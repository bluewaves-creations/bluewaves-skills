#!/usr/bin/env bash
# Runs fusion-intake's suite — its own tests and doc-converter's legacy suite
# against the engine — with the union of the scripts' PEP 723 dependency sets
# (tests import the scripts directly, so uv must supply their deps too).
# The two run apart, each from its own folder: their conftest.py and
# test_convert.py share names, and the legacy modules import each other by
# their bare names. Tests marked `soffice` auto-skip when LibreOffice is not
# on PATH, and the readers that need pandoc or LibreOffice read alone without
# them.
#
#   bash dev/fusion/fusion-intake/tests/run.sh [extra pytest args]
set -euo pipefail

cd "$(dirname "$0")"

suite() {
  uv run --no-project --python 3.14 \
    --with pytest \
    --with pyyaml \
    --with pymupdf \
    --with openpyxl \
    --with "python-docx==1.2.0" \
    --with "python-pptx==1.0.2" \
    --with "striprtf==0.0.33" \
    --with pillow \
    --with pillow-heif \
    --with "charset-normalizer==3.5.2" \
    --with "duckdb==2.0.0.dev2610011535" \
    --with "xlrd==2.0.2" \
    --with "xlwt==1.3.0" \
    --with "ocrmac; sys_platform == 'darwin'" \
    pytest -q -p no:cacheprovider "$@"
}

suite --ignore=legacy . "$@"
(cd legacy && suite . "$@")
