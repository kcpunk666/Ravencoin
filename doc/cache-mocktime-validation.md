# Functional-test cache mocktime investigation

The wallet RPC testing for PR #1223 exposed the same mempool synchronization timeout on master and the proposed PR. The unrelated test framework defect was isolated on unmodified upstream master `6d48ae0175b10283248146ae3080e2ba70966739`.

## Initial investigation

[Run 52899360827](https://github.com/kcpunk666/Ravencoin/actions/runs/52899360827): 10 unmodified attempts, 10 instrumented attempts and 10 peer-readiness variants. The first unmodified attempt failed (66 seconds); all 29 subsequent attempts passed. All modes reused the same cache after the first attempt, so this result did not establish a peer-readiness cause or correction.

Source inspection identified `RavenTestFramework._initialize_chain()` calling `disable_mocktime()` after building the block cache; loading an existing cache does not execute this branch. Tests that request mocktime before cache initialization lose it only when the cache is cold.

Candidate: [0219d17b60ff3156fcfbb16b7e59d1cd2679ea71](https://github.com/kcpunk666/Ravencoin/commit/0219d17b60ff3156fcfbb16b7e59d1cd2679ea71). It saves the test-requested `self.mocktime` before cache construction and restores it afterwards, including the unchanged zero-time case. Only the Python functional-test framework is modified.

## Controlled comparison

[Run 52902786792](https://github.com/kcpunk666/Ravencoin/actions/runs/52902786792) tested the exact master and candidate revisions (Ubuntu 22.04 x86-64, pinned dependency builds, disposable regtest wallets; no production data). Both native daemon/CLI builds and functional hashing helpers succeeded; tracked source was verified unchanged.

| Case | Master | Candidate |
|---|---:|---:|
| Unmodified wallet_listtransactions, cold | 0/4 | 4/4 |
| Unmodified wallet_listtransactions, warm | 4/4 | 4/4 |
| Instrumented wallet_listtransactions, cold | 0/4 | 4/4 |
| Instrumented wallet_listtransactions, warm | 4/4 | 4/4 |
| No-mocktime control, cold and warm | 2/2 | 2/2 |
| wallet_basic, wallet_groups, rpc_addressindex | 3/3 | 3/3 |
| **Total** | **13/21** | **21/21** |

All 8 master cold wallet attempts failed with a mempool synchronization timeout (65–66 seconds). Each instrumented cold failure logged requested mocktime `1524191426` falling to `0`, both nodes connected with the same 200-block chain, and a transaction in the first node's mempool but not the second's. All 4 instrumented warm master attempts retained mocktime and passed. The candidate retained `1524191426` in every instrumented cold/warm attempt, and retained `0` in both no-mocktime controls. All 8 candidate cold wallet attempts passed (8–14 seconds). No additional handshake wait was applied.

Artifacts: master `18305550290`; candidate `18303693795` (30-day retention), logs only.

This confirms the cache-dependent clock loss and its causal role in this reproduced wallet test failure. It does not establish the cause of every mempool synchronization issue. Further regression results will be recorded separately; Windows/macOS and the complete suite have not yet been validated by this comparison.

## Broader regression validation

[Run 52909462107](https://github.com/kcpunk666/Ravencoin/actions/runs/52909462107) compared the same pinned source revisions with fresh native builds and exact-source verification, on Linux using Python 3.11.18. Three independently generated caches per lane tested unmodified `wallet_listreceivedby.py`, each followed by a warm-cache run. The complete basic functional suite then ran serially without modifications.

| Case | Master | Candidate |
|---|---:|---:|
| wallet_listreceivedby, independent cold caches | 0/3 | 3/3 |
| wallet_listreceivedby, matching warm caches | 3/3 | 3/3 |
| Basic functional suite (95 test cases) | 94/95 | 95/95 |

Master cold attempts failed after 66–67 seconds; candidate cold attempts passed in 9–16 seconds. The master basic suite's only failure was `feature_shutdown.py`, whose RPC worker thread reported `RemoteDisconnected` during shutdown. The candidate passed that test on this run, but the cache-clock correction is not an RPC shutdown fix and the difference should not be attributed to it. Serial suite durations were 779 s (master) and 784 s (candidate), accumulated. No extended suite, Windows or macOS validation is claimed.

Evidence artifacts: [master](https://github.com/kcpunk666/Ravencoin/actions/runs/52909462107/artifacts/18307936934), [candidate](https://github.com/kcpunk666/Ravencoin/actions/runs/52909462107/artifacts/18307891586). Logs only; no wallet or node datadir artifacts retained.

Together the focused comparisons show 11/11 cold-cache wallet tests failing on master and passing on the candidate (including four instrumented attempts), while warm-cache controls passed on both. The isolated correction is ready for upstream review.
