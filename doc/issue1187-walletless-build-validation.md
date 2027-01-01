# Issue #1187 — wallet-disabled build reproduction

Upstream issue: https://github.com/RavenProject/Ravencoin/issues/1187
Baseline run: https://github.com/kcpunk666/Ravencoin/actions/runs/53063642163
Workflow commit: `09ab0b9cccb978605d3b5b56b2cff050aa6bdee2`.

The original March 2022 issue reports a missing db_cxx.h while configuring --disable-wallet. Reproduced independently on both exact upstream master `6d48ae0175b10283248146ae3080e2ba70966739` and develop `22549129888d02e0e08fcdb9f96f3c699167e774`, on Ubuntu 22.04 using pinned dependencies, NO_WALLET=1 in depends and --disable-wallet at configure. The compiler could not see a system db_cxx.h and the dependency prefix lacked it; config reported wallet=no and test/config.ini confirmed ENABLE_WALLET false.

Both builds failed with fatal error: db_cxx.h: No such file or directory, from wallet/db.h:22. With make -k, the same eleven translation units failed on each revision:

- miner.cpp
- validation.cpp
- coins.cpp
- core_write.cpp
- consensus/tx_verify.cpp
- assets/assets.cpp
- assets/messages.cpp
- assets/rewards.cpp
- rpc/assets.cpp
- rpc/messages.cpp
- rpc/rewards.cpp

Tracked source integrity checks passed, and diagnostics were uploaded. Daemon/RPC smoke and native unit tests were skipped because no complete binaries were available. This is a reproducible source/feature-configuration issue, not a missing required dependency. Installing BDB to hide the failure would not validate a genuinely wallet-disabled node.

Initial source review suggests guarding wallet-only includes and code, preserving common consensus and asset processing, and verifying both wallet-disabled and wallet-enabled builds. Further errors may surface after the first set of includes is resolved; no fix has been validated yet. No upstream PRs, master or develop changed.

## First compile isolation prototype

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53081744460. Prototype script at `d740ce3d1b0e9d74e9f9bbbb9df8f1ccb566ed33`, applied only to a disposable exact master checkout. The build again confirmed no BDB header and wallet disabled. All original missing-BDB diagnostic failures were eliminated, but compilation still failed: CAssetOutputEntry was incomplete in validation.cpp, coins.cpp, core_write.cpp, consensus/tx_verify.cpp and assets/assets.cpp; unqualified make_pair calls also failed in tx_verify.cpp; rpc/assets.cpp had an unmatched preprocessor directive introduced by our prototype when the insertion matched a commented include. Source-diff integrity and artifact upload succeeded; runtime and unit tests remained skipped.

## Prototype v2

Script commit `b33548c92204bc22da05086dc94234e52310c075` moves the CAssetOutputEntry definition intact from wallet/wallet.h to the existing shared assets/assettypes.h (which wallet.h already includes), qualifies three existing make_pair calls, and matches only an actual preprocessor include when inserting configuration guards. No field or consensus rule change is intended.

Verification run: https://github.com/kcpunk666/Ravencoin/actions/runs/53082659572, workflow commit `0a630986316fbb3269857b2b41f58639f961a51c`. Both wallet-disabled and wallet-enabled builds are queued on the same exact master base and prototype. Native unit checks in both, wallet-disabled startup/RPC smoke, and complete basic wallet-enabled functional suite will execute if builds succeed. These are experiments, not yet a validated fix or an upstream PR.

## Version 2 results and version 3

Both v2 lanes failed during C++ compilation, not configure. The primary diagnostic in each was incomplete CKeyID in boost::variant<CNoDestination, CKeyID, CScriptID>, instantiated from assets/assettypes.h:25 where the newly relocated CAssetOutputEntry contains a CTxDestination by value. The earlier wallet header supplied the complete type by transitive inclusion. The repeated Boost template diagnostics across translation units are consequences of that one dependency; runtime and unit steps were skipped. Prototype application and tracked-diff integrity passed.

Version 3 explicitly includes pubkey.h (the defining header of CKeyID) before script/standard.h in assets/assettypes.h, without altering the structure. Script commit `f615a1303039e56e9a9816839b078150aeaf48bb`. The revised workflow separately builds raven-tx after the daemon/CLI so any utility-specific failure does not block runtime or unit verification, and adds a walletless generatetoaddress three-block regtest check.

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53089444746 (queued at report time), workflow `c70d4f9dcf8b4cc1612197756f255155543c47e1`. No successful candidate compilation yet, no upstream production changes or PR modifications.

## Version 3 results

