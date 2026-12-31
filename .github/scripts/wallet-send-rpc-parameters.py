#!/usr/bin/env python3
"""Independent regtest validation of wallet RPC argument positions in PR #1223."""
import os
from decimal import Decimal
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal, assert_raises_rpc_error
from test_framework.authproxy import JSONRPCException


class SendArgumentsTest(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2

    def run_test(self):
        lane = os.environ["VALIDATION_LANE"]
        assert lane in ("master", "candidate")
        n, receiver = self.nodes
        n.generate(110)
        self.sync_all()
        source = None
        assert_equal(n.settxfee(Decimal("0.01")), True)

        def fund_source():
            # Ordinary wallet sends can consume the smallest UTXO, including a
            # prior test's source. Fund a fresh address immediately before each
            # source-restricted call and verify the confirmed spendable output.
            address = n.getnewaddress()
            txid = n.sendtoaddress(address, 200)
            n.generate(1)
            self.sync_all()
            outputs = n.listunspent(1, 9999999, [address])
            assert_equal(len(outputs), 1)
            assert_equal(outputs[0]["txid"], txid)
            assert_equal(outputs[0]["amount"], Decimal("200"))
            assert_equal(outputs[0]["spendable"], True)
            self.log.info("SOURCE_FUNDED amount=%s", outputs[0]["amount"])
            return address

        def verify(txid, dest, amount, subtract=False, comment=None, comment_to=None, restricted=False):
            tx = n.gettransaction(txid)
            decoded = n.decoderawtransaction(tx["hex"])
            fee = -tx["fee"]
            assert fee > 0
            paid = sum(out["value"] for out in decoded["vout"]
                       if dest in out["scriptPubKey"].get("addresses", []))
            assert_equal(paid, Decimal(str(amount)) - fee if subtract else Decimal(str(amount)))
            if comment is not None:
                assert_equal(tx.get("comment"), comment)
            if comment_to is not None:
                assert_equal(tx.get("to"), comment_to)
            if restricted:
                for vin in decoded["vin"]:
                    prev = n.decoderawtransaction(n.gettransaction(vin["txid"])["hex"])
                    assert_equal(prev["vout"][vin["vout"]]["scriptPubKey"]["addresses"], [source])
                for out in decoded["vout"]:
                    assert out["scriptPubKey"]["addresses"][0] in (source, dest)
            n.generate(1)
            self.sync_all()
            assert_equal(receiver.getreceivedbyaddress(dest), paid)
            return fee

        # Required-only behavior must work in both lanes.
        for method in ("sendtoaddress", "sendfromaddress", "sendmany"):
            dest = receiver.getnewaddress()
            if method == "sendtoaddress":
                txid = n.sendtoaddress(dest, 2)
            elif method == "sendfromaddress":
                source = fund_source()
                txid = n.sendfromaddress(source, dest, 2)
            else:
                txid = n.sendmany("", {dest: 2})
            verify(txid, dest, 2, restricted=(method == "sendfromaddress"))
            self.log.info("MINIMAL_OK %s", method)

        def exercise(label, invoke, subtract=False, comment=None, comment_to=None, restricted=False):
            nonlocal source
            if restricted:
                source = fund_source()
            dest = receiver.getnewaddress()
            before = set(n.getrawmempool())
            try:
                txid = invoke(dest)
            except JSONRPCException as error:
                if lane != "master":
                    raise
                assert_equal(set(n.getrawmempool()), before)
                assert "funds" not in error.error["message"].lower(), error.error
                self.log.info("BASELINE_ARGUMENT_FAILURE %s code=%s message=%s",
                              label, error.error["code"], error.error["message"])
                return
            assert lane == "candidate", "Unexpected baseline success: " + label
            fee = verify(txid, dest, 2, subtract, comment, comment_to, restricted)
            self.log.info("CANDIDATE_ARGUMENT_OK %s fee=%s", label, fee)

        exercise("sendfromaddress_comment", lambda d: n.sendfromaddress(source, d, 2, "memo"),
                 comment="memo", restricted=True)
        exercise("sendfromaddress_comment_to", lambda d: n.sendfromaddress(source, d, 2, None, "recipient"),
                 comment_to="recipient", restricted=True)
        exercise("sendfromaddress_subtract", lambda d: n.sendfromaddress(source, d, 2, None, None, True),
                 subtract=True, restricted=True)
        exercise("sendfromaddress_mode_all", lambda d: n.sendfromaddress(source, d, 2, "memo", "recipient", True, 2, "CONSERVATIVE"),
                 subtract=True, comment="memo", comment_to="recipient", restricted=True)
        exercise("sendfromaddress_named_mode", lambda d: n.sendfromaddress(from_address=source, address=d, amount=2, estimate_mode="ECONOMICAL"),
                 restricted=True)
        exercise("sendtoaddress_target", lambda d: n.sendtoaddress(d, 2, "", "", False, 2))
        exercise("sendtoaddress_mode", lambda d: n.sendtoaddress(d, 2, "", "", False, 2, "CONSERVATIVE"))
        exercise("sendtoaddress_named_mode", lambda d: n.sendtoaddress(address=d, amount=2, estimate_mode="ECONOMICAL"))
        exercise("sendmany_target", lambda d: n.sendmany("", {d: 2}, 1, "", [], 2))
        exercise("sendmany_mode", lambda d: n.sendmany("", {d: 2}, 1, "", [d], 2, "CONSERVATIVE"), subtract=True)
        exercise("sendmany_named_mode", lambda d: n.sendmany(fromaccount="", amounts={d: 2}, estimate_mode="ECONOMICAL"))

        if lane == "candidate":
            source = fund_source()
            dest = receiver.getnewaddress()
            before = set(n.getrawmempool())
            assert_raises_rpc_error(-8, "Invalid estimate_mode", n.sendtoaddress, dest, 2, "", "", False, 2, "INVALID")
            assert_raises_rpc_error(-8, "Invalid estimate_mode", n.sendfromaddress, source, dest, 2, "", "", False, 2, "INVALID")
            assert_raises_rpc_error(-8, "Invalid estimate_mode", n.sendmany, "", {dest: 2}, 1, "", [], 2, "INVALID")
            assert_equal(set(n.getrawmempool()), before)
            self.log.info("INVALID_MODES_REJECTED")
        self.log.info("SEND_ARGUMENT_VALIDATION_COMPLETE lane=%s", lane)


if __name__ == "__main__":
    SendArgumentsTest().main()
