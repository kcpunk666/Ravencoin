#!/usr/bin/env python3
# Copyright (c) 2026 The Raven Core developers
# Distributed under the MIT software license, see COPYING.
"""Loopback regtest stress harness for the RPC shutdown candidate.

No automatic retries: every asserted reply must come from its original socket.
All connections and processes are local to the test runner.
"""
import base64
from contextlib import ExitStack
import http.client
import json
import os
import socket
import subprocess
import time
from urllib.parse import urlsplit

from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal, wait_until


class RawRPC:
    def __init__(self, url, stack, close=True):
        u = urlsplit(url)
        assert u.hostname in ('127.0.0.1', 'localhost', '::1')
        self.connection = http.client.HTTPConnection(u.hostname, u.port, timeout=35)
        stack.callback(self.connection.close)
        self.path = u.path or '/'
        auth = base64.b64encode((u.username + ':' + u.password).encode()).decode()
        self.headers = {'Authorization': 'Basic ' + auth,
                        'Content-Type': 'application/json',
                        'Connection': 'close' if close else 'keep-alive'}
        self.seq = 0

    def send(self, method, params=None):
        self.seq += 1
        body = json.dumps({'jsonrpc': '1.0', 'method': method,
                           'params': params or [], 'id': self.seq})
        self.connection.request('POST', self.path, body, self.headers)

    def receive(self):
        response = self.connection.getresponse()
        assert_equal(response.status, 200)
        data = json.loads(response.read())
        assert_equal(data['id'], self.seq)
        assert_equal(data['error'], None)
        return data['result']

    def call(self, method, params=None):
        self.send(method, params)
        return self.receive()


class ShutdownStress(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.extra_args = [['-rpcthreads=12', '-rpcworkqueue=32',
                            '-rpcservertimeout=30']]

    def add_options(self, parser):
        parser.add_option('--rounds', type='int', default=3)

    def active(self, count):
        node = self.nodes[0]
        wait_until(lambda: sum(c['method'] == 'waitfornewblock'
                               for c in node.getrpcinfo()['active_commands']) >= count,
                   timeout=10, err_msg='waiting for all longpolls to be active')

    def shutdown_round(self, delay, workers, count, adversarial):
        node = self.nodes[0]
        tip = {'hash': node.getbestblockhash(), 'height': node.getblockcount()}
        self.log.info('STRESS delay=%d workers=%d polls=%d mixed=%s', delay, workers, count, adversarial)
        with ExitStack() as stack:
            pollers = [RawRPC(node.url, stack) for _ in range(count)]
            for poll in pollers:
                poll.send('waitfornewblock', [30000])
            self.active(count)
            if adversarial:
                # An established keep-alive connection that sends nothing else.
                idle = RawRPC(node.url, stack, close=False)
                assert_equal(idle.call('getblockcount'), tip['height'])
                # A slow sender with an incomplete HTTP request body.
                u = urlsplit(node.url)
                slow = socket.create_connection((u.hostname, u.port), timeout=5)
                stack.callback(slow.close)
                slow.sendall(b'POST / HTTP/1.1\r\nHost: localhost\r\nContent-Length: 100\r\n\r\n{')
                # Close a request only after it is observed running server-side.
                abandoned = RawRPC(node.url, stack)
                abandoned.send('waitfornewblock', [30000])
                self.active(count + 1)
                abandoned.connection.close()
            # A separate socket sends the stop and receives exactly its reply.
            stop = RawRPC(node.url, stack)
            started = time.monotonic()
            stop.send('stop', [delay] if delay else [])
            assert_equal(stop.receive(), 'Raven server stopping')
            # Keep sockets open briefly without reading to emulate delayed readers.
            if adversarial:
                time.sleep(0.5)
            for poll in pollers:
                assert_equal(poll.receive(), tip)
            # Do not close idle/partial connections before checking bounded exit.
            node.wait_until_stopped(timeout=30)
            elapsed = time.monotonic() - started
            assert elapsed < 30, 'shutdown exceeded 30 seconds: %.2f' % elapsed
        self.log.info('STRESS PASS delay=%d workers=%d polls=%d mixed=%s elapsed=%.3fs',
                      delay, workers, count, adversarial, elapsed)

    def failed_start(self, arg, message, expect_http_started):
        node = self.nodes[0]
        assert not node.running
        debug = os.path.join(node.datadir, 'regtest', 'debug.log')
        offset = os.path.getsize(debug)
        process = subprocess.Popen(node.args + node.extra_args + [arg],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            _, stderr = process.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise AssertionError('startup failure did not exit within 30s: ' + arg)
        assert_equal(process.returncode, 1)
        assert message in stderr.decode('utf-8', errors='replace'), stderr
        with open(debug, 'rb') as f:
            f.seek(offset)
            log = f.read().decode('utf-8', errors='replace')
        assert_equal('Starting HTTP server' in log, expect_http_started)
        self.log.info('STARTUP PASS %s HTTP started=%s', arg, expect_http_started)

    def run_test(self):
        assert self.options.rounds > 0
        first = True
        for _ in range(self.options.rounds):
            for delay in (0, 1000):
                for workers, count, mixed in ((12, 6, False), (12, 6, True), (2, 1, False)):
                    if not first:
                        args = ['-rpcthreads=%d' % workers, '-rpcworkqueue=32',
                                '-rpcservertimeout=30']
                        self.start_node(0, extra_args=args)
                    first = False
                    self.shutdown_round(delay, workers, count, mixed)
        # Failure before HTTP startup and failure after HTTP workers have started.
        self.failed_start('-rpcallowip=not-a-subnet', 'Invalid -rpcallowip subnet', False)
        self.failed_start('-onlynet=not-a-network', 'Unknown network specified', True)
        # Verify the same datadir and TCP ports remain usable after both failures.
        self.start_node(0)
        self.shutdown_round(0, 12, 6, True)
        self.log.info('ALL STRESS CASES PASSED')


if __name__ == '__main__':
    ShutdownStress().main()
