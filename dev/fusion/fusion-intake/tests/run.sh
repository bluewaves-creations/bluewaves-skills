#!/usr/bin/env bash
# Runs the doc-converter test suite with the union of the scripts' PEP 723
# dependency sets (tests import prepare.py/convert.py/extractors directly,
# so uv must supply their deps too). Tests marked `soffice` auto-skip when
# LibreOffice is not on PATH (see conftest.py).
#
#   bash skills/doc-converter/tests/run.sh [extra pytest args]
set -euo pipefail

cd "$(dirname "$0")/.."

exec uv run \
  --with pytest \
  --with pyyaml \
  --with pymupdf \
  --with openpyxl \
  --with "python-docx==1.2.0" \
  --with "python-pptx==1.0.2" \
  --with pdfplumber \
  --with beautifulsoup4 \
  --with markdownify \
  --with "striprtf==0.0.33" \
  --with extract-msg \
  --with pillow \
  --with pillow-heif \
  --with "charset-normalizer==3.5.2" \
  --with "duckdb==2.0.0.dev2610011535" \
  --with "xlrd==2.0.2" \
  --with "xlwt==1.3.0" \
  --with "ocrmac; sys_platform == 'darwin'" \
  pytest tests/ -q "$@"
