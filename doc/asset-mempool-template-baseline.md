# Issue #1282: asset mempool and mining template baseline

[Reported issue](https://github.com/RavenProject/Ravencoin/issues/1282) describes a mining-template failure on an older 4.3.2.1 mainnet node. This is a baseline characterization on current upstream source, not a reproduction of that incident.

[Run 52999388506](https://github.com/kcpunk666/Ravencoin/actions/runs/52999388506), isolated Ubuntu 22.04 regtest, pinned dependencies, Python 3.11, wallet-enabled native ravend and raven-cli. Exact master 6d48ae0175b10283248146ae3080e2ba70966739 and develop 22549129888d02e0e08fcdb9f96f3c699167e774, no production changes. Probe 35d46a0bb32dae7e0c141f35e2c949d0217123d2.

| Test | master | develop |
| --- | --- | --- |
| Asset mempool lifecycle | PASS | PASS |
| feature_assets_mempool | PASS | PASS |
| feature_assets_reorg | PASS | PASS |
| feature_unique_assets | PASS | PASS |
| mempool_reorg | PASS | PASS |
| mempool_persist | PASS | PASS |
| mining_prioritisetransaction | PASS | PASS |

Both lanes passed all 10 lifecycle checkpoints, including asset issue/transfer, restart with pending transfer, ordinary block invalidation, mining after invalidation and restart. Invalidation restored the one pending transfer on both lanes; mining emptied the mempool. The probe checked that pending transaction inputs referred either to known pending parents or live confirmed UTXOs. Both native builds, hashing helper and post-test source integrity checks passed.

- [Master job](https://github.com/kcpunk666/Ravencoin/actions/runs/52999388506/job/164101480874), [artifact 18343783036](https://github.com/kcpunk666/Ravencoin/actions/runs/52999388506/artifacts/18343783036).
- [Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/52999388506/job/164101481183), [artifact 18344740896](https://github.com/kcpunk666/Ravencoin/actions/runs/52999388506/artifacts/18344740896).

Pre-existing Python SyntaxWarnings were visible, not suppressed. No mainnet, historical production wallet/data, old release, mining pool, long-duration or cross-platform validation. Logs only; artifact retention 30 days. No failure observed in these limited normal-operation cases. The result neither establishes that the reported incident is fixed nor identifies its cause. No production patch warranted from this evidence alone. Next: bounded routine mixed-asset lifecycle repetition, not a live-network experiment.
