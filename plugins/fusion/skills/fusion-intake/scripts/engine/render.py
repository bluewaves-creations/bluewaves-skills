#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "openpyxl>=3.1.0",
#   "PyYAML>=6.0",
# ]
# ///
"""
Document Conversion Script v2.0
Converts workbooks (xlsx, xlsm, xls), delimited text (csv, tsv) and flowing
documents (docx, odt, rtf) to markdown with YAML front matter. A document's
blocks come from its readings record too (`document_md.py`): headings,
paragraphs, list items and tables, as its structural reader read them. A sheet's cells come from its readings record
(`read.py`, rendered by `sheets_md.py`): every cell as the file stores it,
never as a library displays it (C89–C92). Each sheet is classified knowledge
or dataset from its own structure (`classify.py`), its form and signals in
the front matter; a dataset sheet's section names its file in place of a
table, and so does one whose section would pass the room's ceiling
(`library_ceiling`, 200 KB unset). Without `--readings`, convert runs
`read.py` itself. Features: extensible extractor registry, progressive
disclosure.

Usage:
    uv run python convert.py --input ./sources --output ./markdown
    uv run python convert.py --input ./budget.xlsx --readings budget.readings.jsonl --output ./out
    uv run python convert.py --reprocess --project-root /path/to/project
    uv run python convert.py --input ./data.xlsx --output ./output --dry-run

`converted_date` is today, or the day `SOURCE_DATE_EPOCH` names, so a build
can be reproduced byte for byte (reproducible-builds.org).
"""

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
import yaml
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List

import openpyxl

from classify import classify
from document_md import decided as document_decisions
from document_md import render as render_document
from document_md import rendered_from
from models import room_ceiling
from sheets_md import (SHEET_SUFFIXES, RecordError, check_source, dataset_names, render,
                       section_sizes, sha256, text)


def _today() -> str:
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    if epoch:
        return datetime.fromtimestamp(int(epoch), timezone.utc).strftime("%Y-%m-%d")
    return datetime.now().strftime("%Y-%m-%d")


TODAY = _today()
READ = Path(__file__).with_name("read.py")

results = {
    "success": [],
    "skipped": [],
    "warnings": [],
    "errors": []
}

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
        name = re.sub(re.escape(prefix), '', name, flags=re.IGNORECASE)

    name = re.sub(r'\.(xlsx|xlsm|xls|docx|pptx|csv|tsv|pdf)$', '', name, flags=re.IGNORECASE)
    name = name.lower()
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'\s+', '-', name.strip())
    name = re.sub(r'-+', '-', name)
    name = name.strip('-')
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
        return parts[0].lower().rstrip('s')  # e.g., "scorecards" -> "scorecard"

    return 'reference'


def classify_type(file_path: Path, source_category: str) -> str:
    """Map source_category and filename to YAML type."""
    ext = file_path.suffix.lower()
    if ext in ('.pptx', '.odp'):
        return 'presentation'
    stem_upper = file_path.stem.upper()
    if 'TEMPLATE' in stem_upper:
        return 'template'
    return source_category if source_category else 'reference'


def compute_source_path(file_path: Path, project_root: Path) -> str:
    """Compute source_path relative to project root."""
    try:
        rel = file_path.relative_to(project_root)
        return str(rel.parent) + "/"
    except ValueError:
        return str(file_path.parent) + "/"


# ---------------------------------------------------------------------------
# Extractor registry
# ---------------------------------------------------------------------------

from extractors import find_extractor, load_extractors_from_dir, registered


# ---------------------------------------------------------------------------
# Sheets: workbooks and delimited text, rendered from their readings
# ---------------------------------------------------------------------------

def read_record(file_path: Path, out: Path) -> Path:
    """`file_path` read by `read.py` into a readings record under `out`."""
    record = out / f"{file_path.name}.readings.jsonl"
    run = subprocess.run(["uv", "run", "--quiet", str(READ), "--input", str(file_path),
                          "--out", str(record)], capture_output=True, text=True)
    if run.returncode != 0:
        why = (run.stderr.strip().splitlines() or [f"read.py exited {run.returncode}"])[-1]
        raise RecordError(f"{file_path.name}: not read ({why})")
    return record


