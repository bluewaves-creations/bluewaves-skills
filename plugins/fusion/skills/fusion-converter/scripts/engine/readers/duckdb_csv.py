# /// script
# requires-python = ">=3.11"
# dependencies = ["charset-normalizer==3.5.3", "duckdb==2.0.1"]
# ///
"""DuckDB `read_csv` as the second reader of delimited text (C91, twin C78).

DuckDB detects no encoding (it reads UTF-8, UTF-16 and Latin-1 when told),
so charset-normalizer finds the file's UTF on its own, never told what our
reader found, and the text is handed to DuckDB in UTF-8. A file that is no
UTF it abstains on: its code page is judgment's (ruled, review R15-1). DuckDB's sniffer
then finds the delimiter, the quote and the escape itself.

What DuckDB does that this reader works around, each measured on the
pinned preview (tasks 15.1, 15.2) and again on 2.0.1:
- left to sniff everything, it skips the records before a ragged row
  (`skip` sniffed as 5): `skip=0` and `header=false` are always given;
- a row longer than the sniffed width fails strict mode, which names its
  record: a counting pass widens the columns until none does. Told the
  dialect (`auto_detect=false`), 2.0 keeps no reject table, so the record
  and its kind come from that error. Each widening rescans, so the widths
  start wide;
- a short row is padded with nulls, which are no cells, as an empty field
  is no cell to our reader; padding needs the scan unparallel when a
  quoted field holds a newline;
- told that no field is null (a `nullstr` no field holds), it reads an
  empty field as text and leaves nulls to padding alone: a short row is
  one with a null inside the header's width, and a long row one with a
  value past it (extra empty fields it drops, as they hold no cell);
- left to its first 20,480 rows, its sniffer misses a quote first used
  after them: it sniffs the whole file.
It drops a blank line in a file of several columns and keeps it in a file
of one, as an empty value: our reader reads them the same way. A file
mixing CRLF, LF and CR endings it cannot sniff, and abstains on.

Handed a person's pick (`read.py --dialect`, 16.4), it is told it: the
text is decoded under the picked code page, or DuckDB's sniffer is given
the picked delimiter and still finds the quote and the escape itself. Its
reading says what it was told (`told`)."""

import codecs
import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import charset_normalizer
import duckdb

from readers import Unreadable, label, picks
from readers.cells import Shape, letters, region

READER = {
    "reader": "duckdb",
    "engine": "duckdb",
    "version": duckdb.__version__,
    "lineage": "duckdb",
    "decoder": f"charset-normalizer {charset_normalizer.__version__}",
}

_MAX_COL, _MAX_ROW = 16_384, 1_048_576
# what charset-normalizer is shown: enough text to tell, cut on a line
_SAMPLE = 1 << 20
_CHUNK = 1 << 20
_FETCH = 1_000
# the null string DuckDB is given to find ragged rows: two private-use
# characters no text holds — a file that does leaves its ragged rows unplaced
_ABSENT = "\ue000\ue001"
# the narrowest scan: a row wider than its scan costs a rescan
_WIDE = 32


def _line_end(head: bytes, data: bytes) -> int | None:
    """Where the last whole line of `head` ends: at a newline in its own
    code unit — `0A 00` on an even offset, `00 0A` on an odd one, and their
    32-bit kin — never at a 0A that is half of a character (`上`, U+4E0A, is
    `0A 4E` in UTF-16 LE: RR15b-3). Without zero bytes, any 0A is one."""
    bare = b"\0" not in head
    # UTF-32 LE text keeps its third byte zero but for characters past the
    # BMP: a UTF-16 one holds letters there (RR15d-1)
    wide = head[2::4].count(0) * 2 > len(head[2::4])
    at = len(head)
    while (at := head.rfind(b"\n", 0, at)) >= 0:
        if at % 4 == 0 and data[at + 1 : at + 4] == b"\0\0\0":
            return at + 4
        if (
            wide
            and at % 4 == 0
            and len(data) > at + 3
            and data[at + 1] == 0
            and data[at + 3] == 0
            and 1 <= data[at + 2] <= 16
        ):
            # UTF-32 LE's U+X000A (`0A 00 0X 00`, X a plane from 1 to 16:
            # U+2000A among them) is a character, not UTF-16's newline
            # before a control or a tab (RR15c-2); `0A 00 41 00` is `\nA`
            continue
        if at % 2 == 0 and data[at + 1 : at + 2] == b"\0":
            return at + 2
        if at % 2 and head[at - 1 : at] == b"\0" or bare:
            return at + 1
    return None


