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
