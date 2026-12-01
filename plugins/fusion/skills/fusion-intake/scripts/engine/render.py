#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""The engine's two calls for fusion-intake's convert.py. `read_record` reads
a workbook, delimited text (csv, tsv), a flowing document (docx, odt, rtf) or
a presentation (pptx, odp) by every reader into its readings record
(`read.py`); the record alone is then rendered, every cell as the file stores
it (`sheets_md.py`), each sheet's form classified from its own structure
(`classify.py`), a document's blocks as its structural reader read them
(`document_md.py`). Nothing here writes a document: convert.py does."""

import subprocess
from collections.abc import Iterator, Sequence
from pathlib import Path

from classify import classify
from document_md import render as render_document
from document_md import rendered_from
from sheets_md import SHEET_SUFFIXES, RecordError, render, sha256, waiting

__all__ = [
    "DOCUMENT_SUFFIXES",
    "SHEET_SUFFIXES",
    "RecordError",
    "document_body",
    "document_fields",
    "read_record",
    "sheet_fields",
    "sheets_body",
    "waiting",
]

READ = Path(__file__).with_name("read.py")
# flowing documents and presentations: read twice, rendered from their readings
DOCUMENT_SUFFIXES = frozenset({".docx", ".odt", ".rtf", ".pptx", ".odp"})


# ---------------------------------------------------------------------------
# Sheets: workbooks and delimited text, rendered from their readings
# ---------------------------------------------------------------------------


def read_record(file_path: Path, out: Path, dialect: Sequence[str] = ()) -> Path:
    """`file_path` read by `read.py` into a readings record under `out`; a
    delimited file under the delimiter or code page a person picked
    (`dialect`, as `read.py --dialect` takes it)."""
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
            *(arg for pick in dialect for arg in ("--dialect", pick)),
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
