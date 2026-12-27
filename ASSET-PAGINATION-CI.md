# Ravencoin asset pagination validation workspace

- Fork: kcpunk666/Ravencoin
- Clean contribution branch: fix/asset-negative-pagination (three files)
- CI-only branch: ci/asset-negative-pagination
- Base: upstream develop 22549129888d02e0e08fcdb9f96f3c699167e774
- PR #1295 review: https://github.com/RavenProject/Ravencoin/pull/1295#issuecomment-8010919429

CI starts on a push to the CI branch. The two shell scripts build pinned dependencies,
compile the wallet-enabled daemon/CLI, run 13 selected regtest scripts, compile/run
the C++ unit-test binary, and retain text logs (not wallets, chain data or secrets).
A cache preserves downloaded dependency archives and built dependency packages.
The pipeline only uses a standard hosted Linux runner; no mainnet or credentials.
The dependency copy carries compiler compatibility adjustments, never part of the
proposed upstream change. Do not merge the CI branch upstream. Update the clean
branch separately and then integrate those code changes onto the CI branch.
Review the run results and limitations before publishing the upstream PR.
Prior local evidence: base 416 positive checks and 44 negative failures;
standalone vendored-LevelDB harness 188/188; combined PR + fix 460/460 and restart.
The CI run must independently verify the standalone full-node result.
