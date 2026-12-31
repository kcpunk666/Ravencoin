# Independent validation of RavenProject/Ravencoin PR #1223

## Scope and revisions

- PR: https://github.com/RavenProject/Ravencoin/pull/1223
- Related report: issue #1179 (sendfromaddress optional parameter error).
- Upstream master: `6d48ae0175b10283248146ae3080e2ba70966739`
- Exact, unmodified PR head: `9a8a90c5473deb8d008e27231e85de0b50bd2de2`
- Revised diagnostic: `b01824bcafde2078062b6027821766030d0ad152`
- Test runs: [initial attempt](https://github.com/kcpunk666/Ravencoin/actions/runs/52882815760) and [revised two-lane comparison](https://github.com/kcpunk666/Ravencoin/actions/runs/52893004340).
- Linux x86-64 Ubuntu 22.04, wallet-enabled native daemon/CLI, pinned dependencies and disposable two-node regtest wallets. Both source revisions were verified unchanged after testing.

## Initial attempt

Both builds and the 10-case RPC Boost suites passed. The new diagnostic stopped early on both revisions with `From Address doesn't contain enough funds` (-3). The fixture had funded a source address before an ordinary unrestricted send, which could consume the selected output. The revised diagnostic verifies a fresh confirmed spendable 200-RVN test output immediately before each source-restricted exercise. This is a correction to the test fixture, not the PR.

## Revised targeted functional comparison

All required-only sends (`sendtoaddress`, `sendfromaddress`, `sendmany`) succeeded on both revisions. The following valid optional-argument calls all failed on upstream master with RPC code -1 and succeeded on the exact unmodified candidate.

| Scenario | Master error type | PR head |
|---|---|---|
| sendfromaddress comment | string expected | PASS |
| sendfromaddress comment_to | string expected | PASS |
| sendfromaddress subtract fee | boolean expected | PASS |
| sendfromaddress full positional options | string expected | PASS |
| sendfromaddress named estimate mode | string expected | PASS |
| sendtoaddress confirmation target | integer expected | PASS |
| sendtoaddress positional estimate mode | integer expected | PASS |
| sendtoaddress named estimate mode | string expected | PASS |
| sendmany confirmation target | integer expected | PASS |
| sendmany positional estimate mode and subtract fee | integer expected | PASS |
| sendmany named estimate mode | string expected | PASS |

The probe checked actual decoded recipient output amounts, subtraction of the exact transaction fee where requested, wallet metadata for requested comment/comment_to, source-address input restrictions and change destination, and confirmed recipient receipts. Each candidate invalid estimate mode was rejected with RPC code -8 and no mempool transaction was created. Each baseline rejected valid call similarly left the mempool unchanged. A fixed fee rate of 0.01 test RVN/kB was configured; actual fee estimator calibration or selection accuracy was not tested.

## Existing regression results

| Check | Master | PR head |
|---|---|---|
| Wallet-enabled daemon/CLI and hashing helper | PASS | PASS |
| RPC Boost unit suite | 10/10 | 10/10 |
| Independent diagnostic | PASS (11 expected failures reproduced) | PASS (11 successful corrected scenarios) |
| wallet_basic | PASS | PASS |
| wallet_create_tx | PASS | PASS |
| wallet_groups | PASS | PASS |
| wallet_listtransactions, initial run | FAIL (mempool sync) | FAIL (mempool sync) |
| wallet_listtransactions, initial attempt of revised run | FAIL (mempool sync) | FAIL (mempool sync) |
| wallet_listtransactions, isolated repeat of revised run | PASS | PASS |

The workflows are red because the first failure was preserved even after a successful isolated repeat. The same failure signature appeared on master and PR head; it is not currently attributable to the proposed change, but its underlying cause is not established. Do not represent this as a completely green CI run.

The successful revised targeted diagnostic finished with explicit lane-completion markers. Evidence artifacts (30-day retention): master `18300523358` and candidate `18300865887` in the revised workflow. Only logs, not wallet files or datadirs, were retained.

## Limitations and recommendation

This is focused independent validation of the parameter-index changes on Linux; it is not the complete project test suite, a platform matrix, a mainnet test, or a fee-estimation performance benchmark. No behavior beyond the exercised argument combinations is claimed. The targeted result supports the proposed PR as written. Consider including a functional regression covering these optional parameters. Investigate the shared listtransactions mempool synchronization failure independently if warranted.

No upstream source or PR status was modified. This report was prepared on the contributor's isolated investigation branch.
