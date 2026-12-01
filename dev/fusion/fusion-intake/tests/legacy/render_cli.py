#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "PyYAML>=6.0",
# ]
# ///
"""doc-converter's command line, kept for its legacy suite only: it renders
one file or a folder to markdown on its own (`format_version: 2.0.0`), the
way doc-converter v9.1.3 shipped it, so the suite's end-to-end assertions run
as written. Fusion never ships it: fusion-intake's convert.py writes Fusion
documents through `engine/render.py`.

    uv run render_cli.py --input ./budget.xlsx --output ./out
    uv run render_cli.py --input ./budget.xlsx --readings budget.readings.jsonl --output ./out

`converted_date` is today, or the day `SOURCE_DATE_EPOCH` names, so a build
can be reproduced byte for byte (reproducible-builds.org).
"""

import argparse
import itertools
import os
import re
import sys
import tempfile
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path

import yaml

# the engine lives in the plugin; this helper lives with the tests in dev/
sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[5]
        / "plugins/fusion/skills/fusion-intake/scripts/engine"
    ),
)
from render import (
    DOCUMENT_SUFFIXES,
    SHEET_SUFFIXES,
    document_body,
    document_fields,
    read_record,
    sheet_fields,
    sheets_body,
)
from sheets_md import check_source, text


def _today() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.fromtimestamp(int(epoch), UTC).strftime("%Y-%m-%d")
    return datetime.now().strftime("%Y-%m-%d")


TODAY = _today()

results = {"success": [], "skipped": [], "warnings": [], "errors": []}

# ---------------------------------------------------------------------------
# Infrastructure functions
# ---------------------------------------------------------------------------


def sanitize_filename(
    name: str, prefix_file: str | None = None, prefixes: list | None = None
) -> str:
    """Convert name to lowercase hyphenated filename."""
    all_prefixes = []
    if prefix_file and os.path.exists(prefix_file):
        with open(prefix_file) as f:
            all_prefixes.extend([line.strip() for line in f if line.strip()])
    if prefixes:
        all_prefixes.extend(prefixes)

    # Sort longest-first so longer prefixes match before shorter ones
    all_prefixes.sort(key=len, reverse=True)

    for prefix in all_prefixes:
        name = re.sub(re.escape(prefix), "", name, flags=re.IGNORECASE)

    name = re.sub(
        r"\.(xlsx|xlsm|xls|docx|pptx|csv|tsv|pdf)$", "", name, flags=re.IGNORECASE
    )
    name = name.lower()
    name = re.sub(r"[^\w\s-]", "", name)
    name = re.sub(r"\s+", "-", name.strip())
    name = re.sub(r"-+", "-", name)
    name = name.strip("-")
    return name[:60] if len(name) > 60 else name


def infer_source_category(file_path: Path, base_dir: Path) -> str:
    """Infer source_category from directory path."""
    try:
        rel = file_path.relative_to(base_dir)
        parts = rel.parts
    except ValueError:
        parts = file_path.parts

    # Use first directory component as category if it exists
    if len(parts) > 1:
        return parts[0].lower().rstrip("s")  # e.g., "scorecards" -> "scorecard"

    return "reference"


def classify_type(file_path: Path, source_category: str) -> str:
    """Map source_category and filename to YAML type."""
    ext = file_path.suffix.lower()
    if ext in (".pptx", ".odp"):
        return "presentation"
    stem_upper = file_path.stem.upper()
    if "TEMPLATE" in stem_upper:
        return "template"
    return source_category if source_category else "reference"


def compute_source_path(file_path: Path, project_root: Path) -> str:
    """Compute source_path relative to project root."""
    try:
        rel = file_path.relative_to(project_root)
        return str(rel.parent) + "/"
    except ValueError:
        return str(file_path.parent) + "/"


def _front(
    file_path: Path,
    project_root: Path,
    source_category: str | None,
    doc_type: str | None,
) -> dict:
    if source_category is None:
        source_category = infer_source_category(file_path, project_root / "sources")
    return {
        "title": file_path.stem,
        "type": doc_type or classify_type(file_path, source_category),
        "source_file": file_path.name,
        "source_path": compute_source_path(file_path, project_root),
        "source_category": source_category,
        "converted_date": TODAY,
        "format_version": "2.0.0",
    }


