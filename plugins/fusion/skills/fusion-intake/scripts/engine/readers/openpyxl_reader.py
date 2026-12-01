# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "openpyxl>=3.1.0"]
# ///
"""openpyxl as the second sheet reader: it parses the workbook its own way,
so where it agrees with our SpreadsheetML reader, two independent parses
agree (C88, twin C61).

openpyxl gives a cell its cached value or its formula, never both: the
workbook is loaded twice, once for each. It reads an empty cached value
(`<v></v>`) as none at all, so a formula's empty result and a formula never
calculated look alike to it. There it gives no type — it abstains on what
it cannot tell, and never claims "no stored result" on its own.

Two known places where it reads apart from our reader, each a dispute for
judgment and never a false confirmation: a text holding a literal
`_xHHHH_` (openpyxl drops the `_x005F_` that escapes it, so it decodes as
a character), and a time whose serial falls on a half millisecond (the two
round it apart)."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import openpyxl
from openpyxl.utils.cell import get_column_letter, range_boundaries
from openpyxl.utils.datetime import CALENDAR_MAC_1904

# not public: read-only mode keeps no merges and no hidden rows or columns,
# and this parser — the one read-only mode itself runs — collects them
from openpyxl.worksheet import _reader
from openpyxl.worksheet.formula import ArrayFormula, DataTableFormula

from readers import Unreadable
from readers.cells import STATES, BrokenText, Shape, levels, region, shown, unescape

# what a format code shows is read by our reader's rule, so the two never
# split on a code both parsed alike — the code itself each finds its own way
from readers.sheetml import format_kind

# the grid ECMA-376 allows: XFD columns, 1,048,576 rows
_MAX_COL, _MAX_ROW = 16_384, 1_048_576

READER = {
    "reader": "openpyxl",
    "engine": "openpyxl",
    "version": openpyxl.__version__,
    "lineage": "openpyxl",
}


def _formula(data_type: str, value: object) -> str | None:
    """openpyxl's formula, by its data type: a text that starts with `=`
    is still text."""
    if data_type != "f":
        return None
    if isinstance(value, ArrayFormula):
        return value.text
    if isinstance(value, DataTableFormula):
        # a what-if table: its formula is the input cells it runs on
        return f"=TABLE({value.r1 or ''},{value.r2 or ''})"
    return str(value)


def _text(data_type: str, value: object, ref: str) -> tuple[str | None, str]:
    """openpyxl hands a string back as stored: its `_xHHHH_` escapes are
    still in it (`_x000D_` for a carriage return), and are decoded here."""
    if data_type == "e":
        return "e", str(value)
    kind, text = shown(value)
    if kind != "s":
        return kind, text
    try:
        return kind, unescape(text)
    except BrokenText as exc:
        raise Unreadable(f"unreadable (cell {ref}: {exc})") from exc


def _guarded(rows: Iterator) -> Iterator:
    """openpyxl's rows, parsed one at a time: only its own parsing is
    guarded, so a fault of ours, between rows, still crashes visibly."""
    while True:
        try:
            row = next(rows)
        except StopIteration:
            return
        except Exception as exc:  # noqa: BLE001 — any failure inside openpyxl is the file's
            raise Unreadable(f"unreadable ({exc.__class__.__name__}: {exc})") from exc
        yield row


def _open(path: Path, data_only: bool):
    try:
        return openpyxl.load_workbook(path, read_only=True, data_only=data_only)
    except Exception as exc:  # noqa: BLE001 — any failure inside openpyxl is the file's
        raise Unreadable(f"unreadable ({exc.__class__.__name__}: {exc})") from exc


class _Book:
    """Both of openpyxl's loads, read-only so a sheet streams row by row:
    one gives each cell's cached value, the other its formula."""

    def __init__(self, path: Path) -> None:
        self._values = _open(path, data_only=True)
        try:
            self._formulas = _open(path, data_only=False)
        except BaseException:
            self._values.close()
            raise
        if not self._values.sheetnames:
            self.close()
            # a workbook holds at least one sheet: openpyxl read past them
            # (a Strict-flavour file), and an empty answer is no reading
            raise Unreadable("unreadable (openpyxl found no sheet)")
        self.names: list[str] = list(self._values.sheetnames)
        # what a reading says of the whole workbook: its date system (C95)
        self.found: dict[str, object] = (
            {"date1904": True} if self._values.epoch == CALENDAR_MAC_1904 else {}
        )

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        """(row number, its cells in column order) for each row holding a
        cell. openpyxl's read-only parse skips a row that comes after a later
        one; our reader refuses such a file, so openpyxl then reads it alone."""
        values, formulas = self._values[name], self._formulas[name]
        # a chartsheet has no cells
        if not hasattr(values, "iter_rows"):
            return
        for ws in (values, formulas):
            # a stale <dimension> would cut the read short: read to the last row
            ws.reset_dimensions()
        for cached_row, written_row in zip(
            _guarded(values.iter_rows()), _guarded(formulas.iter_rows()), strict=True
        ):
            cached = {c.column: c for c in cached_row if c.value is not None}
            written = {c.column: c for c in written_row if c.value is not None}
            if not (cached or written):
                continue
            row = next(iter((cached or written).values())).row
            regions = []
            for column in sorted(cached.keys() | written.keys()):
                ref = f"{get_column_letter(column)}{row}"
                w = written.get(column)
                formula = None if w is None else _formula(w.data_type, w.value)
                if column in cached:
                    kind, text = _text(
                        cached[column].data_type, cached[column].value, ref
                    )
                else:
                    kind, text = None, ""
                styled = cached.get(column) or w
                shows = format_kind(styled.number_format)
                indent = (
                    levels(styled.alignment.indent)
                    if styled.alignment is not None
                    else 0
                )
                regions.append(region(ref, kind, text, formula, shows, indent))
            yield row, regions

    def shape(self, name: str) -> Shape:
        """What the sheet hides and merges, from openpyxl's own sheet
        parser run over the sheet once more. Should a release move that
        parser, openpyxl abstains on the workbook, saying why."""
        ws = self._formulas[name]
        state = ws.sheet_state
        if state not in STATES:
            raise Unreadable(f"unreadable (openpyxl reads sheet {name!r} as {state!r})")
        if not hasattr(ws, "iter_rows"):
            return Shape(state)
        parser_class = getattr(_reader, "WorkSheetParser", None)
        if parser_class is None or not all(
            hasattr(ws, a) for a in ("_get_source", "_shared_strings")
        ):
            raise Unreadable(
                f"unreadable (openpyxl {openpyxl.__version__} no longer has the "
                "sheet parser its hidden rows and merges come from)"
            )
        rows: list[int] = []
        try:
            with ws._get_source() as source:
                parser = parser_class(source, ws._shared_strings)
                for _ in parser.parse():
                    # a row's dimensions taken as it is parsed: kept, a row
                    # height on each of 320k rows weighs ~0.1 GB (R14-5)
                    attrs = parser.row_dimensions.pop(str(parser.row_counter), None)
                    if attrs and attrs.get("hidden") in ("1", "true"):
                        rows.append(parser.row_counter)
            columns = [
                n
                for attrs in parser.column_dimensions.values()
                if attrs.get("hidden") in ("1", "true")
                for n in range(int(attrs["min"]), int(attrs["max"]) + 1)
            ]
            refs = (
                [m.ref for m in parser.merged_cells.mergeCell]
                if parser.merged_cells
                else []
            )
            # parsed into the parser's own `sheet_format` when the sheet has one
            zero = getattr(getattr(parser, "sheet_format", None), "zeroHeight", None)
        except Exception as exc:  # noqa: BLE001 — any failure inside openpyxl is the file's
            raise Unreadable(f"unreadable ({exc.__class__.__name__}: {exc})") from exc
        merged = []
        for ref in refs:
            left, top, right, bottom = range_boundaries(ref)
            merged.append((top, left, bottom, right))
        # openpyxl takes XFE and row 0 as given: off the grid, the file is wrong
        if (
            not all(1 <= c <= _MAX_COL for c in columns)
            or not all(1 <= r <= _MAX_ROW for r in rows)
            or not all(
                1 <= top and bottom <= _MAX_ROW and 1 <= left and right <= _MAX_COL
                for top, left, bottom, right in merged
            )
        ):
            raise Unreadable(
                f"unreadable (sheet {name!r} hides or merges off the grid)"
            )
        return Shape(
            state,
            frozenset(rows),
            frozenset(columns),
            frozenset(merged),
            default_rows="hidden" if zero else "visible",
        )

    def close(self) -> None:
        self._values.close()
        self._formulas.close()


@contextmanager
def open_book(path: Path) -> Iterator[_Book]:
    """The workbook's sheet names, and each sheet's rows on demand."""
    book = _Book(path)
    try:
        yield book
    finally:
        book.close()


def read(path: Path) -> dict[str, dict]:
    """Every sheet's reading whole, by name, in openpyxl's order."""
    with open_book(path) as book:
        return {
            name: READER
            | book.found
            | {"regions": [c for _, row in book.rows(name) for c in row]}
            for name in book.names
        }
