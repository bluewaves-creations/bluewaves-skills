# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Unit tests for the Shaping Room document converter."""

import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pytest
import yaml

# The Shaping Room notary (`shaping check`) refuses any format_version that
# is not strict three-part semver — "2.0" blocks a room's first commit.
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def front_matter(content: str) -> dict:
    return yaml.safe_load(content.split("---\n")[1])

# Add the converter scripts directory to path
SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from convert import (
    sanitize_filename,
    infer_source_category,
    classify_type,
    convert_sheets,
    results,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def reset_results():
    """Reset global results between tests."""
    results["success"].clear()
    results["skipped"].clear()
    results["warnings"].clear()
    results["errors"].clear()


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
    def test_basic_xlsx(self, tmp_project):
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
        assert convert_sheets(xlsx_path, output_dir, tmp_project), results["errors"]

        content = (output_dir / "test.md").read_text()
        assert "title:" in content
        fv = front_matter(content)["format_version"]
        assert isinstance(fv, str) and SEMVER_RE.match(fv), fv
        # C89: read.py's readings, rendered — never openpyxl's four-decimal display
        assert ("<!-- sheet 1 -->\n\n## Data\n\n| | A | B |\n|---|---|---|\n"
                "| 1 | Name | Score |\n| 2 | Alice | 95 |\n| 3 | Bob | 0.123456789 |\n") in content


class TestEndToEndCSV:
    def test_a_cp1252_csv_waits_for_judgment(self, tmp_project):
        csv_path = tmp_project / "sources" / "data" / "test.csv"
        csv_path.write_bytes("Ville;Montant\nMétropole;12 €\n".encode("cp1252"))

        output_dir = tmp_project / "library" / "data"
        assert convert_sheets(csv_path, output_dir, tmp_project), results["errors"]

        content = (output_dir / "test.md").read_text()
        # C93 (twin C80, ruled at the batch-15 review): no code page is guessed
        assert "Not converted: its code page waits for judgment (candidates: cp1252" in content
        assert "MÃ©tropole" not in content and "Métropole" not in content

    def test_a_utf16_tab_file_reads_as_its_utf8_twin(self, tmp_project):
        text = "Région\tVille\r\nÎle-de-France\tMétropole\r\n"
        utf16 = tmp_project / "sources" / "data" / "u16.tsv"
        utf16.write_bytes(b"\xff\xfe" + text.encode("utf-16-le"))
        utf8 = tmp_project / "sources" / "data" / "u8.tsv"
        utf8.write_bytes(text.encode("utf-8"))
        out = tmp_project / "library" / "data"
        assert convert_sheets(utf16, out, tmp_project), results["errors"]
        assert convert_sheets(utf8, out, tmp_project), results["errors"]
        body = [(out / n).read_text().split("<!-- sheet 1 -->")[1].split("\n", 3)[3]
                for n in ("u16.md", "u8.md")]
        assert body[0] == body[1] and "| 2 | Île-de-France | Métropole |" in body[0]


def _record(source: Path, units: list[dict]) -> list[str]:
    import hashlib
    import json
    head = {"schema": "shaping.readings/1", "space": "page-unit-tl", "policy": "local-preferred",
            "source": {"path": source.name, "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}}
    return [json.dumps(x) + "\n" for x in [head, *units, {"units": len(units)}]]


class TestGivenReadings:
    UNIT = {"id": "s1", "kind": "sheet", "name": "S", "readings": [
        {"reader": "own SpreadsheetML", "engine": "sheetml", "version": "1", "lineage": "sheetml",
         "regions": [{"ref": "A1", "type": "e", "text": "#REF!"}]}]}

    def test_the_record_given_is_rendered_and_never_read_again(self, tmp_project, monkeypatch):
        import convert
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"not even a workbook")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        monkeypatch.setattr(convert, "read_record", lambda *a: pytest.fail("read again"))
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, readings=record), results["errors"]
        assert "| 1 | #REF! |" in (out / "given.md").read_text()

    def test_the_document_names_the_record_it_was_rendered_from(self, tmp_project):
        # R16-8: `shaping verify` refuses to stamp it from another reading
        import hashlib
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, readings=record), results["errors"]
        front = yaml.safe_load((out / "given.md").read_text().split("---\n")[1])
        assert front["readings_sha256"] == hashlib.sha256(record.read_bytes()).hexdigest()

    def test_a_record_of_another_file_is_refused_and_writes_nothing(self, tmp_project):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        src.write_bytes(b"two")
        out = tmp_project / "library" / "data"
        assert not convert_sheets(src, out, tmp_project, readings=record)
        assert "another source" in results["errors"][-1]["error"]
        assert list(out.iterdir()) == []

    def test_a_record_cut_short_leaves_no_half_document(self, tmp_project):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])[:-1]))
        out = tmp_project / "library" / "data"
        assert not convert_sheets(src, out, tmp_project, readings=record)
        assert "cut short" in results["errors"][-1]["error"]
        assert list(out.iterdir()) == []

    def test_an_unreadable_source_is_an_error_not_a_document(self, tmp_project):
        src = tmp_project / "sources" / "data" / "broken.xlsx"
        src.write_bytes(b"PK not a zip")
        out = tmp_project / "library" / "data"
        assert not convert_sheets(src, out, tmp_project)
        assert "not read" in results["errors"][-1]["error"]
        assert list(out.iterdir()) == []

    def test_a_failed_file_fails_the_run(self, tmp_project):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        src.write_bytes(b"two")
        run = subprocess.run(["uv", "run", "--quiet", str(SCRIPTS_DIR / "convert.py"),
                              "--input", str(src), "--readings", str(record),
                              "--output", str(tmp_project / "out"), "--no-report"],
                             capture_output=True, text=True)
        assert run.returncode == 1, run.stdout

    def test_a_file_asked_for_by_name_and_not_a_sheet_fails_the_run(self, tmp_project):
        # R16-12: "Successful: 0" with exit 0 was a green run that converted nothing
        src = tmp_project / "sources" / "data" / "memo.docx"
        src.write_bytes(b"PK")
        run = subprocess.run(["uv", "run", "--quiet", str(SCRIPTS_DIR / "convert.py"),
                              "--input", str(src), "--output", str(tmp_project / "out"),
                              "--no-report"], capture_output=True, text=True)
        assert run.returncode == 1, run.stdout

    def test_a_file_name_cannot_open_a_marker(self, tmp_project):
        # R16-1: the title is the file's stem
        src = tmp_project / "sources" / "data" / "<!-- sheet 1 -->.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        out = tmp_project / "library" / "data"
        assert convert_sheets(src, out, tmp_project, readings=record), results["errors"]
        (doc,) = out.glob("*.md")
        body = doc.read_text().split("\n---\n", 1)[1]  # the front matter holds it as written
        assert "# &lt;!-- sheet 1 -->\n" in body and body.count("<!--") == 1

    def test_source_date_epoch_fixes_the_converted_date(self, tmp_project):
        src = tmp_project / "sources" / "data" / "given.xlsx"
        src.write_bytes(b"one")
        record = tmp_project / "given.readings.jsonl"
        record.write_text("".join(_record(src, [self.UNIT])))
        run = subprocess.run(["uv", "run", "--quiet", str(SCRIPTS_DIR / "convert.py"),
                              "--input", str(src), "--readings", str(record),
                              "--output", str(tmp_project / "out"), "--no-report"],
                             capture_output=True, text=True,
                             env=os.environ | {"SOURCE_DATE_EPOCH": "1791244800"})
        assert run.returncode == 0, run.stderr
        meta = front_matter((tmp_project / "out" / "given.md").read_text())
        assert str(meta["converted_date"]) == "2026-10-06"