def _sample(path: Path) -> bytes:
    with path.open("rb") as f:
        # three bytes past it: a newline's zero bytes may lie beyond
        data = f.read(_SAMPLE + 3)
        more = len(data) > _SAMPLE or bool(f.read(1))
    if not more:
        return data
    # a sample cut inside a character reads as another encoding altogether
    # (UTF-8 cut short reads as Shift-JIS): end it after a line
    end = _line_end(data[:_SAMPLE], data)
    return data[:_SAMPLE] if end is None else data[:end]


# the encodings charset-normalizer may find: a file that is no UTF has a
# code page no byte tells, which judgment picks (ruled, review R15-1) —
# asked freely, it read a cp1252 French file as Mac Iceland
_UTF = [
    "ascii",
    "utf_8",
    "utf_16",
    "utf_16_le",
    "utf_16_be",
    "utf_32",
    "utf_32_le",
    "utf_32_be",
]
_JUDGED = "no UTF reads it: a code page no byte tells, which waits for judgment"


def _codec(path: Path) -> tuple[str, str]:
    """(the encoding found, the codec that decodes it, its mark dropped)."""
    try:
        best = charset_normalizer.from_bytes(_sample(path), cp_isolation=_UTF).best()
    except Exception as exc:  # any failure inside charset-normalizer is the file's
        raise Unreadable(f"unreadable (charset-normalizer: {exc})") from exc
    if best is None:
        raise Unreadable(f"unreadable ({_JUDGED})")
    # an ASCII sample is UTF-8's: a later accent must decode as UTF-8 (R15-5)
    found = "utf_8" if best.encoding == "ascii" else best.encoding
    if (
        found.startswith(("utf_16", "utf_32"))
        and not best.bom
        and b"\0" not in _sample(path)
    ):
        # a delimiter or a newline in UTF-16 or UTF-32 holds a zero byte: a
        # short single-byte file read as UTF-16 holds none (RR15b-6)
        raise Unreadable(f"unreadable ({_JUDGED})")
    # utf_16 and utf_32 drop their mark themselves; utf_8 keeps it as text
    return found, "utf_8_sig" if best.bom and found == "utf_8" else found


def _written(dst, text: str, held: bool, tail: str) -> tuple[bool, str]:
    """`text` written out, checked: (whether `_ABSENT` was seen, the last
    character, for a marker straddling two chunks)."""
    if "\x00" in text:
        raise Unreadable("unreadable (it holds a NUL: binary, not text)")
    dst.write(text)
    return held or _ABSENT in tail + text, text[-1:] or tail


def _transcode(path: Path, codec: str, out: Path, picked: bool = False) -> bool:
    """The file in UTF-8, decoded with the codec found (or `picked` by a
    person), a chunk at a time; whether it holds `_ABSENT`."""
    decoder = codecs.getincrementaldecoder(codec)("strict")
    done, held, tail = 0, False, ""
    with path.open("rb") as src, out.open("w", encoding="utf-8", newline="") as dst:
        try:
            for chunk in iter(lambda: src.read(_CHUNK), b""):
                held, tail = _written(dst, decoder.decode(chunk), held, tail)
                done += len(chunk)
            held, _ = _written(dst, decoder.decode(b"", final=True), held, tail)
        except UnicodeDecodeError as exc:
            raise Unreadable(
                f"unreadable ({codec}, "
                + (
                    "the code page picked, fails at "
                    if picked
                    else "which charset-normalizer found, fails at "
                )
                + f"byte {done + exc.start}"
                + ("" if picked else f": {_JUDGED}")
                + ")"
            ) from exc
    return held


def _option(value: str) -> str:
    # the sniffer writes an option it found absent as "(empty)"
    return "" if value == "(empty)" else value


