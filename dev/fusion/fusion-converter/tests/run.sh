#!/usr/bin/env bash
# Runs fusion-converter's suite and doc-converter's legacy suite against the
# shipped scripts and engine. uv supplies the union of the scripts' PEP 723
# dependencies, read from their headers, with the fixture makers' (shared
# with fusion-intake's suite). The two run apart, each from its own folder:
# their conftest.py share a name, and the legacy modules import each other by
# their bare names. Tests needing LibreOffice skip when it is not on PATH;
# the readers that need pandoc or LibreOffice read alone without them.
#
#   bash dev/fusion/fusion-converter/tests/run.sh [extra pytest args]
set -euo pipefail

cd "$(dirname "$0")"
# a temp folder of the suite's own: its cleanup never reaches a conversion running beside it
TMPDIR="$(mktemp -d)"
export TMPDIR
trap 'rm -rf "$TMPDIR"' EXIT
SCRIPTS=../../../../plugins/fusion/skills/fusion-converter/scripts
FIXTURES=../../fusion-intake/tests/make_fixtures.py

# every `dependencies` entry of every PEP 723 header in the given files and folders
script_deps() {
  uv run --no-project --python 3.15 python - "$@" <<'PY'
import re
import sys
import tomllib
from pathlib import Path

HEADER = re.compile(r"^# /// script\n((?:#.*\n)*?)^# ///$", re.M)
seen = []
for root in sys.argv[1:]:
    for path in sorted(Path(root).rglob("*.py")) if Path(root).is_dir() else [Path(root)]:
        match = HEADER.search(path.read_text(encoding="utf-8"))
        if match is None:
            continue
        toml = "".join(line[2:] or "\n" for line in match[1].splitlines(keepends=True))
        for dep in tomllib.loads(toml).get("dependencies", []):
            if dep not in seen:
                seen.append(dep)
print("\n".join(seen))
PY
}

WITH=()
while IFS= read -r dep; do
  WITH+=(--with "$dep")
done < <(script_deps "$SCRIPTS" . "$FIXTURES")
# the runner itself: no script header names it
WITH+=(--with pytest)
# xlwt writes the legacy .xls fixtures; no shipped script needs it
WITH+=(--with "xlwt==1.3.0")

suite() {
  uv run --no-project --python 3.15 "${WITH[@]}" pytest -q -p no:cacheprovider "$@"
}

suite --ignore=legacy . "$@"
(cd legacy && suite . "$@")
