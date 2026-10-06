#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pymupdf>=1.24.0",
#   "pillow>=10.0",
#   "pillow-heif>=1.0",
#   "ocrmac>=1.0.1; sys_platform == 'darwin'",
#   "pyyaml>=6.0",
# ]
# ///
"""Read a source with every independent reader available — no reconciling.

Writes one readings record (`shaping.readings/1`) for the notary
(`shaping verify`) to align, reconcile and stamp. Each available reader
reads every unit alone; a unit no reader could read is still listed, with
no readings, so nothing goes silently missing.

    uv run <doc-converter>/scripts/read.py --input rapport.pdf --out rapport.readings.json \
        [--policy local-only|local-preferred|cloud-ok] [--regions disagreements.json]

A PDF's units are its pages (`p1`…); an image's are its frames (`f1`…),
read by the pixels' readers alone.

`--regions` takes what `shaping verify --json` printed (the object or its
`disagreements` array) and re-reads only those stretches, with the third
reader (Qwen) alone. A `locale` judgment is skipped: another reader would
print the same `1,234`. An image has no third reader: Qwen is one of its two.

Exit: 0 written · 1 the source could not be read (unreadable, encrypted,
too large to read) · 2 no reader for its type or its decoder (HEIC without
pillow-heif), a broken roles.yaml or --regions file, or no third reader to
re-read with.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))

import estimates as second_estimates  # noqa: E402
import judges  # noqa: E402
from models import POLICIES, PolicyError, policy_for  # noqa: E402
from readers import (  # noqa: E402
    DPI,
    IMAGES,
    SPACE,
    NeedsLibrary,
    Unreadable,
    apple_vision,
    open_source,
    qwen,
    textlayer,
)

SCHEMA = "shaping.readings/1"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Refused(Exception):
    """The run cannot start as asked; the message says why."""


Requests = dict[int, list[list[float] | None]]


def page_count(path: Path) -> int:
    with pymupdf.open(path) as doc:
        # an encrypted PDF opens but refuses every page load — refuse up front
        if doc.needs_pass:
            raise Unreadable("encrypted")
        return doc.page_count


def units_of(path: Path) -> tuple[str, int]:
    """The source's unit prefix and count: an image's frames, a PDF's pages."""
    return ("f", frame_count(path)) if path.suffix.lower() in IMAGES else ("p", page_count(path))


def frame_count(path: Path) -> int:
    with open_source(path) as source:
        # every frame decoded up front: with no pixel reader on this machine,
        # nothing else would, and a cut file would pass for unread frames
        for n in range(1, len(source) + 1):
            source.picture(n, DPI)
        return len(source)


def read_source(path: Path, policy: str, requests: Requests | None) -> list[dict]:
    """Every unit of a PDF (pages) or an image (frames), read by each reader."""
    image = path.suffix.lower() in IMAGES
    prefix, kind = ("f", "frame") if image else ("p", "page")
    count = frame_count(path) if image else page_count(path)
    if requests is not None:
        if requests and not qwen.endpoints(policy):
            raise Refused(f"no third reader available under {policy} (see roles.yaml)")
        third = qwen.read(path, policy, requests)
        if requests and not third:
            # configured, yet nothing read: an empty record would pass for an answer
            raise Refused(f"no third reader answered under {policy}")
        return [{"id": f"p{n}", "kind": "page", "readings": [third[n]] if n in third else []}
                for n in sorted(requests) if n <= count]
    # an image has no text layer: its readers are the pixels' own
    per_reader = [] if image else [textlayer.read_pdf(path)]
    if apple_vision.available():
        per_reader.append(apple_vision.read(path))
    per_model: list[dict[int, dict]] = []
    if qwen.endpoints(policy):
        # checked before any page is sent: a bad entry found after the night's
        # passes would cost every reading (review R12-8)
        seconds = judges.judges(policy)
        # one tally: an M5 the transcription found down is not asked again for estimates
        strikes: dict[str, int] = {}
        per_reader.append(qwen.read(path, policy, strikes=strikes))
        first = qwen.estimate(path, policy, strikes)
        per_model = [first, second_estimates.second(path, policy, first, seconds)]
    return [
        {"id": f"{prefix}{n}", "kind": kind,
         "readings": [r[n] for r in per_reader if n in r]}
        # estimates beside the readings, never among them: no reader prints one (C95)
        | ({"estimates": found} if (found := [e[n] for e in per_model if n in e]) else {})
        for n in range(1, count + 1)
    ]


