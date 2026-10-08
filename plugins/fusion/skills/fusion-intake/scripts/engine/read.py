#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pymupdf>=1.24.0",
#   "pillow>=10.0",
#   "pillow-heif>=1.0",
#   "ocrmac>=1.0.1; sys_platform == 'darwin'",
#   "pyyaml>=6.0",
#   "openpyxl>=3.1.0",
#   "charset-normalizer==3.5.2",
#   "duckdb==2.0.0.dev2610011535",
#   "xlrd==2.0.2",
#   "python-docx==1.2.0",
#   "python-pptx==1.0.2",
#   "striprtf==0.0.33",
# ]
# ///
"""Read a source with every independent reader available — no reconciling.

Writes one readings record (`shaping.readings/1`), as JSON Lines — a header,
then one unit per line — for the notary (`shaping verify`) to align,
reconcile and stamp. Each available reader
reads every unit alone; a unit no reader could read is still listed, with
no readings, so nothing goes silently missing.

    uv run <doc-converter>/scripts/read.py --input rapport.pdf --out rapport.readings.jsonl \
        [--policy local-only|local-preferred|cloud-ok] [--regions disagreements.json]

A PDF's units are its pages (`p1`…); an image's are its frames (`f1`…),
read by the pixels' readers alone; a workbook's are its sheets (`s1`…, each
naming its sheet), read cell by cell by our own SpreadsheetML reader and by
openpyxl — a sheet past 1,000 rows as one unit per block of rows (`s1r1`,
`s1r1001`…). A docx, an odt or an rtf is one unit (`d1`), its blocks read
in order by two readers: a docx by our own WordprocessingML reader and
python-docx, an odt by our own ODF reader and pandoc, an rtf by striprtf and
pandoc — pandoc where it is installed. A pptx or an odp is one unit per
slide (`sl1`…), its blocks then its speaker notes: a pptx read by our own
PresentationML reader and python-pptx, an odp by our own ODF reader and
LibreOffice (written again as pptx) where it is installed. A csv or tsv is a workbook of one sheet, read by our own
decoder and sniffer and by DuckDB `read_csv`; a legacy `.xls` is read by
xlrd and by LibreOffice (written again as xlsx, read by our reader).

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
import contextlib
import hashlib
import json
import os
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from pathlib import Path
from typing import Protocol

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))

import estimates as second_estimates  # noqa: E402
import judges  # noqa: E402
from models import POLICIES, PolicyError, policy_for  # noqa: E402
from readers import (  # noqa: E402
    DELIMITED,
    DOCUMENTS,
    DPI,
    LEGACY_WORKBOOKS,
    PAGES,
    PRESENTATIONS,
    SHEETS,
    SPACE,
    Family,
    NeedsLibrary,
    NotAPick,
    Unreadable,
    apple_vision,
    delimited,
    duckdb_csv,
    family,
    libreoffice,
    libreoffice_xls,
    odf_text,
    ooxml_docx,
    ooxml_pptx,
    open_source,
    openpyxl_reader,
    pandoc,
    python_docx_reader,
    python_pptx_reader,
    striprtf_reader,
    qwen,
    sheetml,
    textlayer,
    xlrd_reader,
)
from readers.cells import Shape, written  # noqa: E402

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


def units_of(path: Path) -> tuple[Family, int]:
    """The source's family and unit count, every unit checked readable."""
    fam = family(path)
    if fam is None:
        raise Refused("no reader for this type")
    if fam is SHEETS:
        # its units are sheets, read by read_sheets and judged by judge_sheets
        raise Refused("a workbook has no pages or frames to count: its units are its sheets")
    return fam, (page_count(path) if fam.text_layer else frame_count(path))


# a sheet past this many rows is read in blocks of it: a 320k × 10 sheet
# then reads within 0.2 GB and verifies within 0.2 GB, where 10,000-row
# blocks cost the notary 0.67 GB — macOS keeps each block's large buffers
# resident (ADR "Row blocks of 1,000", task 14.3)
BLOCK = 1_000
_MAX_ROW = 1_048_576


