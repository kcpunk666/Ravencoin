#!/usr/bin/env python3
"""Diagnostic: restricted verifier reissuance and rejected RPC wallet effects."""
from test_framework.authproxy import JSONRPCException
from test_framework.test_framework import RavenTestFramework
from test_framework.util import assert_equal


class VerifierReissue(RavenTestFramework):
    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2
        self.extra_args = [['-assetindex'], ['-assetindex']]

    def confirm(self):
        self.nodes[0].generate(1)
        self.sync_all()

    @staticmethod
    def wallet_state(node):
        info = node.getwalletinfo()
        return {k: info.get(k) for k in ('txcount', 'balance', 'unconfirmed_balance', 'immature_balance', 'keypoolsize')}

    def check_asset(self, asset, amount, verifier):
        for node in self.nodes:
            data = node.getassetdata(asset)
            assert_equal(amount, data['amount'])
            assert_equal(verifier, data['verifier_string'])
            assert_equal(verifier, node.getverifierstring(asset))

    def rejected_rpc(self, kind, length, action):
        n0 = self.nodes[0]
        before_pool = set(n0.getrawmempool())
        before_wallet = self.wallet_state(n0)
        try:
            result = action()
        except JSONRPCException as exc:
            assert_equal(before_pool, set(n0.getrawmempool()))
            after_wallet = self.wallet_state(n0)
            self.log.info("BOUNDARY kind=%s length=%d result=RPC_REJECT code=%s message=%s",
                          kind, length, exc.error.get('code'), exc.error.get('message'))
            self.log.info("WALLET kind=%s length=%d before=%s after=%s",
                          kind, length, before_wallet, after_wallet)
            return None
        assert_equal(64, len(result[0]))
        self.log.info("BOUNDARY kind=%s length=%d result=PASS", kind, length)
        return result

    def run_test(self):
        n0 = self.nodes[0]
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
            expression = ' & '.join(['#VQAB'] * longer + ['#VQA'] * (count - longer))
            stripped = expression.replace('#', '').replace(' ', '')
            assert_equal(length, len(stripped))
            root = 'VRREISS%03d' % length
            asset = '$' + root
            n0.issue(root)
            self.confirm()
            n0.issuerestrictedasset(asset, 1, '#VQA', address)
            self.confirm()
            self.check_asset(asset, 1, 'VQA')
            result = self.rejected_rpc('reissue', length,
                lambda: n0.reissuerestrictedasset(asset, 1, address, True, expression))
            assert length > 74 or result is not None
            assert length <= 80 or result is None
            self.confirm()
            self.check_asset(asset, 2 if result else 1, stripped if result else 'VQA')

            # Separate asset names to distinguish rejected issuance effects from reissue.
            if length >= 75:
                issue_root = 'VRISS%03d' % length
                n0.issue(issue_root)
                self.confirm()
                issue_result = self.rejected_rpc('issue', length,
                    lambda: n0.issuerestrictedasset('$' + issue_root, 1, expression, address))
                assert length <= 80 or issue_result is None
                self.confirm()
                if issue_result:
                    self.check_asset('$' + issue_root, 1, stripped)

        # Omitted or explicitly disabled verifier change must preserve current rule.
        n0.issue('VRNOCHANGE')
        self.confirm()
        n0.issuerestrictedasset('$VRNOCHANGE', 1, '#VQA', address)
        self.confirm()
        n0.reissuerestrictedasset('$VRNOCHANGE', 1, address)
        self.confirm()
        self.check_asset('$VRNOCHANGE', 2, 'VQA')
        n0.reissuerestrictedasset('$VRNOCHANGE', 1, address, False, expression)
        self.confirm()
        self.check_asset('$VRNOCHANGE', 3, 'VQA')
        self.log.info("BOUNDARY no-change controls PASS; reissue and wallet diagnostic complete")


if __name__ == '__main__':
    VerifierReissue().main()
