#!/usr/bin/env python3
"""Instrument wallet_listtransactions without editing the upstream test or daemon."""
import json
import os
import time
from wallet_listtransactions import ListTransactionsTest

PEER_FIELDS = ("id", "inbound", "version", "relaytxes", "pingtime",
               "pingwait", "startingheight", "synced_headers", "synced_blocks",
               "lastsend", "lastrecv")


class MempoolSyncDiagnostic(ListTransactionsTest):
    def set_test_params(self):
        super().set_test_params()
        self.lane = os.environ["SYNC_MODE"]
        assert self.lane in ("observe", "peer-wait")
        self.sync_count = 0

    def snapshot(self, stage):
        rows = []
        for i, node in enumerate(self.nodes):
            try:
                chain = node.getblockchaininfo()
                peers = [{key: peer.get(key) for key in PEER_FIELDS if key in peer}
                         for peer in node.getpeerinfo()]
                rows.append({"node": i, "height": chain.get("blocks"),
                             "best": chain.get("bestblockhash"),
                             "ibd": chain.get("initialblockdownload"),
                             "mempool": sorted(node.getrawmempool()), "peers": peers})
            except Exception as error:
                rows.append({"node": i, "snapshot_error": type(error).__name__})
        self.log.info("SYNC_SNAPSHOT %s %s", stage, json.dumps(rows, default=str, sort_keys=True))

    def setup_network(self):
        super().setup_network()
        self.snapshot("AFTER_ORIGINAL_SETUP")
        if self.lane == "peer-wait":
            start = time.monotonic()
            deadline = start + 15
            while time.monotonic() < deadline:
                peers = [node.getpeerinfo() for node in self.nodes]
                if all(group and all(p["version"] > 0 and p.get("relaytxes", False)
                                     for p in group) for group in peers):
                    break
                time.sleep(0.05)
            else:
                self.snapshot("PEER_WAIT_TIMEOUT")
                raise AssertionError("Peer readiness barrier timed out")
            # Wait for evidence of round-trip message processing, not only
            # a nonzero version. This is a diagnostic variant, not a fix.
            for node in self.nodes:
                node.ping()
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                peers = [node.getpeerinfo() for node in self.nodes]
                if all(group and all(p["version"] > 0 and p.get("relaytxes", False)
                                     and "pingtime" in p and not p.get("pingwait", 0)
                                     for p in group) for group in peers):
                    self.log.info("PEER_WAIT_COMPLETE elapsed_ms=%.1f", (time.monotonic() - start) * 1000)
                    self.snapshot("AFTER_PEER_WAIT")
                    break
                time.sleep(0.05)
            else:
                self.snapshot("PING_WAIT_TIMEOUT")
                raise AssertionError("Peer ping readiness barrier timed out")

    def sync_all(self, node_groups=None):
        self.sync_count += 1
        start = time.monotonic()
        try:
            super().sync_all(node_groups)
        except Exception:
            self.snapshot("SYNC_FAILURE_%d" % self.sync_count)
            self.log.info("SYNC_FAILURE_ELAPSED ms=%.1f", (time.monotonic() - start) * 1000)
            raise
        self.log.info("SYNC_COMPLETE stage=%d elapsed_ms=%.1f", self.sync_count,
                      (time.monotonic() - start) * 1000)

    def run_test(self):
        super().run_test()
        self.log.info("WALLET_MEMPOOL_DIAGNOSTIC_COMPLETE mode=%s", self.lane)


if __name__ == "__main__":
    MempoolSyncDiagnostic().main()