class Book(Protocol):
    names: list[str]
    # what the reader found about the file itself (a csv's encoding and delimiter)
    found: dict[str, object]

    def shape(self, name: str) -> Shape: ...

    def rows(self, name: str) -> Iterable[tuple[int, list[dict]]]: ...


class Abstains(Exception):
    """A reader that failed on the workbook: it reads none of it."""

    def __init__(self, reader: str, cause: Unreadable) -> None:
        super().__init__(f"{reader} abstains: {cause}")
        self.reader, self.cause = reader, cause


def _blocks(reader: str, rows: Iterable[tuple[int, list[dict]]],
            size: int) -> Iterator[tuple[int, list[dict]]]:
    """(first row, cells) for each block of `size` rows holding a cell. A
    row coming after a later one would land in a block already written."""
    first, cells, last = 0, [], 0
    try:
        for row, found in rows:
            if row <= last:
                raise Unreadable(f"unreadable (row {row} comes after row {last})")
            last = row
            start = (row - 1) // size * size + 1
            if start != first and cells:
                yield first, cells
                cells = []
            first = start
            cells += found
    except Unreadable as exc:
        raise Abstains(reader, exc) from exc
    if cells:
        yield first, cells


def _merged(mine: list[tuple[dict, Iterator[tuple[int, list[dict]]]]]
            ) -> Iterator[tuple[int, list[dict]]]:
    """Each block any reader holds a cell in, with every reader's reading of
    it: a reader that read the sheet and found nothing there read it empty.
    A stream moves on only once its block is handed over, so one block at a
    time is held, never the next one too."""
    heads = [next(stream, None) for _, stream in mine]
    while any(h is not None for h in heads):
        start = min(h[0] for h in heads if h is not None)
        taken = [h is not None and h[0] == start for h in heads]
        readings = [meta | {"regions": heads[i][1] if taken[i] else []}
                    for i, (meta, _) in enumerate(mine)]
        heads = [None if t else h for h, t in zip(heads, taken, strict=True)]
        yield start, readings
        del readings
        heads = [next(stream, None) if t else h
                 for (_, stream), h, t in zip(mine, heads, taken, strict=True)]


def sheet_units(books: list[tuple[dict, Book]], size: int = BLOCK) -> Iterator[dict]:
    """Every sheet a reader lists, in our reader's order where it read, as
    units streamed one at a time. A sheet whose cells all lie in its first
    `size` rows is one unit (`s1`); a longer one is a unit per block holding
    a cell or something the sheet hides or merges, each naming its first
    row (`s1r1`, `s1r1001`) and its rows."""
    # a sheet only one reader lists comes after
    names = list(dict.fromkeys(name for _, book in books for name in book.names))
    for n, name in enumerate(names, 1):
        mine = [(meta, book) for meta, book in books if name in book.names]
        # what each reader found the sheet hides and merges, before any cell
        shapes = [_shape(meta["reader"], book, name) for meta, book in mine]
        blocks = _merged([(meta, _blocks(meta["reader"], book.rows(name), size))
                          for meta, book in mine])
        pending = [head] if (head := next(blocks, None)) else []
        if head is not None and head[0] == 1 and (after := next(blocks, None)):
            pending.append(after)
            del after
        del head
        if len(pending) < 2 and (not pending or pending[0][0] == 1):
            readings = pending[0][1] if pending else [meta | {"regions": []} for meta, _ in mine]
            yield {"id": f"{SHEETS.prefix}{n}", "kind": SHEETS.kind, "name": name,
                   "readings": [r | written(s) for r, s in zip(readings, shapes, strict=True)]}
            continue
        # a block where no cell sits may still hide a row or start a merge
        starts = sorted({(r - 1) // size * size + 1 for shape in shapes
                         for r in (*shape.hidden_rows, *(m[0] for m in shape.merged),
                                   *shape.longer_rows, *shape.shorter_rows)})
        empty = [meta | {"regions": []} for meta, _ in mine]
        for start, readings in _with_starts(_drain(pending, blocks), starts, empty):
            # the grid ends at row 1,048,576, inside the last block
            rows = (start, min(start + size - 1, _MAX_ROW))
            yield {"id": f"{SHEETS.prefix}{n}r{start}", "kind": SHEETS.kind, "name": name,
                   "rows": list(rows),
                   "readings": [r | written(s, rows) for r, s in zip(readings, shapes, strict=True)]}
            del readings


