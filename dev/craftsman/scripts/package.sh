#!/usr/bin/env bash
# Craftsman packager — regenerates the importable plugin from the flow's
# canonical skills. The committed manifest
# (craftsman-plugin/.claude-plugin/plugin.json) is the source of record and
# is never touched here; only the skills mirror is rebuilt.
#
#   scripts/package.sh        rebuild craftsman-plugin/skills/ from skills/
#
# The mirror is a build artifact kept in git so the folder imports into
# Xcode 27 (Settings → Intelligence → Plug-ins → Add from file) with no
# build step on the user's side. check.sh gates it against drift, so this
# is the one command that keeps it honest. Idempotent: re-run to resync;
# each skill dir is replaced whole.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
src="$root/skills"
dst="$root/craftsman-plugin/skills"
[ -d "$src" ] || { echo "FAIL: $src not found (run from a craftsman clone)"; exit 1; }

rm -rf "$dst"
mkdir -p "$dst"
fail=0
n=0
for dir in "$src"/*/; do
  [ -d "$dir" ] || continue
  name=$(basename "$dir")
  cp -R "$dir" "$dst/$name"
  diff -r "$dir" "$dst/$name" >/dev/null \
    && echo "  $name -> craftsman-plugin/skills/$name" \
    || { echo "FAIL: $name differs after copy"; fail=1; }
  n=$((n + 1))
done

[ "$n" -gt 0 ] || { echo "FAIL: no skills found in $src"; fail=1; }
diff -r "$src" "$dst" >/dev/null \
  || { echo "FAIL: craftsman-plugin/skills does not mirror skills/"; fail=1; }

[ "$fail" -eq 0 ] && echo "package: all green" || exit 1
