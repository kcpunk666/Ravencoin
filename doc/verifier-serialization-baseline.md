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
