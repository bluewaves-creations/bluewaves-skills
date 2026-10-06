# /// script
# requires-python = ">=3.11"
# dependencies = ["charset-normalizer==3.5.2", "duckdb==2.0.0.dev2610011535"]
# ///
"""DuckDB `read_csv` as the second reader of delimited text (C91, twin C78).

DuckDB detects no encoding (it reads UTF-8, UTF-16 and Latin-1 when told),
so charset-normalizer finds the file's on its own, never told what our
reader found, and the text is handed to DuckDB in UTF-8. DuckDB's sniffer
then finds the delimiter, the quote and the escape itself.

Three things DuckDB does that this reader works around, each measured on
the pinned preview (task 15.1):
- left to sniff everything, it skips the records before a ragged row
  (`skip` sniffed as 5): `skip=0` and `header=false` are always given;
- a row longer than the sniffed width is rejected, which would move every
  row after it up one: a counting pass widens the columns until none is;
- a short row is padded with nulls, which are no cells, as an empty field
  is no cell to our reader; padding needs the scan unparallel when a
  quoted field holds a newline;
- its ragged rows are those it rejects read unpadded at the header's
  width, numbered counting blank lines, which it never returns: the blank
  lines are counted in its own dialect to place them.
It drops a blank line in a file of several columns and keeps it in a file
of one, as an empty value: our reader reads them the same way."""

import bisect
import codecs
import itertools
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import charset_normalizer
import duckdb

from readers import Unreadable
from readers.cells import Shape, letters, region

READER = {"reader": "duckdb", "engine": "duckdb", "version": duckdb.__version__,
          "lineage": "duckdb", "decoder": f"charset-normalizer {charset_normalizer.__version__}"}

_MAX_COL, _MAX_ROW = 16_384, 1_048_576
# what charset-normalizer is shown: enough text to tell, cut on a line
_SAMPLE = 1 << 20
_CHUNK = 1 << 20
_FETCH = 1_000


def _sample(path: Path) -> bytes:
    with path.open("rb") as f:
        head = f.read(_SAMPLE)
        more = bool(f.read(1))
    if not more or b"\n" not in head:
        return head
    # a sample cut inside a character reads as another encoding altogether
    # (UTF-8 cut short reads as Shift-JIS): end it after a line
    end = head.rindex(b"\n") + 1
    if end % 2 and end < len(head) and head[end] == 0:
        # UTF-16 LE's newline is \n then a zero byte
        end += 1
    return head[:end]


def _codec(path: Path) -> tuple[str, str]:
    """(the encoding found, the codec that decodes it, its mark dropped)."""
    try:
        best = charset_normalizer.from_bytes(_sample(path)).best()
    except Exception as exc:  # noqa: BLE001 — any failure inside charset-normalizer is the file's
        raise Unreadable(f"unreadable (charset-normalizer: {exc})") from exc
    if best is None:
        raise Unreadable("unreadable (charset-normalizer finds no text encoding)")
    # utf_16 and utf_32 drop their mark themselves; utf_8 keeps it as text
    return best.encoding, "utf_8_sig" if best.bom and best.encoding == "utf_8" else best.encoding


def _transcode(path: Path, codec: str, out: Path) -> None:
    """The file in UTF-8, decoded with the codec found, a chunk at a time."""
    decoder = codecs.getincrementaldecoder(codec)("strict")
    done = 0
    with path.open("rb") as src, out.open("w", encoding="utf-8", newline="") as dst:
        try:
            for chunk in iter(lambda: src.read(_CHUNK), b""):
                text = decoder.decode(chunk)
                if "\x00" in text:
                    raise Unreadable("unreadable (it holds a NUL: binary, not text)")
                dst.write(text)
                done += len(chunk)
            dst.write(decoder.decode(b"", final=True))
        except UnicodeDecodeError as exc:
            raise Unreadable(f"unreadable ({codec}, which charset-normalizer found, fails at "
                             f"byte {done + exc.start})") from exc


