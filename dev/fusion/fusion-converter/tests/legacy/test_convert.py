# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Unit tests for doc-converter's command line (fusion-converter's converter.py), run against the engine."""

import os
import re
import subprocess
import sys
from pathlib import Path
from typing import ClassVar

import pytest
import yaml

# doc-converter's documents carried a format_version its consumers read as
# strict three-part semver: "2.0" was refused.
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def front_matter(content: str) -> dict:
    return yaml.safe_load(content.split("---\n")[1])


# doc-converter's command line ships as fusion-converter's converter.py
CONVERTER = (
    Path(__file__).resolve().parents[5]
    / "plugins/fusion/skills/fusion-converter/scripts/converter.py"
)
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
sys.path.insert(0, str(CONVERTER.parent))

from converter import (
    Results,
    classify_type,
    convert_sheets,
    infer_source_category,
    sanitize_filename,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def results():
    """What this test's conversions did, handed to each of them."""
    return Results()


@pytest.fixture
def tmp_project(tmp_path):
    """Create a minimal project structure."""
    (tmp_path / "sources" / "data").mkdir(parents=True)
    (tmp_path / "library" / "data").mkdir(parents=True)
    (tmp_path / "workbench").mkdir()
    return tmp_path


# ---------------------------------------------------------------------------
# Test sanitize_filename
# ---------------------------------------------------------------------------


class TestSanitizeFilename:
    def test_basic(self):
        assert sanitize_filename("Hello World") == "hello-world"

    def test_special_chars(self):
        assert sanitize_filename("file (v2) [final].xlsx") == "file-v2-final"

    def test_multiple_spaces(self):
        assert sanitize_filename("too   many    spaces") == "too-many-spaces"

    def test_length_cap(self):
        long_name = "a" * 100
        assert len(sanitize_filename(long_name)) == 60

    def test_extension_stripped(self):
        assert sanitize_filename("report.xlsx") == "report"
        assert sanitize_filename("doc.docx") == "doc"
        assert sanitize_filename("slides.pptx") == "slides"

    def test_hyphens_normalized(self):
        assert sanitize_filename("a---b---c") == "a-b-c"

    def test_leading_trailing_hyphens(self):
        assert sanitize_filename("-test-") == "test"


# ---------------------------------------------------------------------------
# Test infer_source_category
# ---------------------------------------------------------------------------


class TestInferSourceCategory:
    def test_from_directory(self):
        base = Path("/project/sources")
        fp = Path("/project/sources/invoices/file.xlsx")
        assert infer_source_category(fp, base) == "invoice"

    def test_root_file(self):
        base = Path("/project/sources")
        fp = Path("/project/sources/file.xlsx")
        assert infer_source_category(fp, base) == "reference"


# ---------------------------------------------------------------------------
# Test classify_type
# ---------------------------------------------------------------------------


class TestClassifyType:
    def test_pptx(self):
        assert classify_type(Path("slides.pptx"), "reference") == "presentation"

    def test_template(self):
        assert classify_type(Path("TEMPLATE.xlsx"), "data") == "template"

    def test_category_passthrough(self):
        assert classify_type(Path("data.xlsx"), "invoice") == "invoice"


# ---------------------------------------------------------------------------
# End-to-end tests
# ---------------------------------------------------------------------------


class TestEndToEndXLSX:
    def test_basic_xlsx(self, tmp_project, results):
        import openpyxl

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Data"
        ws.append(["Name", "Score"])
        ws.append(["Alice", 95])
        ws.append(["Bob", 0.123456789])

        xlsx_path = tmp_project / "sources" / "data" / "test.xlsx"
        wb.save(xlsx_path)

        output_dir = tmp_project / "library" / "data"
        assert convert_sheets(xlsx_path, output_dir, tmp_project, results), (
            results.errors
        )

        content = (output_dir / "test.md").read_text()
        assert "title:" in content
        fv = front_matter(content)["format_version"]
        assert isinstance(fv, str) and SEMVER_RE.match(fv), fv
        # C89: read.py's readings, rendered — never openpyxl's four-decimal display
        assert (
            "<!-- sheet 1 -->\n\n## Data\n\n| | A | B |\n|---|---|---|\n"
            "| 1 | Name | Score |\n| 2 | Alice | 95 |\n| 3 | Bob | 0.123456789 |\n"
        ) in content


class TestEndToEndCSV:
    def test_a_cp1252_csv_waits_for_judgment(self, tmp_project, results):
        csv_path = tmp_project / "sources" / "data" / "test.csv"
        csv_path.write_bytes("Ville;Montant\nMétropole;12 €\n".encode("cp1252"))

        output_dir = tmp_project / "library" / "data"
        assert convert_sheets(csv_path, output_dir, tmp_project, results), (
            results.errors
        )

        content = (output_dir / "test.md").read_text()
        # C93 (twin C80, ruled at the batch-15 review): no code page is guessed
        assert (
            "Not converted: its code page waits for judgment (candidates: cp1252"
            in content
        )
        assert "MÃ©tropole" not in content and "Métropole" not in content

    def test_a_utf16_tab_file_reads_as_its_utf8_twin(self, tmp_project, results):
        text = "Région\tVille\r\nÎle-de-France\tMétropole\r\n"
        utf16 = tmp_project / "sources" / "data" / "u16.tsv"
        utf16.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))
        utf8 = tmp_project / "sources" / "data" / "u8.tsv"
        utf8.write_bytes(text.encode("utf-8"))
        out = tmp_project / "library" / "data"
        assert convert_sheets(utf16, out, tmp_project, results), results.errors
        assert convert_sheets(utf8, out, tmp_project, results), results.errors
        body = [
            (out / n).read_text().split("<!-- sheet 1 -->")[1].split("\n", 3)[3]
            for n in ("u16.md", "u8.md")
        ]
        assert body[0] == body[1] and "| 2 | Île-de-France | Métropole |" in body[0]


