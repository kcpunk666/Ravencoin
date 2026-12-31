#!/usr/bin/env python3
"""Disposable regtest-only recovery probe for PR 1319."""
import os
import time
from pathlib import Path

from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal

# Public test fixture from wallet_bip44.py. Never use real wallet credentials.
WORDS = "climb imitate repair vacant moral analyst barely night enemy fault report funny"
EXTENSION = "regtest-only-extension"
OLD_TIME = 1700000000


class MnemonicRecoveryProbe(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.mode = os.environ.get("RECOVERY_MODE", "plain")
        assert self.mode in ("plain", "extension")
        self.restore_args = ["-bip44=1", "-mnemonic=" + WORDS]
        if self.mode == "extension":
            self.restore_args += ["-mnemonicpassphrase=" + EXTENSION]
        self.extra_args = [self.restore_args + ["-mocktime=" + str(OLD_TIME)]]

    def run_test(self):
        node = self.nodes[0]
        address = node.getnewaddress()
        blocks = node.generatetoaddress(101, address)
        expected_balance = node.getbalance()
        assert expected_balance > 0
        historical = node.getblock(blocks[0])
        assert historical["time"] < int(time.time()) - 86400
        txid = historical["tx"][0]
        expected_tx = node.gettransaction(txid)
        height = node.getblockcount()
        self.stop_node(0)
        # Preserve the original fixture rather than deleting it.
        wallet = Path(node.datadir) / "regtest" / "wallet.dat"
        os.rename(str(wallet), str(wallet.with_name("wallet-original.dat")))
        self.start_node(0, extra_args=self.restore_args + ["-mocktime=0"])
        assert_equal(node.getblockcount(), height)
        assert_equal(node.validateaddress(address)["ismine"], True)
        observed_balance = node.getbalance()
        self.log.info("Recovery mode=%s expected=%s observed=%s", self.mode,
                      expected_balance, observed_balance)
        assert_equal(observed_balance, expected_balance)
        assert_equal(node.gettransaction(txid)["txid"], expected_tx["txid"])
        self.restart_node(0, extra_args=self.restore_args + ["-mocktime=0"])
        assert_equal(node.getbalance(), expected_balance)
        assert_equal(node.gettransaction(txid)["txid"], txid)
        self.log.info("Recovery and restart verified: %s", self.mode)


if __name__ == "__main__":
    MnemonicRecoveryProbe().main()
