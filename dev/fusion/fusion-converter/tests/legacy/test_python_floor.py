# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Every script parses at the oldest Python its PEP 723 header accepts: uv
may resolve that one (Debian 12 ships 3.11), and syntax newer than the floor
fails every input, PDFs included (batch-13 review R13-1).

`ast` checks the grammar a newer version added (PEP 695 type parameters,
`type` statements), not all of it: a 3.12 f-string nesting quotes, or a
3.12 library call, parses here and fails there. Only a run on 3.11 proves
those (R13-17)."""

import ast
import re
from pathlib import Path

import pytest

SCRIPTS = sorted(
    (
        Path(__file__).resolve().parents[5]
        / "plugins"
        / "fusion"
        / "skills"
        / "fusion-converter"
        / "scripts"
        / "engine"
    ).rglob("*.py")
)
_FLOOR = re.compile(r'^# requires-python = ">=3\.(\d+)"', re.MULTILINE)


@pytest.mark.parametrize(
    "script", SCRIPTS, ids=lambda p: p.relative_to(p.parents[1]).as_posix()
)
def test_a_script_parses_on_its_declared_floor(script):
    text = script.read_text(encoding="utf-8")
    m = _FLOOR.search(text)
    # a module without a header is imported by a script that has one: 3.11
    minor = int(m[1]) if m else 11
    ast.parse(text, filename=str(script), feature_version=(3, minor))
