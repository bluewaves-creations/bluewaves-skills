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

import re
import shlex
import subprocess
import urllib.error
import urllib.parse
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


# uv names the URL it could not fetch: for a locked script, the URL its lock recorded
_FETCH = re.compile(r"Failed to fetch: (\S+)")


_USERINFO = re.compile(r"(\w[\w+.-]*://)[^/@\s]+@")


def _bare(url: str) -> str:
    """the URL without any user:password@ (it must not reach a log), its port kept"""
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    if ":" in host:
        host = f"[{host}]"  # an IPv6 literal keeps its brackets
    netloc = f"{host}:{parts.port}" if parts.port else host
    return urllib.parse.urlunsplit(parts._replace(netloc=netloc))


def _reachable(url: str) -> bool:
    """an answer of any status is a reachable index; no answer is offline"""
    # Proxies as uv sees them: the environment only, read now (urlopen keeps the first ones
    # it saw, and on macOS would add the system's, which uv ignores).
    proxies = urllib.request.ProxyHandler(urllib.request.getproxies_environment())
    try:
        urllib.request.build_opener(proxies).open(url, timeout=10).close()
    except urllib.error.HTTPError:
        return True
    except urllib.error.URLError as error:
        # A proxy that refuses the tunnel (4xx) answered for the index; one that fails it
        # (5xx) is up with no way out. http.client words both "Tunnel connection failed".
        tunnel = re.match(r"Tunnel connection failed: (\d{3})", str(error.reason))
        return bool(tunnel) and int(tunnel[1]) < 500
    except (OSError, ValueError):
        return False
    return True


def _libraries() -> None:
    """After a failed read: were the readers' libraries what failed? uv and
    read.py share exit 2, so uv is asked again on its own. Offline (C13) is
    uv failing to fetch a URL that gives no answer; any other failure is uv's
    own reason."""
    run = subprocess.run(
        ["uv", "sync", "--locked", "--quiet", "--script", str(READ)],
        capture_output=True,
        text=True,
        check=False,
    )
    if run.returncode == 0:
        return
    fetched = _FETCH.search(run.stderr)
    if fetched and not _reachable(_bare(fetched[1])):
        index = urllib.parse.urlsplit(fetched[1]).hostname
        command = f"uv sync --locked --script {shlex.quote(str(READ))}"
        raise Offline(
            f"the readers' libraries are not installed and {index} cannot be "
            f"reached. Once online, run: {command}"
        )
    why = (run.stderr.strip().splitlines() or [f"uv exited {run.returncode}"])[0]
    why = _USERINFO.sub(r"\1", why)  # uv's line may quote a credentialed index URL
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
            "--locked",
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
