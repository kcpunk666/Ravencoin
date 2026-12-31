# Independent validation of RavenProject/Ravencoin PR #1325

[PR #1325](https://github.com/RavenProject/Ravencoin/pull/1325) proposes interruptible orphan-transaction processing so that other peers can be serviced while pending work drains.

Exact upstream master 6d48ae0175b10283248146ae3080e2ba70966739; exact PR head b3553e9428fbe2192d3c27eb8d6d408b96412f43 (NiftyRaven/add-pull-request-template), one commit ahead of master. Both untouched production trees built the native wallet-enabled daemon/CLI and functional hash helper. Unchanged author test fetched from exact candidate revision and run on both trees in isolated regtest.

[Run 53016977574](https://github.com/kcpunk666/Ravencoin/actions/runs/53016977574).

| Check | Master | Candidate |
| --- | --- | --- |
| Author's local P2P responsiveness test | FAIL at final log ordering assertion | PASS |
| Mempool acceptance and prerequisite assertions | PASS (reached final assertion) | PASS |
| Basic functional suite | Not run | 96/96 PASS, 0 skipped |
| Exact source and post-test integrity | PASS | PASS |

The baseline failure was specifically at the assertion that the second peer's ping is processed before the last orphan is accepted; preceding checks of transaction acceptance and observed log records passed. Candidate also passed the registered test inside the standard suite. Candidate suite wall time 684 s (662 s accumulated). Existing Python SyntaxWarnings visible on direct test, not suppressed; direct test warmed module cache before the full suite.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/53016977574/job/164160466625), [artifact 18351496950](https://github.com/kcpunk666/Ravencoin/actions/runs/53016977574/artifacts/18351496950).
- [Candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/53016977574/job/164160466324), [artifact 18352711151](https://github.com/kcpunk666/Ravencoin/actions/runs/53016977574/artifacts/18352711151).

Ubuntu 22.04, pinned dependency harness 73069cb1bf075fb04322edba451c9805ce420baa, Python 3.11, disposable local regtest nodes only. No production network, mainnet funds, Windows, macOS, GUI, full C++ unit suite or extended functional suite. Artifact retention 30 days. The first result supports the change in this fixture, not universal latency guarantees. The final assertion does not establish that the ping occurred after the first orphan acceptance; log ordering and repeatability will be checked separately without modifying targets. No existing PRs or master modified.
