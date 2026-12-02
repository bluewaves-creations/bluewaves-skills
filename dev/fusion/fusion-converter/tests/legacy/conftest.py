# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Shared pytest config for doc-converter's legacy suite, run against the engine."""

import shutil
import sys
from pathlib import Path

import pytest

# Make the engine importable (read.py, render.py, the readers); the tests live in dev/.
SCRIPTS_DIR = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-converter"
    / "scripts"
    / "engine"
)
sys.path.insert(0, str(SCRIPTS_DIR))


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "soffice: test requires the LibreOffice 'soffice' binary on PATH "
        "(skipped where LibreOffice is absent).",
    )


def _has_soffice() -> bool:
    return shutil.which("soffice") is not None


# Tests marked @pytest.mark.soffice are auto-skipped when soffice is absent.
def pytest_collection_modifyitems(config, items):
    if _has_soffice():
        return
    skip = pytest.mark.skip(reason="soffice not on PATH")
    for item in items:
        if "soffice" in item.keywords:
            item.add_marker(skip)
