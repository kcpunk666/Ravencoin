#!/usr/bin/env python3
"""Summarize a default functional run and preserve diagnostics, not wallet data."""
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import sys

evidence, work = map(Path, sys.argv[1:])
log = (evidence / "full-functional.log").read_text(errors="replace")
log = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", log)
rows = {}
for line in log.splitlines():
    cols = [part.strip() for part in line.split("|")]
    if len(cols) != 3 or not re.fullmatch(r"[\w-]+\.py(?:\s+.*)?", cols[0]):
        continue
    m = re.search(r"\b(Passed|Failed|Skipped)$", cols[1])
    if m:
        rows[cols[0]] = m.group(1).lower()
counts = Counter(rows.values())
summary = {"total": len(rows), "passed": counts["passed"], "failed": counts["failed"],
           "skipped": counts["skipped"], "failed_tests": [n for n, s in rows.items() if s == "failed"],
           "skipped_tests": [n for n, s in rows.items() if s == "skipped"]}
(evidence / "summary.json").write_text(json.dumps(summary, indent=2))
(evidence / "results.json").write_text(json.dumps(rows, indent=2))
print("FULL-AB SUMMARY", json.dumps(summary, sort_keys=True), flush=True)

# Test runner removes successful directories. Retain diagnostic logs and port
# assignments from remaining test directories without copying raw configs.
for case in sorted(work.glob("raven_test_runner_*/*")):
    if not case.is_dir() or not (case.name.startswith(("feature_", "interface_", "mempool_", "mining_", "p2p_", "rpc_", "wallet_", "example_"))):
        continue
    dest = evidence / "remaining-logs" / case.parent.name / case.name
    dest.mkdir(parents=True, exist_ok=True)
    ports = []
    for config in sorted(case.glob("node*/raven.conf")):
        for line in config.read_text(errors="replace").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() in ("rpcport", "port"):
                ports.append({"node": config.parent.name, "kind": key.strip(), "port": value.strip()})
    duplicates = sorted(p for p, count in Counter(p["port"] for p in ports).items() if count > 1)
    (dest / "ports.json").write_text(json.dumps({"ports": ports, "duplicate_ports": duplicates}, indent=2))
    for path in [case / "test_framework.log"] + sorted(case.glob("node*/regtest/debug.log")):
        if path.is_file():
            name = "test_framework.log" if path.name == "test_framework.log" else path.parent.parent.name + "-debug.log"
            shutil.copyfile(path, dest / name)
