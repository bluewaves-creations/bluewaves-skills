#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
plugin="plugins/craftsman"
fail=0
err() { echo "FAIL: $1"; fail=1; }

[ -L CLAUDE.md ] && [ "$(readlink CLAUDE.md)" = "AGENTS.md" ] \
  || err "CLAUDE.md must be a symlink pointing at AGENTS.md"

agents_lines=$(wc -l < AGENTS.md | tr -d ' ')
[ "$agents_lines" -le 100 ] || err "AGENTS.md is $agents_lines lines (budget 100)"

# A plugin installed alone still carries its terms (factory C11).
for lic in LICENSE "$plugin/LICENSE"; do
  [ -f "$lic" ] && grep -q "Apache License" "$lic" && grep -q "Version 2.0, January 2004" "$lic" \
    || err "$lic missing or not Apache 2.0 (C11)"
done
[ -f "$plugin/NOTICE" ] && grep -q "^Craftsman, by Bluewaves" "$plugin/NOTICE" \
  || err "$plugin/NOTICE missing or not naming the house (C11)"

for dir in "$plugin"/skills/*/; do
  s="${dir}SKILL.md"
  [ -f "$s" ] || { err "$dir missing SKILL.md"; continue; }
  lines=$(wc -l < "$s" | tr -d ' ')
  [ "$lines" -le 70 ] || err "$s is $lines lines (budget 70)"
  IFS= read -r first < "$s" || true
  [ "$first" = '---' ] || err "$s missing frontmatter"
  base=$(basename "${dir%/}")
  grep -q "^name: $base\$" "$s" || err "$s frontmatter name must be '$base' (match directory)"
  grep -q "^license: Apache-2.0$" "$s" || err "$s license must be Apache-2.0 (match LICENSE, C11)"
  [ "$(grep -c '^---$' "$s")" -ge 2 ] || err "$s frontmatter is not closed"
  desc=$(awk '/^---$/{c++; next} c==1' "$s" \
    | awk '/^description:/{d=1; print; next} /^[a-zA-Z-]+:/{d=0} d')
  # no pipe into grep -q or head: they stop reading early, and pipefail turns the writer's SIGPIPE into a false red
  grep -q 'Use when' <<< "$desc" \
    || err "$s description must state triggers ('Use when …')"
  first=${desc%%$'\n'*}
  if grep -q '^description: *[>|-]*$' <<< "$first"; then
    dlen=$(printf '%s' "$desc" | tail -n +2 | tr -d '\n' | wc -c | tr -d ' ')
  else
    dlen=$(printf '%s' "$first" | sed 's/^description: *//' | wc -c | tr -d ' ')
  fi
  [ "$dlen" -le 1024 ] || err "$s description is $dlen chars (spec limit 1024)"
  for ref in "${dir}references/"*.md; do
    [ -e "$ref" ] || continue
    rl=$(wc -l < "$ref" | tr -d ' ')
    [ "$rl" -le 120 ] || err "$ref is $rl lines (budget 120)"
  done
done

tmpl="$plugin/skills/craftsman-init/references/AGENTS.template.md"
tmpl_lines=$(wc -l < "$tmpl" | tr -d ' ')
[ "$tmpl_lines" -le 100 ] \
  || err "$tmpl is $tmpl_lines lines (≤100: floor of the rendered constitution, C1; init's wc -l gate covers the rendered file)"

# Contract: the Flow table is 2-column with the skill name in column 2.
flow_skills=$(awk -F'|' '/^## Flow[[:space:]]*$/{f=1;next} /^## /{f=0} f && NF==4 {n=$3; gsub(/[[:space:]]/,"",n); if (n ~ /^[a-z][a-z-]*$/) print n}' "$tmpl" | sort -u)
[ -n "$flow_skills" ] || err "no skill names extracted from the Flow table in $tmpl"
for sk in $flow_skills; do
  [ -d "$plugin/skills/$sk" ] || err "Flow table names '$sk' but $plugin/skills/$sk is missing"
done
for dir in "$plugin"/skills/*/; do
  base=$(basename "${dir%/}")
  grep -qx "$base" <<< "$flow_skills" \
    || err "$plugin/skills/$base exists but no Flow-table row routes to it"
done

if command -v uvx >/dev/null 2>&1; then
  for dir in "$plugin"/skills/*/; do
    uvx --from skills-ref agentskills validate "$dir" >/dev/null 2>&1 \
      || err "agentskills validate failed for $dir"
  done
fi

# The plugin manifest: valid JSON, every required field present and non-empty.
man="$plugin/.claude-plugin/plugin.json"
msg=$(python3 - "$man" <<'PY'
import json, sys
try:
    m = json.load(open(sys.argv[1]))
except Exception:
    print("is missing or not valid JSON"); sys.exit(1)
for k in ("name", "description", "version", "author"):
    if not m.get(k):
        print(f'missing or empty required field "{k}"'); sys.exit(1)
PY
) || err "$man $msg"
skill_n=$(find "$plugin/skills" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
[ "$skill_n" -eq 9 ] || err "$plugin/skills has $skill_n skill dirs, expected 9"

[ "$fail" -eq 0 ] && echo "check: all green" || exit 1