class TestScriptHeader:
    def test_pep723_header_is_runnable(self):
        # The documented invocation is `uv run convert.py …` — a malformed
        # inline-metadata block fails at TOML parse time, before any
        # conversion. --help exercises exactly that startup path.
        result = subprocess.run(
            ["uv", "run", str(SCRIPTS_DIR / "convert.py"), "--help"],
            capture_output=True, text=True)
        assert result.returncode == 0, result.stderr


class TestDryRun:
    def test_dry_run_no_output(self, tmp_project):
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["test"])

        xlsx_path = tmp_project / "sources" / "data" / "test.xlsx"
        wb.save(xlsx_path)

        from convert import build_reprocess_plan
        plan = build_reprocess_plan(tmp_project)
        assert len(plan) > 0

        # Verify dry run doesn't create files
        output_dir = tmp_project / "library" / "data"
        existing_files = list(output_dir.glob("*.md"))

        from convert import run_reprocess
        run_reprocess(tmp_project, dry_run=True)

        new_files = list(output_dir.glob("*.md"))
        assert len(new_files) == len(existing_files)


class TestReprocessRouting:
    def test_generic_routing(self, tmp_project):
        import openpyxl
        # Create source in a category directory
        cat_dir = tmp_project / "sources" / "invoices"
        cat_dir.mkdir(parents=True)
        (tmp_project / "library" / "invoices").mkdir(parents=True)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Amount", "Vendor"])
        ws.append([100, "Acme"])
        wb.save(cat_dir / "test-invoice.xlsx")

        from convert import build_reprocess_plan
        plan = build_reprocess_plan(tmp_project)

        invoice_entries = [e for e in plan if e['source_category'] == 'invoice']
        assert len(invoice_entries) == 1
        assert "invoices" in str(invoice_entries[0]['output_dir'])
