# /// script
# requires-python = ">=3.11"
# dependencies = ["xlrd==2.0.2"]
# ///
"""xlrd as the first reader of a legacy Excel workbook (`.xls`, BIFF), set
against LibreOffice's own parse of it (`libreoffice_xls`): two independent
parsers of the same binary records (C89, twin C76).

xlrd reads each cell's stored value, never its formula: its readings say
so (`abstains: ["formula"]`), and a formula then stands on LibreOffice's
reading alone. It tells a date from a number by its own test of the number
format; what it cannot tell, it is told by the same format: a format with
`[h]`, `[m]` or `[s]` prints a duration, and a serial below 1 is a time of
day in the 1900 system (it has no day 0), and in the 1904 one unless the
format prints a day — read by the SpreadsheetML reader's rule, so the two
readers never split on what a format shows. It finds what a sheet
hides and merges with `formatting_info`."""

import datetime as dt
import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import xlrd

from readers import Unreadable, sheetml
from readers.cells import STATES, Shape, letters, region, shown

READER = {
    "reader": "xlrd",
    "engine": "xlrd",
    "version": xlrd.__version__,
    "lineage": "xlrd",
    "abstains": ["formula"],
}

_ELAPSED = re.compile(r"\[(h+|m+|s+)\]", re.IGNORECASE)
_MS = dt.timedelta(milliseconds=1)


def _ms(value: dt.datetime) -> dt.datetime:
    """To the millisecond, as the SpreadsheetML reader reads a serial."""
    whole = value.replace(microsecond=0)
    return whole + _MS * round(value.microsecond / 1000)


class _Book:
    def __init__(self, path: Path) -> None:
        try:
            self._book = xlrd.open_workbook(
                str(path), formatting_info=True, on_demand=True
            )
        except Exception as exc:  # noqa: BLE001 — any failure inside xlrd is the file's
            if "encrypted" in str(exc).lower():
                raise Unreadable("encrypted") from exc
            raise Unreadable(f"unreadable ({exc.__class__.__name__}: {exc})") from exc
        self.names: list[str] = self._book.sheet_names()
        # what a reading says of the whole workbook: its date system (C95)
        self.found: dict[str, object] = (
            {"date1904": True} if self._book.datemode == 1 else {}
        )

    def _sheet(self, name: str):
        try:
            return self._book.sheet_by_name(name)
        except Exception as exc:  # noqa: BLE001 — any failure inside xlrd is the file's
            raise Unreadable(
                f"unreadable (sheet {name!r}: {exc.__class__.__name__}: {exc})"
            ) from exc

    def _format(self, xf_index: int) -> str:
        xf = self._book.xf_list[xf_index]
        fmt = self._book.format_map.get(xf.format_key)
        return fmt.format_str if fmt is not None else ""

    def _date(self, serial: float, xf_index: int) -> object:
        code = self._format(xf_index)
        if _ELAPSED.search(code):
            return dt.timedelta(milliseconds=round(serial * 86_400_000))
        if serial < 0 or (self._book.datemode == 0 and 60 <= serial < 61):
            # no day holds it — before every epoch, or Lotus's 1900-02-29,
            # which xlrd would print as the 28th: the number it is
            return serial
        # the 1900 system has no day 0; the 1904 one's is a day only a
        # format printing one shows (R15-7)
        if 0 <= serial < 1 and (
            self._book.datemode == 0 or not sheetml.date_kind(code).day
        ):
            return (
                dt.datetime.min + dt.timedelta(milliseconds=round(serial * 86_400_000))
            ).time()
        try:
            return _ms(xlrd.xldate_as_datetime(serial, self._book.datemode))
        except (xlrd.xldate.XLDateError, OverflowError, ValueError):
            # past every calendar xlrd knows: the number it is
            return serial

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        """(row number, its cells in column order) for each row holding one."""
        sheet = self._sheet(name)
        try:
            for r in range(sheet.nrows):
                found = []
                for c, cell in enumerate(sheet.row(r)):
                    ref = f"{letters(c + 1)}{r + 1}"
                    if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                        continue
                    shows = sheetml.format_kind(self._format(cell.xf_index))
                    indent = self._book.xf_list[cell.xf_index].alignment.indent_level
                    if cell.ctype == xlrd.XL_CELL_ERROR:
                        text = xlrd.error_text_from_code.get(cell.value)
                        if text is None:
                            raise Unreadable(
                                f"unreadable (cell {ref} holds error code {cell.value})"
                            )
                        found.append(region(ref, "e", text, None, shows, indent))
                        continue
                    value = (
                        bool(cell.value)
                        if cell.ctype == xlrd.XL_CELL_BOOLEAN
                        else self._date(cell.value, cell.xf_index)
                        if cell.ctype == xlrd.XL_CELL_DATE
                        else cell.value
                    )
                    kind, text = shown(value)
                    found.append(region(ref, kind, text, None, shows, indent))
                if found:
                    yield r + 1, found
        finally:
            self._book.unload_sheet(name)

    def shape(self, name: str) -> Shape:
        """What the sheet hides and merges, from its row, column and merge
        records."""
        sheet = self._sheet(name)
        try:
            state = STATES[sheet.visibility] if sheet.visibility in (0, 1, 2) else None
            if state is None:
                raise Unreadable(
                    f"unreadable (sheet {name!r} has visibility {sheet.visibility})"
                )
            return Shape(
                state,
                frozenset(
                    r + 1 for r, info in sheet.rowinfo_map.items() if info.hidden
                ),
                frozenset(
                    c + 1 for c, info in sheet.colinfo_map.items() if info.hidden
                ),
                # upper limits exclusive, zero-based: one-based and inclusive
                frozenset(
                    (rlo + 1, clo + 1, rhi, chi)
                    for rlo, rhi, clo, chi in sheet.merged_cells
                ),
                # DEFAULTROWHEIGHT's fDyZero: a row with no ROW record is hidden
                default_rows="hidden" if sheet.default_row_hidden else "visible",
            )
        finally:
            self._book.unload_sheet(name)

    def close(self) -> None:
        self._book.release_resources()


@contextmanager
def open_book(path: Path) -> Iterator[_Book]:
    """The workbook's sheet names, and each sheet's rows on demand."""
    book = _Book(path)
    try:
        yield book
    finally:
        book.close()
