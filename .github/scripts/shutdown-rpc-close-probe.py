#!/usr/bin/env python3
"""CI-only regtest probe: compare idle-connection behavior after successful HTTP replies."""
import base64
import http.client
import json
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit, unquote
from test_framework.test_framework import RavenTestFramework
from test_framework.util import wait_until


class RPC:
    def __init__(self, url):
        parts = urlsplit(url)
        assert parts.scheme == "http" and parts.hostname == "127.0.0.1"
        self.conn = http.client.HTTPConnection(parts.hostname, parts.port, timeout=22)
        credentials = unquote(parts.username) + ":" + unquote(parts.password)
        self.headers = {"Authorization": "Basic " + base64.b64encode(credentials.encode()).decode(),
                        "Content-Type": "application/json"}
        self.path = parts.path or "/"
        self.counter = 0

    def call(self, method, params, expected):
        self.counter += 1
        start = time.monotonic()
        outcome = {}
        try:
            self.conn.request("POST", self.path,
                              json.dumps({"jsonrpc": "1.0", "id": self.counter,
                                          "method": method, "params": params}), self.headers)
            response = self.conn.getresponse()
            payload = json.loads(response.read().decode())
            outcome["http_status"] = response.status
            outcome["ok"] = (response.status == 200 and payload.get("error") is None
                             and payload.get("id") == self.counter and payload.get("result") == expected)
            if not outcome["ok"]:
                outcome["error"] = "UnexpectedRPCReply"
        except Exception as exc:
            outcome = {"ok": False, "error": type(exc).__name__}
        outcome["duration_seconds"] = round(time.monotonic() - start, 6)
        outcome["finished"] = time.monotonic()
        return outcome

    def finish_call(self, method, params, expected, close_after):
        try:
            return self.call(method, params, expected)
        finally:
            if close_after:
                self.close()

    def close(self):
        self.conn.close()


class Probe(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.extra_args = [["-rpcthreads=4"]]

    def add_options(self, parser):
        parser.add_option("--probe-delay", type="int", default=0)
        parser.add_option("--probe-polls", type="int", default=1)
        parser.add_option("--probe-mode", type="choice", choices=["all-open", "replies-close", "all-close"], default="all-close")

    def run_test(self):
        node = self.nodes[0]
        delay = self.options.probe_delay
        count = self.options.probe_polls
        assert delay in (0, 1000) and count in (1, 3)
        height = node.getblockcount()
        tip = {"hash": node.getbestblockhash(), "height": height}
        peers = [RPC(node.url) for _ in range(count + 1)]
        mode = self.options.probe_mode
        close_replies = mode != "all-open"
        record = {"delay_ms": delay, "poll_count": count, "mode": mode}
        try:
            for peer in peers:
                assert peer.call("getblockcount", [], height)["ok"], "RPC warmup failed"
            with ThreadPoolExecutor(max_workers=count + 1) as pool:
                futures = [pool.submit(peer.finish_call, "waitfornewblock", [15000], tip, close_replies)
                           for peer in peers[:count]]
                wait_until(lambda: sum(call["method"] == "waitfornewblock"
                                       for call in node.getrpcinfo()["active_commands"]) == count,
                           timeout=5, err_msg="all longpolls active")
                assert not any(f.done() for f in futures), "longpoll ended before stop"
                if mode == "all-close":
                    # The framework uses a persistent observer RPC socket. Close it
                    # after the barrier, before sending stop. CI-only access to the
                    # existing wrapper internals; no target source modification.
                    node.rpc.auth_service_proxy_instance._AuthServiceProxy__conn.close()
                process = node.process
                def watch_exit():
                    code = process.wait(timeout=25)
                    return code, time.monotonic()
                exit_future = pool.submit(watch_exit)
                sent = time.monotonic()
                record["stop"] = peers[-1].finish_call("stop", [delay] if delay else [], "Raven server stopping", close_replies)
                record["longpolls"] = [future.result(timeout=24) for future in futures]
                try:
                    code, ended = exit_future.result(timeout=27)
                    record["exit"] = {"code": code, "seconds_after_stop": round(ended - sent, 6)}
                except Exception as exc:
                    record["exit"] = {"error": type(exc).__name__}
                for reply in [record["stop"]] + record["longpolls"]:
                    reply["seconds_after_stop"] = round(reply.pop("finished") - sent, 6)
                if record["exit"].get("code") == 0:
                    node.wait_until_stopped(timeout=2)
                record["passed"] = (record["stop"]["ok"] and
                                    all(r["ok"] and r["seconds_after_stop"] >= 0 for r in record["longpolls"]) and
                                    record["exit"].get("code") == 0)
        except Exception as exc:
            record["probe_error"] = type(exc).__name__
            record["passed"] = False
        finally:
            for peer in peers:
                peer.close()
            print("PHASE_RESULT " + json.dumps(record, sort_keys=True), flush=True)
        assert record["passed"], "shutdown phase probe failed"


if __name__ == "__main__":
    Probe().main()
