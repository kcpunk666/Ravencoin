#!/usr/bin/env python3
"""Independent regtest-only historical asset wallet recovery probe for PR 1319."""
import os
from pathlib import Path

from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal

# Public test fixture, never use for production funds.
WORDS = "climb imitate repair vacant moral analyst barely night enemy fault report funny"
EXTENSION = "regtest-only-extension"
OLD_TIME = 1700000000
ASSET = "RECOVERYPROBE"


class MnemonicAssetRecovery(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2
        self.restore_args = ["-bip44=1", "-mnemonic=" + WORDS,
                             "-mnemonicpassphrase=" + EXTENSION,
                             "-assetindex", "-keypool=20"]
        self.extra_args = [self.restore_args + ["-mocktime=" + str(OLD_TIME)],
                           ["-mocktime=" + str(OLD_TIME)]]

    def run_test(self):
        n, other = self.nodes
        mining_address = n.getnewaddress()
        asset_address = n.getnewaddress()
        recipient = other.getnewaddress()
        n.generatetoaddress(432, mining_address)
        assert_equal(n.getblockchaininfo()["bip9_softforks"]["assets"]["status"], "active")
        issued = n.issue(ASSET, 100, asset_address)[0]
        n.generatetoaddress(3, mining_address)
        expected_assets = {ASSET: 100, ASSET + "!": 1}
        assert_equal(n.listmyassets(asset=ASSET + "*"), expected_assets)
        expected_balance = n.getbalance()
        assert expected_balance > 0
        assert_equal(n.gettransaction(issued)["txid"], issued)
        tip = n.getblockcount()

        self.stop_node(0)
        wallet = Path(n.datadir) / "regtest" / "wallet.dat"
        os.rename(str(wallet), str(wallet.with_name("wallet-original.dat")))
        args = self.restore_args + ["-mocktime=0"]
        self.start_node(0, extra_args=args)

        assert_equal(n.getblockcount(), tip)
        assert_equal(n.validateaddress(mining_address)["ismine"], True)
        assert_equal(n.validateaddress(asset_address)["ismine"], True)
        actual_balance = n.getbalance()
        actual_assets = n.listmyassets(asset=ASSET + "*")
        self.log.info("RESTORE rvn expected=%s observed=%s; assets expected=%s observed=%s",
                      expected_balance, actual_balance, expected_assets, actual_assets)
        assert_equal((actual_balance, actual_assets), (expected_balance, expected_assets))
        assert_equal(n.gettransaction(issued)["txid"], issued)
        self.restart_node(0, extra_args=args)
        assert_equal(n.listmyassets(asset=ASSET + "*"), expected_assets)
        assert_equal(n.getbalance(), expected_balance)
        self.log.info("RESTORE and restart PASS")

        # Spend only simulated test assets and verify the confirmed transfer.
        assert_equal(n.validateaddress(recipient)["ismine"], False)
        sent = n.transfer(ASSET, 7, recipient)[0]
        n.generatetoaddress(1, mining_address)
        remaining = {ASSET: 93, ASSET + "!": 1}
        assert_equal(n.listmyassets(asset=ASSET + "*"), remaining)
        assert_equal(n.listassetbalancesbyaddress(recipient)[ASSET], 7)
        assert n.gettransaction(sent)["confirmations"] > 0
        self.restart_node(0, extra_args=args)
        assert_equal(n.listmyassets(asset=ASSET + "*"), remaining)
        assert_equal(n.listassetbalancesbyaddress(recipient)[ASSET], 7)
        self.log.info("TRANSFER and restart PASS")


if __name__ == "__main__":
    MnemonicAssetRecovery().main()
