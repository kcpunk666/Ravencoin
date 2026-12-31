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

Ubuntu 22.04, pinned dependency harness 73069cb1bf075fb04322edba451c9805ce420baa, Python 3.11, disposable local regtest nodes only. No production network, mainnet funds, Windows, macOS, GUI, full C++ unit suite or extended functional suite. Artifact retention 30 days. The first result supports the change in this fixture, not universal latency guarantees. The initial final assertion alone does not establish that the ping occurred after the first orphan acceptance.

## Repeated local validation

[Run 53019958516](https://github.com/kcpunk666/Ravencoin/actions/runs/53019958516), same exact target revisions. The original author's test was copied to a temporary location and instrumented only to log the first acceptance, second peer ping, and last acceptance positions before its original final assertion. Original workload/assertions and target source were unchanged.

| Metric | Master | Candidate |
| --- | --- | --- |
| Original test passed | 0/15 | 15/15 |
| Second peer ping processed before first acceptance | 0/15 | 0/15 |
| Second peer ping processed between first and last acceptance | 0/15 | 15/15 |
| Second peer ping processed after last acceptance | 15/15 | 0/15 |
| Mempool acceptance and prerequisite assertions | 15/15 | 15/15 |

Every baseline failure was at the original final ordering assertion; every candidate trial passed. All planned trials completed and both exact-source checks and builds passed. The initial uninstrumented candidate direct test and the 96/96 basic functional suite are separate supporting results. Log order is not elapsed time or a measurement of live network latency; the two CI lanes were separate runners, not a same-runner crossover.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/53019958516/job/164170445694), [artifact 18352214405](https://github.com/kcpunk666/Ravencoin/actions/runs/53019958516/artifacts/18352214405).
- [Candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/53019958516/job/164170445291), [artifact 18352597926](https://github.com/kcpunk666/Ravencoin/actions/runs/53019958516/artifacts/18352597926).

Recommendation: independent evidence supports the proposed change in this bounded regtest fixture. No production changes proposed; no claim of comprehensive denial-of-service resilience, arbitrary throughput or latency improvement, other dependency profiles or platforms. No existing PRs or master modified.
