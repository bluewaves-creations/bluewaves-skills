# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""The readings record (C88): a type no reader reads is refused by name.
(doc-converter's PDF and image readers fed its model judges; Fusion reads
those formats through fusion-intake's page route, so they are not carried.)"""

import sys
from pathlib import Path

SCRIPTS_DIR = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-intake"
    / "scripts"
    / "engine"
)
sys.path.insert(0, str(SCRIPTS_DIR))

import read  # noqa: E402


class TestReadingsRecord:
    def _run(self, args, capsys):
        code = read.main(args)
        out = capsys.readouterr()
        return code, out

    def test_a_type_without_a_reader_is_refused_by_name(self, tmp_path, capsys):
        src = tmp_path / "interview.m4a"
        src.write_bytes(b"\0")
        out = tmp_path / "r.json"
        code, streams = self._run(["--input", str(src), "--out", str(out)], capsys)
        assert code == 2
        assert "interview.m4a" in streams.err
        assert not out.exists()
