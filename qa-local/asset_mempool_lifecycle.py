#!/usr/bin/env python3
"""Local regtest baseline characterization for issue #1282; no fault injection."""
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal


class AssetMempoolLifecycle(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.extra_args = [["-assetindex", "-txindex", "-persistmempool=1"]]

    def check_pending_inputs(self, label):
        n = self.nodes[0]
        pending = set(n.getrawmempool())
        for txid in pending:
            tx = n.getrawtransaction(txid, True)
            for vin in tx["vin"]:
                parent, vout = vin["txid"], vin["vout"]
                if parent in pending:
                    parent_tx = n.getrawtransaction(parent, True)
                    assert vout < len(parent_tx["vout"])
                else:
                    assert n.gettxout(parent, vout, False) is not None, (
                        "Pending transaction has missing confirmed input", txid)
        self.log.info("CHECK %s pending=%d PASS", label, len(pending))

    def mine(self, label, count=1):
        n = self.nodes[0]
        height = n.getblockcount()
        hashes = n.generate(count)
        assert_equal(len(hashes), count)
        assert_equal(n.getblockcount(), height + count)
        self.check_pending_inputs(label)
        return hashes

    def run_test(self):
        n = self.nodes[0]
        self.mine("activation", 432)
        assert_equal(n.getblockchaininfo()["bip9_softforks"]["assets"]["status"], "active")
        asset = "LIFECYCLEPROBE"
        address = n.getnewaddress()
        issue = n.issue(asset, 100, address)[0]
        assert issue in n.getrawmempool()
        self.check_pending_inputs("pending issue")
        self.mine("confirmed issue")
        transfer = n.transfer(asset, 7, n.getnewaddress())[0]
        assert transfer in n.getrawmempool()
        self.check_pending_inputs("pending transfer")

        self.restart_node(0)
        self.check_pending_inputs("restart with pending transfer")
        assert transfer in n.getrawmempool()
        block = self.mine("confirmed transfer")[0]
        assert n.gettransaction(transfer)["confirmations"] > 0
        n.invalidateblock(block)
        self.check_pending_inputs("ordinary block invalidation")
        self.mine("mining resumed")
        self.restart_node(0)
        self.check_pending_inputs("restart after mining")
        self.mine("second mining after restart")


if __name__ == "__main__":
    AssetMempoolLifecycle().main()