def _with_starts(blocks: Iterator[tuple[int, list[dict]]], starts: list[int],
                 empty: list[dict]) -> Iterator[tuple[int, list[dict]]]:
    """The blocks holding a cell, with an empty block, in order, for each
    start among `starts` none of them has."""
    pending = list(starts)
    for start, readings in blocks:
        while pending and pending[0] < start:
            yield pending.pop(0), empty
        if pending and pending[0] == start:
            pending.pop(0)
        yield start, readings
        del readings
    for start in pending:
        yield start, empty


def _shape(reader: str, book: Book, name: str) -> Shape:
    try:
        return book.shape(name)
    except Unreadable as exc:
        raise Abstains(reader, exc) from exc


def _drain(pending: list, rest: Iterator) -> Iterator:
    """The blocks already taken, then the rest — each let go once handed over."""
    while pending:
        yield pending.pop(0)
    yield from rest


def sheet_readers(path: Path) -> list:
    """A workbook's two readers, a legacy workbook's, or a delimited file's."""
    suffix = path.suffix.lower()
    if suffix in DELIMITED:
        return [delimited, duckdb_csv]
    if suffix in LEGACY_WORKBOOKS:
        return [xlrd_reader, libreoffice_xls]
    return [sheetml, openpyxl_reader]


def read_sheets(path: Path, readers: Sequence | None = None,
                chosen: tuple[str, ...] = ()) -> Iterator[dict]:
    """Every unit of a workbook, streamed, read by each of `readers`; a
    delimited file under a person's picks (`chosen`, 16.4)."""
    with contextlib.ExitStack() as stack:
        books = []
        for reader in sheet_readers(path) if readers is None else readers:
            try:
                book = stack.enter_context(reader.open_book(path, chosen) if chosen
                                           else reader.open_book(path))
            except NotAPick as exc:
                # the person's pick is wrong, not the reader: nothing is read
                raise Refused(f"--dialect: {exc}") from exc
            except Unreadable as exc:
                raise Abstains(reader.READER["reader"], exc) from exc
            books.append((reader.READER | book.found, book))
        yield from sheet_units(books)


def document_readers(path: Path) -> list[tuple[str, Callable[[Path], dict]]]:
    """(name, read) for each reader of a flowing document or a presentation,
    in the order their readings are listed: pandoc and LibreOffice only
    where they are installed."""
    suffix = path.suffix.lower()
    first = {".docx": ("own WordprocessingML", ooxml_docx.read),
             ".odt": ("own ODF", odf_text.read), ".rtf": ("striprtf", striprtf_reader.read),
             ".pptx": ("own PresentationML", ooxml_pptx.read),
             ".odp": ("own ODF", odf_text.read)}[suffix]
    if suffix == ".docx":
        return [first, ("python-docx", python_docx_reader.read)]
    if suffix == ".pptx":
        return [first, ("python-pptx", python_pptx_reader.read)]
    if suffix == ".odp":
        if not libreoffice.available():
            print(f"read.py: {path.name}: LibreOffice is not installed: {first[0]} reads it alone",
                  file=sys.stderr)
            return [first]
        return [first, ("LibreOffice", python_pptx_reader.read_through_libreoffice)]
    if not pandoc.available():
        print(f"read.py: {path.name}: pandoc is not installed: {first[0]} reads it alone",
              file=sys.stderr)
        return [first]
    return [first, ("pandoc", pandoc.read)]


