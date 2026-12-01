#!/usr/bin/env bash
# Build every example and both page libraries, strictly (a copy note fails); print only problems. Exit 1 on any failure.
cd "$(dirname "$0")/.." || exit 1
set -o pipefail   # a failed build fails the run, even through the filter that hides uv's notices
status=0
for d in examples/*/; do
  n=$(basename "$d"); [ "$n" = broken ] && continue
  out=$(uv run -q python core/build.py "$d/document.md" --strict 2>&1 | grep -v UV_NATIVE) || status=1
  echo "$out" | grep -v " ok$\|· thin:"
done
for d in tests/library tests/library-l; do   # the page libraries set every page kind side by side, against the order rules
  out=$(uv run -q python core/build.py "$d/document.md" --strict --library 2>&1 | grep -v UV_NATIVE) || status=1
  echo "$out" | grep -v " ok$\|· thin:"
done
exit $status
