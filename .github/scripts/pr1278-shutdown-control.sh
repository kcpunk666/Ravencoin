#!/usr/bin/env bash
set -euo pipefail
export RAVEND="$PWD/src/ravend" RAVENCLI="$PWD/src/raven-cli"
original=test/functional/feature_shutdown.py
reference="$RUNNER_TEMP/pr1278-shutdown-original.py"
probe="$GITHUB_WORKSPACE/harness/.github/scripts/pr1278-shutdown-probe.py"
cp "$original" "$reference"
trap 'cp "$reference" "$original"' EXIT
mkdir -p "$RUNNER_TEMP/pr1278-shutdown-diagnostic"
printf 'variant\tround\texit_code\n' > "$EVIDENCE/shutdown-control.tsv"
failed=0
for variant in delayed immediate; do
  if [[ "$variant" == delayed ]]; then
    cat "$probe" > "$original"
  else
    sed 's/\.stop(1000)/.stop()/' "$probe" > "$original"
  fi
  for i in 1 2 3; do
    rc=0
    timeout 5m python3 test/functional/test_runner.py --jobs=1 --quiet --combinedlogslen=100 --tmpdirprefix="$RUNNER_TEMP/pr1278-shutdown-diagnostic" feature_shutdown.py 2>&1 | tee "$EVIDENCE/shutdown-$variant-$i.log" || rc="${PIPESTATUS[0]}"
    printf '%s\t%s\t%s\n' "$variant" "$i" "$rc" | tee -a "$EVIDENCE/shutdown-control.tsv"
    if [[ "$rc" != 0 ]]; then failed=1; fi
  done
done
exit "$failed"
