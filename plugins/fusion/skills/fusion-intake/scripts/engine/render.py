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

import os
import shlex
import subprocess
import urllib.error
import urllib.request
from collections.abc import Iterator, Sequence
from pathlib import Path

from classify import classify
from document_md import render as render_document
from document_md import rendered_from
from sheets_md import SHEET_SUFFIXES, RecordError, render, sha256, waiting

__all__ = [
    "DOCUMENT_SUFFIXES",
    "SHEET_SUFFIXES",
    "Offline",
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


class Offline(RecordError):
    """The readers' libraries are not installed and their index cannot be
    reached: the message holds the command to run once online (C13)."""


def _reachable(index: str) -> bool:
    """an answer of any status is a reachable index; no answer is offline"""
    try:
        urllib.request.urlopen(index, timeout=10).close()
    except urllib.error.HTTPError:
        return True
    except (urllib.error.URLError, OSError):
        return False
    return True


def _libraries() -> None:
    """After a failed read: were the readers' libraries what failed? uv and
    read.py share exit 2, so uv is asked again on its own; a failure there is
    offline when the index gives no answer (C13), uv's own reason otherwise."""
    run = subprocess.run(
        ["uv", "sync", "--quiet", "--script", str(READ)],
        capture_output=True,
        text=True,
        check=False,
    )
    if run.returncode == 0:
        return
    # uv's own setting, as uv reads it: the index it failed to reach
    index = (
        os.environ.get("UV_DEFAULT_INDEX")
        or os.environ.get("UV_INDEX_URL")
        or "https://pypi.org/simple"
    )
    if not _reachable(index):
        command = f"uv sync --script {shlex.quote(str(READ))}"
        raise Offline(
            f"the readers' libraries are not installed and {index} cannot be "
            f"reached. Once online, run: {command}"
        )
    why = (run.stderr.strip().splitlines() or [f"uv exited {run.returncode}"])[-1]
    raise RecordError(f"the readers' libraries could not be installed ({why})")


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
        check=False,
    )
    if run.returncode != 0:
        _libraries()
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
