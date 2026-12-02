#!/usr/bin/env bash
# Build every example (the skill's and the workshop's) and both page libraries, strictly (a copy note fails); print only problems. Exit 1 on any failure.
cd "$(dirname "$0")/.." || exit 1
python3 tools/where.py || exit 1   # the images stored once, copied in (shared-images.txt)
skill=../../plugins/griffe-studio/skills/griffe-studio   # the skill builds from its own folder and its own locked environment
set -o pipefail   # a failed build fails the run, even through the filter that hides uv's notices
status=0
for d in "$skill"/examples/*/ examples/*/; do
  n=$(basename "$d"); [ "$n" = broken ] && continue
  out=$(uv run -q --project "$skill" python "$skill/core/build.py" "$d/document.md" --strict 2>&1 | grep -v UV_NATIVE) || status=1
  echo "$out" | grep -v " ok$\|· thin:"
done
for d in tests/library tests/library-l; do   # the page libraries set every page kind side by side, against the order rules
  out=$(uv run -q --project "$skill" python "$skill/core/build.py" "$d/document.md" --strict --library 2>&1 | grep -v UV_NATIVE) || status=1
  echo "$out" | grep -v " ok$\|· thin:"
done
exit $status
