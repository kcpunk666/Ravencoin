#!/usr/bin/env python3
"""Record cache-clock state without changing upstream wallet test assertions."""
import json
import os
from wallet_listtransactions import ListTransactionsTest


class CacheMocktimeProbe(ListTransactionsTest):
    def set_test_params(self):
        super().set_test_params()
        self.clock_mode = os.environ.get("CLOCK_PROBE_MODE", "wallet")
        assert self.clock_mode in ("wallet", "unmocked")
        if self.clock_mode == "unmocked":
            self.disable_mocktime()
        self.sync_stage = 0

    def setup_chain(self):
        self.requested_time = self.mocktime
        super().setup_chain()
        self.log.info("CACHE_CLOCK requested=%d after_cache=%d preserved=%s",
                      self.requested_time, self.mocktime, self.requested_time == self.mocktime)
        if self.clock_mode == "unmocked":
            assert self.requested_time == self.mocktime == 0

    def sync_all(self, node_groups=None):
        self.sync_stage += 1
        try:
            super().sync_all(node_groups)
        except Exception:
            info = []
            for i, node in enumerate(self.nodes):
                try:
                    chain = node.getblockchaininfo()
                    info.append({"node": i, "height": chain.get("blocks"),
                                 "best": chain.get("bestblockhash"),
                                 "mediantime": chain.get("mediantime"),
                                 "progress": chain.get("verificationprogress"),
                                 "mempool": sorted(node.getrawmempool()),
                                 "peers": [{k: p.get(k) for k in ("id", "version", "relaytxes",
                                      "startingheight", "synced_blocks", "synced_headers", "inbound")}
                                           for p in node.getpeerinfo()]})
                except Exception as error:
                    info.append({"node": i, "snapshot_error": type(error).__name__})
            self.log.info("CACHE_SYNC_FAILURE stage=%d clock=%d snapshot=%s", self.sync_stage,
                          self.mocktime, json.dumps(info, default=str, sort_keys=True))
            raise

    def run_test(self):
        if self.clock_mode == "wallet":
            super().run_test()
        else:
            assert self.mocktime == 0
            assert all(node.getblockcount() == 200 for node in self.nodes)
        self.log.info("CACHE_CLOCK_PROBE_COMPLETE mode=%s", self.clock_mode)


if __name__ == "__main__":
    CacheMocktimeProbe().main()
