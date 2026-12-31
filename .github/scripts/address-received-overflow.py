#!/usr/bin/env python3
"""Independent regtest validation of RavenProject/Ravencoin PR #1322."""
import os
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal, assert_raises_rpc_error

COIN = 100000000
QTY = 9000000001
DELTA = QTY * COIN
SIGNED_CROSSING = ((1 << 63) - 1) // DELTA + 1
UNSIGNED_CROSSING = ((1 << 64) - 1) // DELTA + 1
ASSET = "RECEIVED_OVERFLOW_TEST"


class ReceivedOverflowTest(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 1
        self.extra_args = [["-addressindex", "-assetindex"]]

    def run_test(self):
        node = self.nodes[0]
        lane = os.environ["VALIDATION_LANE"]
        assert lane in ("develop", "candidate")
        node.generate(432)
        assert_equal(node.getblockchaininfo()["bip9_softforks"]["assets"]["status"], "active")
        a, b, rvn = [node.getnewaddress() for _ in range(3)]

        # Confirm ordinary RVN results still agree in both RPC forms.
        node.sendtoaddress(rvn, 5)
        node.generate(1)
        ordinary = node.getaddressbalance({"addresses": [rvn]})
        assert_equal(ordinary, {"balance": 5 * COIN, "received": 5 * COIN})
        expanded = {row["assetName"]: row for row in
                    node.getaddressbalance({"addresses": [rvn]}, True)}
        assert_equal(expanded["RVN"], dict(ordinary, assetName="RVN"))

        node.issue(ASSET, QTY, a, "", 0, False)
        node.generate(1)
        query = {"addresses": [a]}

        def row():
            return {r["assetName"]: r for r in
                    node.getaddressbalance(query, True)}[ASSET]

        def check(receipts, balance):
            actual = row()
            assert_equal(actual["balance"], balance)
            assert_equal(type(actual["received"]), int)
            assert_equal(actual["received"], receipts * DELTA)
            self.log.info("RECEIVED_EXACT receipts=%d balance=%d received=%d",
                          receipts, balance, actual["received"])

        check(1, DELTA)
        for receipts in range(2, (UNSIGNED_CROSSING if lane == "candidate" else SIGNED_CROSSING) + 1):
            node.transfer(ASSET, QTY, b)
            node.generate(1)
            check(receipts - 1, 0)
            node.transfer(ASSET, QTY, a)
            last = node.generate(1)[0]
            if lane == "develop" and receipts == SIGNED_CROSSING:
                actual = row()
                assert_equal(actual["balance"], DELTA)
                assert actual["received"] != receipts * DELTA, actual
                self.log.info("BASELINE_OVERFLOW observed=%s expected=%d",
                              actual["received"], receipts * DELTA)
            elif receipts == UNSIGNED_CROSSING:
                assert_raises_rpc_error(-1, "Address received amount exceeds uint64 range",
                                        node.getaddressbalance, query, True)
                self.log.info("UNSIGNED_LIMIT_REJECTED expected=%d", receipts * DELTA)
                node.invalidateblock(last)
                check(UNSIGNED_CROSSING - 1, 0)
                node.reconsiderblock(last)
                assert_raises_rpc_error(-1, "Address received amount exceeds uint64 range",
                                        node.getaddressbalance, query, True)
                self.log.info("BOUNDARY_REORG_VERIFIED")
            else:
                check(receipts, DELTA)

        self.log.info("ADDRESS_RECEIVED_VALIDATION_COMPLETE lane=%s", lane)


if __name__ == "__main__":
    ReceivedOverflowTest().main()
