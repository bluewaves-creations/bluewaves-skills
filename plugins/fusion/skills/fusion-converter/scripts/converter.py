#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "PyYAML>=6.0",
#   "pymupdf>=1.28.2,<2",  # 2.x: fewer wheels, an ML runtime never called (ADR)
#   "pillow>=10.0.0",
# ]
# ///
"""fusion-converter: any document to faithful Markdown, anywhere, through Fusion's engine.

doc-converter v9.1.3's command line, standalone. Workbooks, delimited text, documents
and presentations are read by every reader of the engine and rendered from their
readings: written here. Everything else (PDF, legacy office, html, images, mail) is
staged in a work dir apart from the person's folders, as pages and images for the
agent to reconstruct (references/reconstruct.md); `check` then holds the agent's
document to the seed, `cleanup` removes the work dir. A file is written beside its
source, or under the folder named; a batch under `converted/` beside its input. An
existing document is never replaced without `--overwrite`, a source never touched.
Inside a Fusion bucket nothing is converted: fusion-intake owns conversion there.

    uv run --locked converter.py convert --input ./budget.xlsx
    uv run --locked converter.py convert --input ./reports --dry-run
    uv run --locked converter.py check --manifest <run_dir>/manifest.json
    uv run --locked converter.py cleanup --run-dir <run_dir>

Exit codes: 0 done, 1 a file not converted, 2 usage, 3 the readers' libraries cannot
be installed offline (the command to run is printed), 4 inside a Fusion bucket.

`converted_date` is today, or the day `SOURCE_DATE_EPOCH` names, so a build can be
reproduced byte for byte (reproducible-builds.org).
"""

import argparse
import itertools
import json
import os
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from collections.abc import Iterable, Sequence
from datetime import UTC, datetime
from pathlib import Path

import yaml

# the engine renders in this process; its readers run in their own (read.py, through
# uv), each with the dependencies its PEP 723 header names
sys.path.insert(0, str(Path(__file__).resolve().parent / "engine"))
import stage
from render import (
    DOCUMENT_SUFFIXES,
    SHEET_SUFFIXES,
    Offline,
    RecordError,
    document_body,
    document_fields,
    read_record,
    sheet_fields,
    sheets_body,
    waiting,
)
from sheets_md import check_source, text

PRESENTATION_SUFFIXES = {".pptx", ".odp", ".ppt", ".key"}
ENGINE_SUFFIXES = SHEET_SUFFIXES | DOCUMENT_SUFFIXES
STAGED_SUFFIXES = (
    stage.LIBREOFFICE_EXTS
    | {".pdf"}
    | stage.IMAGE_EXTS
    | stage.TIFF_EXTS
    | stage.MAIL_EXTS
)
CONVERTIBLE = ENGINE_SUFFIXES | STAGED_SUFFIXES
WORK_PREFIX = "fusion-converter-"
TOOL = "fusion-converter"
REPORT = "conversion-report.md"
# the report's second line: how a later run knows the file is its own to replace
REPORT_MARK = "<!-- written by fusion-converter -->"
OFFLINE, IN_A_BUCKET = 3, 4
SEED_KEPT = (
    "source_file",
    "source_path",
    "source_category",
    "converted_date",
    "format_version",
)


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
        # outside a sources/ folder: no category to read from the path
        return "reference"

    # Use first directory component as category if it exists
    if len(parts) > 1:
        return parts[0].lower().rstrip("s")  # e.g., "scorecards" -> "scorecard"

    return "reference"


def classify_type(file_path: Path, source_category: str) -> str:
    """Map source_category and filename to YAML type."""
    ext = file_path.suffix.lower()
    if ext in PRESENTATION_SUFFIXES:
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
    content.append("# Conversion Report")
    content.append(REPORT_MARK + "\n")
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
        f.write("\n".join(content) + "\n")


# ---------------------------------------------------------------------------
# Standalone conversion
# ---------------------------------------------------------------------------


