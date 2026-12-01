#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "PyYAML>=6.0",
# ]
# ///
"""
The engine's renderer: workbooks (xlsx, xlsm, xls), delimited text (csv,
tsv), flowing documents (docx, odt, rtf) and presentations (pptx, odp) to
markdown with YAML front matter, from their readings record (`read.py`):
every cell as the file stores it, never as a library displays it (C89–C92),
and a document's headings, paragraphs, list items and tables as its
structural reader read them (`document_md.py`). Each sheet is classified
knowledge or dataset from its own structure (`classify.py`), its form and
signals in the front matter, and rendered whole as its table. Without
`--readings`, render runs `read.py` itself.

fusion-intake's convert.py calls `sheets_body` and `document_body`; the
command line renders one file or a folder on its own, for checking:

    uv run engine/render.py --input ./budget.xlsx --output ./out
    uv run engine/render.py --input ./budget.xlsx --readings budget.readings.jsonl --output ./out

`converted_date` is today, or the day `SOURCE_DATE_EPOCH` names, so a build
can be reproduced byte for byte (reproducible-builds.org).
"""

import argparse
import itertools
import os
import re
import subprocess
import sys
import tempfile
import yaml
from collections.abc import Iterable, Iterator
from pathlib import Path
from datetime import datetime, timezone

from classify import classify
from document_md import render as render_document
from document_md import rendered_from
from sheets_md import SHEET_SUFFIXES, RecordError, check_source, render, sha256, text


def _today() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%d")
    return datetime.now().strftime("%Y-%m-%d")


TODAY = _today()
READ = Path(__file__).with_name("read.py")

results = {"success": [], "skipped": [], "warnings": [], "errors": []}

# ---------------------------------------------------------------------------
# Infrastructure functions
# ---------------------------------------------------------------------------


def sanitize_filename(name: str, prefix_file: str = None, prefixes: list = None) -> str:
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


# ---------------------------------------------------------------------------
# Sheets: workbooks and delimited text, rendered from their readings
# ---------------------------------------------------------------------------


def read_record(file_path: Path, out: Path) -> Path:
    """`file_path` read by `read.py` into a readings record under `out`."""
    record = out / f"{file_path.name}.readings.jsonl"
    run = subprocess.run(
        [
            "uv",
            "run",
            "--quiet",
            str(READ),
            "--input",
            str(file_path),
            "--out",
            str(record),
        ],
        capture_output=True,
        text=True,
    )
    if run.returncode != 0:
        why = (run.stderr.strip().splitlines() or [f"read.py exited {run.returncode}"])[
            -1
        ]
        raise RecordError(f"{file_path.name}: not read ({why})")
    return record


def sheet_fields(record: Path) -> dict:
    """What a sheet document's front matter says of its record: the very
    record rendered, and each sheet's form from its own structure, and why
    (C90); a file waiting for its pick has none until read under the pick."""
    forms = classify(record)
    return {
        "readings_sha256": sha256(record),
        "classification": [
            {"sheet": n, "form": f.form, "signals": f.signals}
            for n, f in sorted(forms.items())
        ],
    }


def sheets_body(record: Path) -> Iterator[str]:
    """Every sheet section of the document, one chunk at a time."""
    return render(record)


def document_fields(record: Path) -> dict:
    """What a flowing document's front matter says of its record: the very
    record rendered, and the reader whose reading the body shows."""
    return {"readings_sha256": sha256(record), "rendered_from": rendered_from(record)}


def document_body(record: Path) -> str:
    return render_document(record)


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
            for chunk in chunks:
                f.write(chunk)
        partial.replace(output_file)
    finally:
        partial.unlink(missing_ok=True)
    return output_file


def convert_sheets(
    file_path: Path,
    output_dir: Path,
    project_root: Path,
    source_category: str = None,
    doc_type: str = None,
    filename_prefixes: list = None,
    filename_override: str = None,
    readings: Path = None,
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
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


# flowing documents and presentations: read twice, rendered from their readings
DOCUMENT_SUFFIXES = frozenset({".docx", ".odt", ".rtf", ".pptx", ".odp"})


def convert_document(
    file_path: Path,
    output_dir: Path,
    project_root: Path,
    source_category: str = None,
    doc_type: str = None,
    filename_prefixes: list = None,
    filename_override: str = None,
    readings: Path = None,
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
    except Exception as e:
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
