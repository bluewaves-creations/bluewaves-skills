"""Fixtures for the fusion-converter suite. The script under test is the shipped one;
the file makers are fusion-intake's (dev only), so both skills convert the same files."""

import shutil
import sys
import tempfile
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


def _work_dirs() -> set[Path]:
    return set(Path(tempfile.gettempdir()).glob("fusion-converter-*"))


@pytest.fixture(autouse=True)
def no_work_dir_left():
    """Each test's staged work dirs are removed, whether it passed or failed."""
    before = _work_dirs()
    yield
    for left in _work_dirs() - before:
        shutil.rmtree(left, ignore_errors=True)


@pytest.fixture
def work_dirs():
    """The work dirs this test made so far (to prove none leaked)."""
    before = _work_dirs()
    return lambda: _work_dirs() - before