def read_document(path: Path) -> list[dict]:
    """A flowing document's one unit, or a presentation's one per slide,
    read by each of its readers alone. A reader that fails on the file
    abstains, saying why; only when every one does is the file unreadable.
    A slide one reader lacks is read by the others alone."""
    readings, failed = [], []
    for name, reader in document_readers(path):
        try:
            readings.append(reader(path))
        except Unreadable as exc:
            print(f"read.py: {path.name}: {name} abstains: {exc}", file=sys.stderr)
            failed.append(exc)
    if not readings:
        raise failed[0]
    if family(path) is DOCUMENTS:
        return [{"id": f"{DOCUMENTS.prefix}1", "kind": DOCUMENTS.kind, "readings": readings}]
    counts = [len(r["slides"]) for r in readings]
    if not max(counts):
        raise Unreadable("unreadable (no slide to read)")
    if len(set(counts)) > 1:
        (first, n), *others = zip((r["reader"] for r in readings), counts, strict=True)
        print(f"read.py: {path.name}: {first} reads {n} slide{'' if n == 1 else 's'}, "
              + ", ".join(f"{name} {m}" for name, m in others)
              + ": a slide one reader lacks is read by the others alone", file=sys.stderr)
    return [{"id": f"{PRESENTATIONS.prefix}{n}", "kind": PRESENTATIONS.kind,
             "readings": [{k: v for k, v in r.items() if k != "slides"}
                          | {"regions": r["slides"][n - 1]}
                          for r in readings if n <= len(r["slides"])]}
            for n in range(1, max(counts) + 1)]


def frame_count(path: Path) -> int:
    with open_source(path) as source:
        # every frame decoded up front: with no pixel reader on this machine,
        # nothing else would, and a cut file would pass for unread frames
        for n in range(1, len(source) + 1):
            source.picture(n, DPI)
        return len(source)