def convert_sheets(file_path: Path, output_dir: Path, project_root: Path,
                   source_category: str = None, doc_type: str = None,
                   filename_prefixes: list = None, filename_override: str = None,
                   readings: Path = None, verification: Path = None) -> bool:
    """A workbook's or a delimited file's library document, its sheets
    rendered from `readings` — the record of this very file — or from a
    record `read.py` writes now; each ambiguous sheet as `verification`, the
    notary's record of this file, decided its form (C92)."""
    try:
        filename = filename_override or sanitize_filename(file_path.stem, prefixes=filename_prefixes)
        display_name = file_path.stem

        if source_category is None:
            source_category = infer_source_category(file_path, project_root / "sources")
        if doc_type is None:
            doc_type = classify_type(file_path, source_category)

        source_path = compute_source_path(file_path, project_root)

        yaml_data = {
            "title": display_name,
            "type": doc_type,
            "source_file": file_path.name,
            "source_path": source_path,
            "source_category": source_category,
            "converted_date": TODAY,
            "format_version": "2.0.0",
        }

        # a domain extractor reads its metadata from the workbook; the cells
        # below still come from the readings alone
        # a file's name is text like a cell's: it may hold `<` or a line break (R16-1)
        content = f"# {text(display_name)}\n"
        if registered() and file_path.suffix.lower() in (".xlsx", ".xlsm"):
            wb = openpyxl.load_workbook(file_path, data_only=True)
            try:
                extractor = find_extractor(file_path, source_category, wb)
                if extractor:
                    meta = extractor.extract(wb, file_path.name, source_path=source_path)
                    if meta:
                        yaml_data.update(meta)
                    content = extractor.render_summary(yaml_data, display_name)
            finally:
                wb.close()

        with tempfile.TemporaryDirectory(prefix="convert-") as tmp:
            record = Path(readings) if readings else read_record(file_path, Path(tmp))
            check_source(record, file_path)
            # R16-8: the very record this rendering came from — `shaping verify`
            # refuses to stamp the document from another (a re-read, another pick)
            yaml_data["readings_sha256"] = sha256(record)
            # C90: each sheet's form from its own structure, and why; a file
            # waiting for its pick has none until it is read under the pick
            forms = classify(record)
            yaml_data["classification"] = [{"sheet": n, "form": f.form, "signals": f.signals}
                                           for n, f in sorted(forms.items())]
            names = dataset_names(record, filename)
            datasets = {n: names[n] for n, f in forms.items() if f.form == "dataset"}
            if verification is not None:
                decided = _decide(yaml_data["classification"], Path(verification), record)
                for n, form in decided.items():
                    if form == "dataset":
                        datasets[n] = names[n]
                    else:
                        # C93: a dataset by nature a person decided knowledge
                        datasets.pop(n, None)
            # the room the document lands in, as the notary reads it (R18-10)
            ceiling = room_ceiling(output_dir / f"{filename}.md")
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file = output_dir / f"{filename}.md"
            # written beside, then moved: a failure halfway leaves no half document
            partial = output_dir / f".{filename}.md.partial"
            try:
                _write(partial, yaml_data, content, record, datasets, {})
                # C91: a sheet's section past the room's ceiling is stored as a
                # dataset, measured as written — as `shaping verify` measures it
                sizes = section_sizes(partial)
                over = {n: sizes[n] for n in forms
                        if n not in datasets and sizes.get(n, 0) > ceiling}
                if over:
                    notes = {}
                    for entry in yaml_data["classification"]:
                        if (n := entry["sheet"]) in over:
                            entry["stored"] = "dataset"
                            entry["note"] = f"{entry['form']} by nature, stored as dataset: over ceiling"
                            notes[n] = (f"{entry['note']} (rendered, it would hold {over[n]:,} bytes; "
                                        f"the room's ceiling is {ceiling:,})")
                    _write(partial, yaml_data, content, record,
                           datasets | {n: names[n] for n in over}, notes)
                partial.replace(output_file)
            finally:
                partial.unlink(missing_ok=True)

        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


