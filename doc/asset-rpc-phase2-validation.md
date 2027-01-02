# Asset RPC integration phase 2

Phase 1 reliability source `30a8d35f7425484e3cb368db9d55346a957810e7` is the control and first parent of the integration. Both integrated Phase 1 jobs passed the corrected [run 53313247349](https://github.com/kcpunk666/Ravencoin/actions/runs/53313247349). See the [Phase 1 evidence](https://github.com/kcpunk666/Ravencoin/blob/ci/reliability-phase1/doc/reliability-phase1-validation.md). The clean-master controls had genuine strict shutdown, cache and P2P failures.

Combined source revision: `ab25299946337b858a27df107f8b6df50f734f15`. Original PR heads, all based on `6d48ae0175b10283248146ae3080e2ba70966739`:

- [#1338](https://github.com/RavenProject/Ravencoin/pull/1338) `70938cd9037492df60b91a03e04b5912ed7a5cfc` — wallet: clarify settxfee minimums and test asset transfer fees
- [#1342](https://github.com/RavenProject/Ravencoin/pull/1342) `bcbac56dbcfa1fc0723ba532aa9682956748d4d3` — rpc: correct named asset argument conversions and restricted reissue dispatch
- [#1343](https://github.com/RavenProject/Ravencoin/pull/1343) `88bf4d9832c3f7e80a7380cf293d41235590d428` — rpc: fix purgesnapshot height argument and validate arity
- [#1346](https://github.com/RavenProject/Ravencoin/pull/1346) `cb8ff3ffb8809bb9e72803a433660002d3e18a9a` — rpc: reject unsupported restricted verifier lengths before wallet mutation

## Source verification

Eight extra files relative to Phase 1, sixteen total relative to master. Six files retain exact original PR blobs. For the two shared files, each individual patch was reconstructed from its common base and compared byte-for-byte to its PR head; the disjoint hunks were then applied together. The combined returned file contents were verified.

| Path | Blob SHA | Verification |
| --- | --- | --- |
| `src/rpc/assets.cpp` | `1d3e4f0a82cbb4b87229bd3ebe5e9cbd682ec4a3` | Combined non-overlapping hunks |
| `src/rpc/client.cpp` | `712ffdd59a7a1fb956de2d2af1b16f46353b42ca` | Original PR blob |
| `test/functional/rpc_asset_named_arguments.py` | `2d59288b8185340400e171213618d202c99fb242` | Original PR blob |
| `test/functional/test_runner.py` | `7bc95790cc23e1342c509ae7f6b3e8d7c3302207` | Combined non-overlapping hunks |
| `src/wallet/rpcwallet.cpp` | `aeae4f9136bac21e23c27a28363b6d65a51ef490` | Original PR blob |
| `test/functional/rpc_assettransfer.py` | `5dbc7077adb138b35c459d646fd8a9b4883c0694` | Original PR blob |
| `test/functional/rpc_snapshot_purge.py` | `f83d03e70f89527a1ac9d111dee93a29850f0c84` | Original PR blob |
| `test/functional/feature_restricted_assets.py` | `16ec6336ca1808df9630fcbe0ba276d6d8f06c8c` | Original PR blob |

Both source branches remain separate; CI-only changes are on `ci/asset-rpc-phase2`. No upstream PR, master, or develop mutations.

## Planned validation

[Workflow run 53318337628](https://github.com/kcpunk666/Ravencoin/actions/runs/53318337628), workflow commit `d61733894b96c9c21588d76521dec1ac29a4e724`. All four jobs started on Ubuntu 22.04, Python 3.11, headless wallet-enabled isolated regtest, with pinned and legacy libevent configurations.

- Control and candidate each built independently on both libevent versions.
- 328 native unit cases per lane. 95 default functional cases per Phase 1 lane and 97 per Phase 2 lane (two newly registered tests).
- 20 strict shutdown trials, 12 cold/warm cache cases and 30 concurrent wallet/P2P tests per lane.
- Five asset transfer and restricted asset repeats per lane. On Phase 2, three further named-RPC and three snapshot purge test repetitions per lane. Require the fee and verifier markers, 13/13 named argument cases and 6/6 snapshot cases.
- Preserve all test outcomes and require exact source integrity; no wallet files or cookies included in archived artifacts.

The workflows were syntax-checked locally. Runtime results are pending. The lanes use separate runners; elapsed time comparisons are descriptive. #1332 targets develop and is excluded from this master-targeted stack. Walletless builds and database-related drafts remain separate planned work. #1346 remains draft; integrated success would be conditional on the reliability stack, including #1333, and does not settle the standalone shutdown discrepancy.