class InABucket(Exception):
    """A path inside a Fusion bucket: fusion-intake converts there, never this skill."""


def bucket_of(path: Path) -> Path | None:
    """The Fusion bucket holding `path` (BUCKET.md and LEDGER.md at its root), if any."""
    for folder in (path, *path.parents):
        if (folder / "BUCKET.md").is_file() and (folder / "LEDGER.md").is_file():
            return folder
    return None


def _refuse_buckets(paths: Iterable[Path]) -> None:
    for path in paths:
        root = bucket_of(path)
        if root is not None:
            raise InABucket(
                f"{path} is inside the Fusion bucket {root}: fusion-intake owns "
                "conversion there (drop the files in its inbox/ and run fusion-intake); "
                "nothing was converted"
            )


def _hidden(rel: Path) -> bool:
    # dot files and folders, and the lock files Office leaves beside an open document
    return any(part.startswith((".", "~$")) for part in rel.parts)


def _name(src: Path) -> str:
    return sanitize_filename(src.stem) or "document"


def plan(inputs: Sequence[Path], output: Path | None = None) -> dict:
    """What a run converts: `pairs` (source, document), `skipped` (files left to
    fusion-intake: inside a bucket below a folder named), `errors` (what was named and
    cannot be converted), `root` (where documents go), `batch`. A single file goes
    beside itself or into `output`; a batch keeps its folders under `output`, else
    under `converted/` beside its input. Every document path is unique, the batch's
    report name reserved: a name two sources share gets the extension, then a number."""
    inputs = list(dict.fromkeys(Path(i).expanduser().resolve() for i in inputs))
    output = Path(output).expanduser().resolve() if output else None
    errors, skipped = [], []
    for missing in (i for i in inputs if not i.exists()):
        errors.append(
            {"file": str(missing), "error": f"{missing}: no such file or folder"}
        )
    inputs = [i for i in inputs if i.exists()]
    if not inputs:
        return {
            "pairs": [],
            "skipped": [],
            "errors": errors,
            "root": None,
            "batch": False,
        }
    batch = len(inputs) > 1 or inputs[0].is_dir()
    common = Path(os.path.commonpath([i if i.is_dir() else i.parent for i in inputs]))
    if output is not None:
        root = output
    elif not batch:
        root = inputs[0].parent
    elif len(inputs) == 1:
        root = inputs[0].parent / "converted"
    else:
        root = common / "converted"
    files = []
    for i in inputs:
        if i.is_dir():
            files += [
                f
                for f in sorted(i.rglob("*"))
                if f.is_file()
                and f.suffix.lower() in CONVERTIBLE
                and not _hidden(f.relative_to(i))
                and not f.is_relative_to(root)
            ]
            skipped += [
                {
                    "file": str(f),
                    "reason": f"inside the output folder {root}: left as it is",
                }
                for f in sorted(i.rglob("*"))
                if f.is_file()
                and f.suffix.lower() in CONVERTIBLE
                and not _hidden(f.relative_to(i))
                and f.is_relative_to(root)
            ]
        elif i.suffix.lower() in CONVERTIBLE:
            files.append(i)
        else:
            known = ", ".join(sorted(CONVERTIBLE))
            errors.append(
                {
                    "file": str(i),
                    "error": f"{i.name}: not a format this converts ({known})",
                }
            )
    kept = []
    for f in dict.fromkeys(files):
        bucket = bucket_of(f.resolve().parent)
        if bucket is None:
            kept.append(f)
        else:
            skipped.append(
                {
                    "file": str(f),
                    "reason": f"inside the Fusion bucket {bucket}: fusion-intake owns "
                    "its conversion",
                }
            )
    if not kept and not errors:
        left_out = any(root.is_relative_to(i) for i in inputs if i.is_dir())
        errors.append(
            {
                "file": ", ".join(str(i) for i in inputs),
                "error": "nothing to convert: no file of a format this converts"
                + (" outside the output folder" if left_out else "")
                + (
                    " and outside a Fusion bucket"
                    if any("Fusion bucket" in s["reason"] for s in skipped)
                    else ""
                ),
            }
        )
    folder = {f: root / f.parent.relative_to(common) if batch else root for f in kept}
    shared = defaultdict(int)
    for f in kept:
        shared[(folder[f], _name(f))] += 1
    taken = {root / REPORT} if batch else set()
    pairs = []
    for f in kept:
        stem = _name(f)
        if shared[(folder[f], stem)] > 1:
            stem = f"{stem}-{f.suffix.lower().lstrip('.')}"
        out, n = folder[f] / f"{stem}.md", 2
        while out in taken:
            out, n = folder[f] / f"{stem}-{n}.md", n + 1
        taken.add(out)
        pairs.append((f, out))
    return {
        "pairs": pairs,
        "skipped": skipped,
        "errors": errors,
        "root": root,
        "batch": batch,
    }