def _box(raw: object, flag: str) -> list[float] | None:
    if raw is None:
        return None
    if (not isinstance(raw, list) or len(raw) != 4
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in raw)):
        raise Refused(f"{flag}: a bbox is not four numbers")
    x0, y0, x1, y1 = raw
    if not (0 <= x0 <= x1 <= 1 and 0 <= y0 <= y1 <= 1):
        raise Refused(f"{flag}: bbox {raw} is outside {SPACE} corners")
    return [float(v) for v in raw]


def load_disagreements(path: Path, count: int, flag: str = "--regions",
                       prefix: str = "p") -> list[tuple[int, dict]]:
    """(unit number, entry) for each disagreement `shaping verify --json`
    printed (the object or its `disagreements` array), its bbox checked.
    `prefix`: the source's units, `p` pages or `f` frames."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Refused(f"{flag} {path.name}: unreadable ({exc.__class__.__name__})") from exc
    if isinstance(raw, dict) and isinstance(raw.get("disagreements"), list):
        raw = raw["disagreements"]
    if not isinstance(raw, list):
        raise Refused(f"{flag} {path.name}: not a list of disagreements")
    found = []
    for entry in raw:
        unit = entry.get("unit") if isinstance(entry, dict) else None
        # ASCII digits only: `²` is a digit to isdigit(), and int() refuses it
        page = (int(unit[1:]) if isinstance(unit, str) and unit[:1] == prefix
                and unit[1:].isascii() and unit[1:].isdigit() else 0)
        if not 1 <= page <= count:
            raise Refused(f"{flag} {path.name}: {unit!r} is no {'frame' if prefix == 'f' else 'page'} "
                          "of this source")
        found.append((page, entry | {"bbox": _box(entry.get("bbox"), flag)}))
    return found


def load_requests(path: Path, count: int) -> Requests:
    """The stretches to re-read per page, from `shaping verify --json`."""
    requests: Requests = {}
    for page, entry in load_disagreements(path, count):
        # a locale judgment needs no other reader, and a re-read that cannot
        # be placed on the page settles nothing: neither is sent
        if entry.get("kind") != "locale" and entry["bbox"] is not None:
            requests.setdefault(page, []).append(entry["bbox"])
    return requests


TYPES = {".pdf", *IMAGES}


def write_atomic(out: Path, payload: dict) -> None:
    # a half-written record would read as a document with missing pages
    tmp = out.with_name(f".{out.name}.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--policy", choices=POLICIES,
                    help="default: the room's (shaping-room.yaml), else local-preferred; "
                         "never looser than the room's")
    ap.add_argument("--regions", type=Path,
                    help="re-read only these stretches (`shaping verify --json` output)")
    args = ap.parse_args(argv)

    suffix = args.input.suffix.lower()
    if suffix not in TYPES:
        print(f"read.py: {args.input.name}: no reader for this type", file=sys.stderr)
        return 2
    try:
        args.policy = policy_for(args.input, args.policy)
        if args.regions is not None and suffix in IMAGES:
            raise Refused("no third reader for an image: Apple OCR and Qwen are already its two "
                          "readers (a judge settles its disagreements)")
        requests = (None if args.regions is None
                    else load_requests(args.regions, page_count(args.input)))
        units = read_source(args.input, args.policy, requests)
    except (Refused, NeedsLibrary, PolicyError, qwen.RolesError) as exc:
        print(f"read.py: {args.input.name}: {exc}", file=sys.stderr)
        return 2
    except Unreadable as exc:
        print(f"read.py: {args.input.name}: {exc}", file=sys.stderr)
        return 1
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, FileNotFoundError, IsADirectoryError) as exc:
        print(f"read.py: {args.input.name}: unreadable ({exc})", file=sys.stderr)
        return 1
    write_atomic(args.out, {
        "schema": SCHEMA,
        "space": SPACE,
        "policy": args.policy,
        "source": {"path": str(args.input), "sha256": sha256(args.input)},
        "units": units,
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