def read_source(path: Path, policy: str, requests: Requests | None) -> list[dict]:
    """Every unit of a PDF (pages) or an image (frames), read by each reader."""
    fam, count = units_of(path)
    if requests is not None:
        if requests and not qwen.endpoints(policy):
            raise Refused(f"no third reader available under {policy} (see roles.yaml)")
        third = qwen.read(path, policy, requests)
        if requests and not third:
            # configured, yet nothing read: an empty record would pass for an answer
            raise Refused(f"no third reader answered under {policy}")
        return [{"id": f"{fam.prefix}{n}", "kind": fam.kind,
                 "readings": [third[n]] if n in third else []}
                for n in sorted(requests) if n <= count]
    # an image has no text layer: its readers are the pixels' own
    per_reader = [textlayer.read_pdf(path)] if fam.text_layer else []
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
        {"id": f"{fam.prefix}{n}", "kind": fam.kind,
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
                       fam: Family = PAGES) -> list[tuple[int, dict]]:
    """(unit number, entry) for each disagreement `shaping verify --json`
    printed (the object or its `disagreements` array), its bbox checked.
    `fam`: the source's units, pages or frames."""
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
        page = (int(unit[1:]) if isinstance(unit, str) and unit[:1] == fam.prefix
                and unit[1:].isascii() and unit[1:].isdigit() else 0)
        if not 1 <= page <= count:
            raise Refused(f"{flag} {path.name}: {unit!r} is no {fam.kind} "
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


def write_record(out: Path, header: dict, units: Iterable[dict]) -> None:
    """The record as JSON Lines: the header, one unit per line, so neither
    side ever holds a large workbook whole (ADR 14.1), then a last line
    counting the units — a record cut between two units is never taken
    for a shorter one."""
    # a half-written record would read as a document with missing pages
    tmp = out.with_name(f".{out.name}.tmp")
    try:
        with tmp.open("w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(header, ensure_ascii=False) + "\n")
            count = 0
            for unit in units:
                # written in chunks, never as one string: a 12 MB string per
                # block grows the process ~12 MB a block on macOS, while
                # chunks keep a 320k-row sheet flat (measured, task 14.3)
                json.dump(unit, f, ensure_ascii=False)
                f.write("\n")
                # let the unit go before the next is read: one block held at a time
                del unit
                count += 1
            f.write(json.dumps({"units": count}) + "\n")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)


def write_sheets(out: Path, header: dict, path: Path, chosen: tuple[str, ...] = ()) -> None:
    """A workbook's record. A reader that fails on the file abstains, saying
    why, and the record starts over without it: its readings of the sheets
    before the fault are withdrawn too. Only when every reader fails is the
    workbook unreadable."""
    readers = sheet_readers(path)
    failed: list[Unreadable] = []
    while True:
        try:
            write_record(out, header, read_sheets(path, readers, chosen))
            return
        except Abstains as exc:
            print(f"read.py: {path.name}: {exc}", file=sys.stderr)
            failed.append(exc.cause)
            readers = [r for r in readers if r.READER["reader"] != exc.reader]
            if not readers:
                raise failed[0] from None


def load_record(path: Path) -> dict:
    """A record whole, header and units — for tools and tests; the notary
    reads it a unit at a time."""
    head, *units, end, _ = path.read_bytes().split(b"\n")
    found = [json.loads(u) for u in units]
    if json.loads(end) != {"units": len(found)}:
        raise ValueError(f"{path.name}: its last line does not count its {len(found)} units")
    return json.loads(head) | {"units": found}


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
    ap.add_argument("--dialect", action="append", default=[],
                    help="read a delimited file under the delimiter or code page a person "
                         "picked (`shaping verify --decide`): \"delimiter ';'\" or "
                         "\"encoding cp1252\"; repeatable")
    args = ap.parse_args(argv)

    fam = family(args.input)
    if fam is None:
        print(f"read.py: {args.input.name}: no reader for this type", file=sys.stderr)
        return 2
    try:
        args.policy = policy_for(args.input, args.policy)
        if args.dialect and args.input.suffix.lower() not in DELIMITED:
            raise Refused("--dialect is for delimited text: a workbook says how it is read")
        if args.regions is not None and fam in (DOCUMENTS, PRESENTATIONS):
            what = "document" if fam is DOCUMENTS else "presentation"
            raise Refused(f"no third reader for a {what}: its two readers read every block "
                          "(a judge settles their disagreements)")
        if args.regions is not None and fam is SHEETS:
            raise Refused("no third reader for a workbook: its two readers read every cell "
                          "(a judge settles their disagreements)")
        if args.regions is not None and not fam.text_layer:
            raise Refused("no third reader for an image: Apple OCR and Qwen are already its two "
                          "readers (a judge settles its disagreements)")
        requests = (None if args.regions is None
                    else load_requests(args.regions, page_count(args.input)))
        header = {"schema": SCHEMA, "space": SPACE, "policy": args.policy,
                  "source": {"path": str(args.input), "sha256": sha256(args.input)}}
        if fam is SHEETS:
            write_sheets(args.out, header, args.input, tuple(args.dialect))
        elif fam in (DOCUMENTS, PRESENTATIONS):
            write_record(args.out, header, read_document(args.input))
        else:
            write_record(args.out, header, read_source(args.input, args.policy, requests))
    except (Refused, NeedsLibrary, PolicyError, qwen.RolesError) as exc:
        print(f"read.py: {args.input.name}: {exc}", file=sys.stderr)
        return 2
    except Unreadable as exc:
        print(f"read.py: {args.input.name}: {exc}", file=sys.stderr)
        return 1
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, FileNotFoundError, IsADirectoryError) as exc:
        print(f"read.py: {args.input.name}: unreadable ({exc})", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
