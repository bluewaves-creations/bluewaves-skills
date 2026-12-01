#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
fail=0
err() { echo "FAIL: $1"; fail=1; }

[ -L CLAUDE.md ] && [ "$(readlink CLAUDE.md)" = "AGENTS.md" ] \
  || err "CLAUDE.md must be a symlink pointing at AGENTS.md"

agents_lines=$(wc -l < AGENTS.md | tr -d ' ')
[ "$agents_lines" -le 100 ] || err "AGENTS.md is $agents_lines lines (budget 100)"

[ -f LICENSE ] && grep -q "Apache License" LICENSE && grep -q "Version 2.0, January 2004" LICENSE \
  || err "LICENSE missing or not Apache 2.0 (C14)"
[ -f NOTICE ] && grep -q "^Craftsman, by Bluewaves" NOTICE || err "NOTICE missing or not naming the house (C14)"

for dir in skills/*/; do
  s="${dir}SKILL.md"
  [ -f "$s" ] || { err "$dir missing SKILL.md"; continue; }
  lines=$(wc -l < "$s" | tr -d ' ')
  [ "$lines" -le 70 ] || err "$s is $lines lines (budget 70)"
  head -1 "$s" | grep -q '^---$' || err "$s missing frontmatter"
  base=$(basename "${dir%/}")
  grep -q "^name: $base\$" "$s" || err "$s frontmatter name must be '$base' (match directory)"
  grep -q "^license: Apache-2.0$" "$s" || err "$s license must be Apache-2.0 (match LICENSE, C14)"
  [ "$(grep -c '^---$' "$s")" -ge 2 ] || err "$s frontmatter is not closed"
  desc=$(awk '/^---$/{c++; next} c==1' "$s" \
    | awk '/^description:/{d=1; print; next} /^[a-zA-Z-]+:/{d=0} d')
  printf '%s' "$desc" | grep -q 'Use when' \
    || err "$s description must state triggers ('Use when …')"
  if printf '%s' "$desc" | head -1 | grep -q '^description: *[>|-]*$'; then
    dlen=$(printf '%s' "$desc" | tail -n +2 | tr -d '\n' | wc -c | tr -d ' ')
  else
    dlen=$(printf '%s' "$desc" | head -1 | sed 's/^description: *//' | wc -c | tr -d ' ')
  fi
  [ "$dlen" -le 1024 ] || err "$s description is $dlen chars (spec limit 1024)"
  for ref in "${dir}references/"*.md; do
    [ -e "$ref" ] || continue
    rl=$(wc -l < "$ref" | tr -d ' ')
    [ "$rl" -le 120 ] || err "$ref is $rl lines (budget 120)"
  done
done

tmpl="skills/craftsman-mode/references/AGENTS.template.md"
tmpl_lines=$(wc -l < "$tmpl" | tr -d ' ')
[ "$tmpl_lines" -le 100 ] \
  || err "$tmpl is $tmpl_lines lines (≤100: floor of the rendered constitution, C1; init's wc -l gate covers the rendered file)"

# Contract: the Flow table is 2-column with the skill name in column 2.
flow_skills=$(awk -F'|' '/^## Flow[[:space:]]*$/{f=1;next} /^## /{f=0} f && NF==4 {n=$3; gsub(/[[:space:]]/,"",n); if (n ~ /^[a-z][a-z-]*$/) print n}' "$tmpl" | sort -u)
[ -n "$flow_skills" ] || err "no skill names extracted from the Flow table in $tmpl"
for sk in $flow_skills; do
  [ -d "skills/$sk" ] || err "Flow table names '$sk' but skills/$sk is missing"
done
for dir in skills/*/; do
  base=$(basename "${dir%/}")
  echo "$flow_skills" | grep -qx "$base" \
    || err "skills/$base exists but no Flow-table row routes to it"
done

if command -v uvx >/dev/null 2>&1; then
  for dir in skills/*/; do
    uvx --from skills-ref agentskills validate "$dir" >/dev/null 2>&1 \
      || err "agentskills validate failed for $dir"
  done
fi

# Xcode plugin package (C19/C20): manifest well-formed, mirror never drifts.
pkg="craftsman-plugin"
man="$pkg/.claude-plugin/plugin.json"
if [ ! -f "$man" ]; then
  err "$man missing (plugin manifest, C19)"
elif command -v python3 >/dev/null 2>&1; then
  # Authoritative: valid JSON with every top-level field present and non-empty.
  msg=$(python3 - "$man" <<'PY'
import json, sys
try:
    m = json.load(open(sys.argv[1]))
except Exception:
    print("is not valid JSON"); sys.exit(1)
for k in ("name", "description", "version", "author"):
    if not m.get(k):
        print(f'missing or empty required field "{k}"'); sys.exit(1)
PY
) || err "$man $msg (C20)"
else
  # python3 absent: best-effort presence check (no JSON parser in pure bash).
  for field in name description version author; do
    grep -q "\"$field\"" "$man" || err "$man missing required field \"$field\" (C20)"
  done
fi
if [ ! -d "$pkg/skills" ]; then
  err "$pkg/skills missing — run scripts/package.sh (C19)"
else
  pkg_n=$(find "$pkg/skills" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
  [ "$pkg_n" -eq 9 ] || err "$pkg/skills has $pkg_n skill dirs, expected 9 (C20)"
  # diff -r is load-bearing: any content edit, missing skill, or extra file
  # (either direction) surfaces here — subsumes per-skill SKILL.md checks.
  diff -r skills "$pkg/skills" >/dev/null 2>&1 \
    || err "$pkg/skills drifts from skills/ — run scripts/package.sh (C20)"
fi

[ "$fail" -eq 0 ] && echo "check: all green" || exit 1