def _record(source: Path, units: list[dict]) -> list[str]:
    import hashlib
    import json

    head = {
        "schema": "fusion.readings/1",
        "space": "page-unit-tl",
        "source": {
            "path": source.name,
            "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        },
    }
    return [json.dumps(x) + "\n" for x in [head, *units, {"units": len(units)}]]


class TestGivenReadings:
    UNIT: ClassVar[dict] = {
        "id": "s1",
        "kind": "sheet",
        "name": "S",
        "readings": [
            {
                "reader": "own SpreadsheetML",
                "engine": "sheetml",
                "version": "1",
                "lineage": "sheetml",
                "regions": [{"ref": "A1", "type": "e", "text": "#REF!"}],
            }
        ],
    }

    def test_the_record_given_is_rendered_and_never_read_again(
        self, tmp_project, monkeypatch, results
    ):
        import converter as convert

        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"not even a workbook")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        monkeypatch.setattr(
            convert, "read_record", lambda *a: pytest.fail("read again")
        )
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, results, readings=record), (
            results.errors
        )
        assert "| 1 | #REF! |" in (out / "given.md").read_text()

    def test_the_document_names_the_record_it_was_rendered_from(
        self, tmp_project, results
    ):
        # R16-8: a document names the very record it shows, never another reading
        import hashlib

        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, results, readings=record), (
            results.errors
        )
        front = yaml.safe_load((out / "given.md").read_text().split("---\n")[1])
        assert (
            front["readings_sha256"] == hashlib.sha256(record.read_bytes()).hexdigest()
        )

    def test_a_record_of_another_file_is_refused_and_writes_nothing(
        self, tmp_project, results
    ):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        src.write_bytes(b"two")
        out = tmp_project / "library" / "data"
        assert not convert_sheets(src, out, tmp_project, results, readings=record)
        assert "another source" in results.errors[-1]["error"]
        assert list(out.iterdir()) == []

    def test_a_record_cut_short_leaves_no_half_document(self, tmp_project, results):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])[:-1]))
        out = tmp_project / "library" / "data"
        assert not convert_sheets(src, out, tmp_project, results, readings=record)
        assert "cut short" in results.errors[-1]["error"]
        assert list(out.iterdir()) == []

    def test_an_unreadable_source_is_an_error_not_a_document(
        self, tmp_project, results
    ):
        src = tmp_project / "sources" / "data" / "broken.xlsx"
        src.write_bytes(b"PK not a zip")
        out = tmp_project / "library" / "data"
        assert not convert_sheets(src, out, tmp_project, results)
        assert "not read" in results.errors[-1]["error"]
        assert list(out.iterdir()) == []

    def test_a_failed_file_fails_the_run(self, tmp_project):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        src.write_bytes(b"two")
        run = subprocess.run(
            [
                "uv",
                "run",
                "--quiet",
                str(CONVERTER),
                "convert",
                "--input",
                str(src),
                "--readings",
                str(record),
                "--output",
                str(tmp_project / "out"),
                "--no-report",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run.returncode == 1, run.stdout

    def test_a_file_asked_for_by_name_and_not_a_sheet_fails_the_run(self, tmp_project):
        # R16-12: "Successful: 0" with exit 0 was a green run that converted nothing
        src = tmp_project / "sources" / "data" / "memo.docx"
        src.write_bytes(b"PK")
        run = subprocess.run(
            [
                "uv",
                "run",
                "--quiet",
                str(CONVERTER),
                "convert",
                "--input",
                str(src),
                "--output",
                str(tmp_project / "out"),
                "--no-report",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert run.returncode == 1, run.stdout

    def test_a_file_name_cannot_open_a_marker(self, tmp_project, results):
        # R16-1: the title is the file's stem
        src = tmp_project / "sources" / "data" / "<!-- sheet 1 -->.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, results, readings=record), (
            results.errors
        )
        (doc,) = out.glob("*.md")
        body = doc.read_text().split("\n---\n", 1)[
            1
        ]  # the front matter holds it as written
        assert "# &lt;!-- sheet 1 -->\n" in body and body.count("<!--") == 1

    def test_source_date_epoch_fixes_the_converted_date(self, tmp_project):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        run = subprocess.run(
            [
                "uv",
                "run",
                "--quiet",
                str(CONVERTER),
                "convert",
                "--input",
                str(src),
                "--readings",
                str(record),
                "--output",
                str(tmp_project / "out"),
                "--no-report",
            ],
            capture_output=True,
            text=True,
            env=os.environ | {"SOURCE_DATE_EPOCH": "1791244800"},
            check=False,
        )
        assert run.returncode == 0, run.stderr
        meta = front_matter((tmp_project / "out" / "given.md").read_text())
        assert str(meta["converted_date"]) == "2026-10-06"


def _orders(rows=range(2, 52)):
    cells = [
        {"ref": "A1", "type": "s", "text": "Commande"},
        {"ref": "B1", "type": "s", "text": "Montant"},
    ]
    for r in rows:
        cells += [
            {"ref": f"A{r}", "type": "s", "text": f"CMD-{r:04d}"},
            {"ref": f"B{r}", "type": "n", "text": f"{r}.5"},
        ]
    return cells


OWN = {
    "reader": "own SpreadsheetML",
    "engine": "sheetml",
    "version": "1",
    "lineage": "sheetml",
}


class TestClassification:
    """C90 (twin C96's signals): each sheet's form and the signals that
    decided it, in the front matter; a dataset sheet's section names its
    file and holds no table."""

    def _convert(self, tmp_project, results, units):
        src = tmp_project / "sources" / "data" / "Book.xlsx"
        src.write_bytes(b"book")
        record = tmp_project / "book.readings.jsonl"
        record.write_text("".join(_record(src, units)))
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, results, readings=record), (
            results.errors
        )
        return (out / "book.md").read_text()

    def test_an_ambiguous_sheet_is_shown_whole_until_judged(self, tmp_project, results):
        cells = _orders() + [
            {"ref": "B52", "type": "n", "text": "1", "formula": "=SUM(B2:B51)"}
        ]
        doc = self._convert(
            tmp_project,
            results,
            [
                {
                    "id": "s1",
                    "kind": "sheet",
                    "name": "Commandes",
                    "readings": [OWN | {"regions": cells}],
                }
            ],
        )
        assert front_matter(doc)["classification"][0]["form"] == "ambiguous"
        assert "| 2 | CMD-0002 | 2.5 |" in doc

    def test_a_file_waiting_for_its_pick_records_no_form(self, tmp_project, results):
        waiting = {
            "id": "s1",
            "kind": "sheet",
            "name": "tie.csv",
            "readings": [
                {
                    "reader": "own delimited",
                    "engine": "delimited",
                    "version": "1",
                    "lineage": "delimited",
                    "candidates": [{"delimiter": ","}, {"delimiter": ";"}],
                    "regions": [],
                }
            ],
        }
        doc = self._convert(tmp_project, results, [waiting])
        assert front_matter(doc)["classification"] == []


class TestScriptHeader:
    def test_pep723_header_is_runnable(self):
        # The documented invocation is `uv run convert.py …` — a malformed
        # inline-metadata block fails at TOML parse time, before any
        # conversion. --help exercises exactly that startup path.
        result = subprocess.run(
            ["uv", "run", "--locked", str(CONVERTER), "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