def _engine_document(
    src: Path,
    out: Path,
    project_root: Path,
    readings: Path | None,
    dialect: Sequence[str],
) -> str | None:
    """The document of a file the engine reads, written at `out`; the reason when not.
    A delimiter or code page the readers could not settle waits for a person's pick:
    no document is written without its cells."""
    if dialect and src.suffix.lower() not in {".csv", ".tsv"}:
        return f"--dialect is for delimited text (csv, tsv), not {src.name}"
    with tempfile.TemporaryDirectory(prefix=WORK_PREFIX) as tmp:
        try:
            record = readings or read_record(src, Path(tmp), dialect)
            pending = waiting(record) if src.suffix.lower() in SHEET_SUFFIXES else None
        except Offline:
            raise  # its own exit: the command to run once online
        except RecordError as exc:
            return str(exc)
        except Exception as exc:  # noqa: BLE001 — one file's failure, never the batch's
            return f"{src.name}: not read ({type(exc).__name__}: {exc})"
        if pending:
            kind, picks = pending
            options = ", ".join(stage.dialect_option(pick) for pick in picks)
            return (
                f"{src.name}: its {kind} waits for a person's pick — show them the "
                f"file's first lines, ask which reads it, then run the conversion "
                f"again with it ({options})"
            )
        write = (
            convert_sheets if src.suffix.lower() in SHEET_SUFFIXES else convert_document
        )
        before = len(results["errors"])
        ok = write(
            src, out.parent, project_root, readings=record, filename_override=out.stem
        )
    return None if ok else results["errors"].pop(before)["error"]


def _staged_for_agent(src: Path, out: Path, project_root: Path) -> dict:
    """The work dir the agent reconstructs `src` from, apart from the person's
    folders: its manifest.json names the document to write and its seed."""
    work = Path(tempfile.mkdtemp(prefix=WORK_PREFIX))
    try:
        if src.suffix.lower() in stage.TIFF_EXTS:
            with tempfile.TemporaryDirectory(prefix=WORK_PREFIX) as tmp:
                png = Path(tmp) / f"{src.stem}.png"
                stage.tiff_to_png(src, png)
                staged = stage.stage(png, work)
        else:
            staged = stage.stage(src, work)
    except BaseException:
        shutil.rmtree(work, ignore_errors=True)
        raise
    pdf = staged["intermediate_pdf"]
    manifest = {
        "tool": TOOL,
        "path": staged["path"],
        "source": str(src),
        "run_dir": str(work),
        "output_file": str(out),
        "front_matter_seed": _front(src, project_root, None, None),
        "page_count": staged["page_count"],
        "pages": staged["pages"],
        "images": [str(p) for p in staged["images"]],
        "attachments": [str(work / name) for name in staged["attachments"]],
        "intermediate_pdf": str(pdf) if pdf else None,
    }
    path = work / "manifest.json"
    path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {"source": str(src), "output": str(out), "manifest": str(path)}