# DuckDB 2.0 stores no rejects when told the dialect (auto_detect=false), so a
# record is read from strict mode's first error: its line, and why, under the
# names its reject table used.
_CSV_ERROR = re.compile(r"CSV Error on Line: (\d+)")
_COLUMNS = re.compile(r"Expected Number of Columns: (\d+) Found: (\d+)")
_KINDS = (
    ("unterminated quote", "UNQUOTED VALUE"),
    ("invalid unicode", "INVALID UNICODE"),
    ("maximum line size", "LINE SIZE OVER MAXIMUM"),
)


def _reject(exc: duckdb.Error) -> tuple[int, str] | None:
    """(record line, kind) of strict mode's CSV error; None for any other."""
    text = str(exc)
    if (found := _CSV_ERROR.search(text)) is None:
        return None
    # the reason is the last line before "Possible fixes:": the record quoted
    # above it (any number of lines) is the file's text, never read as a reason
    head = text.split("\nPossible fixes:", 1)[0]
    reason = next((ln for ln in reversed(head.splitlines()) if ln.strip()), "")
    if columns := _COLUMNS.fullmatch(reason.strip()):
        wanted, got = map(int, columns.groups())
        return int(found[1]), "TOO MANY COLUMNS" if got > wanted else "MISSING COLUMNS"
    lowered = reason.lower()
    kind = next((k for words, k in _KINDS if words in lowered), "INVALID STATE")
    return int(found[1]), kind


def _scan(width: int, nulls: bool = True) -> str:
    """`nulls`: an empty field reads null, as padding does; otherwise only
    padding does."""
    columns = "{" + ", ".join(f"'c{i}': 'VARCHAR'" for i in range(1, width + 1)) + "}"
    return (
        f"read_csv($path, auto_detect=false, columns={columns}, delim=$delim, "
        "quote=$quote, escape=$escape, header=false, skip=0, encoding='utf-8', "
        "null_padding=true, parallel=false, strict_mode=true"
        + ("" if nulls else f", nullstr='{_ABSENT}', allow_quoted_nulls=false")
        + ")"
    )


def _duckdb(what: str, run):
    try:
        return run()
    except duckdb.Error as exc:
        raise Unreadable(
            f"unreadable (DuckDB {what}: {str(exc).splitlines()[0]})"
        ) from exc


