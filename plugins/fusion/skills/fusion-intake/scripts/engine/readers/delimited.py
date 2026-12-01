# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Our own reader of delimited text (C91, twin C78): it finds the file's
encoding and its delimiter itself, then parses it with Python's `csv`, so
where it agrees with DuckDB, which finds both its own way, two readings
agree.

A delimited file is a workbook of one sheet named after the file: row 1 is
its first record, header or not, and every field is a text cell kept
exactly — nothing trimmed, nothing typed (a column's type is for whoever
reads the table, under its locale). An empty field is no cell.

A blank line is no row in a file of several columns, as DuckDB reads it;
in a file of one column it is an empty value, so a row.

Two delimiters, or two encodings, that fit the file equally are never
guessed (C93): the reader reads no cell and lists each candidate with a
preview, for judgment. A file that is no UTF is always such a file: no
byte tells Windows-1252 from the Mac's code page, only reading does.

Once a person has picked (`read.py --dialect "encoding cp1252"`), the file
is read under the pick, and the pick is recorded beside the candidates it
was made among (16.4). A pick the file does not wait for is refused."""

import codecs
import collections
import csv
import hashlib
import io
import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from readers import NotAPick, Unreadable, label, picks
from readers.cells import Shape, letters, region

READER = {
    "reader": "own delimited",
    "engine": "delimited",
    "version": "1",
    "lineage": "delimited",
}

# what a delimiter can be: a comma, a semicolon (a comma-decimal locale's
# csv), a tab and a pipe
DELIMITERS = (",", ";", "\t", "|")
# the grid a sheet allows: a cell past it could not be named
_MAX_COL, _MAX_ROW = 16_384, 1_048_576
# the delimiter is told from the first records: enough to see it repeat
_SAMPLE = 1 << 16
_CHUNK = 1 << 20
# UTF-32's marks come first: UTF-32 LE's begins with UTF-16 LE's
_BOMS = (
    (codecs.BOM_UTF32_LE, "utf-32-le"),
    (codecs.BOM_UTF32_BE, "utf-32-be"),
    (codecs.BOM_UTF8, "utf-8"),
    (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)

# what a file that is no UTF may be read as (ruled 2026-10-06, review R15-1):
# no byte tells these apart, so judgment picks among those reading it
# differently — Western and Central European Windows, Latin-9, the Mac's
# and DOS's own
CODE_PAGES = ("cp1252", "iso8859-15", "cp1250", "mac_roman", "cp850")
# a control character from 0x80–0x9F is no text: ISO-8859-15 reading such a
# byte reads no text
_C1 = re.compile("[\x80-\x9f]")
# what judgment is shown of each candidate: its first lines, cut short
PREVIEW_ROWS, PREVIEW_WIDTH = 3, 120

# a field may run long (a pasted note): the default 128 KiB would refuse it
csv.field_size_limit(2**31 - 1)


def _decodes(path: Path, start: int, encoding: str) -> bool:
    """Whether every byte past `start` decodes, the whole file read once."""
    decoder = codecs.getincrementaldecoder(encoding)("strict")
    with path.open("rb") as f:
        f.seek(start)
        try:
            for chunk in iter(lambda: f.read(_CHUNK), b""):
                decoder.decode(chunk)
            decoder.decode(b"", final=True)
        except UnicodeDecodeError:
            return False
    return True


def _utf16(head: bytes) -> str | None:
    """UTF-16 without its mark, by where its zero bytes fall: Latin text in
    UTF-16 has a zero in every other byte, on the high side."""
    even, odd = head[0::2].count(0), head[1::2].count(0)
    half = len(head) // 2
    if odd > half * 0.3 and even * 4 < odd:
        return "utf-16-le"
    if even > half * 0.3 and odd * 4 < even:
        return "utf-16-be"
    return None


def encoding(path: Path) -> tuple[str, int] | None:
    """(the codec, the length of its byte-order mark) of a UTF file: a mark
    first, then UTF-16 by its zero bytes, then UTF-8 if every byte decodes
    (ASCII among them). None for a file that is no UTF: its code page is
    judgment's (`code_pages`)."""
    with path.open("rb") as f:
        head = f.read(4096)
    for mark, codec in _BOMS:
        if head.startswith(mark):
            if not _decodes(path, len(mark), codec):
                raise Unreadable(
                    f"unreadable (its {codec} mark is followed by bytes {codec} "
                    "does not decode)"
                )
            return codec, len(mark)
    for codec in (_utf16(head), "utf-8"):
        if codec is not None and _decodes(path, 0, codec):
            return codec, 0
    return None


def _reading(path: Path, codec: str) -> bytes | None:
    """The digest of the whole file's text in `codec`, or None when a byte
    does not decode or decodes to a control character."""
    decoder = codecs.getincrementaldecoder(codec)("strict")
    digest = hashlib.sha256()
    with path.open("rb") as f:
        try:
            for chunk in [*iter(lambda: f.read(_CHUNK), b""), b""]:
                text = decoder.decode(chunk, final=not chunk)
                if _C1.search(text):
                    return None
                digest.update(text.encode("utf-8"))
        except UnicodeDecodeError:
            return None
    return digest.digest()


