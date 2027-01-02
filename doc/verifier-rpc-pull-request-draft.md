# rpc: reject unsupported restricted verifier lengths before wallet mutation

## Summary

Addresses the RPC-side usability and wallet-state consequences of [#1235](https://github.com/RavenProject/Ravencoin/issues/1235). The existing verifier validation RPC accepts expressions of 75–80 stripped bytes, but normal restricted asset issuance and reissuance fail when the serialized string crosses the current script push boundary. Rejected issuance calls in disposable regtest wallets also added unwanted transaction records.

This standalone change checks the currently usable length (74 bytes after whitespace and qualifier markers are removed) before RPC transaction construction, returns a precise invalid-parameter error, updates help text, and preserves reissuance when the caller is not changing the verifier. It covers `issuerestrictedasset`, `reissuerestrictedasset`, and `isvalidverifierstring`. The shared parser, on-chain validation, consensus rules, existing assets, GUI and raw transaction creation are unchanged. This is not an expansion of the verifier length or a complete protocol-level resolution of #1235.

Exact candidate: `cb8ff3ffb8809bb9e72803a433660002d3e18a9a`, two files (RPC source and existing restricted assets functional test), directly based on master `6d48ae0175b10283248146ae3080e2ba70966739`. Permanent regression tests assert the precise error, unchanged wallet transaction count/balance/keypool/mempool on rejection, valid boundary issuance/reissue, peer asset data and omitted/disabled verifier changes.

## Validation

- [Clean master/develop baseline](https://github.com/kcpunk666/Ravencoin/actions/runs/53214636556): lengths 4 and 72–74 validated and confirmed on two peers; 75–80 accepted by the validator but rejected by issuance; 81 rejected by the validator.
- [Reissue and wallet-state baseline](https://github.com/kcpunk666/Ravencoin/actions/runs/53216573717): same boundary for reissuance. All 12 rejected issuance attempts at 75–80 (six per lane) increased wallet txcount by one, with unchanged immediate measured balances and mempool. Rejection did not demonstrate loss of funds. No-change controls passed.
- [Exact candidate targeted run](https://github.com/kcpunk666/Ravencoin/actions/runs/53219169505): 11/11 boundaries, 14/14 wallet/mempool equality checks, both no-change controls, all three focused scripts, exact source integrity passed.
- [Full regression comparison](https://github.com/kcpunk666/Ravencoin/actions/runs/53226499368):

| Test | Clean master | Exact candidate |
|---|---:|---:|
| Native unit tests | 326/326 | 326/326 |
| Basic functional scripts | 95/95 | 95/95 |
| Restricted asset repeats | 5/5 | 5/5 |
| Reorg repeats | 5/5 | 5/5 |
| Strict shutdown repeats | 5/5 | 4/5 |

## Important: standalone shutdown intermittency

The full candidate CI job is **not green**: the final shutdown repeat exited 0 and printed success but a background longpoll thread emitted RemoteDisconnected followed by ConnectionRefusedError. Both baseline and candidate subsequently reproduced the same exception.

| Strict shutdown diagnostic | Master | Candidate |
|---|---:|---:|
| [Independent 50 per lane](https://github.com/kcpunk666/Ravencoin/actions/runs/53229923114) | 48/50 | 35/50 |
| [80 same-runner paired trials per lane](https://github.com/kcpunk666/Ravencoin/actions/runs/53231528686) | 62/80 | 53/80 |

All nonpasses in these diagnostics were the same background RPC exception, no other failure classes. The candidate excess persists and has not been causally explained; do not interpret these results as an equivalence demonstration.

To investigate the existing shutdown issue, [diagnostic CI with pending #1333](https://github.com/kcpunk666/Ravencoin/actions/runs/53241199966) compared exact #1333 alone (`53af3a16e441ea186efe20f276aff12878bde07d`) with the same patch applied byte-for-byte to this verifier candidate in disposable CI checkouts only. Two counterbalanced hosts, strengthened shutdown test with full longpoll and stop reply assertions:

| Strict shutdown test | #1333 alone | #1333 + verifier |
|---|---:|---:|
| Immediate | 40/40 | 40/40 |
| Delayed (1000 ms) | 40/40 | 40/40 |
| Total | 80/80 | 80/80 |

Both composed builds also passed all verifier boundary and no-change checks. This supports the existing shutdown fix addressing the observed failure mode, not a proof the standalone verifier branch has no effect on incidence. The composed diagnostic is not the proposed PR tree and is not a full combined suite. Neither #1333 nor master was modified. The standalone failure is disclosed for maintainer review. If #1333 is merged first, revalidate against the merged upstream before marking ready.

## Scope and limits

Linux Ubuntu 22.04, pinned legacy dependencies, Python 3.11, wallet-enabled isolated regtest; no Windows/macOS, GUI, mainnet, production wallets, historical replay, or wallet-disabled validation. Pre-existing Python SyntaxWarnings visible. The lower effective RPC limit is intentional; expanding the shared serialization/consensus behavior requires separate compatibility analysis. No claim of all-green standalone stress testing.

[Detailed investigation and retained evidence](https://github.com/kcpunk666/Ravencoin/blob/f7c05c86ba5bac352ef095a69303dd32c2e0aef1/doc/verifier-serialization-baseline.md). CI artifacts have 30-day retention. Development and testing were AI-assisted.