def _write_report(
    root: Path, done: list, needs_agent: list, errors: list
) -> str | None:
    """The batch's conversion-report.md, unless a file of that name is already there and
    is not one this script wrote: a person's file is never replaced, nor written
    through a link to somewhere else."""
    path = root / REPORT
    if path.is_symlink():
        return None
    if path.exists():
        try:
            head = path.read_bytes()[:200] if path.is_file() else b""
        except OSError:
            head = b""
        if REPORT_MARK.encode() not in head:
            return None
    results["success"][:] = [d["output"] for d in done]
    results["errors"][:] = errors
    results["skipped"][:] = [n["source"] for n in needs_agent]
    results["warnings"][:] = [
        f"{n['source']}: staged for the agent, its document still to write"
        for n in needs_agent
    ]
    root.mkdir(parents=True, exist_ok=True)
    generate_report(root)
    return str(path)


def convert(
    inputs: Sequence[Path],
    output: Path | None = None,
    *,
    readings: Path | None = None,
    dialect: Sequence[str] = (),
    overwrite: bool = False,
    dry_run: bool = False,
    report: bool = True,
    project_root: Path | None = None,
) -> dict:
    """Every file the inputs hold converted, or staged for the agent; nothing inside
    a Fusion bucket (InABucket when one is named, skipped when found below a folder),
    nothing over an existing document without `overwrite`. Each file fails alone. When
    the readers' libraries cannot be installed offline, the run stops there: what was
    done and staged is reported with `offline`, the command to run once online."""
    for found in results.values():
        found.clear()
    paths = [Path(i).expanduser().resolve() for i in inputs]
    _refuse_buckets(paths + ([Path(output).expanduser().resolve()] if output else []))
    planned = plan(paths, output)
    pairs, errors = planned["pairs"], planned["errors"]
    _refuse_buckets(out for _, out in pairs)
    if dry_run:
        return {
            "plan": [
                {"source": str(s), "output": str(o)}
                | ({"exists": True} if o.exists() else {})
                for s, o in pairs
            ],
            "skipped": planned["skipped"],
            "errors": errors,
        }
    project_root = Path(project_root).resolve() if project_root else Path.cwd()
    done, needs_agent, warnings, offline = [], [], [], None
    for src, out in pairs:
        print(f"Converting: {src}", file=sys.stderr)
        if out.exists() and not overwrite:
            reason = (
                f"{out} exists — never replaced without a yes: ask the person, then run "
                "again with --overwrite (or name another --output)"
            )
        elif src.suffix.lower() in ENGINE_SUFFIXES:
            try:
                reason = _engine_document(src, out, project_root, readings, dialect)
            except Offline as exc:
                offline = str(exc)
                break
            if reason is None:
                done.append({"source": str(src), "output": str(out)})
        elif readings or dialect:
            reason = f"--readings and --dialect are for what the engine reads, not {src.name}"
        else:
            try:
                needs_agent.append(_staged_for_agent(src, out, project_root))
                reason = None
            except stage.StageError as exc:
                reason = str(exc)
            except Exception as exc:  # noqa: BLE001 — one file's failure, never the batch's
                reason = f"{src.name}: not staged ({type(exc).__name__}: {exc})"
        if reason is not None:
            errors.append({"file": str(src), "error": reason})
    report_path = None
    if report and planned["batch"] and pairs and offline is None:
        report_path = _write_report(planned["root"], done, needs_agent, errors)
        if report_path is None:
            warnings.append(
                f"{planned['root'] / REPORT} exists and is not a report this wrote: "
                "left as it is, no report written"
            )
    result = {
        "done": done,
        "needs_agent": needs_agent,
        "skipped": planned["skipped"],
        "errors": errors,
        "warnings": warnings,
        "report": report_path,
    }
    return result | ({"offline": offline} if offline else {})


def _front_matter(path: Path) -> dict | None:
    content = path.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        return None
    parts = content.split("---\n", 2)
    if len(parts) < 3:
        return None
    try:
        meta = yaml.safe_load(parts[1])
    except yaml.YAMLError:
        return None
    return {**meta, "\0body": parts[2]} if isinstance(meta, dict) else None


