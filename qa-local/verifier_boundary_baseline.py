#!/usr/bin/env python3
"""Diagnostic-only restricted asset verifier boundary test, disposable regtest."""
from test_framework.authproxy import JSONRPCException
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal, assert_raises_rpc_error


class VerifierBoundary(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2
        self.extra_args = [['-assetindex'], ['-assetindex']]

    def confirm(self):
        self.nodes[0].generate(1)
        self.sync_all()

    def run_test(self):
        n0, n1 = self.nodes
        n0.generate(432)
        self.sync_all()
        assert_equal("active", n0.getblockchaininfo()['bip9_softforks']['messaging_restricted']['status'])
        address = n0.getnewaddress()
        for q in ('#VQA', '#VQAB'):
            n0.issuequalifierasset(q)
            self.confirm()
            n0.addtagtoaddress(q, address)
            self.confirm()

        for length in (4, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81):
            count, longer = divmod(length + 1, 4)
            assert 0 <= longer <= count
            expression = ' & '.join(['#VQAB'] * longer + ['#VQA'] * (count - longer))
            expected = expression.replace('#', '').replace(' ', '')
            assert_equal(length, len(expected))
            if length > 80:
                assert_raises_rpc_error(-8, 'length greater than 80', n0.isvalidverifierstring, expression)
                self.log.info("BOUNDARY length=%d validation=REJECT_EXPECTED issuance=NOT_ATTEMPTED", length)
                continue
            assert_equal('Valid Verifier', n0.isvalidverifierstring(expression))
            root = 'VBOUND%03d' % length
            asset = '$' + root
            n0.issue(root)
            self.confirm()
            before = set(n0.getrawmempool())
            try:
                result = n0.issuerestrictedasset(asset, 1, expression, address)
            except JSONRPCException as exc:
                if length <= 74:
                    raise
                assert_equal(before, set(n0.getrawmempool()))
                self.log.info("BOUNDARY length=%d validation=PASS issuance=RPC_REJECT code=%s message=%s",
                              length, exc.error.get('code'), exc.error.get('message'))
                self.confirm()
                continue
            assert_equal(64, len(result[0]))
            self.confirm()
            for node in (n0, n1):
                assert_equal(expected, node.getverifierstring(asset))
                assert_equal(expected, node.getassetdata(asset)['verifier_string'])
                assert_equal(1, node.getassetdata(asset)['amount'])
            self.log.info("BOUNDARY length=%d validation=PASS issuance=PASS peer_roundtrip=PASS", length)
        self.log.info("BOUNDARY diagnostic complete; upper-bound rejections are observations, not fixes")


if __name__ == '__main__':
    VerifierBoundary().main()
