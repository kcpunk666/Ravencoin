#!/usr/bin/env python3
"""Independent regtest-only mixed-input signing check for PR #1323."""
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal

ASSET = "MIXEDSIGNPROBE"


class MixedInputSigning(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2
        self.extra_args = [["-assetindex"], ["-assetindex"]]

    def run_test(self):
        sender, source = self.nodes
        sender.generate(432)
        self.sync_all()
        assert_equal(sender.getblockchaininfo()["bip9_softforks"]["assets"]["status"], "active")
        sender.sendtoaddress(source.getnewaddress(), 100)
        sender.issue(ASSET, 100, source.getnewaddress())
        sender.generate(1)
        self.sync_all()
        assert_equal(source.listmyassets(asset=ASSET)[ASSET], 100)

        # Create four confirmed independent asset receipts into the sender wallet.
        receipts = []
        for i in range(4):
            receipt = source.transfer(ASSET, 25, sender.getnewaddress())[0]
            receipts.append(receipt)
            # The miner is a different peer; wait for relay before mining.
            self.sync_all()
            assert receipt in sender.getrawmempool()
            block = sender.generate(1)[0]
            assert receipt in sender.getblock(block)["tx"]
            self.sync_all()
            assert sender.gettransaction(receipt)["confirmations"] > 0
            assert_equal(sender.listmyassets(asset=ASSET)[ASSET], 25 * (i + 1))
        assert_equal(sender.listmyassets(asset=ASSET)[ASSET], 100)
        # listmyassets also returns the matching ownership token.
        assert_equal(source.listmyassets(asset=ASSET), {ASSET + "!": 1})

        # 95 units cannot be covered by fewer than four 25-unit asset inputs.
        # The wallet must also select one or more native RVN inputs for fees.
        txid = sender.transfer(ASSET, 95, source.getnewaddress())[0]
        decoded = sender.getrawtransaction(txid, True)
        parents = [vin["txid"] for vin in decoded["vin"]]
        assert set(receipts).issubset(parents), "Expected all four asset receipts to be selected"
        assert len(parents) >= 5, "Expected an additional native fee input"
        assert all(vin["sequence"] == 0xfffffffe for vin in decoded["vin"]), "Input sequence changed"
        assert sender.gettransaction(txid)["fee"] < 0
        self.log.info("Mixed transaction selected %d inputs, four known asset receipts and native fee input(s)", len(parents))

        block = sender.generate(1)[0]
        assert txid in sender.getblock(block)["tx"]
        self.sync_all()
        assert sender.gettransaction(txid)["confirmations"] > 0
        assert_equal(sender.listmyassets(asset=ASSET)[ASSET], 5)
        assert_equal(source.listmyassets(asset=ASSET)[ASSET], 95)
        assert_equal(source.listmyassets(asset=ASSET + "!")[ASSET + "!"], 1)
        self.log.info("Mixed input signing, confirmation, balances and owner token PASS")


if __name__ == "__main__":
    MixedInputSigning().main()
