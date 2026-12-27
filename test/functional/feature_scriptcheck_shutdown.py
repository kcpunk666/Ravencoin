#!/usr/bin/env python3
# Copyright (c) 2026 The Raven Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Verify clean shutdown and restart with script-check worker threads."""

from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal


class ScriptCheckShutdownTest(RavenTestFramework):
    def set_test_params(self):
        self.num_nodes = 1
        self.setup_clean_chain = True
        self.extra_args = [["-par=2"]]

    def run_test(self):
        node = self.nodes[0]
        self.log.info("Restart with an idle script-check worker")
        self.restart_node(0, extra_args=["-par=2"])
        assert_equal(node.getblockcount(), 0)

        self.log.info("Mine a block and restart with a script-check worker")
        tip = node.generate(1)[0]
        self.restart_node(0, extra_args=["-par=2"])
        assert_equal(node.getbestblockhash(), tip)

        self.log.info("Restart without background script-check workers")
        self.restart_node(0, extra_args=["-par=1"])
        assert_equal(node.getbestblockhash(), tip)


if __name__ == "__main__":
    ScriptCheckShutdownTest().main()
