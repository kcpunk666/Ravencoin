# Issue #1235: restricted asset verifier serialization baseline

[Upstream report](https://github.com/RavenProject/Ravencoin/issues/1235). [Baseline CI run](https://github.com/kcpunk666/Ravencoin/actions/runs/53214636556) tested exact master 6d48ae0175b10283248146ae3080e2ba70966739 and develop 22549129888d02e0e08fcdb9f96f3c699167e774 using two isolated regtest nodes per lane. Probe 1f79dbc3b7894cdccd58f5748b1858aaf30b70ac. Both native builds and source-integrity checks passed.

| Stripped verifier length | Validator RPC (both lanes) | Issuance (both lanes) |
|---|---|---|
| 4, 72, 73, 74 | Valid | Confirmed, exact verifier round trip on both peers |
| 75–79 | Valid | RPC -4, transaction rejected; empty reason |
| 80 | Valid | RPC -4, transaction rejected; reason says length greater than 80 |
| 81 | RPC -8, length greater than 80 | Not attempted |

Mempool unchanged immediately after each rejected issuance; mining another block succeeded. Wallet-internal state was not measured in this run. All three existing functional regressions (feature_restricted_assets, feature_assets_reorg, feature_assets_mempool) passed on each revision. Diagnostic success means observations completed, not the defect was fixed. Pre-existing Python SyntaxWarnings remained visible.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/53214636556/job/164791142619), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53214636556/artifacts/18430758568).
- [Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/53214636556/job/164791142192), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53214636556/artifacts/18431977081).

Source inspection: construction serializes the string, including its length, into a script push. The verifier reader assumes a fixed offset. The shared reader and verifier checks are also used in transaction validation, including restricted issuance and reissuance. Do not change the shared parser or consensus limits based solely on these regtest results: accepting transactions rejected by old nodes could be consensus-incompatible. First characterize reissuance and wallet side effects; consider a narrowly scoped user-facing RPC preflight/error improvement rather than a protocol expansion.

Limitations: Ubuntu 22.04, pinned legacy dependencies, Python 3.11, no GUI, no production wallets, no mainnet, no historical-chain replay or cross-platform tests. Logs only; artifacts retained for 30 days.

## Reissuance and wallet-side effects

[Reissue baseline run 53216573717](https://github.com/kcpunk666/Ravencoin/actions/runs/53216573717), same master/develop revisions, probe abcae84df468e42a17ac86e848e8724eb9c66182. Both jobs passed all observation and focused regression checks.

| Stripped length | Reissue (both revisions) | Issuance (both revisions) |
|---|---|---|
| 4, 72–74 | Pass, peer round trip | Earlier baseline passed |
| 75–79 | RPC -32600, misleading non-issued qualifier reason | RPC -4, empty reason |
| 80 | RPC -32600, misleading over-80 reason | RPC -4, misleading over-80 reason |
| 81 | RPC -8, length greater than 80 | RPC -8, length greater than 80 |

All 12 rejected issuance calls at lengths 75–80 (six per revision) increased the test wallet transaction count by one. No immediately measured balance or mempool change. Rejected reissuance did not add a transaction record, but keypool size increased by one (also at 81); issuance at 75–80 also showed a one-key increase. This is a measured wallet-state side effect, not evidence of lost funds. Prior verifier and confirmed asset quantity remained unchanged after rejected reissuance. Omitted and explicitly disabled verifier-change controls passed even with unused long input. Each of the three focused regression scripts again passed on both revisions.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/53216573717/job/164797279320), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53216573717/artifacts/18431054430).
- [Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/53216573717/job/164797279584), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53216573717/artifacts/18431954099).

## RPC-only prototype

