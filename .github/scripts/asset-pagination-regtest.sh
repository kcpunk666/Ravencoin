#!/usr/bin/env bash
# Run all specified tests on distinct temporary loopback-only regtest chains.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
mkdir -p ci-evidence
export RAVEN_TEST_BIN="$PWD/src/ravend"
export RAVENCLI="$PWD/src/raven-cli"
wrapper="$RUNNER_TEMP/ravend-regtest"
cat > "$wrapper" <<'WRAP'
#!/bin/sh
exec "${RAVEN_TEST_BIN:?Select the tested daemon}" -regtest -bind=127.0.0.1 -rpcbind=127.0.0.1 -dnsseed=0 -connect=0 -upnp=0 "$@"
WRAP
chmod +x "$wrapper"
export RAVEND="$wrapper"
export PYTHONPATH="$PWD/test/functional"
tests=(
  test/functional/feature_assets.py
  test/functional/feature_asset_index_pagination.py
  .github/scripts/asset-pagination-restart.py
  test/functional/feature_assets_reorg.py
  test/functional/feature_assets_mempool.py
  test/functional/feature_restricted_assets.py
  test/functional/feature_raw_restricted_assets.py
  test/functional/feature_messaging.py
  test/functional/feature_listmyassets.py
  test/functional/feature_rawassettransactions.py
  test/functional/feature_unique_assets.py
  test/functional/rpc_assettransfer.py
  test/functional/rpc_addressindex.py
)
fail=0
printf 'test\texit_code\n' > ci-evidence/results.tsv
for test in "${tests[@]}"; do
  name="$(basename "$test" .py)"
  dir="$(mktemp -d "$RUNNER_TEMP/raven-$name-XXXXXX")"
  rmdir "$dir"
  rc=0
  python3 "$test" --srcdir="$PWD/src" --tmpdir="$dir" 2>&1 | tee "ci-evidence/$name.log" || rc="${PIPESTATUS[0]}"
  printf '%s\t%s\n' "$name" "$rc" | tee -a ci-evidence/results.tsv
  if [[ "$rc" != 0 ]]; then fail=1; fi
done
cat ci-evidence/results.tsv
grep -F 'Positive/total/empty checks passed: 416' ci-evidence/feature_asset_index_pagination.log
grep -F 'Negative-offset failures: 0' ci-evidence/feature_asset_index_pagination.log
exit "$fail"