def check(manifest: Path) -> list[str]:
    """What the agent's document lacks against its manifest; empty when it holds."""
    try:
        staged = json.loads(Path(manifest).read_text(encoding="utf-8"))
        out, seed = Path(staged["output_file"]), staged["front_matter_seed"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"{manifest}: not a fusion-converter manifest ({exc})"]
    if not out.is_file():
        return [f"not written: {out}"]
    meta = _front_matter(out)
    if meta is None:
        return [f"{out}: no YAML front matter"]
    problems = [
        f"{key} missing from the front matter" for key in seed if not meta.get(key)
    ]
    problems += [
        f"{key} differs from the seed ({seed[key]!r})"
        for key in SEED_KEPT
        if meta.get(key) and str(meta[key]) != str(seed[key])
    ]
    body = [
        ln
        for ln in meta["\0body"].splitlines()
        if ln.strip() and not ln.startswith("# ")
    ]
    if not body:
        problems.append(f"{out}: the body is empty")
    return problems


def cleanup(run_dir: Path) -> None:
    """Remove a work dir this script made, and nothing else."""
    run = Path(run_dir).resolve()
    manifest = run / "manifest.json"
    try:
        tool = json.loads(manifest.read_text(encoding="utf-8")).get("tool")
    except (OSError, ValueError, AttributeError):
        tool = None
    if not (run.is_dir() and run.name.startswith(WORK_PREFIX) and tool == TOOL):
        raise ValueError(f"{run} is not a fusion-converter work dir: left as it is")
    shutil.rmtree(run)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _say(payload: dict) -> None:
    print(json.dumps(payload, indent=2, ensure_ascii=False))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert documents to Markdown with YAML front matter, anywhere "
        "but inside a Fusion bucket",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser(
        "convert", help="convert files or folders (or stage them for the agent)"
    )
    p.add_argument(
        "--input",
        "-i",
        nargs="+",
        action="extend",
        required=True,
        type=Path,
        help="files or folders to convert",
    )
    p.add_argument(
        "--output",
        "-o",
        type=Path,
        help="folder for the documents (default: beside a single file, "
        "converted/ beside a batch)",
    )
    p.add_argument(
        "--readings",
        type=Path,
        help="the readings record of one --input file (read.py's)",
    )
    p.add_argument(
        "--dialect",
        action="append",
        default=[],
        help="a delimiter or code page a person picked, as an error lists it",
    )
    p.add_argument(
        "--overwrite",
        action="store_true",
        help="replace existing documents (only after the person said yes)",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="list each source and its document, write nothing",
    )
    p.add_argument(
        "--project-root",
        type=Path,
        help="the folder source_path is relative to (default: cwd)",
    )
    p.add_argument(
        "--no-report", action="store_true", help="no conversion-report.md for a batch"
    )
    p = sub.add_parser("check", help="hold the agent's document to its manifest")
    p.add_argument("--manifest", required=True, type=Path)
    p = sub.add_parser("cleanup", help="remove a work dir this script made")
    p.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args(argv)

    if args.cmd == "check":
        problems = check(args.manifest)
        _say({"ok": not problems, "problems": problems})
        return 1 if problems else 0
    if args.cmd == "cleanup":
        try:
            cleanup(args.run_dir)
        except ValueError as exc:
            _say({"ok": False, "error": str(exc)})
            return 1
        _say({"ok": True, "removed": str(args.run_dir.resolve())})
        return 0

    one_file = len(args.input) == 1 and args.input[0].is_file()
    if (args.readings or args.dialect) and not one_file:
        parser.error("--readings and --dialect belong to one --input file")
    try:
        result = convert(
            args.input,
            args.output,
            readings=args.readings,
            dialect=args.dialect,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            report=not args.no_report,
            project_root=args.project_root,
        )
    except InABucket as exc:
        _say({"refused": str(exc)})
        return IN_A_BUCKET
    _say(result)
    if "offline" in result:
        return OFFLINE
    # a file not converted is never a green run
    return 1 if result["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
