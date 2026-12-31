#!/usr/bin/env python3
"""Negative controls for the mnemonic rescan change, isolated regtest only."""
import os
from pathlib import Path

from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal

# Public, synthetic test mnemonic; never use for mainnet.
WORDS = "climb imitate repair vacant moral analyst barely night enemy fault report funny"
EXTENSION = "regtest-only-extension"
OLD_TIME = 1700000000


class MnemonicRecoveryControls(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.extra_args = [["-bip44=1", "-mnemonic=" + WORDS,
                            "-mnemonicpassphrase=" + EXTENSION,
                            "-mocktime=" + str(OLD_TIME)]]

    def run_test(self):
        node = self.nodes[0]
        address = node.getnewaddress()
        node.generatetoaddress(101, address)
        assert node.getbalance() > 0
        height = node.getblockcount()
        wallet = Path(node.datadir) / "regtest" / "wallet.dat"
        variants = [
            ("wrong-extension", ["-bip44=1", "-mnemonic=" + WORDS,
                                 "-mnemonicpassphrase=wrong-regtest-extension"]),
            ("no-extension", ["-bip44=1", "-mnemonic=" + WORDS]),
            ("generated", ["-bip44=1"]),
        ]
        for name, args in variants:
            self.stop_node(0)
            os.rename(str(wallet), str(wallet.with_name("wallet-before-" + name + ".dat")))
            self.start_node(0, extra_args=args + ["-mocktime=0"])
            assert_equal(node.getblockcount(), height)
            assert_equal(node.validateaddress(address)["ismine"], False)
            assert_equal(node.getbalance(), 0)
            self.restart_node(0, extra_args=args + ["-mocktime=0"])
            assert_equal(node.validateaddress(address)["ismine"], False)
            assert_equal(node.getbalance(), 0)
            self.log.info("CONTROL %s PASS", name)


if __name__ == "__main__":
    MnemonicRecoveryControls().main()
