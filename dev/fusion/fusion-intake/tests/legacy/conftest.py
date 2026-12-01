# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Shared pytest config for doc-converter Stage-1 tests."""

import shutil
import sys
from pathlib import Path

import pytest

# Make the skill's scripts/ importable (prepare.py, convert.py, extractors/).
SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "soffice: test requires the LibreOffice 'soffice' binary on PATH "
        "(run on Bertrand's machine, not CI).",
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


@pytest.fixture(autouse=True)
def no_roles(tmp_path, monkeypatch):
    # a real ~/.config/shaping/roles.yaml would send test pages to a model
    monkeypatch.setenv("SHAPING_ROLES", str(tmp_path / "no-roles.yaml"))
