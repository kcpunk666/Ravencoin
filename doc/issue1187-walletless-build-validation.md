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
