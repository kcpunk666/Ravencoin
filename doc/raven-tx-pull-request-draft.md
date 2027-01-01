# build: restore optional raven-tx utility linkage

## Summary

Restore compilation of the optional `raven-tx` utility when configured with `--with-tx`. Clean master reproduces unresolved asset/server/wallet symbols at link time. The existing historical utility test runner explicitly exits early because the utility did not compile.

The standalone asset decoder and supplied-prevout cache use implementations in server/wallet archives. The target-only build recipe reuses the daemon dependency list with repeated archives and sets `raven_tx_LIBTOOLFLAGS = --preserve-dup-deps` so libtool does not discard the repeated archives needed for cyclic references. No daemon, wallet, consensus, RPC or serialization implementation is changed, and the default `--with-tx=no` remains unchanged.

## Evidence

- [Clean master reproduction](https://github.com/kcpunk666/Ravencoin/actions/runs/53108341884): explicit --with-tx, daemon/CLI build, utility link fails. [Initial archive probe](https://github.com/kcpunk666/Ravencoin/actions/runs/53109684016) showed libtool deduplicating/reordering archives and moving GNU linker group markers outside the archives. [Corrected probe](https://github.com/kcpunk666/Ravencoin/actions/runs/53161219245) linked successfully with duplicate preservation.
- [Clean standalone matrix](https://github.com/kcpunk666/Ravencoin/actions/runs/53170855810): utility-only builds and make all passed with wallet enabled on master and wallet-disabled stacked on pending #1344, no preceding daemon or CLI build. Walletless lane confirmed no Berkeley DB C++ header and disabled wallet.
- [Exact proposed commit](https://github.com/kcpunk666/Ravencoin/actions/runs/53204646954) `f19251c080ee5705c37f16b1fdfea133a9837241`, based on master `6d48ae0175b10283248146ae3080e2ba70966739`, verified byte-for-byte against the tested recipe.

| Final check | Clean master control | Candidate |
|---|---|---|
| ravend / raven-cli | Pass | Pass |
| Native unit suite | 326/326 | 326/326 |
| Basic functional suite | 95/95 | 95/95 |
| Reorg repetitions | 5/5 | 5/5 |
| Shutdown repetitions | 5/5 | 5/5 |
| raven-tx normal build | Known broken; not attempted in final control | Pass |
| Independent raw serialization, txid, JSON, round trip | N/A | Pass |
| Independent OpenSSL signature verification (synthetic test key and fake prevout) | N/A | Pass |
| Synthetic transfer asset decoding and round trip | N/A | Pass |
| Malformed hex rejection | N/A | Pass |
| Original historical fixtures (direct diagnostic execution) | N/A | 38/61 |
| Independently migrated historical fixtures (temporary copies) | N/A | 61/61 |

Clean-master control: [53201242445](https://github.com/kcpunk666/Ravencoin/actions/runs/53201242445). The candidate lane in that run stopped before compilation because shallow checkout omitted its parent; corrected checkout and exact-source check passed in the final run.

## Limitations, earlier failures, and scope

- Original fixtures are unchanged and the disabled default historical runner remains unchanged. Controlled migration in disposable copies changed 14 input address arguments and 22 expected JSON address strings using checksum-verified version-byte mapping (Bitcoin 0/5 to Ravencoin 60/122) with identical hash payloads and unchanged raw hex fixtures. All 61 cases passed after this migration in the [extended matrix](https://github.com/kcpunk666/Ravencoin/actions/runs/53184420762) and final candidate. No expected results were generated from the binary. Permanently updating fixtures and re-enabling the runner conditionally is a possible follow-up, not part of this one-file build fix.
- An earlier smoke stopped before invoking the binary because Python lacked RIPEMD-160; corrected smoke uses a known hash for the synthetic public key and verifies the signature independently.
- Earlier extended full-node suite passed 93/95: reorg test failed at startup due to a port bind conflict; shutdown test printed success but emitted a background RPC-thread exception. Neither recurred in the final master and candidate runs, including ten focused repetitions each. Intermittency is not proven eliminated.
- The utility now pulls in substantial server/wallet implementations: the experimental wallet-enabled binary was about 31.58 MB versus ravend 31.64 MB in the same debug-free Linux configuration. Dependency separation is a potential longer-term improvement; this is a narrow build-recipe repair, not a claim that the utility has a minimal or audited dependency footprint.
- Tested on Ubuntu 22.04 with pinned legacy depends and isolated regtest/synthetic offline inputs only. No real keys, production wallets, public-network, GUI, Windows or macOS tests. Walletless utility validation relies on #1344, not independently on unmodified master.

[Detailed investigation report](https://github.com/kcpunk666/Ravencoin/blob/64f8d5ad830f92838ff73c9dcb78a2ac28fb52e7/doc/raven-tx-link-investigation.md). Logs and diagnostic artifacts (30-day retention) are linked above.
