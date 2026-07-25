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
    sanitize_cell_errors,
    sanitize_filename,
    cell_to_string,
    prune_empty_columns,
    rows_to_table,
    infer_source_category,
    classify_type,
    convert_xlsx,
    convert_csv,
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
# Test sanitize_cell_errors
# ---------------------------------------------------------------------------

class TestSanitizeCellErrors:
    def test_ref_error(self):
        assert sanitize_cell_errors("#REF!") == ""

    def test_na_error(self):
        assert sanitize_cell_errors("#N/A") == ""

    def test_value_error(self):
        assert sanitize_cell_errors("#VALUE!") == ""

    def test_div_error(self):
        assert sanitize_cell_errors("#DIV/0!") == ""

    def test_name_error(self):
        assert sanitize_cell_errors("#NAME?") == ""

    def test_null_error(self):
        assert sanitize_cell_errors("#NULL!") == ""

    def test_num_error(self):
        assert sanitize_cell_errors("#NUM!") == ""

    def test_clean_passthrough(self):
        assert sanitize_cell_errors("Hello") == "Hello"
        assert sanitize_cell_errors(42) == 42
        assert sanitize_cell_errors(None) is None
        assert sanitize_cell_errors(3.14) == 3.14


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
# Test cell_to_string
# ---------------------------------------------------------------------------

class TestCellToString:
    def test_none(self):
        assert cell_to_string(None) == ""

    def test_integer(self):
        assert cell_to_string(42) == "42"

    def test_float_whole(self):
        assert cell_to_string(3.0) == "3"

    def test_float_decimal(self):
        result = cell_to_string(3.14159)
        assert result == "3.1416"

    def test_datetime(self):
        dt = datetime(2026, 3, 12)
        assert cell_to_string(dt) == "2026-03-12"

    def test_pipe_escaping(self):
        assert cell_to_string("a|b") == "a\\|b"

    def test_newline_to_br(self):
        assert cell_to_string("line1\nline2") == "line1<br>line2"

    def test_excel_error(self):
        assert cell_to_string("#REF!") == ""


# ---------------------------------------------------------------------------
# Test prune_empty_columns
# ---------------------------------------------------------------------------

class TestPruneEmptyColumns:
    def test_empty_input(self):
        assert prune_empty_columns([]) == []

    def test_removes_empty_columns(self):
        rows = [
            ["a", None, "b"],
            ["c", None, "d"],
        ]
        result = prune_empty_columns(rows)
        assert result == [["a", "b"], ["c", "d"]]

    def test_keeps_non_empty(self):
        rows = [
            ["a", "x", "b"],
            ["c", "y", "d"],
        ]
        result = prune_empty_columns(rows)
        assert len(result[0]) == 3

    def test_keeps_sparse_columns_after_cap_removal(self):
        # With MAX_COLS removed, prune_empty_columns only drops ALL-empty columns;
        # sparse-but-nonempty columns are kept (no 5%/15-col Phase-2 trim).
        rows = [["h" + str(i) for i in range(20)]]
        rows.append(["val"] * 20)
        for _ in range(98):
            rows.append(["val"] * 5 + [None] * 15)
        result = prune_empty_columns(rows)
        assert len(result[0]) == 20   # all 20 columns retained

    def test_normalizes_ragged_rows(self):
        rows = [
            ["a", "b", "c"],
            ["d", "e"],
        ]
        result = prune_empty_columns(rows)
        assert len(result[0]) == len(result[1])


# ---------------------------------------------------------------------------
# Test rows_to_table
# ---------------------------------------------------------------------------

class TestRowsToTable:
    def test_empty(self):
        assert rows_to_table([]) == "*No data*"

    def test_normal(self):
        rows = [["Name", "Value"], ["A", "1"], ["B", "2"]]
        result = rows_to_table(rows)
        assert "| Name | Value |" in result
        assert "| --- | --- |" in result
        assert "| A | 1 |" in result

    def test_wide_table_no_split(self):
        # MAX_COLS cap removed: wide tables render in full, no "Columns N-M" split.
        header = [f"Col{i}" for i in range(20)]
        data = [str(i) for i in range(20)]
        rows = [header, data]
        result = rows_to_table(rows)
        assert "Columns" not in result        # no chunk-split indicator
        assert "| Col0 |" in result           # first column present
        assert "| Col19 |" in result          # 20th column present in one header row
        assert result.count("\n") == 2        # header, separator, one data row

    def test_all_empty_rows(self):
        rows = [[None, None], [None, None]]
        assert rows_to_table(rows) == "*No data*"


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
        ws.append(["Bob", 87])

        xlsx_path = tmp_project / "sources" / "data" / "test.xlsx"
        wb.save(xlsx_path)

        output_dir = tmp_project / "library" / "data"
        assert convert_xlsx(xlsx_path, output_dir, tmp_project)

        output_file = output_dir / "test.md"
        assert output_file.exists()

        content = output_file.read_text()
        assert "---" in content
        assert "title:" in content
        fv = front_matter(content)["format_version"]
        assert isinstance(fv, str) and SEMVER_RE.match(fv), fv
        assert "Alice" in content


class TestEndToEndCSV:
    def test_basic_csv(self, tmp_project):
        csv_path = tmp_project / "sources" / "data" / "test.csv"
        csv_path.write_text("Name,Score\nAlice,95\nBob,87\n")

        output_dir = tmp_project / "library" / "data"
        assert convert_csv(csv_path, output_dir, tmp_project)

        output_file = output_dir / "test.md"
        assert output_file.exists()

        content = output_file.read_text()
        assert "Alice" in content
        assert "| Name | Score |" in content
        fv = front_matter(content)["format_version"]
        assert isinstance(fv, str) and SEMVER_RE.match(fv), fv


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
