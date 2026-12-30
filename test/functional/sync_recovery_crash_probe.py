#!/usr/bin/env python3
# Investigation-only probe; isolated regtest, no mainnet data.
"""Measure local catch-up and verify asset/UTXO consistency across restart/reindex."""
import os
import re
import time
from pathlib import Path
from test_framework.test_framework import RavenTestFramework
from test_framework.authproxy import JSONRPCException
from test_framework.util import assert_equal, assert_raises_rpc_error, mine_large_block, p2p_port, wait_until

ASSET = "SYNC_RECOVERY"
TAG = "#SYNC_TEST"
RESTRICTED = "$" + ASSET

class SyncRecoveryExtendedProbe(RavenTestFramework):
    def set_test_params(self):
        self.num_nodes = 2
        self.setup_clean_chain = True
        self.extra_args = [["-assetindex=1", "-txindex=0", "-connect=0", "-listen=1", "-shrinkdebugfile=0"] for _ in range(2)]

    def add_options(self, parser):
        parser.add_option("--edge", choices=["noindex", "reject-txindex", "interrupted", "pruned", "abrupt"], default="noindex")

    def setup_network(self):
        if self.options.edge == "noindex":
            for args in self.extra_args:
                args[0] = "-assetindex=0"
        if self.options.edge == "pruned":
            self.extra_args[0] += ["-prune=1", "-blockmaxsize=999000", "-checkblocks=5",
                                  "-limitdescendantcount=100", "-limitdescendantsize=5000",
                                  "-limitancestorcount=100", "-limitancestorsize=5000"]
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
        state = {
            "height": stats["height"], "tip": stats["bestblock"],
            "utxo_hash": stats["hash_serialized_2"], "txouts": stats["txouts"],
            "total_amount": stats["total_amount"],
            "assetdata": node.getassetdata(ASSET),
            "restricted_data": node.getassetdata(RESTRICTED),
            "verifier": node.getverifierstring(RESTRICTED),
            "issuer_tag": node.checkaddresstag(self.issuer, TAG),
            "transient_tag": node.checkaddresstag(self.transient, TAG),
        }
        if self.options.edge != "noindex":
            state.update({
                "asset_balances": node.listaddressesbyasset(ASSET),
                "owner_balances": node.listaddressesbyasset(ASSET + "!"),
                "restricted_balances": node.listaddressesbyasset(RESTRICTED),
                "tagged_addresses": sorted(node.listaddressesfortag(TAG)),
            })
        return state

    def verify(self, label, destination, supply, received, expected=None):
        source, follower = self.nodes
        current = self.snapshot(source)
        observed = self.snapshot(follower)
        self.log.info("SYNC_STATE edge=%s phase=%s source_height=%d follower_height=%d",
                      self.options.edge, label, current["height"], observed["height"])
        if expected is not None:
            assert_equal(current, expected)
        assert_equal(current["assetdata"]["amount"], supply)
        assert_equal(current["restricted_data"]["amount"], 50)
        assert_equal(current["verifier"], TAG[1:])
        assert_equal(current["issuer_tag"], True)
        assert_equal(current["transient_tag"], label == "initial")
        if self.options.edge != "noindex":
            assert_equal(sum(current["asset_balances"].values()), supply)
            assert_equal(sum(current["owner_balances"].values()), 1)
            assert_equal(current["asset_balances"][destination], received)
            assert_equal(sum(current["restricted_balances"].values()), 50)
            assert_equal(current["tagged_addresses"], sorted([self.issuer, self.transient] if label == "initial" else [self.issuer]))
        assert_equal(observed, current)
        assert_equal(follower.listmyassets(ASSET)[ASSET], received)
        self.log.info("SYNC_CHECK edge=%s phase=%s PASS", self.options.edge, label)
        return current

    def interrupted_replay(self, expected):
        follower = self.nodes[1]
        self.stop_node(1)
        log_path = Path(follower.datadir) / "regtest" / "debug.log"
        offset = log_path.stat().st_size
        follower.start(extra_args=self.extra_args[1] + ["-reindex-chainstate", "-stopatheight=480", "-checkblockindex=1"])
        # This shutdown can occur before AppInitMain returns, in which case
        # ravend returns 1 despite having executed its normal shutdown path.
        rc = follower.process.wait(timeout=120)
        with log_path.open("rb") as log:
            log.seek(offset)
            replay_log = log.read().decode("utf-8", errors="replace")
        follower.running = False
        follower.rpc_connected = False
        follower.rpc = None
        follower.process = None
        heights = [int(h) for h in re.findall(r"UpdateTip: new best=\S+ height=(\d+)", replay_log)]
        assert rc in (0, 1), rc
        assert "Shutdown: done" in replay_log, "No completed shutdown marker"
        assert heights and 480 <= max(heights) < expected["height"], heights[-10:]
        self.log.info("SYNC_INTERRUPTION exit=%d last_replayed_height=%d target=%d", rc, max(heights), expected["height"])
        self.start_node(1)  # Deliberately no reindex flag: resume from persisted state.

    def abrupt_replay(self, expected):
        """Characterize the exact asset-reset/coin-reset gap on disposable regtest data."""
        follower = self.nodes[1]
        self.stop_node(1)
        log_path = Path(follower.datadir) / "regtest" / "debug.log"
        offset = log_path.stat().st_size
        key = "RVN_TEST_EXIT_AFTER_ASSET_RESET"
        assert key not in os.environ
        os.environ[key] = "1"
        try:
            follower.start(extra_args=self.extra_args[1] + ["-reindex-chainstate"])
        finally:
            del os.environ[key]
        rc = follower.process.wait(timeout=120)
        follower.running = False
        follower.rpc_connected = False
        follower.rpc = None
        follower.process = None
        with log_path.open("rb") as log:
            log.seek(offset)
            startup = log.read().decode("utf-8", errors="replace")
        assert_equal(rc, 86)
        assert "TEST_ONLY_EXIT_AFTER_ASSET_RESET" in startup
        assert "Shutdown: done" not in startup
        self.log.info("CRASH_INJECTION exit=%d stage=after_asset_reset_before_coins_reset", rc)

        # No rebuild flag: determine whether normal startup refuses or serves
        # state inconsistent with the independent source. Do not accept a
        # timeout or unclassified RPC error as evidence of safe recovery.
        try:
            self.start_node(1)
        except AssertionError:
            proc = follower.process
            if proc is None or proc.poll() is None:
                if proc is not None:
                    proc.kill()
                    proc.wait(timeout=30)
                follower.running = False
                follower.process = None
                raise
            normal_exit = proc.returncode
            follower.running = False
            follower.rpc_connected = False
            follower.rpc = None
            follower.process = None
            self.log.info("CRASH_OBSERVATION outcome=startup_refused exit=%d", normal_exit)
        else:
            height = follower.getblockcount()
            tip_matches = follower.getbestblockhash() == expected["tip"]
            ordinary_present = follower.getassetdata(ASSET) is not None
            restricted_present = follower.getassetdata(RESTRICTED) is not None
            try:
                observed = self.snapshot(follower)
                consistent = observed == expected
            except JSONRPCException as e:
                self.log.info("CRASH_SNAPSHOT rpc_error_code=%s", e.error["code"])
                consistent = False
            self.log.info("CRASH_OBSERVATION outcome=%s height=%d expected_tip=%s ordinary_asset_present=%s restricted_asset_present=%s",
                          "consistent" if consistent else "inconsistent", height, tip_matches,
                          ordinary_present, restricted_present)
            self.stop_node(1)
        # Characterization can succeed even if normal startup is inconsistent.
        # Prove a subsequent explicitly requested rebuild still repairs state.
        self.start_node(1, extra_args=self.extra_args[1] + ["-reindex-chainstate", "-checkblockindex=1"])

    def pruned_guard(self):
        node = self.nodes[0]
        blocks = Path(node.datadir) / "regtest" / "blocks"
        self.issuer = node.getnewaddress()
        self.transient = node.getnewaddress()
        node.generate(432)
        node.issue(asset_name=ASSET, qty=1000, to_address=self.issuer)
        node.generate(1)
        node.reissue(asset_name=ASSET, qty=250, to_address=self.issuer)
        node.generate(1)
        node.issuequalifierasset(TAG)
        node.generate(1)
        node.addtagtoaddress(TAG, self.issuer)
        node.generate(1)
        node.addtagtoaddress(TAG, self.transient)
        node.generate(1)
        node.issuerestrictedasset(RESTRICTED, 50, TAG, self.issuer)
        node.generate(1)
        node.removetagfromaddress(TAG, self.transient)
        node.generate(1)
        issuance_height = 433
        issuance_hash = node.getblockhash(issuance_height)
        # Use the upstream large-block helper and actual standard-size files.
        # No test-only block-size constants, synthetic prune flag or source modifications.
        utxos = []
        for count in range(180):
            if (blocks / "blk00001.dat").exists():
                break
            mine_large_block(node, utxos)
            if (count + 1) % 20 == 0:
                self.log.info("SYNC_PRUNE large_blocks=%d height=%d", count + 1, node.getblockcount())
        assert (blocks / "blk00001.dat").exists(), "Did not roll over the first block file"
        assert (blocks / "blk00000.dat").exists(), "File already pruned unexpectedly"
        node.generate(1100 - node.getblockcount())
        expected = self.snapshot(node)
        assert_equal(expected["assetdata"]["amount"], 1250)
        assert_equal(expected["restricted_data"]["amount"], 50)
        assert_equal(expected["issuer_tag"], True)
        assert_equal(expected["transient_tag"], False)
        wallet = node.listmyassets(ASSET)
        assert_equal(wallet[ASSET], 1250)
        node.pruneblockchain(800)
        wait_until(lambda: not (blocks / "blk00000.dat").exists(), timeout=30,
                   err_msg="Actual first block file removal")
        info = node.getblockchaininfo()
        assert info["pruned"] and info["pruneheight"] > issuance_height, info
        assert_raises_rpc_error(-1, "Block not available (pruned data)", node.getblock, issuance_hash)
        assert_equal(self.snapshot(node), expected)
        self.log.info("SYNC_PRUNE actual_file_removed=true pruneheight=%d tip=%d", info["pruneheight"], info["blocks"])
        self.stop_node(0)
        self.assert_start_raises_init_error(0, extra_args=self.extra_args[0] + ["-reindex-chainstate"],
            expected_msg="Chainstate reindex requires all block data. Please use -reindex to redownload pruned blocks.")
        self.start_node(0)
        assert_equal(self.snapshot(node), expected)
        assert_equal(node.listmyassets(ASSET), wallet)
        assert_raises_rpc_error(-1, "Block not available (pruned data)", node.getblock, issuance_hash)
        self.log.info("SYNC_CHECK edge=pruned phase=rejected_recovery_restart PASS")

    def run_test(self):
        if self.options.edge == "pruned":
            self.pruned_guard()
            return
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
        if self.options.edge == "reject-txindex":
            self.stop_node(1)
            # Change the persisted txindex setting while requesting chainstate-only recovery.
            # An incompatible configuration must be rejected before destructive changes.
            args = [arg for arg in self.extra_args[1] if not arg.startswith("-txindex=")]
            self.assert_start_raises_init_error(1, extra_args=args + ["-txindex=1", "-reindex-chainstate"],
                expected_msg="You need to rebuild the database using -reindex to change -txindex")
            self.start_node(1)
            self.verify("rejected_config_restart", destination, 1250, 225, expected)
        self.log.info("SYNC_RECOVERY edge=%s starting", self.options.edge)
        start = time.monotonic()
        if self.options.edge == "interrupted":
            self.interrupted_replay(expected)
        elif self.options.edge == "abrupt":
            self.abrupt_replay(expected)
        else:
            self.restart_node(1, extra_args=self.extra_args[1] + ["-reindex-chainstate", "-checkblockindex=1"])
        wait_until(lambda: follower.getblockcount() == expected["height"] and
                           follower.getbestblockhash() == expected["tip"],
                   timeout=120, err_msg="Recovery to expected tip")
        assert_equal(follower.getconnectioncount(), 0)
        self.log.info("SYNC_METRIC phase=%s elapsed_seconds=%.6f",
                      self.options.edge, time.monotonic() - start)
        self.verify(self.options.edge, destination, 1250, 225, expected)

        self.restart_node(1)
        assert_equal(follower.getconnectioncount(), 0)
        self.verify("post_recovery_restart", destination, 1250, 225, expected)

if __name__ == "__main__":
    SyncRecoveryExtendedProbe().main()