| Check | Wallet-disabled prototype | Wallet-enabled prototype |
|---|---:|---:|
| Daemon and CLI build | pass | pass |
| Native Raven unit tests | 313/313 | 326/326 |
| raven-tx separate link | fail | fail |
| Walletless startup/RPC smoke | not validated | n/a |
| Basic functional tests | n/a | 93/95 |
| Exact prototype diff integrity | pass | pass |

The original missing BDB blocker is resolved for ravend and raven-cli in a clean wallet-disabled build. The wallet-enabled binaries also build. Both raven-tx attempts failed with unresolved asset and server-library symbols (and wallet symbols in the wallet-enabled lane); the baseline control is needed to establish whether this is independent of the prototype. Do not include a speculative raw utility fix in this change.

Walletless RPC smoke stopped immediately because raven-cli could not find the authentication cookie before the daemon had initialized it. The test did not establish runtime success or a node failure. The follow-up waits explicitly for cookie readiness before RPC and retains the three-block walletless mining check.

The wallet-enabled suite's wallet_backup.py test reported successful restoration and completion, but the runner marked it failed due to Python SyntaxWarning stderr during the first import of test_framework/util.py. rpc_addressindex.py failed at line 286, sendrawtransaction, with code -26 min relay fee not met. The cause of the latter is not established; both issues must be compared with an unmodified master control before regression conclusions. All other 93 basic scripts passed, including asset, restricted asset, reward and shutdown coverage.

Follow-up run: https://github.com/kcpunk666/Ravencoin/actions/runs/53095827773, workflow `abaaff2a666162718f5d6a79aa3b3e54c94d4603`. Same v3 source prototype, with an exact clean wallet-enabled master control. Both wallet-enabled lanes warm Python modules before the original suite and repeat rpc_addressindex five times; the raw utility build remains separately recorded. No upstream changes. Linux regtest only.

## Clean-master control and repeated testing

Run: https://github.com/kcpunk666/Ravencoin/actions/runs/53095827773

| Check | Clean master, wallet enabled | v3, wallet enabled | v3, wallet disabled |
|---|---:|---:|---:|
| ravend and raven-cli build | pass | pass | pass |
| Native unit suite | 326/326 | 326/326 | 313/313 |
| Basic functional suite | 95/95 | 95/95 | n/a |
| Address-index repetitions | 5/5 | 5/5 | n/a |
| Walletless regtest RPC and mining | n/a | n/a | pass |
| Separate raven-tx link | fail | fail | fail |
| Source integrity and artifact upload | pass | pass | pass |

The walletless smoke verified cookie readiness, startup, getblockchaininfo at height zero, getnetworkinfo, getwalletinfo method-not-found (-32601), three blocks mined via generatetoaddress, height three, and absence of wallet.dat. No prior functional failure reproduced in the warmed comparison; this does not prove either previous failure was impossible or establish the precise cause of the intermittent fee rejection. The standalone raven-tx linker failure also occurs on unmodified master. It remains a separate issue, so the run is not evidence of an entirely green build of every target.

## Source-only candidate and final verification

The candidate was committed to fix/wallet-disabled-build as 105805e6d92a0eccc0504a4b2372581d78d5e00e, directly atop master 6d48ae0175b10283248146ae3080e2ba70966739. The source-only commit changes 13 files and excludes investigation workflows and scripts. Final verification runs independently on the exact commit in both wallet modes: https://github.com/kcpunk666/Ravencoin/actions/runs/53102068028 (workflow ddd0433a31c5091225b2e7663cf0b7393fe35ca9). Both lanes have already confirmed byte-for-byte equivalence with the tested prototype; builds and regression tests are still running at report time.

Scope: Linux Ubuntu 22.04, isolated regtest, no real wallets or public-network testing. GUI, Windows, macOS and other toolchains remain unvalidated. Evidence artifacts have 30-day retention. No existing PRs or master changed.

## Exact committed source: final results

Final run 53102068028 completed. Both daemon/CLI builds, exact prototype equivalence and final tracked-source checks passed. Walletless: 313 native cases passed and all startup/RPC/mining smoke checks passed, with no Berkeley DB C++ header in system or depends prefix. Wallet-enabled: 326 native cases passed, all basic functional tests passed, and all five additional address-index repetitions passed. Artifacts uploaded for both lanes.

Both jobs are marked failed solely because the separately attempted raven-tx link still fails; the clean master control in 53095827773 reproduces the same class of unresolved symbols. Issue #1187's missing-header blocker is addressed for ravend and raven-cli, not a claim that an unrestricted make of every binary succeeds. No upstream merge, Windows/macOS/GUI validation, or mainnet testing.
