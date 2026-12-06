#!/usr/bin/env bash
# One sealed trigger run: a fresh copy of the workspace's bucket or plain folder, the agent
# started in it with an emptied environment (no key, no token), project settings only (no
# installed plugin or user skill competes), no MCP server, the plugins named in PLUGIN_DIRS,
# and dev/sandbox.py's seal. Its stream-json goes to stdout; the copy is removed afterwards.
# The query's `where` in QUERIES names the folder.
#   agent.sh WORKSPACE QUERIES MODEL QUERY    (PLUGIN_DIRS: space-separated folders)
set -eu
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../../../.." && pwd)
workspace=$1 queries=$2 model=$3 query=$4
where=$(python3 -c 'import json, sys
print(next(q["where"] for q in json.load(open(sys.argv[1])) if q["query"] == sys.argv[2]))' \
  "$queries" "$query")
run=$(mktemp -d "$workspace/runs/run-XXXXXX")
trap 'rm -rf "$run"' EXIT
cp -R "$workspace/$where" "$run/$where"
mkdir "$run/tmp"
settings=$(python3 "$repo/dev/sandbox.py" \
  '{"permissions":{"allow":["Skill","Read","Glob","Grep","Bash"]}}')
dirs=()
for d in ${PLUGIN_DIRS:?}; do dirs+=(--plugin-dir "$d"); done
cd "$run/$where"
code=0
env -i HOME="$HOME" PATH="$PATH" USER="$USER" LOGNAME="$LOGNAME" TERM=dumb TMPDIR="$run/tmp" \
  claude -p "$query" --output-format stream-json --verbose --model "$model" --max-turns 3 \
  --setting-sources project --strict-mcp-config --settings "$settings" "${dirs[@]}" \
  < /dev/null > "$run/stream" || code=$?
cat "$run/stream"
# a run stopped at --max-turns exits 1 yet finished: its result event says so
if [ "$code" -ne 0 ] && grep -q '"subtype":"error_max_turns"' "$run/stream"; then code=0; fi
exit "$code"
