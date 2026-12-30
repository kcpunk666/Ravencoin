#!/usr/bin/env python3
# Investigation-only probe; isolated regtest, no mainnet data.
"""Measure local catch-up and verify asset/UTXO consistency across restart/reindex."""
import time
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal, p2p_port, wait_until

ASSET = "SYNC_RECOVERY"
TAG = "#SYNC_TEST"
RESTRICTED = "$" + ASSET

class SyncRecoveryProbe(RavenTestFramework):
    def set_test_params(self):
        self.num_nodes = 2
        self.setup_clean_chain = True
        self.extra_args = [["-assetindex", "-connect=0", "-listen=1"], ["-assetindex", "-connect=0", "-listen=1"]]

    def add_options(self, parser):
        parser.add_option("--recovery", choices=["full", "chainstate"], default="full")

    def setup_network(self):
        self.setup_nodes()

    def catchup(self, label):
        source, follower = self.nodes
        assert_equal(follower.getconnectioncount(), 0)
        height = source.getblockcount()
        tip = source.getbestblockhash()
        start_height = follower.getblockcount()
        start = time.monotonic()
        follower.setnetworkactive(True)
        follower.addnode("127.0.0.1:" + str(p2p_port(0)), "onetry")
        wait_until(lambda: any(p["version"] != 0 for p in follower.getpeerinfo()),
                   timeout=60, err_msg="Peer handshake")
        wait_until(lambda: follower.getbestblockhash() == tip,
                   timeout=120, err_msg="Catch-up to expected tip")
        assert_equal(follower.getblockcount(), height)
        self.log.info("SYNC_METRIC phase=%s blocks=%d elapsed_seconds=%.6f",
                      label, height - start_height, time.monotonic() - start)

    def snapshot(self, node):
        stats = node.gettxoutsetinfo()
        return {
            "height": stats["height"], "tip": stats["bestblock"],
            "utxo_hash": stats["hash_serialized_2"], "txouts": stats["txouts"],
            "total_amount": stats["total_amount"],
            "assetdata": node.getassetdata(ASSET),
            "asset_balances": node.listaddressesbyasset(ASSET),
            "owner_balances": node.listaddressesbyasset(ASSET + "!"),
            "restricted_data": node.getassetdata(RESTRICTED),
            "restricted_balances": node.listaddressesbyasset(RESTRICTED),
            "verifier": node.getverifierstring(RESTRICTED),
            "tagged_addresses": sorted(node.listaddressesfortag(TAG)),
        }

    def verify(self, label, destination, supply, received, expected=None):
        source, follower = self.nodes
        current = self.snapshot(source)
        observed = self.snapshot(follower)
        self.log.info("SYNC_STATE phase=%s source_height=%d follower_height=%d source_supply=%s follower_supply=%s source_index_total=%s follower_index_total=%s",
                      label, current["height"], observed["height"],
                      current["assetdata"]["amount"], observed["assetdata"]["amount"],
                      sum(current["asset_balances"].values()), sum(observed["asset_balances"].values()))
        if expected is not None:
            assert_equal(current, expected)
        assert_equal(current["assetdata"]["amount"], supply)
        assert_equal(sum(current["asset_balances"].values()), supply)
        assert_equal(sum(current["owner_balances"].values()), 1)
        assert_equal(current["asset_balances"][destination], received)
        assert_equal(current["restricted_data"]["amount"], 50)
        assert_equal(sum(current["restricted_balances"].values()), 50)
        assert_equal(current["verifier"], TAG[1:])
        assert_equal(current["tagged_addresses"], sorted([self.issuer, self.transient] if label == "initial" else [self.issuer]))
        assert_equal(observed, current)
        assert_equal(follower.listmyassets(ASSET)[ASSET], received)
        self.log.info("SYNC_CHECK phase=%s PASS", label)
        return current

    def run_test(self):
        source, follower = self.nodes
        assert_equal(source.getblockcount(), 0, follower.getblockcount())
        destination = follower.getnewaddress()
        issuer = self.issuer = source.getnewaddress()
        self.transient = source.getnewaddress()
        source.generate(432)
        assert_equal(source.getblockchaininfo()["bip9_softforks"]["assets"]["status"], "active")
        source.issue(asset_name=ASSET, qty=1000, to_address=issuer)
        source.generate(1)
        source.transfer(asset_name=ASSET, qty=100, to_address=destination)
        source.generate(1)
        source.issuequalifierasset(TAG)
        source.generate(1)
        source.addtagtoaddress(TAG, issuer)
        source.generate(1)
        source.addtagtoaddress(TAG, self.transient)
        source.generate(1)
        source.issuerestrictedasset(RESTRICTED, 50, TAG, issuer)
        source.generate(1)
        source.generate(500 - source.getblockcount())
        assert_equal(source.getblockcount(), 500)
        self.catchup("initial")
        self.verify("initial", destination, 1000, 100)

        follower.setnetworkactive(False)
        wait_until(lambda: follower.getconnectioncount() == 0,
                   timeout=30, err_msg="Isolate follower")
        source.reissue(asset_name=ASSET, qty=250, to_address=issuer)
        source.generate(1)
        source.transfer(asset_name=ASSET, qty=125, to_address=destination)
        source.generate(1)
        source.removetagfromaddress(TAG, self.transient)
        source.generate(1)
        source.generate(600 - source.getblockcount())
        assert_equal(source.getblockcount(), 600)
        assert_equal(follower.getblockcount(), 500)
        start = time.monotonic()
        self.restart_node(1)
        assert_equal(follower.getblockcount(), 500)
        self.log.info("SYNC_METRIC phase=restart elapsed_seconds=%.6f", time.monotonic() - start)
        self.catchup("resume")
        expected = self.verify("resume", destination, 1250, 225)

        follower.setnetworkactive(False)
        wait_until(lambda: follower.getconnectioncount() == 0,
                   timeout=30, err_msg="Isolate before recovery")
        flag = "-reindex" if self.options.recovery == "full" else "-reindex-chainstate"
        self.log.info("SYNC_RECOVERY mode=%s starting", self.options.recovery)
        start = time.monotonic()
        self.restart_node(1, extra_args=self.extra_args[1] + [flag, "-checkblockindex=1"])
        wait_until(lambda: follower.getblockcount() == expected["height"] and
                           follower.getbestblockhash() == expected["tip"],
                   timeout=120, err_msg="Recovery to expected tip")
        assert_equal(follower.getconnectioncount(), 0)
        self.log.info("SYNC_METRIC phase=%s elapsed_seconds=%.6f",
                      self.options.recovery, time.monotonic() - start)
        self.verify(self.options.recovery, destination, 1250, 225, expected)

        self.restart_node(1)
        assert_equal(follower.getconnectioncount(), 0)
        self.verify("post_recovery_restart", destination, 1250, 225, expected)

if __name__ == "__main__":
    SyncRecoveryProbe().main()
