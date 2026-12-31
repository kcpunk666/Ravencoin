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

This confirms the reported recovery failure and candidate behavior for these fixtures; it does not prove every historical wallet issue (including issue #1251) has the same root cause. ## Extended A/B validation

[Run 52989566098](https://github.com/kcpunk666/Ravencoin/actions/runs/52989566098), same exact target revisions. Control fixture fb17cc97f88898a488ae9b17eb2041344b85a7fe.

| Scenario | Develop | PR candidate |
| --- | --- | --- |
| Incorrect mnemonic extension (foreign address, zero balance, restart) | PASS | PASS |
| Missing mnemonic extension | PASS | PASS |
| Newly generated unrelated wallet | PASS | PASS |
| Basic functional suite (jobs=1) | 94/95 | 95/95 |

Both builds, hashing helper, and source integrity passed. Develop's only functional suite failure was feature_shutdown.py: main test reported success but its background waitfornewblock thread received RemoteDisconnected followed by ConnectionRefusedError; stderr made the runner mark the test failed. This matches the known pre-existing RPC shutdown failure class addressed separately by PR #1333. Candidate passed that test in this run; no causal improvement attributable to PR #1319 is claimed.

The candidate runner warned that wallet_mnemonic_rescan.py is not registered in its test list. It was independently run and passed in the initial A/B; recommend adding it to BASE_SCRIPTS before merge. The default suite count of 95 does not include that direct test. Both lanes had the same pre-existing Python 3.11 SyntaxWarnings when running the direct controls before the suite. No warnings suppressed.

Runner wall time: develop 823 s, candidate 810 s; this single pair is not a performance comparison.

- [Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/52989566098/job/164068453380), [artifact 18340549591](https://github.com/kcpunk666/Ravencoin/actions/runs/52989566098/artifacts/18340549591).
- [Candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/52989566098/job/164068453180), [artifact 18340619143](https://github.com/kcpunk666/Ravencoin/actions/runs/52989566098/artifacts/18340619143).

No changes or comments to the author's PR. Native RVN recovery and wallet isolation evidence are complete for these fixtures.

## Historical asset recovery and spending

[Run 52996283794](https://github.com/kcpunk666/Ravencoin/actions/runs/52996283794), same exact target revisions, independent probe 3018938115e4419c8de0e8a35569ff2820ae387d. Synthetic BIP39 extension, historical regtest blocks, two wallets, explicit keypool of 20.

| Check | Develop | PR candidate |
| --- | --- | --- |
| Original RVN balance restored | 0 vs 1164499.99643300 | 1164499.99643300 |
| Issued asset balance restored | Absent vs 100 | 100 |
| Asset ownership token restored | Absent vs 1 | 1 |
| Historical issue transaction lookup and restart persistence | Not reached | PASS |
| Confirmed transfer of 7 units to unrelated address; 93 units and owner token retained after restart | Not reached | PASS |

Develop failed exactly at the combined wallet balance/asset assertion after both known addresses were found to be owned. Candidate passed all checks; both builds, hashing helper and source integrity passed. The unrelated recipient's on-chain balance was checked on the sending node (not an independent recipient-wallet balance claim).

- [Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/52996283794/job/164091068762), [artifact 18343655174](https://github.com/kcpunk666/Ravencoin/actions/runs/52996283794/artifacts/18343655174).
- [Candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/52996283794/job/164091069200), [artifact 18341334758](https://github.com/kcpunk666/Ravencoin/actions/runs/52996283794/artifacts/18341334758).

## Recommendation for the author

Independent evidence supports the headless regtest recovery fix. Register wallet_mnemonic_rescan.py in BASE_SCRIPTS, and retain the original test plus consider historical asset/extension cases. GUI restore, pruned chains, key gaps beyond the tested keypool, long-chain performance and other platforms remain unverified. No claim that all wallet recovery failures share this root cause. No existing PR changed or commented on.


