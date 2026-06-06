#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "openpyxl>=3.1.0",
#   "python-docx>=1.1.0",
#   "python-pptx>=0.6.23",
#   "PyYAML>=6.0",
# ]
#
# [tool.uv.optional-dependencies]
# pdf = ["pymupdf>=1.24.0", "pdfplumber>=0.11.0"]
# test = ["pytest>=8.0"]
# ///
"""
Document Conversion Script v2.0
Converts XLSX, DOCX, PPTX, and CSV files to markdown with YAML front matter.
Features: extensible extractor registry, progressive disclosure, column pruning.

Usage:
    uv run python convert.py --input ./sources --output ./markdown
    uv run python convert.py --reprocess --project-root /path/to/project
    uv run python convert.py --input ./data.xlsx --output ./output --dry-run
"""

import argparse
import csv
import fnmatch
import os
import re
import sys
import yaml
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple

import openpyxl
from docx import Document
from pptx import Presentation

# Optional PDF support (A5: pymupdf with pdfplumber fallback)
HAS_PDF = False
HAS_PDFPLUMBER = False
try:
    import fitz  # pymupdf
    HAS_PDF = True
except ImportError:
    pass

if not HAS_PDF:
    try:
        import pdfplumber
        HAS_PDFPLUMBER = True
    except ImportError:
        pass

TODAY = datetime.now().strftime("%Y-%m-%d")

results = {
    "success": [],
    "skipped": [],
    "warnings": [],
    "errors": []
}

EXCEL_ERRORS = {"#REF!", "#N/A", "#VALUE!", "#DIV/0!", "#NULL!", "#NAME?", "#NUM!"}


# ---------------------------------------------------------------------------
# Infrastructure functions
# ---------------------------------------------------------------------------

def sanitize_cell_errors(value) -> Any:
    """Replace Excel error values with empty string."""
    if isinstance(value, str) and value.strip() in EXCEL_ERRORS:
        return ""
    return value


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

    name = re.sub(r'\.(xlsx|docx|pptx|csv|pdf)$', '', name, flags=re.IGNORECASE)
    name = name.lower()
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'\s+', '-', name.strip())
    name = re.sub(r'-+', '-', name)
    name = name.strip('-')
    return name[:60] if len(name) > 60 else name


def cell_to_string(cell) -> str:
    """Convert cell value to markdown-safe string, sanitizing errors."""
    cell = sanitize_cell_errors(cell)
    if cell is None:
        return ''
    if isinstance(cell, (int, float)):
        if isinstance(cell, float) and cell == int(cell):
            return str(int(cell))
        if isinstance(cell, float):
            return f"{cell:.4f}".rstrip('0').rstrip('.')
        return str(cell)
    if isinstance(cell, datetime):
        return cell.strftime('%Y-%m-%d')
    text = str(cell)
    text = text.replace('|', '\\|')
    text = text.replace('\n', '<br>')
    return text.strip()


def prune_empty_columns(rows: List[List]) -> List[List]:
    """Drop columns where ALL cells are None/empty."""
    if not rows:
        return rows
    col_count = max(len(row) for row in rows)
    if col_count == 0:
        return rows

    normalized = []
    for row in rows:
        padded = list(row) + [None] * (col_count - len(row))
        normalized.append(padded)

    col_fill = [0] * col_count
    total_rows = len(normalized)
    for col_idx in range(col_count):
        for row in normalized:
            val = row[col_idx]
            val = sanitize_cell_errors(val)
            if val is not None and str(val).strip():
                col_fill[col_idx] += 1

    # Phase 1: Drop columns with zero fill
    keep_cols = [i for i in range(col_count) if col_fill[i] > 0]

    # Phase 2: If still >15 columns, apply sparsity threshold (5% fill rate)
    if len(keep_cols) > 15 and total_rows > 5:
        threshold = max(1, int(total_rows * 0.05))
        dense_cols = [i for i in keep_cols if col_fill[i] >= threshold]
        if len(dense_cols) >= 3:
            keep_cols = dense_cols

    if not keep_cols:
        return []

    return [[row[c] for c in keep_cols] for row in normalized]


def rows_to_table(rows: List[List]) -> str:
    """Convert rows to markdown table with column pruning."""
    if not rows:
        return "*No data*"
    rows = [r for r in rows if any(sanitize_cell_errors(c) is not None and str(sanitize_cell_errors(c)).strip() for c in r)]
    if not rows:
        return "*No data*"

    rows = prune_empty_columns(rows)
    if not rows or not rows[0]:
        return "*No data*"

    col_count = len(rows[0])
    MAX_COLS = 15
    if col_count <= MAX_COLS:
        string_rows = [[cell_to_string(c) for c in row] for row in rows]
        lines = []
        lines.append('| ' + ' | '.join(string_rows[0]) + ' |')
        lines.append('| ' + ' | '.join(['---'] * col_count) + ' |')
        for row in string_rows[1:]:
            lines.append('| ' + ' | '.join(row) + ' |')
    else:
        lines = []
        for chunk_start in range(0, col_count, MAX_COLS):
            chunk_end = min(chunk_start + MAX_COLS, col_count)
            if chunk_start > 0:
                lines.append(f'\n*Columns {chunk_start + 1}-{chunk_end}:*\n')
            chunk_count = chunk_end - chunk_start
            string_rows = [[cell_to_string(row[c]) for c in range(chunk_start, chunk_end)] for row in rows]
            lines.append('| ' + ' | '.join(string_rows[0]) + ' |')
            lines.append('| ' + ' | '.join(['---'] * chunk_count) + ' |')
            for row in string_rows[1:]:
                lines.append('| ' + ' | '.join(row) + ' |')
    return '\n'.join(lines)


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
    if ext == '.pptx':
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