# flowing documents and presentations: read twice, rendered from their readings
DOCUMENT_SUFFIXES = frozenset({".docx", ".odt", ".rtf", ".pptx", ".odp"})


def convert_document(file_path: Path, output_dir: Path, project_root: Path,
                     source_category: str = None, doc_type: str = None,
                     filename_prefixes: list = None, filename_override: str = None,
                     readings: Path = None, verification: Path = None) -> bool:
    """A flowing document's library document, its blocks rendered from
    `readings` — the record of this very file — or from a record `read.py`
    writes now; each stretch `verification`, the notary's record of this
    file, decided for the other reader shows that reader's blocks (R21-3)."""
    try:
        filename = filename_override or sanitize_filename(file_path.stem, prefixes=filename_prefixes)
        if source_category is None:
            source_category = infer_source_category(file_path, project_root / "sources")
        yaml_data = {
            "title": file_path.stem,
            "type": doc_type or classify_type(file_path, source_category),
            "source_file": file_path.name,
            "source_path": compute_source_path(file_path, project_root),
            "source_category": source_category,
            "converted_date": TODAY,
            "format_version": "2.0.0",
        }
        with tempfile.TemporaryDirectory(prefix="convert-") as tmp:
            record = Path(readings) if readings else read_record(file_path, Path(tmp))
            check_source(record, file_path)
            # R16-8: `shaping verify` stamps the document only from this very record
            yaml_data["readings_sha256"] = sha256(record)
            verified = Path(verification) if verification else None
            # what the body shows, for `shaping verify` to hold to its verdicts
            yaml_data["rendered_from"] = rendered_from(record)
            if decisions := document_decisions(record, verified):
                yaml_data["decided"] = decisions
            body = render_document(record, verified)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{filename}.md"
        # written beside, then moved: a failure halfway leaves no half document
        partial = output_dir / f".{filename}.md.partial"
        try:
            with open(partial, "w", encoding="utf-8") as f:
                f.write("---\n")
                f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True,
                                  sort_keys=False))
                f.write("---\n\n")
                f.write(body)
            partial.replace(output_file)
        finally:
            partial.unlink(missing_ok=True)
        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


def _decide(entries: list[dict], verification: Path, readings: Path) -> dict[int, str]:
    """Each sheet's form as the notary's record settled it, on the very
    signals it ruled on: an ambiguous sheet's by a judge or a person, any
    other's by a person alone (C93); the entry names it and who decided.
    Returns the sheets decided, by form. A record of another source is
    refused."""
    try:
        verified = json.loads(verification.read_text(encoding="utf-8"))
        with readings.open(encoding="utf-8") as lines:
            source = json.loads(next(lines))["source"]["sha256"]
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise RecordError(f"{verification.name}: no verification record") from exc
    if not isinstance(verified, dict) or verified.get("schema") != "shaping.verification/1":
        raise RecordError(f"{verification.name}: no verification record")
    if (verified.get("source") or {}).get("sha256") != source:
        raise RecordError(f"{verification.name} verifies another source than {readings.name} reads")
    forms = verified.get("forms") or {}
    decided: dict[int, str] = {}
    for entry in entries:
        d = forms.get(f"s{entry['sheet']}")
        if ("stored" in entry or not isinstance(d, dict) or d.get("signals") != entry["signals"]
                or entry["form"] != "ambiguous" and d.get("by") != "human"):
            continue
        entry["decided"] = d.get("form") or "knowledge"
        entry["by"], entry["who"] = d.get("by"), d.get("who")
        if d.get("note"):
            entry["note"] = d["note"]
        decided[entry["sheet"]] = entry["decided"]
    return decided


def _write(path: Path, yaml_data: dict, content: str, record: Path, datasets: dict[int, str],
           notes: dict[int, str]) -> None:
    with open(path, 'w', encoding='utf-8') as f:
        f.write("---\n")
        f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, sort_keys=False))
        f.write("---\n\n")
        f.write(content.rstrip("\n") + "\n\n")
        for chunk in render(record, datasets, notes):
            f.write(chunk)


# ---------------------------------------------------------------------------
# Reprocess mode
# ---------------------------------------------------------------------------

