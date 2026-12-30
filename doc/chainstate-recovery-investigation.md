# Chainstate-only asset recovery investigation

Status: experimental candidate; not submitted upstream.

## Revisions and reproduction

- Baseline: `6d48ae0175b10283248146ae3080e2ba70966739`
- Candidate: `d353643150df90b208ec5b6d7c5e88df0140f7c6` (`fix/chainstate-asset-rebuild`)
- Reproduction: isolated regtest nodes, generated wallets, no production chain or wallet.
- Platform: Ubuntu 22.04, pinned dependency build.

On the baseline, full reindex and initial/catch-up synchronization worked with asset activity. Chainstate-only reindex failed to replay an already-issued asset (the validation log reported the asset name had already been used; code 16). The candidate's startup changes rebuild the chain-derived ordinary and restricted asset databases with the UTXO database after compatibility checks. It also rejects chainstate-only recovery when historical block files have been pruned.

## Observed validation

- [Initial reproduction](https://github.com/kcpunk666/Ravencoin/actions/runs/52780263657)
- [Expanded baseline/candidate A/B](https://github.com/kcpunk666/Ravencoin/actions/runs/52786801249): both builds, upstream reindex and restricted asset tests, and full reindex passed. Baseline chainstate-only recovery timed out after 120 seconds; candidate passed in 0.881450 seconds on its 600-block chain. Candidate UTXO hash, tip, ordinary and restricted asset metadata, index balances, verifier, tag state and wallet balance matched after replay and another restart.
- [Extended checks, first attempt](https://github.com/kcpunk666/Ravencoin/actions/runs/52797301012): no-asset-index recovery and preservation of state after a rejected transaction-index change passed. Interrupted-replay probe failed before attempting replay due to a nonexistent test-framework node property.
- [Corrected interruption and actual pruning](https://github.com/kcpunk666/Ravencoin/actions/runs/52803283164): controlled stop at block 480 exited 0, ordinary restart completed to height 600, and all snapshots matched including after another restart (1.423709 seconds for the recovery sequence). Actual manual pruning removed the first block file, lowest stored height 581, tip 1100. Chainstate-only reindex was rejected with the intended diagnostic, ordinary restart preserved UTXO and asset/wallet snapshots, and the old issuance block remained unavailable.
- [Broader A/B regression](https://github.com/kcpunk666/Ravencoin/actions/runs/52829922870): completed successfully: all 16 unchanged upstream functional scripts passed on both exact revisions (32 successful executions), including asset issuance/reorg/mempool/raw transactions, restricted/unique assets, asset wallet listing/transfer, tx/address/spent/timestamp indexes, wallet reorg restoration, invalidation, block import and reindex. Both source verification steps passed.

- [Abrupt interruption characterization](https://github.com/kcpunk666/Ravencoin/actions/runs/52835824543): queued. The candidate is first built unchanged, then a temporary CI-only regtest fault hook is introduced, the instrumented binary is rebuilt and distinguished by hash, and an abrupt process exit is injected after the derived state reset. The probe classifies the next ordinary startup and checks explicit recovery against the independent node. A successful characterization job does not imply safe ordinary restart. No instrumented source is committed to the candidate.

All timings are local synthetic regtest observations, not network or mainnet performance measurements.

## Remaining safety questions

The controlled shutdown test is not a crash test. Source review shows the candidate clears the asset and restricted databases before constructing the wiped coins database. A process or power failure between those operations may leave inconsistent on-disk state if the next startup has no rebuild flag. This is a code-review concern, not an observed corruption result. Existing validation also flushes coin and asset databases separately. Before claiming interruption safety, investigate a durable recovery marker or another mechanism ensuring a partially started rebuild cannot silently be treated as a normal startup. Keep any experimental changes isolated and distinguish upstream behavior from candidate-specific behavior. Windows and macOS are not validated, and the broader regression is not the entire functional suite.

Do not modify upstream master or the existing upstream PRs. Do not submit a new PR as fully validated while the abrupt-interruption investigation is outstanding.
