# Independent validation of RavenProject/Ravencoin PR #1322

## Scope

- Original upstream PR: https://github.com/RavenProject/Ravencoin/pull/1322
- Unmodified upstream develop: `22549129888d02e0e08fcdb9f96f3c699167e774`
- Original PR head: `c4ba767ed4d9be1686610e2f21930791827a0ab6`
- PR plus isolated one-line iterator correction: `8bc9aa9841b32478f76e06d2a32be830a286f666`
- Diagnostic source: `47f3b35ae91216496327eab35193e7c5053d27d7`
- Ubuntu 22.04, GCC 11, native wallet-enabled daemon/CLI and pinned depends build. Fresh single-node regtest with address/asset indexes.
- Original run: https://github.com/kcpunk666/Ravencoin/actions/runs/52878339953
- Successful comparison: https://github.com/kcpunk666/Ravencoin/actions/runs/52880221001

## Initial attempt

The original PR head failed compilation in `src/rpc/misc.cpp:1144–1145`: the result loop declares a map iterator with `pair<CAmount, CAmount>` while the updated map holds `pair<uint64_t, CAmount>`. The isolated correction is `auto it = balances.cbegin();` (one line). Tylerlhess independently reported the same correction in the PR discussion and tested it in their downstream fork; our full-node test supplies separate evidence on the actual PR base.

Our first diagnostic also incorrectly used an amount rejected by the fixed-point RPC parser (10,000,000,000). This was a test-fixture issue, not a regression. The revised diagnostic uses 9,000,000,001 units and derives the signed/unsigned thresholds from the resulting raw amount.

## Full-node results

| Check | Upstream develop | PR head + iterator correction |
|---|---|---|
| Wallet-enabled daemon/CLI and hashing helper | PASS | PASS |
| RPC Boost unit suite | 10/10 PASS | 11/11 PASS (including PR overflow helper test) |
| Independent overflow regtest | PASS (reproduced defect) | PASS (validated correction) |
| `rpc_addressindex` | PASS | PASS |
| `rpc_assettransfer` | PASS | PASS |
| `feature_assets` | PASS | PASS |
| `feature_assets_reorg` | PASS | PASS |
| Exact source unchanged during test | PASS | PASS |

### Boundary evidence (integer values returned by RPC, in raw base units)

- At receipt 11 expected `9900000001100000000`; upstream returned `-8546744072609551616`, while the corrected candidate returned the exact positive integer.
- At receipt 20 the corrected candidate returned `18000000002000000000`, including when the asset balance was zero after spending away.
- At receipt 21 the expected cumulative total `18900000002100000000` exceeds uint64 maximum. The candidate correctly returned RPC error -1, "Address received amount exceeds uint64 range".
- Invalidating the last block restored the receipt-20 total; reconsidering it restored the overflow error.
- Ordinary 5-RVN address query matched both RVN-only and expanded RPC modes on both builds.

The independent probe was copied into the target test tree at runtime and removed on exit. Only logs were uploaded; no wallet files or regtest datadirs. Evidence artifacts (30-day retention) in the successful run: upstream `18295541719`, corrected candidate `18295490582`.

## Limitations

Only Linux x86-64 and one pinned upstream base were tested. The focused RPC suite and four functional regression scripts are not the entire project test suite; Windows, macOS and production/mainnet behavior were not tested. Actual signed-range crossing in the RVN-only path was not exercised; the large history was created with a disposable test asset through normal RPC calls. No upstream changes or PR comments have been made by this validation report.

## Recommendation

Apply the one-line iterator correction to PR #1322 (or the equivalent already suggested in discussion), and consider incorporating the independent regtest diagnostic. The original PR remains unbuildable at its tested head; the corrected candidate passed every selected test.
