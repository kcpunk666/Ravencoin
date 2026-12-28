#!/usr/bin/env python3
"""Repeat the two wallet regressions against exact, separately built nodes.

Preserve exit status, failure signatures, per-node port assignments and logs.
All node data is generated regtest data; never archive datadirs or cookies.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

TESTS = ("wallet_bip44.py", "wallet_encryption.py")
FAILURE_HINTS = ("unable to bind", "address already in use", "bind failed",
                 "unable to start http server", "unable to initialize http event loop keepalive",
                 "failed to decrypt bip 39", "wallet/crypter.cpp:",
                 "assertionerror:", "remote end closed connection",
                 "connectionrefusederror", "error: no rpc connection")
PORT_KEYS = ("port", "rpcport")


def live_group_members(pgid):
    result = subprocess.run(["ps", "-eo", "pid=,pgid=,stat="], check=True,
                            capture_output=True, text=True)
    return [int(pid) for pid, group, state in
            (line.split() for line in result.stdout.splitlines())
            if int(group) == pgid and not state.startswith("Z")]


def cleanup_group(pgid):
    members = live_group_members(pgid)
    if not members:
        return []
    # Each test process has its own session. Only its group is signalled.
    try:
        os.killpg(pgid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    deadline = time.monotonic() + 5
    while live_group_members(pgid) and time.monotonic() < deadline:
        time.sleep(0.1)
    if live_group_members(pgid):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    return members


def port_manifest(data):
    rows = []
    for path in sorted(data.glob("node*/raven.conf")):
        for line in path.read_text(errors="replace").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() in PORT_KEYS:
                rows.append({"node": path.parent.name, "kind": key.strip(),
                             "port": value.strip()})
    return rows


def run_case(target, evidence, work, mode, number, test):
    name = f"{mode}-{number:02d}-{Path(test).stem}"
    output = evidence / name
    output.mkdir()
    data = work / name
    argv = [sys.executable, str(target / "test/functional" / test),
            "--srcdir=" + str(target / "src"), "--nocleanup",
            "--tmpdir=" + str(data), "--portseed=" + str(100 + number * 2 + TESTS.index(test))]
    started = time.monotonic()
    timed_out = False
    with (output / "console.log").open("w") as stream:
        process = subprocess.Popen(argv, cwd=target, stdout=stream,
                                   stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = process.wait(timeout=180)
        except subprocess.TimeoutExpired:
            timed_out = True
            cleanup_group(process.pid)
            rc = process.wait(timeout=10)
        finally:
            leftovers = cleanup_group(process.pid)
    console = (output / "console.log").read_text(errors="replace")
    ports = port_manifest(data)
    repeats = sorted(p for p, n in Counter(r["port"] for r in ports).items() if n > 1)
    (output / "ports.json").write_text(json.dumps({"ports": ports, "duplicate_ports": repeats}, indent=2))
    # Copy logs only, not wallet files, configuration, cookie or chain state.
    logfiles = []
    for path in [data / "test_framework.log"] + sorted(data.glob("node*/regtest/debug.log")):
        if path.is_file():
            dst = output / ("test_framework.log" if path.name == "test_framework.log"
                            else path.parent.parent.name + "-debug.log")
            shutil.copyfile(path, dst)
            logfiles.append(dst)
    hints = set()
    for path in [output / "console.log"] + logfiles:
        for line in path.read_text(errors="replace").splitlines():
            for hint in FAILURE_HINTS:
                if hint in line.lower():
                    hints.add(hint)
    if timed_out:
        hints.add("timeout")
    if leftovers:
        hints.add("leftover process group")
    if rc == 0 and "Tests successful" not in console:
        hints.add("missing positive success marker")
    ok = rc == 0 and "Tests successful" in console and not timed_out and not leftovers
    result = {"mode": mode, "round": number, "test": test, "returncode": rc,
              "status": "PASS" if ok else "FAIL", "seconds": round(time.monotonic()-started, 3),
              "hints": "; ".join(sorted(hints)), "duplicate_ports": ",".join(repeats)}
    (output / "result.json").write_text(json.dumps(result, indent=2))
    # Clean only our isolated test directories once all processes stopped.
    if not live_group_members(process.pid) and data.is_dir():
        shutil.rmtree(data)
    return result, ports


def main():
    parser = argparse.ArgumentParser()
    for name in ("target", "evidence", "work"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--rounds", type=int, default=5)
    opts = parser.parse_args()
    assert opts.rounds > 0
    target, evidence, work = (opts.target.resolve(), opts.evidence.resolve(), opts.work.resolve())
    work.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=True)
    rows = []
    fields = ["mode", "round", "test", "returncode", "status", "seconds", "hints", "duplicate_ports"]
    with (evidence / "results.tsv").open("w", newline="") as result_file:
        writer = csv.DictWriter(result_file, fieldnames=fields, delimiter="\t")
        writer.writeheader()

        def record(item):
            result, _ = item
            rows.append(result)
            writer.writerow(result)
            result_file.flush()
            print("WALLET-AB", json.dumps(result, sort_keys=True), flush=True)

        for number in range(1, opts.rounds + 1):
            for test in TESTS:
                record(run_case(target, evidence, work, "serial", number, test))
        for number in range(1, opts.rounds + 1):
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(run_case, target, evidence, work, "parallel", number, test)
                           for test in TESTS]
                outcomes = [future.result() for future in futures]
            # Diagnose overlaps between the two parallel tests as well.
            owners = {}
            for (result, ports) in outcomes:
                for port in ports:
                    owners.setdefault(port["port"], []).append([result["test"], port["node"], port["kind"]])
            overlap = {port: values for port, values in owners.items()
                       if len(set(value[0] for value in values)) > 1}
            (evidence / f"parallel-{number:02d}-overlaps.json").write_text(json.dumps(overlap, indent=2))
            print(f"PARALLEL-PORT-OVERLAP round={number} {json.dumps(overlap)}", flush=True)
            for item in outcomes:
                record(item)
    assert len(rows) == opts.rounds * 4
    print("WALLET-AB SUMMARY", json.dumps(dict(Counter(row["status"] for row in rows)), sort_keys=True))
    return 1 if any(row["status"] != "PASS" for row in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