def _write(
    output_dir: Path, filename: str, yaml_data: dict, chunks: Iterable[str]
) -> Path:
    """The document, written beside and then moved: a failure halfway leaves
    no half document."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / f"{filename}.md"
    partial = output_dir / f".{filename}.md.partial"
    try:
        with open(partial, "w", encoding="utf-8") as f:
            f.write("---\n")
            f.write(
                yaml.dump(
                    yaml_data,
                    default_flow_style=False,
                    allow_unicode=True,
                    sort_keys=False,
                )
            )
            f.write("---\n\n")
            f.writelines(chunks)
        partial.replace(output_file)
    finally:
        partial.unlink(missing_ok=True)
    return output_file


def convert_sheets(
    file_path: Path,
    output_dir: Path,
    project_root: Path,
    source_category: str | None = None,
    doc_type: str | None = None,
    filename_prefixes: list | None = None,
    filename_override: str | None = None,
    readings: Path | None = None,
) -> bool:
    """A workbook's or a delimited file's document, its sheets rendered from
    `readings` — the record of this very file — or from a record `read.py`
    writes now."""
    try:
        filename = filename_override or sanitize_filename(
            file_path.stem, prefixes=filename_prefixes
        )
        yaml_data = _front(file_path, project_root, source_category, doc_type)
        with tempfile.TemporaryDirectory(prefix="convert-") as tmp:
            record = Path(readings) if readings else read_record(file_path, Path(tmp))
            check_source(record, file_path)
            yaml_data |= sheet_fields(record)
            # a file's name is text like a cell's: it may hold `<` or a line break (R16-1)
            heading = f"# {text(file_path.stem)}\n\n"
            output_file = _write(
                output_dir,
                filename,
                yaml_data,
                itertools.chain([heading], sheets_body(record)),
            )
        results["success"].append(str(output_file))
        return True
    except Exception as e:  # noqa: BLE001 — a batch records each file's failure and goes on
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


def convert_document(
    file_path: Path,
    output_dir: Path,
    project_root: Path,
    source_category: str | None = None,
    doc_type: str | None = None,
    filename_prefixes: list | None = None,
    filename_override: str | None = None,
    readings: Path | None = None,
) -> bool:
    """A flowing document's or a presentation's document, its blocks
    rendered from `readings` — the record of this very file — or from a
    record `read.py` writes now."""
    try:
        filename = filename_override or sanitize_filename(
            file_path.stem, prefixes=filename_prefixes
        )
        yaml_data = _front(file_path, project_root, source_category, doc_type)
        with tempfile.TemporaryDirectory(prefix="convert-") as tmp:
            record = Path(readings) if readings else read_record(file_path, Path(tmp))
            check_source(record, file_path)
            yaml_data |= document_fields(record)
            output_file = _write(
                output_dir, filename, yaml_data, [document_body(record)]
            )
        results["success"].append(str(output_file))
        return True
    except Exception as e:  # noqa: BLE001 — a batch records each file's failure and goes on
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------


def generate_report(output_dir: Path) -> None:
    """Generate conversion report."""
    content = []
    content.append("# Conversion Report\n")
    content.append(f"**Date:** {TODAY}")
    total = len(results["success"]) + len(results["errors"])
    content.append(f"**Total Processed:** {total}")
    content.append(f"**Successful:** {len(results['success'])}")
    content.append(f"**Skipped:** {len(results['skipped'])}")
    content.append(f"**Warnings:** {len(results['warnings'])}")
    content.append(f"**Errors:** {len(results['errors'])}\n")

    if results["errors"]:
        content.append("## Errors\n")
        content.append("| File | Error |")
        content.append("|------|-------|")
        for err in results["errors"]:
            content.append(f"| {err['file']} | {err['error']} |")

    if results["warnings"]:
        content.append("\n## Warnings\n")
        for w in results["warnings"]:
            content.append(f"- {w}")

    content.append("\n## Successfully Converted\n")
    for f in sorted(results["success"]):
        content.append(f"- {f}")

    with open(output_dir / "conversion-report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(content))
    print(
        f"Generated conversion-report.md (Success: {len(results['success'])}, Errors: {len(results['errors'])})"
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="Render workbooks, delimited text, documents and presentations to markdown "
        "with YAML front matter, from their readings",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  uv run engine/render.py --input ./sources --output ./markdown
  uv run engine/render.py --input ./data.xlsx --readings data.readings.jsonl --output ./out
        """,
    )
    parser.add_argument("--input", "-i", required=True, help="Source directory or file")
    parser.add_argument(
        "--output", "-o", required=True, help="Output directory for markdown files"
    )
    parser.add_argument(
        "--readings",
        type=Path,
        help="The readings record of --input (read.py's); without it, read.py runs",
    )
    parser.add_argument(
        "--project-root", help="Root that source_path is relative to (default: cwd)"
    )
    parser.add_argument(
        "--no-report", action="store_true", help="Skip generating conversion report"
    )
    args = parser.parse_args()

    project_root = (
        Path(args.project_root).resolve() if args.project_root else Path.cwd()
    )
    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    if not input_path.exists():
        print(f"Error: Input path does not exist: {input_path}")
        sys.exit(1)
    if args.readings and not input_path.is_file():
        parser.error("--readings is the record of one --input file")

    if input_path.is_file():
        files_to_convert = [input_path]
    else:
        files_to_convert = sorted(
            f
            for f in input_path.rglob("*")
            if f.suffix.lower() in SHEET_SUFFIXES | DOCUMENT_SUFFIXES
        )
    print(f"Found {len(files_to_convert)} files to convert")

    output_path.mkdir(parents=True, exist_ok=True)
    for file_path in files_to_convert:
        ext = file_path.suffix.lower()
        print(f"Converting: {file_path.name}")
        if ext in SHEET_SUFFIXES:
            convert_sheets(file_path, output_path, project_root, readings=args.readings)
        elif ext in DOCUMENT_SUFFIXES:
            convert_document(
                file_path, output_path, project_root, readings=args.readings
            )
        elif input_path.is_file():
            # asked for by name, a file left unconverted is an error (R16-12)
            results["errors"].append(
                {
                    "file": str(file_path),
                    "error": "render.py renders sheets, documents and presentations; "
                    "convert.py routes the rest",
                }
            )
        else:
            results["skipped"].append(str(file_path))

    if not args.no_report:
        generate_report(output_path)
    print(
        f"Converted: {len(results['success'])}, skipped: {len(results['skipped'])}, "
        f"errors: {len(results['errors'])}"
    )
    # a file not converted is never a green run
    sys.exit(1 if results["errors"] else 0)


if __name__ == "__main__":
    main()