_LINE = re.compile(rb"\r\n|\r|\n")


def _lines_of(path: Path) -> Iterator[bytes]:
    """The file's lines whatever their ending, CR alone included (a classic
    Mac file is one line to Python's `for line in f`). Each chunk alone is
    searched: a line with no end grows by pieces, never re-split (RR15c-5)."""
    pieces: list[bytes] = []
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(_CHUNK), b""):
            start = 0
            for m in _LINE.finditer(chunk):
                pieces.append(chunk[start : m.start()])
                yield b"".join(pieces)
                pieces, start = [], m.end()
            pieces.append(chunk[start:])
    if any(pieces):
        yield b"".join(pieces)


def _window(lines: list[str], at: int) -> list[str]:
    """The same stretch of each reading of a line, around `at`: a
    single-byte line reads one character per byte in every page."""
    # past the start, a leading `…` takes one character of the width
    start = max(0, min(at - PREVIEW_WIDTH // 3, len(lines[0]) - (PREVIEW_WIDTH - 1)))
    return [_shown(("…" if start else "") + line[start:]) for line in lines]


def _parting(a: str, b: str) -> int:
    return next(i for i, (x, y) in enumerate(zip(a, b, strict=True)) if x != y)


def code_pages(path: Path) -> list[dict]:
    """The code pages that read the file each into a text of its own, each
    with lines they read apart: every two candidates part in at least one,
    so judgment never picks between two previews alike (RR15b-2). A page
    reading it as another does is that one, and is left out."""
    texts: dict[bytes, str] = {}
    for codec in CODE_PAGES:
        if (seen := _reading(path, codec)) is not None:
            texts.setdefault(seen, codec)
    pages = list(texts.values())
    apart: list[list[str]] = []
    unparted = {(i, j) for i in range(len(pages)) for j in range(i + 1, len(pages))}
    for raw in _lines_of(path):
        if not unparted and len(apart) >= PREVIEW_ROWS:
            break
        read = [raw.decode(c, "replace") for c in pages]
        parts = {(i, j) for i, j in unparted if read[i] != read[j]}
        if not parts and len(apart) < PREVIEW_ROWS and len(set(read)) > 1:
            # the preview is short: any line read apart fills it
            apart.append(
                _window(read, min(_parting(read[0], r) for r in read if r != read[0]))
            )
        while parts:
            # a window where this pair parts: a pair counts as parted only
            # where the window shown parts it (RR15c-1)
            i, j = min(parts)
            shown = _window(read, _parting(read[i], read[j]))
            apart.append(shown)
            seen = {(a, b) for a, b in parts if shown[a] != shown[b]}
            parts -= seen
            unparted -= seen
    return [
        {"encoding": c, "preview": [lines[i] for lines in apart]}
        for i, c in enumerate(pages)
    ]


def _records(text: str, delimiter: str) -> list[list[str]]:
    # loose: the sample may end inside a quoted field
    return list(
        csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=False)
    )


def _whole(sample: str, cut: bool) -> str:
    # the last record may be cut short
    return sample[: sample.rindex("\n") + 1] if cut and "\n" in sample else sample


def sniff(sample: str, cut: bool) -> list[str]:
    """The delimiters whose records most often share one width of two
    fields or more: none when no delimiter splits the file (one column),
    two or more when they fit equally — never guessed between (C93)."""
    fits: dict[str, float] = {}
    for delimiter in DELIMITERS:
        widths = [len(r) for r in _records(_whole(sample, cut), delimiter) if r]
        if not widths:
            continue
        width, count = collections.Counter(widths).most_common(1)[0]
        if width >= 2:
            fits[delimiter] = count / len(widths)
    best = max(fits.values(), default=0)
    return [d for d, fit in fits.items() if fit == best]


def _shown(line: str) -> str:
    return line if len(line) <= PREVIEW_WIDTH else line[: PREVIEW_WIDTH - 1] + "…"


class _File:
    """The file's one sheet: its name, and its rows on demand."""

    def __init__(self, path: Path, chosen: tuple[str, ...] = ()) -> None:
        self._path = path
        self.names = [path.name]
        given = picks(chosen)
        # what judgment is asked between (C93): while it stands, no cell is read
        self._candidates: list[dict] = []
        # what a person picked among them, each beside its candidates (16.4)
        self._chosen: list[dict] = []
        utf = encoding(path)
        pages = code_pages(path) if utf is None else []
        if utf is None and not pages:
            raise Unreadable("unreadable (no UTF and no code page reads it as text)")
        if "encoding" in given and len(pages) < 2:
            raise NotAPick("it waits for no pick of its encoding")
        if len(pages) > 1:
            if "encoding" not in given and "delimiter" in given:
                # a delimiter is found in text, and the text waits for its code page
                raise NotAPick(
                    "its code page waits for judgment first: pick it, then the "
                    "delimiter if the file still waits for one"
                )
            if "encoding" not in given:
                self._candidates = pages
                self.found: dict[str, object] = {"candidates": pages}
                return
            utf = (self._pick("encoding", given["encoding"], pages), 0)
        elif utf is None:
            utf = (pages[0]["encoding"], 0)
        self._codec, self._start = utf
        with self._text() as text:
            sample = text.read(_SAMPLE)
            cut = bool(text.read(1))
        fits = sniff(sample, cut)
        if "delimiter" in given and len(fits) < 2:
            raise NotAPick("it waits for no pick of its delimiter")
        # fields shown apart by a mark no delimiter is, blank records left out
        tied = (
            [
                {
                    "delimiter": d,
                    "preview": [
                        _shown(" ┆ ".join(r))
                        for r in [r for r in _records(_whole(sample, cut), d) if r][
                            :PREVIEW_ROWS
                        ]
                    ],
                }
                for d in fits
            ]
            if len(fits) > 1
            else []
        )
        self._delimiter = (
            self._pick("delimiter", given["delimiter"], tied)
            if tied and "delimiter" in given
            else fits[0]
            if fits
            else "\t"
            if path.suffix.lower() == ".tsv"
            else ","
        )
        # one column only while no record holds a value past it, as DuckDB
        # widens on the first that does — then a blank line is no row (R15-6)
        self._one_column = not fits and not self._split()
        picked = {"chosen": self._chosen} if self._chosen else {}
        self.found = {"encoding": self._codec, "delimiter": self._delimiter} | picked
        if tied and "delimiter" not in given:
            self._candidates = tied
            self.found = {"encoding": self._codec, "candidates": tied} | picked

    def _pick(self, kind: str, value: str, among: list[dict]) -> str:
        """`value`, recorded as picked among `among`; refused if none of them."""
        if value not in [c[kind] for c in among]:
            raise NotAPick(f"{kind} {value!r} is none of its candidates")
        self._chosen.append({"label": label(kind, value), "candidates": among})
        return value

    def _split(self) -> bool:
        """Whether any record holds a value past its first field."""
        with self._text() as text:
            records = csv.reader(
                self._lines(text), delimiter=self._delimiter, strict=True
            )
            row = 0
            try:
                for record in records:
                    # a blank line is a row here: the file is one column so far
                    row += 1
                    if any(record[1:]):
                        return True
            except csv.Error as exc:
                raise Unreadable(f"unreadable (row {row + 1}: {exc})") from exc
            return False

    @contextmanager
    def _text(self) -> Iterator[io.TextIOWrapper]:
        with self._path.open("rb") as raw:
            raw.seek(self._start)
            # newline="": a newline inside a quoted field stays as written
            text = io.TextIOWrapper(
                raw, encoding=self._codec, errors="strict", newline=""
            )
            try:
                yield text
            finally:
                text.detach()

    def _lines(self, text: io.TextIOWrapper) -> Iterator[str]:
        for n, line in enumerate(text, 1):
            if "\x00" in line:
                raise Unreadable(f"unreadable (line {n} holds a NUL: binary, not text)")
            yield line

    def _numbered(self) -> Iterator[tuple[int, list[str]]]:
        """(row number, its fields) for every record that is a row."""
        row = 0
        with self._text() as text:
            records = csv.reader(
                self._lines(text), delimiter=self._delimiter, strict=True
            )
            while True:
                try:
                    record = next(records)
                except StopIteration:
                    return
                except csv.Error as exc:
                    raise Unreadable(f"unreadable (row {row + 1}: {exc})") from exc
                if not record:
                    if not self._one_column:
                        continue
                    # one column: a blank line is that column's empty value
                    record = [""]
                row += 1
                if row > _MAX_ROW or len(record) > _MAX_COL:
                    raise Unreadable(
                        f"unreadable (row {row} lies past a sheet's grid of "
                        f"{_MAX_ROW:,} rows and {_MAX_COL:,} columns)"
                    )
                yield row, record

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        """(row number, its cells in column order) for each row holding one;
        none while the delimiter or the encoding waits for judgment."""
        if self._candidates:
            return
        for row, record in self._numbered():
            found = [
                region(f"{letters(c)}{row}", "s", value, None)
                for c, value in enumerate(record, 1)
                if value
            ]
            if found:
                yield row, found

    def shape(self, name: str) -> Shape:
        """The rows with fewer fields than the header, the first row, and
        those holding a value past its last column (C92) — extra empty
        fields hold no cell, so lose nothing, as DuckDB reads them. A
        delimited file hides and merges nothing."""
        if self._candidates:
            return Shape()
        width, longer, shorter = 0, set(), set()
        for row, record in self._numbered():
            if row == 1:
                width = len(record)
            elif len(record) < width:
                shorter.add(row)
            elif any(record[width:]):
                longer.add(row)
        return Shape(longer_rows=frozenset(longer), shorter_rows=frozenset(shorter))


@contextmanager
def open_book(path: Path, chosen: tuple[str, ...] = ()) -> Iterator[_File]:
    """The file as a workbook of one sheet, read under a person's picks."""
    yield _File(path, chosen)