from extractors import find_extractor, load_extractors_from_dir


# ---------------------------------------------------------------------------
# XLSX converter with progressive disclosure
# ---------------------------------------------------------------------------

def convert_xlsx(file_path: Path, output_dir: Path, project_root: Path,
                 source_category: str = None, doc_type: str = None,
                 filename_prefixes: list = None, filename_override: str = None) -> bool:
    """Convert XLSX file to markdown with progressive disclosure."""
    try:
        wb = openpyxl.load_workbook(file_path, data_only=True)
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
            "format_version": "2.0",
        }

        # Check extractor registry
        source_path = compute_source_path(file_path, project_root)
        extractor = find_extractor(file_path, source_category, wb)
        if extractor:
            meta = extractor.extract(wb, file_path.name, source_path=source_path)
            if meta:
                yaml_data.update(meta)
            content = extractor.render_summary(yaml_data, display_name)
            # Append detailed sheet data
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                rows = list(ws.iter_rows(values_only=True))
                non_empty = [r for r in rows if any(sanitize_cell_errors(c) is not None and str(sanitize_cell_errors(c)).strip() for c in r)]
                if non_empty:
                    content += f"\n\n## {sheet_name}\n\n{rows_to_table(rows)}"
        else:
            content = _convert_generic_xlsx(wb, display_name)

        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{filename}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("---\n")
            f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, sort_keys=False))
            f.write("---\n\n")
            f.write(content)

        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


def _convert_generic_xlsx(wb, display_name: str) -> str:
    """Generic XLSX conversion with pruned columns."""
    sections = [f"# {display_name}\n"]
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        non_empty = [r for r in rows if any(sanitize_cell_errors(c) is not None and str(sanitize_cell_errors(c)).strip() for c in r)]
        if non_empty:
            sections.append(f"## {sheet_name}\n")
            sections.append(rows_to_table(rows))
    return '\n\n'.join(sections)


# ---------------------------------------------------------------------------
# DOCX converter
# ---------------------------------------------------------------------------

def convert_docx(file_path: Path, output_dir: Path, project_root: Path,
                 source_category: str = None, doc_type: str = None,
                 filename_prefixes: list = None, filename_override: str = None) -> bool:
    """Convert DOCX file to markdown."""
    try:
        doc = Document(file_path)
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
            "format_version": "2.0",
        }

        content = [f"# {display_name}\n"]
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            style_name = para.style.name.lower() if para.style else ""
            if 'heading 1' in style_name:
                content.append(f"## {text}\n")
            elif 'heading 2' in style_name:
                content.append(f"### {text}\n")
            elif 'heading 3' in style_name:
                content.append(f"#### {text}\n")
            elif 'title' in style_name:
                content.append(f"## {text}\n")
            else:
                content.append(f"{text}\n")

        for table in doc.tables:
            rows = []
            for row in table.rows:
                row_data = [cell.text.strip() for cell in row.cells]
                rows.append(row_data)
            if rows:
                content.append("\n" + rows_to_table(rows) + "\n")

        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{filename}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("---\n")
            f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, sort_keys=False))
            f.write("---\n\n")
            f.write('\n'.join(content))

        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


# ---------------------------------------------------------------------------
# PPTX converter
# ---------------------------------------------------------------------------

def convert_pptx(file_path: Path, output_dir: Path, project_root: Path,
                 source_category: str = None,
                 filename_prefixes: list = None, filename_override: str = None) -> bool:
    """Convert PPTX file to markdown."""
    try:
        prs = Presentation(file_path)
        filename = filename_override or sanitize_filename(file_path.stem, prefixes=filename_prefixes)
        display_name = file_path.stem

        if source_category is None:
            source_category = infer_source_category(file_path, project_root / "sources")

        source_path = compute_source_path(file_path, project_root)

        yaml_data = {
            "title": display_name,
            "type": "presentation",
            "slides_count": len(prs.slides),
            "source_file": file_path.name,
            "source_path": source_path,
            "source_category": source_category,
            "converted_date": TODAY,
            "format_version": "2.0",
        }

        content = [f"# {display_name}\n"]
        content.append(f"*{len(prs.slides)} slides*\n")

        toc = ["## Table of Contents\n"]
        for i, slide in enumerate(prs.slides, 1):
            title = "Untitled Slide"
            if slide.shapes.title:
                title = slide.shapes.title.text.strip() or title
            toc.append(f"{i}. [{title}](#slide-{i})")
        content.append('\n'.join(toc))
        content.append("\n---\n")

        for i, slide in enumerate(prs.slides, 1):
            title = "Untitled Slide"
            if slide.shapes.title:
                title = slide.shapes.title.text.strip() or title
            content.append(f"## Slide {i}: {title}\n")

            texts = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    if shape != slide.shapes.title:
                        texts.append(shape.text.strip())

            if texts:
                for text in texts:
                    lines = text.split('\n')
                    for line in lines:
                        if line.strip():
                            content.append(f"- {line.strip()}")
                content.append("")

            if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
                notes = slide.notes_slide.notes_text_frame.text.strip()
                if notes:
                    content.append(f"\n**Speaker Notes:** {notes}\n")
            content.append("\n---\n")

        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{filename}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("---\n")
            f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, sort_keys=False))
            f.write("---\n\n")
            f.write('\n'.join(content))

        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


