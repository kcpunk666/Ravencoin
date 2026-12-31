#!/usr/bin/env python3
"""Bounded mixed-asset lifecycle characterization on an isolated regtest node."""
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal

CYCLES = 10
ROOT = "LIFECYCLEBATCH"
CHILD = ROOT + "/CHILD"
UNIQUE = CHILD + "#SERIAL"
EXPECTED = {ROOT: 1000, ROOT + "!": 1, CHILD: 1000, CHILD + "!": 1, UNIQUE: 1}


class MixedAssetLifecycle(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.extra_args = [["-assetindex", "-txindex", "-persistmempool=1"]]

    def check_pool(self):
        n = self.nodes[0]
        pending = set(n.getrawmempool())
        for txid in pending:
            tx = n.getrawtransaction(txid, True)
            for vin in tx["vin"]:
                parent, vout = vin["txid"], vin["vout"]
                if parent in pending:
                    assert vout < len(n.getrawtransaction(parent, True)["vout"])
                else:
                    assert n.gettxout(parent, vout, False) is not None, (
                        "Pending input absent from chain and pool", txid)
        return pending

    def mine(self):
        n = self.nodes[0]
        height = n.getblockcount()
        block = n.generate(1)[0]
        assert_equal(n.getblockcount(), height + 1)
        self.check_pool()
        return block

    def holdings(self):
        assert_equal(self.nodes[0].listmyassets(asset=ROOT + "*"), EXPECTED)

    def run_test(self):
        n = self.nodes[0]
        n.generate(432)
        assert_equal(n.getblockchaininfo()["bip9_softforks"]["assets"]["status"], "active")
        n.issue(ROOT, 1000)
        self.mine()
        n.issue(CHILD, 1000)
        self.mine()
        n.issue(UNIQUE)
        self.mine()
        self.holdings()

        for cycle in range(1, CYCLES + 1):
            # Ordinary wallet self-transfers exercise each asset type without
            # changing ownership or creating conflicting payments.
            transfers = []
            for name, qty in [(ROOT, 2), (CHILD, 3), (UNIQUE, 1), (ROOT + "!", 1)]:
                transfers.append(n.transfer(name, qty, n.getnewaddress())[0])
            assert set(transfers).issubset(self.check_pool())
            self.restart_node(0)
            assert set(transfers).issubset(self.check_pool())
            block = self.mine()
            for txid in transfers:
                assert n.gettransaction(txid)["confirmations"] > 0
            self.holdings()

            n.invalidateblock(block)
            returned = len(set(transfers) & self.check_pool())
            self.log.info("CYCLE %d returned %d/%d transactions after ordinary invalidation",
                          cycle, returned, len(transfers))
            self.mine()
            self.holdings()
            self.restart_node(0)
            self.check_pool()
            self.mine()
            self.holdings()
            self.log.info("CYCLE %d PASS", cycle)


if __name__ == '__main__':
    MixedAssetLifecycle().main()
