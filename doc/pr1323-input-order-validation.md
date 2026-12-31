# Independent validation of RavenProject/Ravencoin PR #1323

[PR #1323](https://github.com/RavenProject/Ravencoin/pull/1323) proposes shuffling wallet transaction inputs before final signing. Exact develop base 22549129888d02e0e08fcdb9f96f3c699167e774 and exact PR head 02f9e73d58fdbc66491b7c97ddbd995ed692b5cd (Tabakkui/Ravencoin).

[Run 53007449206](https://github.com/kcpunk666/Ravencoin/actions/runs/53007449206).

- Develop native daemon/CLI and hash helper built successfully; source integrity passed.
- Author's wallet_create_tx.py failed on develop exactly at the new input-order assertion: wallet input order remained deterministic across all transactions.
- Exact PR head failed compilation: wallet/wallet.cpp:3759:65: error: nSequence was not declared in this scope. Its declaration is inside the inner fee calculation block, but the final input rebuilding uses it outside the block. Candidate functional tests did not run.
- Independent mixed-input probe bf043102d702dc39468c24c54e76dbd92282c93d failed on develop at setup, with 75/100 expected asset units present. The test mined immediately after a different peer broadcast each receipt, without waiting for relay; this is a fixture defect/suspected timing issue, not established wallet or signing failure. Mixed signing was not reached.

[Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/53007449206/job/164128581390), [artifact 18347706926](https://github.com/kcpunk666/Ravencoin/actions/runs/53007449206/artifacts/18347706926).
[PR head job](https://github.com/kcpunk666/Ravencoin/actions/runs/53007449206/job/164128581748), [artifact 18347179362](https://github.com/kcpunk666/Ravencoin/actions/runs/53007449206/artifacts/18347179362).

## Candidate correction and rerun

Separate fork branch fix/pr1323-input-sequence-scope at d6479af91dd86ad408947ffe7cb5818304fd1db5, directly atop the original PR head; one source file, one added line and two removed lines. Move the unchanged sequence constant to the outer scope shared by fee sizing and final signing. No change to value or shuffle mechanism.

Corrected independent test 2b4614dc36b7b7cdec939f72271c2be986f39215 synchronizes mempools before mining each receipt, verifies the exact receipt appears in a mined block and is confirmed, then checks the accumulated asset amount. The corrected probe is to run on both develop and the scope-fix candidate; the author's test is unchanged. [Run 53009842040](https://github.com/kcpunk666/Ravencoin/actions/runs/53009842040): both develop and corrected candidate native daemon/CLI and hash helper built; exact source integrity passed. Author's unmodified wallet_create_tx.py failed at deterministic ordering on develop and passed in full on corrected candidate (including fee-policy tests). Both independent probes confirmed all four asset receipts, but stopped at an incorrect test assertion expecting an empty asset-list result on the source wallet. The API correctly returned its retained owner token, {MIXEDSIGNPROBE!: 1}; no mixed-input signing was reached. No candidate full suite was run because the focused step failed.
 
- [Develop job](https://github.com/kcpunk666/Ravencoin/actions/runs/53009842040/job/164136612645), [artifact 18348377074](https://github.com/kcpunk666/Ravencoin/actions/runs/53009842040/artifacts/18348377074).
- [Corrected candidate job](https://github.com/kcpunk666/Ravencoin/actions/runs/53009842040/job/164136613011), [artifact 18347878202](https://github.com/kcpunk666/Ravencoin/actions/runs/53009842040/artifacts/18347878202).

Probe 9db09ab01d122331ae9c24a4bb44259e4ce6d39e fixes the owner-token expectation and adds an explicit sequence-value check. No further candidate source modifications. Rerun pending.

Ubuntu 22.04, pinned dependency harness 73069cb1bf075fb04322edba451c9805ce420baa, Python 3.11, isolated regtest only; no mainnet wallet or funds. No Windows, GUI, macOS, or comprehensive privacy claim. The original PR is not modified or commented on.