def _option(value: str) -> str:
    # the sniffer writes an option it found absent as "(empty)"
    return "" if value == "(empty)" else value


def _scan(width: int, rejects: bool, padded: bool = True) -> str:
    columns = "{" + ", ".join(f"'c{i}': 'VARCHAR'" for i in range(1, width + 1)) + "}"
    return (f"read_csv($path, auto_detect=false, columns={columns}, delim=$delim, "
            "quote=$quote, escape=$escape, header=false, skip=0, encoding='utf-8', "
            f"null_padding={'true' if padded else 'false'}, parallel=false, strict_mode=true"
            + (", store_rejects=true" if rejects else "") + ")")


def _duckdb(what: str, run):
    try:
        return run()
    except duckdb.Error as exc:
        raise Unreadable(f"unreadable (DuckDB {what}: {str(exc).splitlines()[0]})") from exc


class _File:
    """The file's one sheet, as DuckDB reads it."""

    def __init__(self, path: Path) -> None:
        self._dir = tempfile.TemporaryDirectory(prefix="duckdb-csv-")
        try:
            self._open(path)
        except BaseException:
            self._dir.cleanup()
            raise

    def _open(self, path: Path) -> None:
        found, codec = _codec(path)
        self._utf8 = Path(self._dir.name) / "source.csv"
        _transcode(path, codec, self._utf8)
        self.names = [path.name]
        self._params: dict[str, str] = {"path": str(self._utf8)}
        self._width = 0
        if self._utf8.stat().st_size:
            con = duckdb.connect()
            try:
                delim, quote, escape, columns = _duckdb("sniffs no dialect", lambda: con.execute(
                    "SELECT Delimiter, Quote, Escape, Columns FROM sniff_csv($path, "
                    "ignore_errors=true, header=false, skip=0)", self._params).fetchone())
            finally:
                con.close()
            self._params |= {"delim": _option(delim), "quote": _option(quote),
                             "escape": _option(escape)}
            self._width = self._widened(len(columns))
        self.found = {"encoding": found, "delimiter": self._params.get("delim", ",")}

    def _rejected(self, width: int, padded: bool = True) -> tuple[int, dict[int, str]]:
        """(the rows DuckDB returns at `width`, each record it rejects by its
        number — counting blank lines — with why)."""
        con = duckdb.connect()
        try:
            (count,) = _duckdb("cannot read it", lambda: con.execute(
                f"SELECT count(*) FROM {_scan(width, rejects=True, padded=padded)}",
                self._params).fetchone())
            rejected = con.execute("SELECT line, first(error_type ORDER BY column_idx) "
                                   "FROM reject_errors GROUP BY line ORDER BY line").fetchall()
        finally:
            con.close()
        return count, dict(rejected)

    def _widened(self, width: int) -> int:
        """The sniffed width, doubled until no row is longer: every other
        row DuckDB rejects makes it abstain, saying which and why."""
        while True:
            self._count, rejected = self._rejected(width)
            other = [(line, kind) for line, kind in rejected.items()
                     if kind != "TOO MANY COLUMNS"]
            if other:
                line, kind = other[0]
                raise Unreadable(f"unreadable (DuckDB rejects record {line}: {kind.lower()})")
            if not rejected:
                return width
            if width >= _MAX_COL:
                raise Unreadable(f"unreadable (a row lies past a sheet's {_MAX_COL:,} columns)")
            width = min(width * 2, _MAX_COL)

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        """(row number, its cells in column order) for each row holding one."""
        if not self._width:
            return
        con = duckdb.connect()
        try:
            result = _duckdb("cannot read it", lambda: con.execute(
                f"SELECT * FROM {_scan(self._width, rejects=False)}", self._params))
            row = 0
            while batch := _duckdb("cannot read it", lambda: result.fetchmany(_FETCH)):
                for values in batch:
                    row += 1
                    if row > _MAX_ROW:
                        raise Unreadable(f"unreadable (row {row} lies past a sheet's "
                                         f"{_MAX_ROW:,} rows)")
                    found = [region(f"{letters(c)}{row}", "s", value, None)
                             for c, value in enumerate(values, 1) if value]
                    if found:
                        yield row, found
        finally:
            con.close()

    def shape(self, name: str) -> Shape:
        """The rows with more or fewer fields than the header, as DuckDB
        rejects them read without padding at the header's width (C92); a
        delimited file hides and merges nothing. In a file of one column a
        blank line is an empty value, and a longer row widened it."""
        if self._width <= 1:
            return Shape()
        con = duckdb.connect()
        try:
            first = _duckdb("cannot read it", lambda: con.execute(
                f"SELECT * FROM {_scan(self._width, rejects=False)} LIMIT 1",
                self._params).fetchone()) or ()
        finally:
            con.close()
        # unpadded at a width, DuckDB rejects a record with fewer fields as
        # missing columns, and one with a value past it as too many — extra
        # empty fields it lets by. The header's width is the widest it fills.
        width = max((c for c, v in enumerate(first, 1) if v), default=1)
        _, rejected = self._rejected(width, padded=False)
        blanks: list[int] | None = None
        while True:
            _, wider = self._rejected(width + 1, padded=False)
            # a blank record is never rejected: record 1 rejected is the header
            if 1 not in wider and wider and blanks is None:
                blanks = self._blank_records(max(wider))
                if blanks is None:
                    return Shape(unplaced=True)
            header = 1 if blanks is None else next(
                n for n in itertools.count(1) if n not in blanks)
            if wider.get(header) == "MISSING COLUMNS":
                break
            width, rejected = width + 1, wider
        if not rejected:
            return Shape()
        if blanks is None:
            blanks = self._blank_records(max(rejected))
            if blanks is None:
                return Shape(unplaced=True)
        rows = {line - bisect.bisect_left(blanks, line): kind for line, kind in rejected.items()}
        return Shape(longer_rows=frozenset(r for r, k in rows.items() if k == "TOO MANY COLUMNS"),
                     shorter_rows=frozenset(r for r, k in rows.items() if k != "TOO MANY COLUMNS"))

    def _blank_records(self, last: int) -> list[int] | None:
        """The numbers of the blank records, counting them, in the dialect
        DuckDB sniffed: DuckDB numbers what it rejects so, and returns no
        blank line. None when this count and DuckDB's disagree — the rows
        could not be placed. A misplaced row would show as a dispute with
        our reader, never as an agreement."""
        quote, escape = self._params["quote"], self._params["escape"]
        record, blanks, empty, inside, after_cr, held = 0, [], True, False, False, ""
        with self._utf8.open(encoding="utf-8", newline="") as text:
            for chunk in iter(lambda: text.read(_CHUNK), ""):
                for ch in chunk:
                    if after_cr:
                        after_cr = False
                        if ch == "\n":
                            continue
                    if inside:
                        if held == "escape":
                            held = ""
                            continue
                        if held == "quote":
                            held = ""
                            if ch == quote and escape == quote:
                                continue
                            inside = False
                        elif escape and ch == escape and escape != quote:
                            held = "escape"
                            continue
                        elif ch == quote:
                            held = "quote"
                            continue
                        else:
                            continue
                    if ch in "\r\n":
                        record += 1
                        if empty:
                            blanks.append(record)
                        empty, after_cr = True, ch == "\r"
                        continue
                    empty = False
                    if quote and ch == quote:
                        inside = True
        if not empty:
            record += 1
        if record - len(blanks) != self._count or last > record or last in blanks:
            return None
        return blanks

    def close(self) -> None:
        self._dir.cleanup()


@contextmanager
def open_book(path: Path) -> Iterator[_File]:
    """The file as a workbook of one sheet."""
    book = _File(path)
    try:
        yield book
    finally:
        book.close()
