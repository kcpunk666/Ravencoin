# Named asset RPC validation

## Scope

The production correction is isolated in `fix/asset-rpc-named-arguments`. The conversion table in `src/rpc/client.cpp` used `totalonly` instead of `onlytotal` for both asset-index list commands and `new_unit` instead of `new_units` for both reissue commands. The `reissuerestrictedasset` server registration in `src/rpc/assets.cpp` ordered `to_address` after `change_verifier` and `new_verifier`, unlike the actual implementation and help. No positional argument indices, asset validation rules, or consensus rules changed.

## First controlled comparison

[Run 52914052328](https://github.com/kcpunk666/Ravencoin/actions/runs/52914052328), pinned master `6d48ae0175b10283248146ae3080e2ba70966739` vs production-only candidate `fbd5b55c1cfe1dd108e1469040524e2fbce6773e`. Ubuntu 22.04 x86-64, Python 3.11, wallet-enabled native daemon and CLI; fresh disposable regtest wallet, asset index active, 432 generated blocks. Both builds and tracked source integrity checks passed.

| Case category | Master | Candidate |
|---|---:|---:|
| Named CLI onlytotal true/false for listaddressesbyasset and listassetbalancesbyaddress | 0/4 | 4/4 |
| Root reissue named CLI new_units | 0/1 | 1/1 |
| Restricted reissue named JSON-RPC and CLI, required-only and complete optional fields through reissuable | 0/4 | 4/4 |
| Root raw named and positional CLI controls; restricted positional JSON-RPC and CLI controls | 4/4 | 4/4 |
| **Focused cases** | **4/13** | **13/13** |
| Existing functional scripts (feature_assets, feature_restricted_assets, feature_listmyassets, rpc_assettransfer) | 4/4 | 4/4 |

All nine failures returned RPC code -1 (wrong JSON boolean, integer, or string type). The checks compare actual index count/map values, confirm successful reissues, check supply (100 to 105 units), precision (2 where requested), and restricted verifier string. Rejected reissues were checked for unchanged supply and mempool. The control lane intentionally remains red; no production data or wallets used. The tests cover complete optional fields through reissuable, not every named parameter combination or omitted interior optional field.

Evidence: [master logs artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/52914052328/artifacts/18309680945), [candidate logs artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/52914052328/artifacts/18309221106). Logs only; no wallets or datadirs.

## Permanent regression coverage

The same focused diagnostic was promoted into an executable `test/functional/rpc_asset_named_arguments.py` and registered with the basic test runner at `bcbac56dbcfa1fc0723ba532aa9682956748d4d3`. The script retains all 13 cases; only header/class name/unused import changed versus the validated probe. A final run checks the exact new candidate including standard test-runner integration and broader basic functional suite. No Windows or macOS validation claimed.

## Final candidate integration

[Run 52917764005](https://github.com/kcpunk666/Ravencoin/actions/runs/52917764005), exact candidate `bcbac56dbcfa1fc0723ba532aa9682956748d4d3`. Native wallet-enabled build, functional hashing helper, executable test check, and tracked source integrity checks succeeded. The complete serial basic functional suite passed **96/96** including the newly registered named argument test (794 s accumulated).

The separate first invocation of the new test returned 13/13 successful case results and the framework printed “Tests successful”, but the runner marked it failed because stderr contained two Python 3.11 SyntaxWarnings from existing `test_framework/util.py` lines 376 and 385 (`is -1`). The upstream pinned source contains those same lines, and the existing runner accepts an exit-zero test only if stderr is empty. The full suite subsequently ran the new test successfully with no runner failure. The overall workflow is therefore red; no RPC assertion failed in either invocation. The pre-existing test-framework warning behavior is not changed by this PR, and was not suppressed or rerun to conceal it.

[Final candidate evidence artifact](https://github.com/kcpunk666/Ravencoin/actions/runs/52917764005/artifacts/18311008121). Linux-only; no extended functional suite, Windows, or macOS validation claimed.
