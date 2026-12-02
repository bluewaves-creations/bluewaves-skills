# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Each engine script runs on its own PEP 723 dependencies: `tests/run.sh`
gives the suite the union of every script's, so an import reaching past a
script's own (PyMuPDF through `readers`, batch 19) passes the suite and fails
when fusion-intake runs it. Here each runs alone, through `uv run`."""

import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPTS = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-converter"
    / "scripts"
    / "engine"
)


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv runs the scripts")
@pytest.mark.parametrize(
    "script",
    [
        "content.py",
        "sheets_md.py",
        "classify.py",
        "document_md.py",
        "read.py",
        "render.py",
        "stage.py",
    ],
)
def test_a_script_imports_on_its_own_dependencies(script):
    run = subprocess.run(
        [
            "uv",
            "run",
            "--quiet",
            "--no-project",
            "--script",
            str(SCRIPTS / script),
            "--help",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=600,
        check=False,
    )
    assert "ModuleNotFoundError" not in run.stderr, run.stderr
