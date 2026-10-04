#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pymupdf>=1.24.0",
#   "pillow>=10.0",
#   "ocrmac>=1.0.1; sys_platform == 'darwin'",
# ]
# ///
"""Read a source with every independent reader available — no reconciling.

Writes one readings record (`shaping.readings/1`) for the notary
(`shaping verify`) to align, reconcile and stamp. Each available reader
reads every unit alone; a unit no reader could read is still listed, with
no readings, so nothing goes silently missing.

    uv run <doc-converter>/scripts/read.py --input rapport.pdf --out rapport.readings.json \
        [--policy local-only|local-preferred|cloud-ok]

Exit: 0 written · 1 the source could not be read (unreadable, encrypted) · 2 no reader for its type.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))

from readers import SPACE, apple_vision, textlayer  # noqa: E402

SCHEMA = "shaping.readings/1"
POLICIES = ("local-only", "local-preferred", "cloud-ok")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Unreadable(Exception):
    """A supported source that cannot be read; the message is the reason."""


def read_pdf(path: Path) -> list[dict]:
    with pymupdf.open(path) as doc:
        # an encrypted PDF opens but refuses every page load — refuse up front
        if doc.needs_pass:
            raise Unreadable("encrypted")
        count = doc.page_count
    per_reader = [textlayer.read_pdf(path)]
    if apple_vision.available():
        per_reader.append(apple_vision.read_pdf(path))
    return [
        {"id": f"p{n}", "kind": "page",
         "readings": [r[n] for r in per_reader if n in r]}
        for n in range(1, count + 1)
    ]


READERS = {".pdf": read_pdf}


def _write_atomic(out: Path, payload: dict) -> None:
    # a half-written record would read as a document with missing pages
    tmp = out.with_name(f".{out.name}.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--policy", choices=POLICIES, default="local-preferred")
    args = ap.parse_args(argv)

    reader = READERS.get(args.input.suffix.lower())
    if reader is None:
        print(f"read.py: {args.input.name}: no reader for this type", file=sys.stderr)
        return 2
    try:
        units = reader(args.input)
    except Unreadable as exc:
        print(f"read.py: {args.input.name}: {exc}", file=sys.stderr)
        return 1
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, FileNotFoundError, IsADirectoryError) as exc:
        print(f"read.py: {args.input.name}: unreadable ({exc})", file=sys.stderr)
        return 1
    _write_atomic(args.out, {
        "schema": SCHEMA,
        "space": SPACE,
        "policy": args.policy,
        "source": {"path": str(args.input), "sha256": _sha256(args.input)},
        "units": units,
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
