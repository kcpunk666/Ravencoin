#!/usr/bin/env python3
"""Portable CI-only probe for exact candidate port leases."""
import concurrent.futures
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from test_framework import util, port_allocator


def launch(*args):
    return subprocess.Popen([sys.executable, str(Path(__file__).resolve())] + list(args),
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True)


def read(proc):
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError("Worker did not return allocation result")
    return json.loads(line)


def close_worker(proc):
    if proc.poll() is None:
        try:
            proc.stdin.write("release\n")
            proc.stdin.flush()
            proc.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()
            proc.wait(timeout=10)
    return proc.returncode


def worker():
    # Intentionally use the same seed in independent processes.
    util.PortSeed.n = 0
    ports = [p for n in range(util.MAX_NODES) for p in (util.p2p_port(n),util.rpc_port(n))]
    assert len(ports) == 2 * util.MAX_NODES
    assert len(ports) == len(set(ports))
    assert ports == [p for n in range(util.MAX_NODES) for p in (util.p2p_port(n),util.rpc_port(n))]
    print(json.dumps(ports), flush=True)
    sys.stdin.readline()


def hold(port):
    print(json.dumps(port_allocator._try_lock(port)), flush=True)
    sys.stdin.readline()


def main():
    # Verify the exact lock implementation rejects a competing owner and
    # releases the byte lock when a worker is killed, without unlinking a file.
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1",0))
        port = s.getsockname()[1]
    holder = launch("--hold",str(port))
    try:
        assert read(holder) is True, "child could not take the byte lock"
        assert port_allocator._try_lock(port) is False, "lock did not exclude parent"
        holder.kill()
        holder.wait(timeout=10)
        assert port_allocator._try_lock(port) is True, "lock remained after child exit"
        competitor = launch("--hold",str(port))
        try:
            assert read(competitor) is False, "lock did not exclude another child"
        finally:
            close_worker(competitor)
    finally:
        if holder.poll() is None:
            holder.kill()
            holder.wait(timeout=10)

    results = []
    for i in range(60):
        children = []
        sockets = []
        errors = []
        try:
            children = [launch("--worker") for _ in range(8)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                tasks = [pool.submit(read,p) for p in children]
                try:
                    allocations = [task.result(timeout=30) for task in tasks]
                except Exception:
                    for child in children:
                        if child.poll() is None:
                            child.kill()
                    raise
            ports = [port for allocation in allocations for port in allocation]
            assert len(ports)==128
            for p in ports:
                s = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
                try:
                    if os.name == "nt":
                        s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                    s.bind(("0.0.0.0",p))
                    sockets.append(s)
                except OSError as exc:
                    errors.append(exc.errno)
                    s.close()
            row = {"group":i+1,"duplicate_assignments":len(ports)-len(set(ports)),
                   "bind_errors":errors}
            results.append(row)
            if row["duplicate_assignments"] or errors:
                print("PORTABLE PROBE FAILURE",json.dumps(row,sort_keys=True),flush=True)
        finally:
            for s in sockets:
                s.close()
            codes = [close_worker(p) for p in children]
        assert all(code==0 for code in codes), "worker failed"
    summary = {"groups":len(results),"assignments":128*len(results),
               "duplicate_assignments":sum(row["duplicate_assignments"] for row in results),
               "bind_errors":sum(len(row["bind_errors"]) for row in results),
               "lock_exclusion_and_abrupt_exit_release":"passed"}
    print("PORTABLE PORT LEASE SUMMARY",json.dumps(summary,sort_keys=True),flush=True)
    assert summary["duplicate_assignments"]==summary["bind_errors"]==0


if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--worker":
        worker()
    elif len(sys.argv)>1 and sys.argv[1]=="--hold":
        hold(int(sys.argv[2]))
    else:
        main()