class _File:
    """The file's one sheet, as DuckDB reads it."""

    def __init__(self, path: Path, chosen: tuple[str, ...] = ()) -> None:
        self._dir = tempfile.TemporaryDirectory(prefix="duckdb-csv-")
        try:
            self._open(path, chosen)
        except BaseException:
            self._dir.cleanup()
            raise

    def _open(self, path: Path, chosen: tuple[str, ...]) -> None:
        given = picks(chosen)
        if "encoding" in given:
            # the person's pick, never charset-normalizer's guess
            found = codec = given["encoding"]
            try:
                codecs.lookup(codec)
            except LookupError as exc:
                raise Unreadable(f"unreadable (no codec {codec})") from exc
        else:
            found, codec = _codec(path)
        self._utf8 = Path(self._dir.name) / "source.csv"
        self._marked = _transcode(path, codec, self._utf8, "encoding" in given)
        self.names = [path.name]
        self._params: dict[str, str] = {"path": str(self._utf8)}
        self._width = 0
        if self._utf8.stat().st_size:
            con = duckdb.connect()
            try:
                told = ", delim=$told" if "delimiter" in given else ""
                params = self._params | ({"told": given["delimiter"]} if told else {})
                delim, quote, escape, columns = _duckdb(
                    "sniffs no dialect",
                    lambda: con.execute(
                        "SELECT Delimiter, Quote, Escape, Columns FROM sniff_csv($path, "
                        f"ignore_errors=true, header=false, skip=0, sample_size=-1{told})",
                        params,
                    ).fetchone(),
                )
            finally:
                con.close()
            self._params |= {
                "delim": _option(delim),
                "quote": _option(quote),
                "escape": _option(escape),
            }
            # one column stays one: a blank line is then its empty value
            self._width = self._widened(
                1 if len(columns) == 1 else min(max(2 * len(columns), _WIDE), _MAX_COL)
            )
        self.found: dict[str, object] = {
            "encoding": found,
            "delimiter": self._params.get("delim", ","),
        }
        if given:
            self.found["told"] = [label(kind, value) for kind, value in given.items()]

    def _rejected(self, width: int) -> tuple[int, dict[int, str]]:
        """(the rows DuckDB returns at `width`, the first record it rejects by
        its number, with why)."""
        con = duckdb.connect()
        try:
            (count,) = con.execute(
                f"SELECT count(*) FROM {_scan(width)}", self._params
            ).fetchone()
        except duckdb.Error as exc:
            if (rejected := _reject(exc)) is None:
                raise Unreadable(
                    f"unreadable (DuckDB cannot read it: {str(exc).splitlines()[0]})"
                ) from exc
            line, kind = rejected
            return 0, {line: kind}
        finally:
            con.close()
        return count, {}

    def _widened(self, width: int) -> int:
        """A width, doubled until no row is longer: every other row DuckDB
        rejects makes it abstain, saying which and why."""
        while True:
            self._count, rejected = self._rejected(width)
            other = [
                (line, kind)
                for line, kind in rejected.items()
                if kind != "TOO MANY COLUMNS"
            ]
            if other:
                line, kind = other[0]
                raise Unreadable(
                    f"unreadable (DuckDB rejects record {line}: {kind.lower()})"
                )
            if not rejected:
                return width
            if width >= _MAX_COL:
                raise Unreadable(
                    f"unreadable (a row lies past a sheet's {_MAX_COL:,} columns)"
                )
            width = min(width * 2, _MAX_COL)

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        """(row number, its cells in column order) for each row holding one."""
        if not self._width:
            return
        con = duckdb.connect()
        try:
            result = _duckdb(
                "cannot read it",
                lambda: con.execute(
                    f"SELECT * FROM {_scan(self._width)}", self._params
                ),
            )
            row = 0
            while batch := _duckdb("cannot read it", lambda: result.fetchmany(_FETCH)):
                for values in batch:
                    row += 1
                    if row > _MAX_ROW:
                        raise Unreadable(
                            f"unreadable (row {row} lies past a sheet's "
                            f"{_MAX_ROW:,} rows)"
                        )
                    found = [
                        region(f"{letters(c)}{row}", "s", value, None)
                        for c, value in enumerate(values, 1)
                        if value
                    ]
                    if found:
                        yield row, found
        finally:
            con.close()

    def shape(self, name: str) -> Shape:
        """The rows with fewer fields than the header, the first row, and
        those with a value past its last column (C92), found in one more
        scan that reads an empty field as text; a delimited file hides and
        merges nothing. A file of one column has no ragged row: a longer
        one widened it. Where that scan's rows and the cells' part, or the
        file holds the null string it is given, the rows are unplaced."""
        if self._width <= 1:
            return Shape()
        if self._marked:
            return Shape(unplaced=True)
        con = duckdb.connect()
        try:
            result = _duckdb(
                "cannot read it",
                lambda: con.execute(
                    f"SELECT * FROM {_scan(self._width, nulls=False)}",
                    self._params,
                ),
            )
            row, width, longer, shorter = 0, 0, set(), set()
            while batch := _duckdb("cannot read it", lambda: result.fetchmany(_FETCH)):
                for values in batch:
                    row += 1
                    if row == 1:
                        width = max(
                            (c for c, v in enumerate(values, 1) if v is not None),
                            default=0,
                        )
                    elif width and values[width - 1] is None:
                        shorter.add(row)
                    elif any(values[width:]):
                        longer.add(row)
        finally:
            con.close()
        if row != self._count:
            return Shape(unplaced=True)
        return Shape(longer_rows=frozenset(longer), shorter_rows=frozenset(shorter))

    def close(self) -> None:
        self._dir.cleanup()


@contextmanager
def open_book(path: Path, chosen: tuple[str, ...] = ()) -> Iterator[_File]:
    """The file as a workbook of one sheet, told a person's picks."""
    book = _File(path, chosen)
    try:
        yield book
    finally:
        book.close()
