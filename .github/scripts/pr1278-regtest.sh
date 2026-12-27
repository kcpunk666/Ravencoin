#!/usr/bin/env bash
set -euo pipefail
test "$(git rev-parse HEAD)" = "$TARGET_SHA"
export RAVEND="$PWD/src/ravend" RAVENCLI="$PWD/src/raven-cli"
# Tests initialize isolated temporary regtest directories through the upstream framework.
tests=(
 feature_scriptcheck_shutdown.py
 feature_assets.py feature_assets_reorg.py feature_assets_mempool.py
 feature_restricted_assets.py feature_raw_restricted_assets.py feature_messaging.py
 feature_listmyassets.py feature_rawassettransactions.py feature_unique_assets.py
 rpc_assettransfer.py rpc_addressindex.py rpc_rawtransaction.py rpc_txindex.py
 rpc_spentindex.py rpc_timestampindex.py rpc_blockchain.py rpc_invalidateblock.py
 wallet_basic.py wallet_listtransactions.py wallet_listsinceblock.py wallet_listreceivedby.py
 wallet_reorgsrestore.py wallet_multiwallet.py wallet_import_rescan.py wallet_backup.py
 mempool_reorg.py mempool_persist.py feature_reindex.py feature_rewards.py
)
printf 'test\texit_code\n' > "$EVIDENCE/results.tsv"
fail=0
for name in "${tests[@]}"; do
  file="test/functional/$name"
  dir="$(mktemp -d "$RUNNER_TEMP/pr1278-${name%.py}-XXXXXX")"
  rmdir "$dir"
  rc=0
  if [[ ! -f "$file" ]]; then
    printf 'Test script absent from this revision: %s\n' "$name" | tee "$EVIDENCE/${name%.py}.log"
    rc=77
  else
    timeout 8m python3 "$file" --srcdir="$PWD/src" --tmpdir="$dir" 2>&1 | tee "$EVIDENCE/${name%.py}.log" || rc="${PIPESTATUS[0]}"
  fi
  printf '%s\t%s\n' "$name" "$rc" | tee -a "$EVIDENCE/results.tsv"
  if [[ "$rc" != 0 ]]; then fail=1; fi
done
cat "$EVIDENCE/results.tsv"
exit "$fail"
