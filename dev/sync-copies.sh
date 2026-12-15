#!/usr/bin/env bash
# Copy each shared file from its canonical skill to every skill holding a copy.
# Edit the canonical copy, run this, commit them together. The factory's
# copies-identical gate fails on any copy left behind.
# ensure-uv.sh is shared with bluewaves-skills-private: its reference is the factory's
# (skills-factory/src/skills_factory/shared/ensure-uv.sh, checked out beside this repo).
set -euo pipefail
cd "$(dirname "$0")/.."

sync() {  # sync <canonical file> <path inside a skill>
  local source="$1" inside="$2" copy
  for copy in plugins/*/skills/*/"$inside"; do
    [ "$copy" = "$source" ] || cp "$source" "$copy"
  done
}

# sync_folder <canonical folder> <path inside a skill>: same files, same bytes, nothing extra
sync_folder() {
  local source="$1" inside="$2" copy
  for copy in plugins/*/skills/*/"$inside"; do
    [ "$copy" = "$source" ] || rsync -a --delete --exclude __pycache__ --exclude .DS_Store \
      "$source/" "$copy/"
  done
}

sync ../skills-factory/src/skills_factory/shared/ensure-uv.sh scripts/ensure-uv.sh
sync plugins/fusion/skills/fusion-librarian/scripts/ensure-fusion.sh scripts/ensure-fusion.sh
sync plugins/fusion/skills/fusion-librarian/references/fusion-conventions.md references/fusion-conventions.md
# Fusion's conversion engine: fusion-intake's is canonical, fusion-converter carries it
sync_folder plugins/fusion/skills/fusion-intake/scripts/engine scripts/engine
# The house's sessions' protocol, byte-identical to the factory's; a root file, not a skill copy
cp ../skills-factory/SESSIONS.md SESSIONS.md
