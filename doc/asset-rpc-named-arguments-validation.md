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
