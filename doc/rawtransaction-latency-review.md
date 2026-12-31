# Proposed upstream draft PR

Title: rpc: accelerate non-indexed transaction lookup with bounded chainstate hints

Base: RavenProject/Ravencoin:master (6d48ae0175b10283248146ae3080e2ba70966739)
Head: kcpunk666/Ravencoin:experiment/rawtransaction-lookup-prefix (bd7d6fe5d156c201df17d930fdeaf192832d1bc3)

## Summary

This is a limited read-only transaction-lookup optimization motivated by [issue #1290](https://github.com/RavenProject/Ravencoin/issues/1290). The existing non-indexed lookup may do many point reads to locate a surviving UTXO. The candidate keeps the initial point-read fast path, uses bounded candidate hints from the existing chainstate database and cache, verifies each candidate through the normal cache overlay, and retains the original point-read fallback if hints are unsupported, capped or incomplete. It preserves numeric output ordering and the previous result for fully spent and absent transactions. No new persistent index, database format or consensus rule is introduced. The existing consensus/block-disconnection AccessByTxid path is unchanged; the experimental lookup is called by GetTransaction's slow read-only path.

The reported mainnet slowdown itself has not been reproduced or attributed to this path; the reporter's configuration and workload are unknown. This improves a separately reproduced local bottleneck.

## Evidence

All runs used isolated Ubuntu 22.04 regtest nodes and wallets, wallet-enabled daemon/CLI builds and pinned legacy dependencies. No mainnet datadirs or production wallets were used.

| Run | Outcome |
| --- | --- |
| [52856866625](https://github.com/kcpunk666/Ravencoin/actions/runs/52856866625) | Build succeeded; 24 successful normal lookup samples. Test harness incorrectly assumed one coinbase output and stopped before spent/missing cases. |
| [52858349101](https://github.com/kcpunk666/Ravencoin/actions/runs/52858349101) | Corrected fixture: 28 expected RPC results, 3 existing functional tests passed. Reproduced slow non-indexed lookup. |
| [52860393640](https://github.com/kcpunk666/Ravencoin/actions/runs/52860393640) | Both master and release v4.8.0 built and reproduced slowdown; extended fixture stopped because the many-input transaction fee did not meet relay policy. |
| [52869379931](https://github.com/kcpunk666/Ravencoin/actions/runs/52869379931) | Fee fixture corrected; both exact revisions passed 56 lookup checks and 3 existing regression scripts each, including partial spends and restart. |
| [52872157796](https://github.com/kcpunk666/Ravencoin/actions/runs/52872157796) | Master / first experimental candidate A/B: 61 expected RPC results and 7 existing functional tests per revision. Persisted output shadowing and reorg restore/reapply passed. |
| [52873701382](https://github.com/kcpunk666/Ravencoin/actions/runs/52873701382) | Final exact head / master A/B: both builds, 61 expected RPC results and all 7 existing regression scripts each. Master 14 unit cases and candidate 16 unit cases passed across coins_tests and dbwrapper_tests. Both new candidate cases were executed. Tracked source verified unchanged during testing. |

Final selected functional scripts: rpc_rawtransaction, rpc_txindex, rpc_spentindex, feature_assets_reorg, wallet_reorgsrestore, rpc_invalidateblock, wallet_importprunedfunds.

## Final exact-head sample timings

Milliseconds, without transaction index, separate CI runners:

| Case | Master | Candidate |
| --- | ---: | ---: |
| Fully spent | 737.602 | 0.680 |
| Absent | 734.225 | 0.595 |
| Fully spent after clean restart | 1118.235 | 0.773 |
| Absent after clean restart | 1083.161 | 0.743 |
| Partially spent (6 samples, raw and verbose) | 0.862–3.156 | 0.840–2.942 |
| Restored after reorg | 0.835 | 0.835 |

These are single observations for most individual slow cases and small samples for successful paths, not production benchmarks or a percentile distribution. Normal and indexed lookups remained fast in these fixtures; no production performance guarantees are made.

## Review scope and limitations

- The final candidate explicitly opts in only transparent backing views; generic wrappers or unsupported views fall back. Unit coverage includes numeric ordering, cache overlays and nested views, spent entries, incomplete hint lists, and large-cache fallback.
- Hints are capped at 4096 and the cache walk at 100000 entries. Larger caches or result sets retain legacy latency. These bounds are conservative experimental choices, not tuned for production workloads; near-limit hit latency and large mainnet cache distributions have not been benchmarked.
- Iterator-status failures trigger a legacy lookup; actual storage corruption and power-loss injection have not been validated.
- Windows, macOS, mainnet-scale workload, concurrent RPC stress, REST-specific behavior, and the complete functional/unit suites are unvalidated.
- Request focused maintainer review of cache overlay semantics, database key iteration and failure handling, and the cap tradeoff before marking ready. Open as a draft rather than claiming the original issue is fixed.

No existing upstream PRs or master branches were modified during investigation.