def resolve_route(file_path: Path, sources_dir: Path, routing_config: dict) -> Dict:
    """Match a single file against routing rules and return category/type/output info."""
    result = {
        'source_category': None,
        'doc_type': None,
        'output_subdir': None,
    }
    if not routing_config or 'routes' not in routing_config:
        return result
    try:
        rel_path = str(file_path.relative_to(sources_dir))
    except ValueError:
        rel_path = file_path.name

    for route in routing_config['routes']:
        if fnmatch.fnmatch(rel_path, route.get('pattern', '')):
            result['source_category'] = route.get('category')
            result['doc_type'] = route.get('type')
            result['output_subdir'] = route.get('output')
            break
    return result


def build_reprocess_plan(project_root: Path, routing_config: dict = None) -> List[Dict]:
    """Walk sources/ and build conversion plan with routing rules."""
    sources_dir = project_root / "sources"
    library_dir = project_root / "library"
    plan = []

    # Load optional routing.yaml
    if routing_config is None:
        routing_file = project_root / "routing.yaml"
        if routing_file.exists():
            with open(routing_file) as f:
                routing_config = yaml.safe_load(f) or {}

    for file_path in sorted(sources_dir.rglob("*")):
        if not file_path.is_file():
            continue
        if file_path.name.startswith('.'):
            continue
        ext = file_path.suffix.lower()
        if ext not in SHEET_SUFFIXES | DOCUMENT_SUFFIXES | {'.pdf'}:
            continue

        rel_path = file_path.relative_to(sources_dir)
        parts = rel_path.parts

        entry = {
            'file_path': file_path,
            'source_category': None,
            'doc_type': None,
            'output_dir': None,
        }

        # Use directory structure for routing: sources/{category}/ -> library/{category}/
        if len(parts) > 1:
            category_dir = parts[0]
            entry['source_category'] = category_dir.lower().rstrip('s') if category_dir.endswith('s') else category_dir.lower()
            entry['doc_type'] = classify_type(file_path, entry['source_category'])
            entry['output_dir'] = library_dir / category_dir
        else:
            entry['source_category'] = infer_source_category(file_path, sources_dir)
            entry['doc_type'] = classify_type(file_path, entry['source_category'])
            entry['output_dir'] = library_dir / 'references'

        # Apply routing overrides if present
        if routing_config:
            route_info = resolve_route(file_path, sources_dir, routing_config)
            if route_info.get('source_category'):
                entry['source_category'] = route_info['source_category']
            if route_info.get('doc_type'):
                entry['doc_type'] = route_info['doc_type']
            if route_info.get('output_subdir'):
                entry['output_dir'] = library_dir / route_info['output_subdir']

        plan.append(entry)

    return plan


