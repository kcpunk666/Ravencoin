#!/usr/bin/env python3
"""Regtest check for the local pagination fix after restart and chain rollback."""
from feature_assets import AssetTest
from test_framework.util import assert_equal

class PaginationRestart(AssetTest):
    def run_test(self):
        self.activate_assets()
        a, b = self.nodes[:2]
        sender, recipient = a.getnewaddress(), b.getnewaddress()
        asset = 'QA1295RESTART'
        a.issue(asset, 100, sender)
        a.generate(5); self.sync_all()
        a.transfer(asset, 25, recipient, "", 0, "", sender)
        transfer_block = a.generate(1)[0]
        self.sync_all()
        def check(node, expected_asset, expected_sender, expected_recipient):
            for rpc, key, expect in [
                (node.listaddressesbyasset, asset, expected_asset),
                (node.listassetbalancesbyaddress, sender, expected_sender),
                (node.listassetbalancesbyaddress, recipient, expected_recipient),
            ]:
                full = rpc(key)
                assert_equal(full, expect)
                assert_equal(rpc(key, True), len(full))
                ordered = list(full.items())
                for start in (-2147483648, -len(full)-1, -len(full), -1, 0, 2147483647):
                    offset = len(full)+start if start < 0 else start
                    for count in (1, 2, 100):
                        expected = {} if offset<0 else dict(ordered[offset:offset+count])
                        assert_equal(rpc(key, False, count, start), expected)
        before = ({sender:75, recipient:25}, {asset:75, asset+'!':1}, {asset:25})
        after = ({sender:100}, {asset:100, asset+'!':1}, {})
        check(a,*before)
        check(b,*before)
        self.log.info('Confirmed transfer: pagination and signed 32-bit offset extremes passed')
        self.restart_node(0)
        a = self.nodes[0]
        check(a,*before)
        self.log.info('Restarted node: pagination and totals preserved')
        a.invalidateblock(transfer_block)
        assert_equal(a.getblockcount(),437)
        check(a,*after)
        self.log.info('Disconnected transfer block: asset records and negative pagination updated')
        a.reconsiderblock(transfer_block)
        check(a,*before)
        self.log.info('Reconsidered transfer block: all results restored')
        self.log.info('Restart, rollback, reconsideration and signed offset boundary checks successful')

if __name__ == '__main__':
    PaginationRestart().main()
