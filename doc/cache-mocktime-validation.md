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