# ---------------------------------------------------------------------------
# CSV converter
# ---------------------------------------------------------------------------

def convert_csv(file_path: Path, output_dir: Path, project_root: Path,
                source_category: str = None, doc_type: str = None,
                filename_prefixes: list = None, filename_override: str = None) -> bool:
    """Convert CSV file to markdown."""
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
            "format_version": "2.0",
        }

        with open(file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            rows = list(reader)

        content = f"# {display_name}\n\n"
        if rows:
            content += rows_to_table(rows)
        else:
            content += "*No data*"

        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{filename}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("---\n")
            f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, sort_keys=False))
            f.write("---\n\n")
            f.write(content)

        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


# ---------------------------------------------------------------------------
# PDF converter (optional)
# ---------------------------------------------------------------------------

def convert_pdf(file_path: Path, output_dir: Path, project_root: Path,
                source_category: str = None, doc_type: str = None,
                filename_prefixes: list = None, filename_override: str = None) -> bool:
    """Convert PDF file to markdown (requires pymupdf or pdfplumber)."""
    if not HAS_PDF and not HAS_PDFPLUMBER:
        results["warnings"].append(f"PDF support not available (install pymupdf or pdfplumber): {file_path}")
        return False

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
            "page_count": 0,
            "source_file": file_path.name,
            "source_path": source_path,
            "source_category": source_category,
            "converted_date": TODAY,
            "format_version": "2.0",
        }

        content = [f"# {display_name}\n"]

        # Try pymupdf first, fall back to pdfplumber
        if HAS_PDF:
            doc = fitz.open(file_path)
            yaml_data["page_count"] = len(doc)
            content.append(f"*{len(doc)} pages*\n")
            for i, page in enumerate(doc, 1):
                text = page.get_text().strip()
                if text:
                    content.append(f"## Page {i}\n")
                    content.append(text)
                    content.append("")
            doc.close()
        elif HAS_PDFPLUMBER:
            pdf = pdfplumber.open(file_path)
            yaml_data["page_count"] = len(pdf.pages)
            content.append(f"*{len(pdf.pages)} pages*\n")
            for i, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if text and text.strip():
                    content.append(f"## Page {i}\n")
                    content.append(text.strip())
                    content.append("")
            pdf.close()

        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{filename}.md"
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("---\n")
            f.write(yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, sort_keys=False))
            f.write("---\n\n")
            f.write('\n'.join(content))

        results["success"].append(str(output_file))
        return True
    except Exception as e:
        results["errors"].append({"file": str(file_path), "error": str(e)})
        return False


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
        if ext not in ('.xlsx', '.docx', '.pptx', '.csv', '.pdf'):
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

        if ext == '.xlsx':
            convert_xlsx(file_path, entry['output_dir'], project_root, **common)
        elif ext == '.docx':
            convert_docx(file_path, entry['output_dir'], project_root, **common)
        elif ext == '.pptx':
            convert_pptx(file_path, entry['output_dir'], project_root,
                        source_category=entry['source_category'],
                        filename_prefixes=filename_prefixes,
                        filename_override=entry.get('filename_override'))
        elif ext == '.csv':
            convert_csv(file_path, entry['output_dir'], project_root, **common)
        elif ext == '.pdf':
            convert_pdf(file_path, entry['output_dir'], project_root, **common)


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
                "xlsx": ["*.xlsx"],
                "docx": ["*.docx"],
                "pptx": ["*.pptx"],
                "csv": ["*.csv"],
                "pdf": ["*.pdf"],
                "all": ["*.xlsx", "*.docx", "*.pptx", "*.csv", "*.pdf"]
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

            if ext == '.xlsx':
                convert_xlsx(file_path, out_dir, project_root, **common)
            elif ext == '.docx':
                convert_docx(file_path, out_dir, project_root, **common)
            elif ext == '.pptx':
                convert_pptx(file_path, out_dir, project_root,
                            source_category=common.get('source_category'),
                            filename_prefixes=filename_prefixes or None)
            elif ext == '.csv':
                convert_csv(file_path, out_dir, project_root, **common)
            elif ext == '.pdf':
                convert_pdf(file_path, out_dir, project_root, **common)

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


if __name__ == "__main__":
    main()
