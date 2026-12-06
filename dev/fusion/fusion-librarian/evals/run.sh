#!/usr/bin/env bash
# fusion-librarian's trigger set, one harness, one description: every query run RUNS times
# (default 3) on each model, each run sealed in its own copy of the workspace (agent.sh,
# dev/sandbox.py). Every plugin of the three marketplaces is loaded from its working tree
# with --plugin-dir: this repo's, and the sibling checkouts named in MARKETPLACES.
# Two verdicts per model: trigger_eval's (fusion-librarian loads on its own queries, not
# on the near misses; 2 of 3 runs) and read_boundary.py's, stricter, on the same runs
# (each query's owner loads and no other house skill does, or none for a query no house
# skill owns), which is the check that no sibling loses its own queries.
#   TRIGGER_EVAL=<skill-shaper>/scripts/trigger_eval.py \
#   MARKETPLACES="<bluewaves-skills-private> <7flows-skills>" \
#     bash run.sh tuning|heldout ROUND     (MODELS, RUNS, JOBS)
# Results: results/<set>-<round>-<model>.json; transcripts (gitignored) beside them.
set -u
cd "$(dirname "$0")"
here=$PWD
repo=$(cd ../../../.. && pwd)
set_name=$1 round=$2
queries=$here/trigger-$set_name.json
[ -f "$queries" ] || { echo "no query set $queries" >&2; exit 2; }
[ -f "${TRIGGER_EVAL:-}" ] || { echo "TRIGGER_EVAL: skill-shaper's trigger_eval.py" >&2; exit 2; }
PLUGIN_DIRS=""
for p in "$repo"/plugins/*; do PLUGIN_DIRS="$PLUGIN_DIRS $p"; done
for m in ${MARKETPLACES:?}; do
  for p in "$m"/plugins/*; do PLUGIN_DIRS="$PLUGIN_DIRS $(cd "$p" && pwd)"; done
done
export PLUGIN_DIRS
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
uv run -q make_workspace.py "$work" > /dev/null || exit 2
mkdir "$work/runs"
version=$(claude --version | cut -d' ' -f1)
commit=$(git -C "$repo" rev-parse --short HEAD)
# the description measured, even uncommitted: the SKILL.md blob
skill=$(git -C "$repo" hash-object plugins/fusion/skills/fusion-librarian/SKILL.md | cut -c1-7)
status=0
mkdir -p results
for model in ${MODELS:-claude-sonnet-5-5 claude-opus-5-5}; do
  name=$set_name-$round-$model
  transcripts=$here/transcripts/$name
  rm -rf "$transcripts"; mkdir -p transcripts
  uv run -q "$TRIGGER_EVAL" "$queries" --skill fusion-librarian \
    --agent-cmd "$here/agent.sh $work $queries $model {query}" \
    --detect-regex '"name":\s*"Skill",\s*"input":\s*\{\s*"skill":\s*"(?:fusion:)?{skill}"' \
    --runs "${RUNS:-3}" --jobs "${JOBS:-6}" --timeout 300 --min-completed "${MIN_COMPLETED:-2}" \
    --label "claude-code-$version/$model/fusion-librarian@$commit+skill-$skill/$set_name-$round" \
    --transcripts "$transcripts" --out "results/$name.json" < /dev/null > "$transcripts.log" 2>&1
  python3 - "results/$name.json" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); a = d["summary"]["all"]
print(f'{d["label"]}: {a["passed"]}/{a["queries"]} fn={a["false_negatives"]} fp={a["false_positives"]} unscored={a["unscored"]}')
PY
  uv run -q ../../fusion-converter/evals/read_boundary.py "$queries" "$transcripts" \
    > "transcripts/$name.verdict.txt" || status=1
  grep -E '^(PASS|FAIL)' "transcripts/$name.verdict.txt"
done
exit $status
