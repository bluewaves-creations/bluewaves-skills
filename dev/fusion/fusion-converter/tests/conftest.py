"""Fixtures for the fusion-converter suite. The script under test is the shipped one;
the file makers are fusion-intake's (dev only), so both skills convert the same files."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
SKILL = ROOT / "plugins" / "fusion" / "skills" / "fusion-converter"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "dev" / "fusion" / "fusion-intake" / "tests"))


@pytest.fixture
def bucket(tmp_path):
    """A Fusion bucket as fusion-intake knows one: BUCKET.md and LEDGER.md at its root."""
    root = tmp_path / "bucket"
    (root / "inbox").mkdir(parents=True)
    (root / "BUCKET.md").write_text("---\nname: b\n---\n", encoding="utf-8")
    (root / "LEDGER.md").write_text("# Ledger\n", encoding="utf-8")
    return root
