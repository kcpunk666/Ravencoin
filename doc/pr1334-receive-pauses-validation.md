# PR #1334 receive-pause independent validation — initial A/B

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53021022077
Workflow: `04bfbf5374910442d089b68e23f10f12150f7313`
Date: 2026-12-31. Linux Ubuntu 22.04, Python 3.11, wallet-enabled headless daemon, pinned dependency build harness `73069cb1bf075fb04322edba451c9805ce420baa`.

| Check | develop `22549129888d02e0e08fcdb9f96f3c699167e774` | candidate `671c111bd8e8facde0ea205c70a32ec687915a32` |
|---|---|---|
| Fresh daemon, CLI and functional hash helper build | pass | pass |
| Native Raven unit suite | 326/326 | 326/326 |
| Direct P2P regressions | 5/5 | 5/5 |
| Basic functional runner | 95/95 | 94/95 |
| Tracked source integrity | pass | pass |
| Overall job | success | failure |

Both lanes explicitly passed p2p_timeouts, p2p_leak, p2p_leak_tx, p2p_mempool and p2p_disconnect_ban; the basic runner also passed p2p_feefilter on both. Basic functional accumulated durations were 693 s (develop) and 686 s (candidate); these are not controlled performance measurements.

The sole candidate failure was feature_shutdown.py: the worker calling waitfornewblock(5000) received HTTP RemoteDisconnected, then ConnectionRefusedError on retry while the main test thread reported Tests successful. The runner correctly records stderr as failure. This is the previously observed shutdown disconnect signature, also reported by the PR author. It is not evidence by itself of a receive-pause regression; the develop lane passed this time. A repeat on both exact revisions is warranted, with stderr retained and failures not suppressed.

No direct reproduction of receive-pause behavior was attempted by these existing tests. The native Raven unit suite is not a separate secp256k1 standalone suite. No Qt, Windows, macOS, testnet or mainnet claims. The candidate is not an all-green validation. No source changes, existing PR modifications or merges were made. Artifacts retained for 30 days contain build/test logs, not wallets or node data directories.

## Standalone shutdown repeat (25 per lane)

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53024175114
Workflow commit: `28f36492bdec6c50893e845683e26e2ce618d059`. Same exact source revisions and pinned Linux tooling; independent runner per lane. Each invocation used the original functional runner (which classifies nonempty stderr as failure), a fresh regtest directory, and a bounded timeout. No source changes.

| Outcome | Develop | Candidate |
|---|---:|---:|
| Passed | 24/25 | 17/25 |
| RemoteDisconnected followed by ConnectionRefusedError | 1/25 (4%) | 8/25 (32%) |
| Other failure | 0 | 0 |

Both jobs intentionally failed overall because not every test passed. This confirms that the shutdown failure is not unique to the candidate. However, the difference in observed frequency is substantial; neither causality nor equivalence can be inferred because the two lanes ran on different machines and had noticeably differing test durations. The PR modifies P2P socket exceptional-readiness registration, not HTTP RPC shutdown logic. The original shutdown test starts one node, waits for a blocking RPC to become active and requests shutdown. A same-runner alternating A/B run is planned to reduce runner/timing confounding. Do not classify the candidate as fully validated yet.


## Final same-runner alternating A/B (40 pairs)

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53031366342
Workflow commit: `fa9638e370851f79e4422b54a2207025e4ae5399`. Both exact revisions were independently built on a single Ubuntu 22.04 runner using the same pinned dependency cache and isolated build prefixes. The workflow verified both original test script and test runner were byte-identical across revisions, warmed each functional framework, and alternated the order of each pair (develop first in odd pairs and candidate first in even pairs). Each trial used a fresh regtest directory and original test runner; timeouts and stderr were not suppressed.

| Outcome | Develop | Candidate |
|---|---:|---:|
| Pass | 31/40 (77.5%) | 30/40 (75%) |
| Shutdown disconnect | 9/40 (22.5%) | 10/40 (25%) |
| Other failure | 0 | 0 |

All 80 trial rows were present. Both passed in 23 pairs, both failed in 2, develop alone failed in 7, and candidate alone failed in 8. The observed candidate excess is one disconnect (2.5 percentage points), compared with seven excess disconnects (28 points) when the revisions ran on different hosts. Both builds, warm-up and source integrity checks succeeded. The overall job intentionally failed because not every shutdown trial passed. The logs and results CSV are retained in the workflow artifact for 30 days.

### Conclusion and recommendation

The original 25-per-lane failure-frequency disparity did not persist under the more controlled alternating same-host comparison. The observed shutdown signature exists on unmodified develop as well as the candidate, and the paired comparison provides no compelling evidence of a candidate-specific increase. This is not proof of equivalence, nor does it identify the root cause of RPC shutdown behavior. Do not pool the independent-runner and paired trial counts as if conditions were identical.

Fresh builds, 326 native unit cases per revision, five focused P2P tests per revision and the rest of the 95-case basic functional suite showed no new failures. The candidate's initial functional result remains accurately recorded as 94/95 (not all green). Treat the original shutdown race as a separate unresolved issue, already addressed by an independent proposed RPC shutdown contribution; do not silently modify this test or patch this PR. The specific receive-pause behavior was not directly reproduced, so this is an independent regression assessment rather than a direct demonstration that the change fixes its motivating issue. No Windows, macOS, GUI, public-network, release certification or standalone secp256k1 test claims.

Independent validation is complete at the tested scope; the upstream PR remains for maintainers to review. No upstream PR comments, metadata, production code, master changes or merges were made.
