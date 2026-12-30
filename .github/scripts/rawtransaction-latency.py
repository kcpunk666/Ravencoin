#!/usr/bin/env python3
"""Diagnostic only: compare raw lookup latency with and without txindex on regtest.

No timing pass/fail threshold: runner load and cache state vary.
Only a small number of sequential, ordinary RPC calls are made.
"""
from time import perf_counter
from decimal import Decimal
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal
from test_framework.authproxy import JSONRPCException


class RawTransactionLatency(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2
        self.extra_args = [["-txindex=0"], ["-txindex=1"]]

    def lookup(self, node, label, txid, verbose, expect_found, samples=1):
        values = []
        for sample in range(samples):
            t0 = perf_counter()
            try:
                result = node.getrawtransaction(txid, verbose)
            except JSONRPCException as exc:
                assert_equal(expect_found, False)
                assert_equal(exc.error["code"], -5)
                result = None
            else:
                assert_equal(expect_found, True)
                if verbose:
                    assert_equal(result["txid"], txid)
            self.log.info("LOOKUP node=%d case=%s verbose=%s sample=%d elapsed_ms=%.3f found=%s",
                          node.index, label, verbose, sample + 1,
                          (perf_counter() - t0) * 1000, result is not None)
            values.append(result)
        return values[-1]

    def run_test(self):
        plain, indexed = self.nodes
        plain.generate(110)
        self.sync_all()
        assert_equal(plain.getbestblockhash(), indexed.getbestblockhash())
        coin = plain.listunspent()[0]
        spent_txid = coin["txid"]
        raw = plain.createrawtransaction(
            [{"txid": spent_txid, "vout": coin["vout"]}],
            {plain.getnewaddress(): coin["amount"] - Decimal("0.01")})
        signed = plain.signrawtransaction(raw)
        assert_equal(signed["complete"], True)
        txid = plain.sendrawtransaction(signed["hex"])
        self.sync_all()

        for verbose in (False, True):
            a = self.lookup(plain, "mempool", txid, verbose, True, 3)
            b = self.lookup(indexed, "mempool", txid, verbose, True, 3)
            assert_equal(a, b)

        plain.generate(1)
        self.sync_all()
        assert_equal(plain.getbestblockhash(), indexed.getbestblockhash())
        assert_equal(plain.gettxout(spent_txid, coin["vout"]), None)
        for verbose in (False, True):
            a = self.lookup(plain, "confirmed_unspent", txid, verbose, True, 3)
            b = self.lookup(indexed, "confirmed_unspent", txid, verbose, True, 3)
            assert_equal(a, b)
        # Spend the ordinary transaction we created above, not the coinbase.
        # Coinbase may contain an additional commitment output.
        parent = indexed.getrawtransaction(txid, True)
        assert_equal(len(parent["vout"]), 1)
        output = plain.gettxout(txid, 0)
        assert_equal(output is not None, True)
        child = plain.createrawtransaction(
            [{"txid": txid, "vout": 0}],
            {plain.getnewaddress(): output["value"] - Decimal("0.01")})
        signed_child = plain.signrawtransaction(child)
        assert_equal(signed_child["complete"], True)
        child_txid = plain.sendrawtransaction(signed_child["hex"])
        plain.generate(1)
        self.sync_all()
        assert_equal(plain.getbestblockhash(), indexed.getbestblockhash())
        assert_equal(plain.gettxout(txid, 0), None)
        assert_equal(indexed.gettxout(txid, 0), None)
        assert_equal(indexed.getrawtransaction(child_txid, True)["confirmations"], 1)
        self.lookup(indexed, "confirmed_fully_spent", txid, False, True)
        self.lookup(plain, "confirmed_fully_spent", txid, False, False)
        # Use one deterministic absent hash, never an external/mainnet txid.
        missing = "12" * 32
        self.lookup(indexed, "absent", missing, False, False)
        self.lookup(plain, "absent", missing, False, False)
        self.log.info("LOOKUP_DIAGNOSTICS_COMPLETE")


if __name__ == "__main__":
    RawTransactionLatency().main()
