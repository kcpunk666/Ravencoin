# Independent validation of RavenProject/Ravencoin PR #1319

[PR #1319](https://github.com/RavenProject/Ravencoin/pull/1319) by Tabakkui targets develop. Tested its exact head 7549371a456356d1a5bc391e3e76ddf1c2082237 against its exact parent/base 22549129888d02e0e08fcdb9f96f3c699167e774. No source changes to either target. Independent probe c658890551f5397a44a8babbd6033ed9f068f5cc.

[Run 52987351930](https://github.com/kcpunk666/Ravencoin/actions/runs/52987351930)

| Scenario | Develop | PR candidate |
| --- | --- | --- |
| Author's original functional test | FAIL (0 vs 5000 regtest RVN) | PASS |
| Historical recovery without extension | FAIL (0 vs 5000) | PASS (5000) |
| Historical recovery with extension | FAIL (0 vs 5000) | PASS (5000) |

The independent probe uses old mock time to create historical blocks, saves the original disposable wallet, opens a new wallet from the same public test mnemonic (and extension, if selected), verifies the derived address is owned, and checks restored balance, transaction lookup and restart persistence. Both baseline failures reached the balance comparison, so later assertions were not reached; both candidate runs completed all checks.

Both lanes built native wallet-enabled ravend and raven-cli and the functional hashing helper; exact checkout and post-test source integrity passed. Develop job intentionally failed because all three regressions reproduced.

- [Develop job 164061024979](https://github.com/kcpunk666/Ravencoin/actions/runs/52987351930/job/164061024979), [artifact 18337804735](https://github.com/kcpunk666/Ravencoin/actions/runs/52987351930/artifacts/18337804735).
- [Candidate job 164061025405](https://github.com/kcpunk666/Ravencoin/actions/runs/52987351930/job/164061025405), [artifact 18340195277](https://github.com/kcpunk666/Ravencoin/actions/runs/52987351930/artifacts/18340195277).

Ubuntu 22.04, pinned dependencies (harness 73069cb1bf075fb04322edba451c9805ce420baa), Python 3.11. Existing literal identity SyntaxWarnings were visible, not suppressed. Linux headless isolated regtest only. No real wallet, seed, mainnet funds, GUI, Windows, macOS, long-chain rescan performance, or pruning testing. Artifacts retained 30 days; no wallet/datadir uploads.

This confirms the reported recovery failure and candidate behavior for these fixtures; it does not prove every historical wallet issue (including issue #1251) has the same root cause. Full basic regression comparison and unrelated/wrong-extension controls pending. No changes or comments to the author's PR.