[Candidate cb8ff3f](https://github.com/kcpunk666/Ravencoin/commit/cb8ff3ffb8809bb9e72803a433660002d3e18a9a) on fix/rpc-verifier-preflight targets early rejection and correct help messages in issuerestrictedasset, reissuerestrictedasset (only when changing verifier), and isvalidverifierstring. It leaves shared script parsing, consensus validation, raw transaction creation, GUI, existing verifiers and the 80-character shared validator unchanged. It intentionally does not expand the usable length. The existing functional restricted assets script adds positive and negative boundaries, wallet state/mempool equality on rejects, peer state checks, and no-change controls. [Candidate CI](https://github.com/kcpunk666/Ravencoin/actions/runs/53219169505) completed successfully; see targeted results below. Full regression testing and compatibility review are required before submitting upstream.

## Targeted validation of exact candidate

[Run 53219169505](https://github.com/kcpunk666/Ravencoin/actions/runs/53219169505), [job](https://github.com/kcpunk666/Ravencoin/actions/runs/53219169505/job/164805470097), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53219169505/artifacts/18433930353). Exact candidate cb8ff3ffb8809bb9e72803a433660002d3e18a9a; native wallet-enabled ravend and CLI build, source integrity and hashing helper passed.

- 11/11 boundary cases passed, including 4, 72–74 successful issuance and reissue with exact peer verifier/amount, and 75–81 rejected with RPC -8 and the accurate length message. All 14 rejected issuance/reissuance calls preserved wallet txcount, measured balance fields, keypool size, and mempool contents. Issuance and reissuance no longer enter the observed late rejection path.
- Both no-change reissuance controls passed; existing verifier and expected asset quantity preserved.
- All three focused functional scripts passed: feature_restricted_assets (now includes boundary assertions), feature_assets_reorg and feature_assets_mempool.
- Pre-existing Python SyntaxWarnings visible. Ubuntu 22.04, no GUI or public network.
- [Full native/functional suite and 15 repeat tests per revision](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368) in progress on exact candidate and clean master control; not yet complete.

## Full regression comparison

[Run 53226499368](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368) exact candidate cb8ff3ffb8809bb9e72803a433660002d3e18a9a and pristine master 6d48ae0175b10283248146ae3080e2ba70966739.

| Test | Master control | Candidate |
|---|---|---|
| Native unit tests | 326/326 | 326/326 |
| Basic functional suite | 95/95 | 95/95 |
| Restricted asset repeats | 5/5 | 5/5 (11 boundary cases each) |
| Reorg repeats | 5/5 | 5/5 |
| Shutdown repeats, strict stdout/stderr | 5/5 | 4/5 |
| Exact source integrity and artifacts | Pass | Pass |

Candidate shutdown repetition 5 exited 0 and printed Tests successful, but the background test_long_call thread emitted RemoteDisconnected followed by ConnectionRefusedError during waitfornewblock. Strict check failed and job is red; no suppression. This signature has been observed on unrelated prior testing (see [raven-tx investigation](https://github.com/kcpunk666/Ravencoin/blob/64f8d5ad830f92838ff73c9dcb78a2ac28fb52e7/doc/raven-tx-link-investigation.md)). It is not established that the new change caused the failure or that the failure is harmless. The verifier candidate does not change the shutdown implementation.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368/job/164829276152), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368/artifacts/18437208167).
- [Candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368/job/164829276482), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368/artifacts/18436777970).
- [Dedicated comparison](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114) queued: 50 fresh shutdown repetitions per revision with individual elapsed times, strict status, classification, and synthetic regtest failure logs. Hold upstream submission pending results.

## Dedicated shutdown stress comparison

[Run 53229923114](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114) completed all 50 repetitions per revision with source integrity and artifact upload.

| Strict result | Master | Exact verifier candidate |
|---|---:|---:|
| Pass | 48 | 35 |
| Successful stdout and exit 0, background RPC exception | 2 | 15 |
| Other failure | 0 | 0 |
| Median elapsed script time (ms) | 540 | 528 |
| Min/max elapsed script time (ms) | 490/742 | 476/1139 |

Both jobs are red: exception signature reproduces on unmodified master, but the higher observed rate on candidate (30% vs 4%) in this single unpaired comparison is a material discrepancy. Different CI runner assignments and execution timing are confounders; no causal inference or harmlessness claim. Wall-clock measurements include startup, Python harness and cleanup, not shutdown latency alone.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114/job/164840342960), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114/artifacts/18437237877).
- [Candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114/job/164840343293), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114/artifacts/18438222494).
- [Paired follow-up](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686): two runner replicates, both revisions built on each runner in opposite order, 40 paired trials per runner with alternated test order, common unchanged shutdown harness, explicit binary paths, distinct port seeds and retained strict failures. 160 executions planned. No PR submission until reviewed.

