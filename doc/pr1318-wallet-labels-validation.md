# PR #1318 independent wallet receiving-address validation

Upstream: https://github.com/RavenProject/Ravencoin/pull/1318 (issue #1155).
Initial run: https://github.com/kcpunk666/Ravencoin/actions/runs/53046178806
Workflow commit: `1f0ae7199c981fb7281ec43f2437f28bc3cfe389`.
Exact develop `22549129888d02e0e08fcdb9f96f3c699167e774`, exact author head `680eb828c3628b470a659aaa1eeb06ee39f1ef0a`. Ubuntu 22.04, Python 3.11, pinned dependencies, wallet-enabled headless daemon, fresh local regtest wallets.

| Check | Develop | PR candidate |
|---|---:|---:|
| Full daemon / CLI / hash helper build | pass | pass |
| Independent behavioral assertions | 11/15 | 15/15 |
| Original basic functional suite | 95/95 | 94/95 |
| Candidate labels test with only expected zero balance corrected | n/a | pass |
| Source integrity | pass | pass |

The baseline creates an unnecessary new receiving address with one already-labeled receive key or with two already-labeled keys. It failed the single-reuse, no-single-duplicate, multiple-reuses-existing and no-multiple-duplicate assertions. The candidate passed all four, plus the controls for repeat RPC stability, restart persistence, confirmed receipt, used-address rotation, rotated-label correctness, stable rotated address, existing legacy behavior, and label isolation. This independently reproduces and validates the intended fix in the tested scenarios.

The sole unchanged-candidate functional suite failure was wallet_labels.py at listaccounts(): the actual dictionary included receive-created with a zero balance, but the expected dictionary omitted it. This matches the earlier reported finding in the upstream discussion. A temporary copy of the original functional test was run with only the expected dictionary corrected, and it completed successfully. Neither full-suite lane reproduced the previously observed shutdown disconnect on this run.

## Isolated test correction

Branch: `investigate/pr1318-label-test-fix`
Commit: `88deba8173ce6507f1b4c7b66b832cb95e19f510` (one commit ahead of the exact author head; GitHub compare confirms a single line changed in test/functional/wallet_labels.py). No production changes to the author patch.
Final verification queued: https://github.com/kcpunk666/Ravencoin/actions/runs/53059952930
This will rerun the independent 15 checks, the native Raven unit suite and all basic functional tests against the exact corrected commit. Until completed, do not describe the candidate as all-green.

The test cases use synthesized regtest wallets, not a GUI or public mainnet wallet. The multi-address check covers two unused addresses; no guarantee of selection ordering or general privacy behavior is inferred. No native unit results from the initial run, no Windows/macOS/Qt claims. Existing upstream PRs and master were not modified; no upstream comments or merges. Evidence artifacts have 30-day retention and exclude wallet files and datadirs.

## Final verification — completed

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53059952930
Workflow commit: `81c96444969009eba1007322959aa12e038d4774`.
Exact tested corrected commit: `88deba8173ce6507f1b4c7b66b832cb95e19f510`.

| Check | Result |
|---|---:|
| Wallet-enabled daemon, CLI and hash helper builds | pass |
| Independent behavioral checks | 15/15 |
| Native Raven unit cases | 326/326 |
| Basic functional tests (including corrected wallet_labels.py) | 95/95 |
| Tracked-source integrity | pass |
| Evidence artifact upload | pass |

All substantive validation steps passed, including the full basic suite rather than only a standalone corrected test. The candidate's previously failing original suite remains accurately recorded at 94/95; the corrected revision is 95/95. The sole difference from the upstream PR head is the one-line test fixture correction; actual wallet behavior is unchanged by that correction. No production change by us is required for these scenarios. Recommendation: maintainers can use the isolated test-only commit and evidence alongside the original author's patch. No merge recommendation beyond the tested scope, and no Windows, macOS, GUI, security audit, or full release certification. Existing PRs and master remain unchanged.
