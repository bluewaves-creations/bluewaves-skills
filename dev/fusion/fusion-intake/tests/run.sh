#!/usr/bin/env bash
# Runs fusion-intake's suite — its own tests and doc-converter's legacy suite
# against the engine. The tests import the scripts directly, so uv supplies
# the union of the scripts' PEP 723 dependencies, read from their headers:
# a dependency a script adds reaches the suite without a second list here.
# The two run apart, each from its own folder: their conftest.py and
# test_convert.py share names, and the legacy modules import each other by
# their bare names. Tests marked `soffice` auto-skip when LibreOffice is not
# on PATH, and the readers that need pandoc or LibreOffice read alone without
# them.
#
#   bash dev/fusion/fusion-intake/tests/run.sh [extra pytest args]
set -euo pipefail

cd "$(dirname "$0")"
SCRIPTS=../../../../plugins/fusion/skills/fusion-intake/scripts

# every `dependencies` entry of every PEP 723 header under the given folders
script_deps() {
  uv run --no-project --python 3.15 python - "$@" <<'PY'
import re
import sys
import tomllib
from pathlib import Path

HEADER = re.compile(r"^# /// script\n((?:#.*\n)*?)^# ///$", re.M)
seen = []
for root in sys.argv[1:]:
    for path in sorted(Path(root).rglob("*.py")):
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
done < <(script_deps "$SCRIPTS" .)
# xlwt writes the legacy .xls fixtures; no shipped script needs it
WITH+=(--with "xlwt==1.3.0")

suite() {
  uv run --no-project --python 3.15 "${WITH[@]}" pytest -q -p no:cacheprovider "$@"
}

suite --ignore=legacy . "$@"
(cd legacy && suite . "$@")
