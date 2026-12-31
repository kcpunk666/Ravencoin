# Snapshot purge RPC validation

Baseline: RavenProject/Ravencoin@6d48ae0175b10283248146ae3080e2ba70966739
Fix-only candidate: kcpunk666/Ravencoin@87f9f1dfe984a962fdef74bc164cd1dc7f92a9a6
Probe: ecfc5844d2d2ae2a4df77542bb78eec438b460f2
Integrated regression candidate: 88bf4d9832c3f7e80a7380cf293d41235590d428

## A/B results

[Actions run 52925766106](https://github.com/kcpunk666/Ravencoin/actions/runs/52925766106)

| Case | Baseline | Fix-only candidate |
| --- | --- | --- |
| Missing/excess arguments rejected without mutation | Fail | Pass |
| Raw positional RPC | Fail | Pass |
| Raw named RPC | Fail | Pass |
| CLI positional RPC | Fail | Pass |
| CLI named RPC | Fail | Pass |
| Expected snapshots persist after restart | Pass (unchanged snapshots) | Pass (purged snapshots remain absent; control retained) |
| Existing feature_rewards | Pass | Pass |
| Existing feature_assets | Pass | Pass |

Baseline valid calls failed with RPC -1, JSON value is not an integer as expected. Excess argument handling gave the integer error instead of usage. The candidate reads the second parameter and requires exactly two parameters. Both builds and source integrity checks passed. The baseline job intentionally reports failure because the regression reproduced.

[Baseline job](https://github.com/kcpunk666/Ravencoin/actions/runs/52925766106/job/163856392431), [candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/52925766106/job/163856392701).
Artifact IDs: baseline 18313339791, candidate 18312609386 (30-day retention).

Native wallet-enabled daemon and CLI, Ubuntu 22.04, Python 3.11, pinned dependency harness 73069cb1bf075fb04322edba451c9805ce420baa. Isolated clean regtest wallet only; no mainnet, Windows, macOS, GUI, or production wallet testing. No assertion about larger workloads or other snapshot RPCs. No intermittent failures observed in this single A/B run; it is not a stress test.

## Final integrated validation

[Run 52983566352](https://github.com/kcpunk666/Ravencoin/actions/runs/52983566352), [job 164048397602](https://github.com/kcpunk666/Ravencoin/actions/runs/52983566352/job/164048397602), [artifact 18337119455](https://github.com/kcpunk666/Ravencoin/actions/runs/52983566352/artifacts/18337119455) (30-day retention).

- Exact integrated candidate 88bf4d9832c3f7e80a7380cf293d41235590d428: native wallet-enabled daemon and CLI build, functional hashing helper, executable regression, and post-test source integrity all passed.
- Direct snapshot regression: 6/6 passed.
- Basic functional suite, jobs=1: 96 passed, 0 failed, 0 skipped; 830 seconds wall-clock runtime reported by test runner, 809 seconds accumulated test time. Includes rpc_snapshot_purge, feature_rewards and feature_assets.
- Pre-existing Python 3.11 SyntaxWarnings in test_framework/util.py (literal identity comparison) appeared on the standalone run; no warnings were suppressed. GitHub runner also reported Node.js action deprecation warnings.
- No intermittent failures observed in this validation; not repeated stress testing. Linux regtest only, as above. No extended suite or full C++ unit suite claimed.
- Upstream master still matched the baseline at final comparison; candidate two commits ahead, zero behind, exactly three changed files.