def run_reprocess(project_root: Path, dry_run: bool = False, category: str = None) -> None:
    """Execute full reprocessing of sources/ into library/."""
    # Load routing config for prefixes
    routing_config = None
    routing_file = project_root / "routing.yaml"
    if routing_file.exists():
        with open(routing_file) as f:
            routing_config = yaml.safe_load(f) or {}

    plan = build_reprocess_plan(project_root, routing_config)
    filename_prefixes = routing_config.get('filename_prefixes', []) if routing_config else []

    if category:
        plan = [e for e in plan if e['source_category'] == category]

    # A4: Collision detection — compute output filenames and resolve collisions
    output_names = {}  # {output_path: [entries]}
    for entry in plan:
        fname = sanitize_filename(entry['file_path'].stem, prefixes=filename_prefixes)
        out_path = str(entry['output_dir'] / f"{fname}.md")
        output_names.setdefault(out_path, []).append(entry)

    # Resolve collisions by appending source-dir-based suffix
    for out_path, entries in output_names.items():
        if len(entries) > 1:
            for entry in entries:
                rel = entry['file_path'].relative_to(project_root / "sources")
                dir_part = rel.parts[0] if len(rel.parts) > 1 else "unknown"
                # Extract year or distinguishing suffix from directory name (e.g., "scorecards-2025" -> "2025")
                year_match = re.search(r'(\d{4})', dir_part)
                suffix = year_match.group(1) if year_match else dir_part.replace('/', '-')
                base_fname = sanitize_filename(entry['file_path'].stem, prefixes=filename_prefixes)
                entry['filename_override'] = f"{base_fname}-{suffix}"

    print(f"Reprocess plan: {len(plan)} files to convert")

    if dry_run:
        print("\n--- DRY RUN ---")
        for entry in plan:
            fname = entry.get('filename_override') or sanitize_filename(entry['file_path'].stem, prefixes=filename_prefixes)
            print(f"  {entry['file_path'].name}")
            print(f"    -> {entry['output_dir']}/{fname}.md  [type={entry['doc_type']}, cat={entry['source_category']}]")
        return

    for entry in plan:
        file_path = entry['file_path']
        ext = file_path.suffix.lower()
        print(f"Converting: {file_path.name}")
        common = dict(
            source_category=entry['source_category'],
            doc_type=entry.get('doc_type'),
            filename_prefixes=filename_prefixes,
            filename_override=entry.get('filename_override'),
        )

        if ext in SHEET_SUFFIXES:
            convert_sheets(file_path, entry['output_dir'], project_root, **common)


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_report(output_dir: Path) -> None:
    """Generate conversion report."""
    content = []
    content.append(f"# Conversion Report\n")
    content.append(f"**Date:** {TODAY}")
    total = len(results['success']) + len(results['errors'])
    content.append(f"**Total Processed:** {total}")
    content.append(f"**Successful:** {len(results['success'])}")
    content.append(f"**Skipped:** {len(results['skipped'])}")
    content.append(f"**Warnings:** {len(results['warnings'])}")
    content.append(f"**Errors:** {len(results['errors'])}\n")

    if results['errors']:
        content.append("## Errors\n")
        content.append("| File | Error |")
        content.append("|------|-------|")
        for err in results['errors']:
            content.append(f"| {err['file']} | {err['error']} |")

    if results['warnings']:
        content.append("\n## Warnings\n")
        for w in results['warnings']:
            content.append(f"- {w}")

    content.append("\n## Successfully Converted\n")
    for f in sorted(results['success']):
        content.append(f"- {f}")

    with open(output_dir / "conversion-report.md", 'w', encoding='utf-8') as f:
        f.write('\n'.join(content))
    print(f"Generated conversion-report.md (Success: {len(results['success'])}, Errors: {len(results['errors'])})")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Convert Office documents to markdown with YAML front matter (v2.0)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  uv run python convert.py --input ./sources --output ./markdown
  uv run python convert.py --reprocess --project-root /path/to/project
  uv run python convert.py --input ./data.xlsx --output ./output --dry-run
        """
    )
    parser.add_argument("--input", "-i", help="Source directory or file")
    parser.add_argument("--output", "-o", help="Output directory for markdown files")
    parser.add_argument("--readings", type=Path,
                        help="The readings record of --input (read.py's); without it, read.py runs")
    parser.add_argument("--verification", type=Path,
                        help="The notary's record of --input: each ambiguous sheet is rendered "
                             "as it decided (shaping verify --decide, judge.py)")
    parser.add_argument("--type", "-t", choices=["xlsx", "docx", "pptx", "csv", "pdf", "all"], default="all",
                        help="Document type to convert (default: all)")
    parser.add_argument("--reprocess", action="store_true",
                        help="Walk sources/ recursively, convert all to library/")
    parser.add_argument("--category", help="Filter reprocess to specific category")
    parser.add_argument("--project-root", help="Project root directory")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would be converted without writing")
    parser.add_argument("--no-report", action="store_true", help="Skip generating conversion report")
    parser.add_argument("--extractors-dir", help="Directory containing custom extractor modules")
    parser.add_argument("--routing", help="Path to routing.yaml for pattern-based categorization")

    args = parser.parse_args()

    # Load custom extractors
    if args.extractors_dir:
        load_extractors_from_dir(args.extractors_dir)

    # Determine project root
    if args.project_root:
        project_root = Path(args.project_root).resolve()
    else:
        project_root = Path.cwd()

    print("=" * 60)
    print("Document Converter v2.0")
    print("=" * 60)
    print(f"Project root: {project_root}")

    if args.reprocess:
        print(f"Mode: REPROCESS (sources/ -> library/)")
        if args.category:
            print(f"Category filter: {args.category}")
        print("=" * 60)
        run_reprocess(project_root, dry_run=args.dry_run, category=args.category)
    else:
        if not args.input or not args.output:
            parser.error("--input and --output are required unless using --reprocess")

        input_path = Path(args.input).resolve()
        output_path = Path(args.output).resolve()

        if not input_path.exists():
            print(f"Error: Input path does not exist: {input_path}")
            sys.exit(1)
        if (args.readings or args.verification) and not input_path.is_file():
            parser.error("--readings and --verification are records of one --input file")
        if args.verification and not args.readings:
            parser.error("--verification renders the readings it verified: give --readings")

        output_path.mkdir(parents=True, exist_ok=True)

        # A1: Load routing config if --routing provided
        routing_config = None
        filename_prefixes = []
        if args.routing:
            routing_path = Path(args.routing).resolve()
            if routing_path.exists():
                with open(routing_path) as rf:
                    routing_config = yaml.safe_load(rf) or {}
                filename_prefixes = routing_config.get('filename_prefixes', [])

        print(f"Input: {input_path}")
        print(f"Output: {output_path}")
        print(f"Type: {args.type}")
        if routing_config:
            print(f"Routing: {args.routing}")
        print("=" * 60)

        files_to_convert = []
        if input_path.is_file():
            files_to_convert.append(input_path)
        else:
            patterns = {
                "xlsx": ["*.xlsx", "*.xlsm", "*.xls"],
                "docx": ["*.docx"],
                "pptx": ["*.pptx"],
                "csv": ["*.csv", "*.tsv"],
                "pdf": ["*.pdf"],
                "all": [f"*{s}" for s in sorted(SHEET_SUFFIXES)] + ["*.docx", "*.pptx", "*.pdf"]
            }
            for pattern in patterns[args.type]:
                files_to_convert.extend(input_path.rglob(pattern))

        print(f"\nFound {len(files_to_convert)} files to convert\n")

        for file_path in files_to_convert:
            ext = file_path.suffix.lower()
            print(f"Converting: {file_path.name}")

            # Resolve routing for this file
            route_info = {'source_category': None, 'doc_type': None, 'output_subdir': None}
            if routing_config:
                sources_dir = project_root / "sources"
                route_info = resolve_route(file_path, sources_dir, routing_config)

            common = dict(
                source_category=route_info.get('source_category'),
                doc_type=route_info.get('doc_type'),
                filename_prefixes=filename_prefixes or None,
            )
            # Use routed output dir if available, else CLI output
            out_dir = output_path
            if route_info.get('output_subdir'):
                out_dir = project_root / "library" / route_info['output_subdir']

            if ext in SHEET_SUFFIXES:
                convert_sheets(file_path, out_dir, project_root, readings=args.readings,
                               verification=args.verification, **common)
            elif ext in DOCUMENT_SUFFIXES:
                convert_document(file_path, out_dir, project_root, readings=args.readings,
                                 verification=args.verification, **common)
            elif input_path.is_file():
                # asked for by name, a file left unconverted is an error (R16-12)
                results["errors"].append({"file": str(file_path), "error":
                                          "convert.py renders sheets, documents and presentations; prepare.py routes the rest"})
            else:
                results["skipped"].append(str(file_path))

    if not args.dry_run and not args.no_report:
        print("\nGenerating report...")
        report_dir = project_root / "workbench" if args.reprocess else Path(args.output).resolve()
        report_dir.mkdir(parents=True, exist_ok=True)
        generate_report(report_dir)

    print("\n" + "=" * 60)
    print("Conversion complete!")
    print(f"  Successful: {len(results['success'])}")
    print(f"  Skipped: {len(results['skipped'])}")
    print(f"  Warnings: {len(results['warnings'])}")
    print(f"  Errors: {len(results['errors'])}")
    print("=" * 60)
    # a file not converted is never a green run
    sys.exit(1 if results["errors"] else 0)


if __name__ == "__main__":
    main()
