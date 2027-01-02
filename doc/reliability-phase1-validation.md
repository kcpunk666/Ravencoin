# Reliability integration phase 1 — initial regression evidence

This is a fork-only integration/CI report. No upstream pull requests or target branches are changed.

- Exact unmodified reference: `6d48ae0175b10283248146ae3080e2ba70966739`.
- Integrated source: `30a8d35f7425484e3cb368db9d55346a957810e7`.
- Combined exact PR heads: #1333 `53af3a16e441ea186efe20f276aff12878bde07d`, #1335 `5732168b1fb5544076a498f0453dfe01635c0f3b`, #1336 `df42453305a890fc00bce2722dd05cd745bb38a8`, #1337 `81ce76eb33627350c8d5d798587a1730bb6f5772`, #1341 `0219d17b60ff3156fcfbb16b7e59d1cd2679ea71`.
- Source comparison and all eight changed blob hashes verified; all four jobs passed exact-source and final integrity checks.
- [First A/B workflow run 53263195995](https://github.com/kcpunk666/Ravencoin/actions/runs/53263195995), CI commit `8cb30d28e02ea5c5b7daa90eaa043e2d79338a52`.

## Observed results from job logs

| Test | [Master 2.1.12](https://github.com/kcpunk666/Ravencoin/actions/runs/53263195995/job/164946667802) | [Integrated 2.1.12](https://github.com/kcpunk666/Ravencoin/actions/runs/53263195995/job/164946667725) | [Master 2.1.8](https://github.com/kcpunk666/Ravencoin/actions/runs/53263195995/job/164946667821) | [Integrated 2.1.8](https://github.com/kcpunk666/Ravencoin/actions/runs/53263195995/job/164946667554) |
| --- | ---: | ---: | ---: | ---: |
| Wallet-enabled daemon/CLI, unit and hash binaries | pass | pass | pass | pass |
| Native unit cases | 326/326 | 328/328 | 326/326 | 328/328 |
| Default functional suite (95 distinct result rows each) | 95/95 | 95/95 | 94/95 | 95/95 |
| Strict shutdown, immediate | 8/10 | 10/10 | 9/10 | 10/10 |
| Strict shutdown, 1000 ms delay | 0/10 | 10/10 | 0/10 | 10/10 |
| Cold wallet test cache | 0/6 | 6/6 | 0/6 | 6/6 |
| Warm wallet test cache | 6/6 | 6/6 | 6/6 | 6/6 |
| Concurrent wallet encryption, P2P leak, BIP44 | 28/30 | 30/30 | 30/30 | 30/30 |

No skipped default functional tests were recorded. Master legacy `wallet_hd.py` failed during initialization with “Unable to bind to 0.0.0.0:60727” and a consequent no-RPC-connection assertion. Master pinned P2P parallel trials 4 and 7 failed in the ping synchronization wait. Both master cold-cache groups failed with mempool synchronization assertions; matching warm cache controls passed. The strict shutdown comparison used the same strengthened test file in all lanes; failures on master included RPC disconnect/refusal. No corresponding test failures occurred on either integrated lane. The isolated Linux Python allocator exercise also completed 7,680 port assignments (15 groups of eight independent workers, 64 ports each), with zero duplicates and bind errors while leases were held.

## Timing and CI issue

Median whole-script shutdown times for immediate and 1000 ms delay respectively (ms, across all trials including failed master trials): master pinned 530 and 1389; integrated pinned 2432 and 3395; master legacy 539.5 and 1391.5; integrated legacy 2428.5 and 3393.5. Whole default-suite wall times were 430/606 s (master/integrated pinned) and 416/623 s (master/integrated legacy). The runs used separate runners, failed master trials terminate earlier, and these figures include harness overhead; they are neither matched latency benchmarks nor proof of a particular per-request cost.

All four overall job conclusions were failure. A workflow filename substitution mistakenly called `rpc-phase1-evidence.py` after the functional suite, but the pinned harness contains `rpc-full-ab-evidence.py`. This caused exit code 2 even on suites that had printed ALL Passed. The actual 95 distinct result rows per lane were manually counted from the job logs, and the targeted steps ran afterward. The initial run remains red; master also had genuine test failures as listed above.

The path was corrected, the helper existence is checked before building, and the workflow YAML, bash blocks and helper were smoke-tested with 95-pass and 94-pass/one-failure sample inputs. [Corrected workflow commit](https://github.com/kcpunk666/Ravencoin/commit/1196e054c24dbf8326cf87e8493027487e963be3). [Corrected rerun 53313247349](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349) has since completed (see the corrected-rerun section below). No test failures or exit codes were suppressed.

## Boundaries

Ubuntu 22.04, wallet-enabled headless, Python 3.11 and pinned legacy build dependencies, synthetic/disposable regtest only. Dependency compatibility changes were restricted to copied dependency trees. Windows, macOS, wallet-disabled builds, mainnet, GUI and sustained backpressure were not covered here. This finite integrated test does not establish a cause for every historical failure. Results remain fork CI evidence and do not replace upstream maintainer review or required checks. AI-assisted investigation and testing.

## Corrected rerun completed

[Run 53313247349](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349) finished. Both integrated jobs are green; both controls are red due to genuine targeted failures. The repaired evidence parser recorded exactly 95 distinct basic functional results for every lane.

| Test | [Master pinned](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349/job/165104957299) | [Integrated pinned](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349/job/165104957224) | [Master legacy](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349/job/165104956849) | [Integrated legacy](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349/job/165104957179) |
| --- | ---: | ---: | ---: | ---: |
| Native unit cases | 326/326 | 328/328 | 326/326 | 328/328 |
| Default functional suite | 95/95 | 95/95 | 95/95 | 95/95 |
| Strict shutdown, immediate | 6/10 | 10/10 | 9/10 | 10/10 |
| Strict shutdown, 1000 ms | 0/10 | 10/10 | 0/10 | 10/10 |
| Cold / warm cache | 0/6, 6/6 | 6/6, 6/6 | 0/6, 6/6 | 6/6, 6/6 |
| Concurrent wallet and P2P | 29/30 | 30/30 | 29/30 | 30/30 |

Master pinned P2P parallel trial 3 and master legacy trial 10 failed. Integrated jobs passed every step including source integrity. Median whole-script shutdown times (immediate/delayed, ms) were 544.5/1396.5 and 2448/3405 pinned, 473/1367 and 2448.5/3401 legacy (master/integrated). Basic suite wall times 439/630 s pinned and 404/633 s legacy. The same limitations about different runners, timed failed trials and harness overhead apply. Initial failures remain preserved. Phase 1 is validated for the tested configurations and can serve as the control for phase 2.
