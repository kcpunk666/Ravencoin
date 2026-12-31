#!/usr/bin/env python3
"""Diagnostic only: compare raw lookup latency with and without txindex on regtest.

No timing pass/fail threshold: runner load and cache state vary.
Only a small number of sequential, ordinary RPC calls are made.
"""
from time import perf_counter
from decimal import Decimal, ROUND_DOWN
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal, connect_nodes_bi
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
        # Exercise a partially spent transaction on both sides of a clean
        # restart, so the fallback must also work from persisted chainstate.
        child_coin = plain.gettxout(child_txid, 0)
        assert_equal(child_coin is not None, True)
        count = 16
        value = ((child_coin["value"] - Decimal("0.01")) / count).quantize(
            Decimal("0.00000001"), rounding=ROUND_DOWN)
        outputs = {plain.getnewaddress(): value for _ in range(count)}
        assert_equal(len(outputs), count)
        fanout = plain.createrawtransaction([{"txid": child_txid, "vout": 0}], outputs)
        signed_fanout = plain.signrawtransaction(fanout)
        assert_equal(signed_fanout["complete"], True)
        fanout_txid = plain.sendrawtransaction(signed_fanout["hex"])
        plain.generate(1)
        self.sync_all()
        assert_equal(len(indexed.getrawtransaction(fanout_txid, True)["vout"]), count)
        # A many-input transaction requires more fee than the one-input
        # setup transactions. Budget for up to 4 kB at the stricter node's
        # advertised relay rate, and verify the signed size before broadcast.
        relay_rate = max(node.getnetworkinfo()["relayfee"] for node in (plain, indexed))
        consolidation_fee = max(Decimal("0.01"), relay_rate * Decimal(4))
        consolidate = plain.createrawtransaction(
            [{"txid": fanout_txid, "vout": n} for n in range(count - 1)],
            {plain.getnewaddress(): value * (count - 1) - consolidation_fee})
        signed_consolidate = plain.signrawtransaction(consolidate)
        assert_equal(signed_consolidate["complete"], True)
        signed_bytes = len(signed_consolidate["hex"]) // 2
        assert consolidation_fee * 1000 >= relay_rate * signed_bytes
        self.log.info("Consolidation fixture: bytes=%d relay_rate=%s fee=%s",
                      signed_bytes, relay_rate, consolidation_fee)
        plain.sendrawtransaction(signed_consolidate["hex"])
        plain.generate(1)
        self.sync_all()

        def check_partial(label):
            for node in (plain, indexed):
                for n in range(count - 1):
                    assert_equal(node.gettxout(fanout_txid, n), None)
                assert_equal(node.gettxout(fanout_txid, count - 1)["value"], value)
            for verbose in (False, True):
                a = self.lookup(plain, label, fanout_txid, verbose, True, 3)
                b = self.lookup(indexed, label, fanout_txid, verbose, True, 3)
                assert_equal(a, b)

        check_partial("partially_spent")
        tip = plain.getbestblockhash()
        self.stop_nodes()
        self.start_nodes()
        connect_nodes_bi(self.nodes, 0, 1)
        self.sync_all()
        assert_equal(plain.getbestblockhash(), tip)
        assert_equal(indexed.getbestblockhash(), tip)
        check_partial("restarted_partially_spent")
        self.lookup(indexed, "restarted_fully_spent", txid, False, True)
        self.lookup(plain, "restarted_fully_spent", txid, False, False)
        self.lookup(indexed, "restarted_absent", missing, False, False)
        self.lookup(plain, "restarted_absent", missing, False, False)
        # Exercise a persisted backing-view key shadowed by a spent cache
        # entry, then restore it by invalidating that block on both nodes.
        last = count - 1
        final_spend = plain.createrawtransaction(
            [{"txid": fanout_txid, "vout": last}],
            {plain.getnewaddress(): value - Decimal("0.01")})
        signed_final = plain.signrawtransaction(final_spend)
        assert_equal(signed_final["complete"], True)
        plain.sendrawtransaction(signed_final["hex"])
        block = plain.generate(1)[0]
        self.sync_all()
        assert_equal(plain.gettxout(fanout_txid, last, False), None)
        self.lookup(plain, "spent_persisted_output", fanout_txid, False, False)
        self.lookup(indexed, "spent_persisted_output", fanout_txid, False, True)
        for node in (plain, indexed):
            node.invalidateblock(block)
        self.sync_all()
        assert_equal(plain.getbestblockhash(), tip)
        for node in (plain, indexed):
            assert_equal(node.gettxout(fanout_txid, last, False)["value"], value)
        a = self.lookup(plain, "reorg_restored_output", fanout_txid, False, True)
        b = self.lookup(indexed, "reorg_restored_output", fanout_txid, False, True)
        assert_equal(a, b)
        for node in (plain, indexed):
            node.reconsiderblock(block)
        self.sync_all()
        assert_equal(plain.getbestblockhash(), block)
        assert_equal(plain.gettxout(fanout_txid, last, False), None)
        self.lookup(plain, "reorg_reapplied_spend", fanout_txid, False, False)
        self.log.info("LOOKUP_DIAGNOSTICS_COMPLETE")


if __name__ == "__main__":
    RawTransactionLatency().main()