## Same-runner paired comparison

[Run 53231528686](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686) completed 80 pairs on two hosts, reversed build order and alternated test order; both exact source checks and artifact uploads passed.

| Host | Master strict pass / background exception | Candidate strict pass / background exception |
|---|---|---|
| Master-first | 30 / 10 | 24 / 16 |
| Candidate-first | 32 / 8 | 29 / 11 |
| Total | 62 / 18 | 53 / 27 |

All 45 exceptions met the same background RPC signature; zero other failures. Of 80 pairs, 40 both passed, 5 both had exceptions, 13 master-only exceptions, 22 candidate-only exceptions. Candidate excess persists in direction on both runners, but is smaller than the unpaired 50-per-lane result. This is an observed association, not an established mechanism. Median total script times on each host were nearly identical between revisions (455.5 vs 455.0 ms, 525.0 vs 526.5 ms). The results do not demonstrate equivalence. Both jobs are red and the PR remains on hold.

- [Master-first job](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686/job/164845514780), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686/artifacts/18438137669).
- [Candidate-first job](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686/job/164845515062), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686/artifacts/18437644604).

## Diagnostic with pending shutdown fix

[PR #1333](https://github.com/RavenProject/Ravencoin/pull/1333) remains open; its exact head 53af3a16e441ea186efe20f276aff12878bde07d modifies only src/httpserver.cpp and test/functional/feature_shutdown.py to preserve HTTP shutdown replies and propagate test-thread exceptions. It is not merged into master. [Positive-control run 53241199966](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966) queued: build exact #1333 alone and exact verifier candidate temporarily composed with the identical #1333 patch in disposable CI worktrees, verify patch byte equality; two counterbalanced hosts, 40 pairs per host using the strengthened shutdown test (20 immediate, 20 delayed per lane), and rerun candidate-specific restricted-asset regression on composed builds. This is diagnostic only, not a proposal to stack or modify either PR branch. Even a passing composed run would not make the standalone verifier job green.

## Positive-control results and proposed review status

[Run 53241199966](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966) completed successfully on both hosts. Exact #1333 patch applied byte-for-byte to the verifier candidate solely in disposable CI worktrees; both source checks and patch-equivalence assertions passed.

| Strict strengthened shutdown test | #1333 alone | #1333 + verifier candidate |
|---|---:|---:|
| Immediate stop | 40/40 | 40/40 |
| Delayed stop (1000 ms) | 40/40 | 40/40 |
| Total | 80/80 | 80/80 |

Both composed builds passed the restricted asset functional script, all 11 verifier boundaries and both no-change controls. No observed wallet state/mempool mutation on rejected verifier calls. Median full-script elapsed times were closely matched on both hosts: immediate 2439.5 vs 2439.0 ms and 2444.5 vs 2446.5 ms; delayed 3396.0 vs 3396.0 ms and 3397.0 vs 3398.0 ms. These are whole-script measurements; not standalone shutdown latency.

- [Master-first job](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966/job/164876656301), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966/artifacts/18443545836).
- [Candidate-first job](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966/job/164876656127), [artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966/artifacts/18442289122).

Interpretation: the independent shutdown correction removes the observed symptom in these 160 strict trials, including with the verifier change present. This strengthens the case that the old shutdown path is the relevant failure mode, but the earlier standalone excess is real and unexplained; no causal or equivalence claim. The standalone verifier tree remains two files and its strict shutdown jobs remain red. The composed diagnostic is not an upstream merge or a full combined regression suite. Recommend a transparent standalone draft for maintainer review or wait for #1333 to merge and retest. Do not mark standalone as all-green or silently stack #1333 on it.
