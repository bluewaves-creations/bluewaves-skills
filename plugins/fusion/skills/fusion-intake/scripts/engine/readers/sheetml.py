# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""Our own SpreadsheetML reader (ECMA-376 Part 1 §18): an xlsx or xlsm read
from its XML with the standard library alone, independent of openpyxl.

Every sheet the workbook lists is read, in its order, keyed by name, and
streamed row by row; each non-empty cell becomes one region
(`readers.cells`). A formula sits beside
its cached value, a shared formula is translated to each cell it fills, and
a number is a date when its number format says so (§18.8.30–31); what the
format shows is recorded beside the value (C95).

What the file cannot back is refused as `Unreadable`, naming the fault; a
fault of our own code still crashes visibly."""

import datetime as dt
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

from readers import Unreadable
from readers.cells import STATES, BrokenText, Shape, levels, region, shown
from readers.cells import unescape as _decode

MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_R_ID = "{" + _REL_NS + "}id"
_PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"
# the Strict flavour of ECMA-376 names the same parts under its own namespaces
_STRICT_MAIN = "{http://purl.oclc.org/ooxml/spreadsheetml/main}"
_STRICT_REL = "http://purl.oclc.org/ooxml/officeDocument/relationships"

READER = {
    "reader": "own SpreadsheetML",
    "engine": "sheetml",
    "version": "1",
    "lineage": "sheetml",
}

_REF = re.compile(r"([A-Z]{1,3})([0-9]+)")
_MAX_COL, _MAX_ROW = 16_384, 1_048_576
# §18.8.30: the built-in formats that print a date or a time (14–22, 45–47),
# and the East Asian ones every locale maps to dates (27–36, 50–58); of
# them, 18–21 and 45–47 print a time of day alone
_DATE_IDS = frozenset([*range(14, 23), *range(45, 48), *range(27, 37), *range(50, 59)])
_TIME_IDS = frozenset([*range(18, 22), *range(45, 48)])
_ELAPSED_IDS = frozenset([46])
# `0%`, `0.00%`, and text `@`
_PERCENT_IDS, _TEXT_IDS = frozenset([9, 10]), frozenset([49])
_WINDOWS_EPOCH = dt.datetime(1899, 12, 30)
_MAC_EPOCH = dt.datetime(1904, 1, 1)


def col_number(letters: str) -> int:
    n = 0
    for c in letters:
        n = n * 26 + ord(c) - 64
    return n


def col_letters(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def _cell_ref(ref: str) -> tuple[int, int]:
    m = _REF.fullmatch(ref)
    row, col = (int(m[2]), col_number(m[1])) if m else (0, 0)
    if not (1 <= row <= _MAX_ROW and 1 <= col <= _MAX_COL):
        raise Unreadable(f"unreadable (a cell reference {ref!r} names no cell)")
    return row, col


def _true(raw: str | None) -> bool:
    # xsd:boolean: `1` and `true` are true, anything else (and none) false
    return raw in ("1", "true")


def _merge(ref: str) -> tuple[int, int, int, int]:
    """(top, left, bottom, right) of a merged range, top-left first; one
    cell alone is a range of one."""
    first, sep, last = ref.partition(":")
    # `B2` alone is a range of one; `B2:` is cut, and _cell_ref refuses it
    (top, left), (bottom, right) = _cell_ref(first), _cell_ref(last if sep else first)
    if top > bottom or left > right:
        raise Unreadable(f"unreadable (a merge {ref!r} runs backwards)")
    return top, left, bottom, right


def unescape(text: str) -> str:
    try:
        return _decode(text)
    except BrokenText as exc:
        raise Unreadable(f"unreadable ({exc})") from exc


# --- number formats ---------------------------------------------------------

# a quoted literal, an escaped or padding character, a [Red] or [$-409]
# bracket — none of them prints a date part (§18.8.31)
_LITERAL = re.compile(r'"[^"]*"|\\.|_.|\*.|\[(?![hms]+\])[^\]]*\]', re.IGNORECASE)
_ELAPSED = re.compile(r"\[(h+|m+|s+)\]", re.IGNORECASE)


class _Kind(NamedTuple):
    """What a number format prints: a date or time at all, a duration, and
    a calendar day (a year, a day, or a month's name or number)."""

    date: bool
    elapsed: bool
    day: bool


_NUMBER = _Kind(False, False, False)


def _date_code(code: str) -> _Kind:
    """Read from the code's first section, the one a positive number takes.
    An `m` is a month unless it follows an hour or comes before seconds."""
    first = _LITERAL.sub("", code.split(";")[0])
    if first.strip().lower() == "general":
        return _NUMBER
    if not re.search(r"[dmyhs]", first, re.IGNORECASE):
        return _NUMBER
    # AM/PM and A/P print the half of the day, not a month (RR15-4)
    first = re.sub(r"AM/PM|A/P", "", first, flags=re.IGNORECASE)
    minutes = re.sub(
        r"(h+[^dmyhs]*)m+|m+([^dmyhs]*s)", r"\1\2", first, flags=re.IGNORECASE
    )
    return _Kind(
        True,
        bool(_ELAPSED.search(first)),
        bool(re.search(r"[dym]", minutes, re.IGNORECASE)),
    )


# the xls reader reads a format code's day by this same rule
date_kind = _date_code


def _shows(kind: _Kind) -> str | None:
    if not kind.date:
        return None
    return "duration" if kind.elapsed else "date" if kind.day else "time"


def format_kind(code: str) -> str | None:
    """What a format code shows a value as (`cells.FORMATS`), read from its
    first section as a date is: None for General and any other number. A
    quoted or escaped `%` prints a sign, never a percent."""
    if (shown := _shows(_date_code(code))) is not None:
        return shown
    first = _LITERAL.sub("", code.split(";")[0])
    return "text" if "@" in first else "percent" if "%" in first else None


class _Formats:
    def __init__(self, styles: ET.Element | None, main: str) -> None:
        codes: dict[int, str] = {}
        xfs: list[int] = []
        self._indent: list[int] = []
        if styles is not None:
            for fmt in styles.iter(f"{main}numFmt"):
                codes[_int(fmt.get("numFmtId"), "a number format id")] = fmt.get(
                    "formatCode", ""
                )
            cell_xfs = styles.find(f"{main}cellXfs")
            if cell_xfs is not None:
                xfs = [
                    _int(xf.get("numFmtId", "0"), "a number format id")
                    for xf in cell_xfs.findall(f"{main}xf")
                ]
                # §18.8.1: an alignment's indent, in levels; openpyxl reads it whatever
                # `applyAlignment` says, and so do we
                self._indent = [
                    levels(a.get("indent"))
                    if (a := xf.find(f"{main}alignment")) is not None
                    else 0
                    for xf in cell_xfs.findall(f"{main}xf")
                ]
        self._kind: list[_Kind] = []
        self._shows: list[str | None] = []
        for fid in xfs:
            if fid in codes:
                self._kind.append(_date_code(codes[fid]))
                self._shows.append(format_kind(codes[fid]))
            else:
                kind = _Kind(
                    fid in _DATE_IDS,
                    fid in _ELAPSED_IDS,
                    fid in _DATE_IDS and fid not in _TIME_IDS,
                )
                self._kind.append(kind)
                self._shows.append(
                    _shows(kind)
                    or (
                        "percent"
                        if fid in _PERCENT_IDS
                        else "text"
                        if fid in _TEXT_IDS
                        else None
                    )
                )

    def kind(self, style: int) -> _Kind:
        # a style past the list is the default: General
        return self._kind[style] if 0 <= style < len(self._kind) else _NUMBER

    def shows(self, style: int) -> str | None:
        return self._shows[style] if 0 <= style < len(self._shows) else None

    def indent(self, style: int) -> int:
        return self._indent[style] if 0 <= style < len(self._indent) else 0


def _date(serial: float, date1904: bool, kind: _Kind) -> object:
    """The value a date-formatted number stands for: a duration, a time of
    day, or a date and time to the millisecond. A serial no calendar holds
    stays the number it is. Below 1 the 1900 system has no day (Excel prints
    the nonexistent 1900-01-00), so it is a time of day; in the 1904 system
    serial 0 is 1904-01-01, a day only a format printing one shows."""
    if kind.elapsed:
        return dt.timedelta(milliseconds=round(serial * 86_400_000))
    if serial < 0 or (not date1904 and 60 <= serial < 61):
        # no day holds it — before every epoch, or Lotus's 1900-02-29, which
        # would otherwise land on the 28th beside serial 59 (R15-10)
        return serial
    day, fraction = divmod(serial, 1)
    clock = dt.timedelta(milliseconds=round(fraction * 86_400_000))
    if 0 <= serial < 1 and clock.days == 0 and not (date1904 and kind.day):
        return (dt.datetime.min + clock).time()
    if date1904:
        epoch = _MAC_EPOCH
    else:
        epoch = _WINDOWS_EPOCH
        # Lotus's 1900-02-29 sits at serial 60: every serial below it is a day early
        if 0 < serial < 60:
            day += 1
    try:
        return epoch + dt.timedelta(days=day) + clock
    except OverflowError:
        return serial


# --- shared formulas ---------------------------------------------------------

_STRING = re.compile(r'"(?:[^"]|"")*"')
_SHEET = re.compile(r"'(?:[^']|'')*'")
_TOKEN = re.compile(
    r"(?<![A-Za-z0-9_.])"
    r"(?:(?P<c1>\$?)(?P<col>[A-Z]{1,3})(?P<r1>\$?)(?P<row>[0-9]+)(?![A-Za-z0-9_(.!])"
    r"|(?P<a1>\$?)(?P<cola>[A-Z]{1,3}):(?P<a2>\$?)(?P<colb>[A-Z]{1,3})(?![A-Za-z0-9_(.!])"
    r"|(?P<b1>\$?)(?P<rowa>[0-9]+):(?P<b2>\$?)(?P<rowb>[0-9]+)(?![A-Za-z0-9_(.!:]))"
)


def _moved(fixed: str, value: int, by: int, limit: int) -> int | None:
    n = value if fixed else value + by
    return n if 1 <= n <= limit else None


def _shift_refs(part: str, drow: int, dcol: int) -> str:
    def sub(m: re.Match[str]) -> str:
        if m["col"]:
            c = _moved(m["c1"], col_number(m["col"]), dcol, _MAX_COL)
            r = _moved(m["r1"], int(m["row"]), drow, _MAX_ROW)
            return (
                "#REF!"
                if c is None or r is None
                else f"{m['c1']}{col_letters(c)}{m['r1']}{r}"
            )
        if m["cola"]:
            a = _moved(m["a1"], col_number(m["cola"]), dcol, _MAX_COL)
            b = _moved(m["a2"], col_number(m["colb"]), dcol, _MAX_COL)
            return (
                "#REF!"
                if a is None or b is None
                else f"{m['a1']}{col_letters(a)}:{m['a2']}{col_letters(b)}"
            )
        a = _moved(m["b1"], int(m["rowa"]), drow, _MAX_ROW)
        b = _moved(m["b2"], int(m["rowb"]), drow, _MAX_ROW)
        return "#REF!" if a is None or b is None else f"{m['b1']}{a}:{m['b2']}{b}"

    return _TOKEN.sub(sub, part)


def shift(formula: str, drow: int, dcol: int) -> str:
    """The formula a shared formula's master gives a cell `drow` rows and
    `dcol` columns away: relative references move, `$` ones stay, and text
    in quotes — a string or a sheet's name — is never touched."""
    out, i = [], 0
    while i < len(formula):
        quoted = _STRING.match(formula, i) or _SHEET.match(formula, i)
        if quoted:
            out.append(quoted[0])
            i = quoted.end()
            continue
        j = i
        while j < len(formula) and formula[j] not in "\"'":
            j += 1
        out.append(_shift_refs(formula[i:j], drow, dcol))
        i = j
    return "".join(out)


# --- the package -------------------------------------------------------------


def _int(raw: str | None, what: str) -> int:
    try:
        return int(raw or "")
    except ValueError as exc:
        raise Unreadable(f"unreadable ({what} {raw!r} is not a number)") from exc


# The guards below wrap only the standard library's own decoders — zipfile
# and ElementTree — whole, whatever they raise (an unknown XML encoding is a
# LookupError, a part the package lacks a KeyError): any of it is the
# file's fault. Our own code runs outside them, so a fault of ours still
# crashes visibly (the batch-13 rule, R13-15 and R13-22).


def _broken(exc: Exception, name: str) -> Unreadable:
    if isinstance(exc, KeyError):
        return Unreadable(f"unreadable (no part {name})")
    return Unreadable(f"unreadable ({name}: {exc.__class__.__name__}: {exc})")


def _part(z: zipfile.ZipFile, name: str) -> bytes:
    try:
        return z.read(name)
    except Exception as exc:  # noqa: BLE001 — see the guards' note above
        raise _broken(exc, name) from exc


def _xml(data: bytes, name: str) -> ET.Element:
    try:
        return ET.fromstring(data)
    except Exception as exc:  # noqa: BLE001 — see the guards' note above
        raise _broken(exc, name) from exc


def _rels(z: zipfile.ZipFile, part: str) -> dict[str, tuple[str, str]]:
    """r:id -> (type, part name) for one part's relationships."""
    folder, name = posixpath.split(part)
    rels_name = posixpath.join(folder, "_rels", f"{name}.rels")
    if rels_name not in z.NameToInfo:
        return {}
    out = {}
    for rel in _xml(_part(z, rels_name), rels_name).iter(f"{_PKG}Relationship"):
        target = rel.get("Target", "")
        if rel.get("TargetMode") == "External":
            continue
        resolved = (
            target.lstrip("/")
            if target.startswith("/")
            else posixpath.normpath(posixpath.join(folder, target))
        )
        out[rel.get("Id", "")] = (rel.get("Type", ""), resolved)
    return out


def _text(node: ET.Element, main: str) -> str:
    """A string item's text: its `t`, or its rich runs' `t` joined; a
    phonetic guide (`rPh`) is a reading aid, never part of the text."""
    parts = [t.text or "" for t in node.findall(f"{main}t")]
    parts += [
        t.text or "" for r in node.findall(f"{main}r") for t in r.findall(f"{main}t")
    ]
    return unescape("".join(parts))


def _iterparse(z: zipfile.ZipFile, name: str, events: tuple[str, ...]):
    """A part's XML events, streamed. Only opening and parsing are guarded:
    what the caller does with each event runs in the caller's frame."""
    try:
        with z.open(name) as source:
            yield from ET.iterparse(source, events=events)
    except Exception as exc:  # noqa: BLE001 — see the guards' note above
        raise _broken(exc, name) from exc


def _strings(z: zipfile.ZipFile, name: str | None, main: str) -> list[str]:
    if name is None or name not in z.NameToInfo:
        return []
    out = []
    for _, node in _iterparse(z, name, ("end",)):
        if node.tag == f"{main}si":
            out.append(_text(node, main))
            node.clear()
    return out


class _Workbook:
    def __init__(self, path: Path) -> None:
        try:
            self.zip = zipfile.ZipFile(path)
        except Exception as exc:  # noqa: BLE001 — see the guards' note above
            raise _broken(exc, path.name) from exc
        try:
            self._open()
        except BaseException:
            self.zip.close()
            raise

    def _open(self) -> None:
        root_rels = _rels(self.zip, "")
        office = next(
            (p for t, p in root_rels.values() if t.endswith("/officeDocument")), None
        )
        if office is None:
            raise Unreadable("unreadable (no workbook in the package)")
        wb = _xml(_part(self.zip, office), office)
        self.main = _STRICT_MAIN if wb.tag.startswith(_STRICT_MAIN) else MAIN
        r_id = "{" + _STRICT_REL + "}id" if self.main == _STRICT_MAIN else _R_ID
        rels = _rels(self.zip, office)
        pr = wb.find(f"{self.main}workbookPr")
        self.date1904 = pr is not None and pr.get("date1904", "").lower() in (
            "1",
            "true",
        )
        # what a reading says of the whole workbook: its date system (C95)
        self.found: dict[str, object] = {"date1904": True} if self.date1904 else {}
        by_type = {t.rsplit("/", 1)[-1]: p for t, p in rels.values()}
        self.formats = _Formats(
            _xml(_part(self.zip, by_type["styles"]), by_type["styles"])
            if "styles" in by_type
            else None,
            self.main,
        )
        self.strings = _strings(self.zip, by_type.get("sharedStrings"), self.main)
        self.sheets: list[tuple[str, str | None]] = []
        self.states: dict[str, str] = {}
        sheets = wb.find(f"{self.main}sheets")
        for s in sheets.findall(f"{self.main}sheet") if sheets is not None else []:
            name = s.get("name", "")
            kind, part = rels.get(s.get(r_id, ""), ("", None))
            if any(name == n for n, _ in self.sheets):
                raise Unreadable(f"unreadable (two sheets named {name!r})")
            state = s.get("state", "visible")
            if state not in STATES:
                raise Unreadable(
                    f"unreadable (sheet {name!r} has an unknown state {state!r})"
                )
            self.states[name] = state
            # a chartsheet has no cells: it is listed, and reads empty
            self.sheets.append((name, part if kind.endswith("/worksheet") else None))
        if not self.sheets:
            raise Unreadable("unreadable (the workbook lists no sheet)")

    @property
    def names(self) -> list[str]:
        return [name for name, _ in self.sheets]

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        """(row number, its cells in column order) for each row holding a
        cell, as the sheet's XML gives them — streamed, so a sheet of any
        length is never held whole (ADR 14.1)."""
        part = dict(self.sheets)[name]
        if part is None:
            return
        main = self.main
        shared: dict[str, tuple[str, int, int]] = {}
        found: list[tuple[int, dict]] = []
        row, col = 0, 0
        data: ET.Element | None = None
        for event, node in _iterparse(self.zip, part, ("start", "end")):
            if event == "start":
                if node.tag == f"{main}sheetData":
                    data = node
                elif node.tag == f"{main}row":
                    row = (
                        _int(node.get("r"), "a row number")
                        if node.get("r")
                        else row + 1
                    )
                    col = 0
                    found = []
                continue
            if node.tag == f"{main}row":
                if found:
                    yield row, [c for _, c in sorted(found, key=lambda t: t[0])]
                # a parsed row is dropped whole: kept, 320k empty rows still weigh
                if data is not None:
                    data.clear()
                continue
            if node.tag != f"{main}c":
                continue
            ref = node.get("r")
            if ref:
                r, col = _cell_ref(ref)
                if r != row:
                    raise Unreadable(f"unreadable (cell {ref} sits in row {row})")
            else:
                col += 1
                ref = f"{col_letters(col)}{row}"
            cell = self._cell(node, ref, row, col, shared)
            if cell is not None:
                found.append((col, cell))
            node.clear()

    def shape(self, name: str) -> Shape:
        """What the sheet hides and merges (§18.3.1.13, .55, .73): read in
        a pass of its own, since `<mergeCells>` follows every row — a block
        must know its merges before its cells are written."""
        part = dict(self.sheets)[name]
        state = self.states[name]
        if part is None:
            return Shape(state)
        main = self.main
        rows: set[int] = set()
        columns: set[int] = set()
        merged: set[tuple[int, int, int, int]] = set()
        default = "visible"
        row = 0
        data: ET.Element | None = None
        for event, node in _iterparse(self.zip, part, ("start", "end")):
            if event == "end":
                if node.tag == f"{main}row" and data is not None:
                    data.clear()
                continue
            if node.tag == f"{main}sheetData":
                data = node
            elif node.tag == f"{main}row":
                row = _int(node.get("r"), "a row number") if node.get("r") else row + 1
                if _true(node.get("hidden")):
                    if not 1 <= row <= _MAX_ROW:
                        # kept, it would make a block off the grid (R14-11)
                        raise Unreadable(
                            f"unreadable (hidden row {row} lies off the grid)"
                        )
                    rows.add(row)
            elif node.tag == f"{main}sheetFormatPr" and _true(node.get("zeroHeight")):
                # every row not listed is hidden; a listed row by its own `hidden`
                default = "hidden"
            elif node.tag == f"{main}col" and _true(node.get("hidden")):
                low, high = (
                    _int(node.get(k), "a column number") for k in ("min", "max")
                )
                if not 1 <= low <= high <= _MAX_COL:
                    raise Unreadable(
                        f"unreadable (columns {low}–{high} lie off the grid)"
                    )
                columns.update(range(low, high + 1))
            elif node.tag == f"{main}mergeCell":
                merged.add(_merge(node.get("ref", "")))
        return Shape(
            state,
            frozenset(rows),
            frozenset(columns),
            frozenset(merged),
            default_rows=default,
        )

    def close(self) -> None:
        self.zip.close()

    def _formula(
        self,
        f: ET.Element,
        ref: str,
        row: int,
        col: int,
        shared: dict[str, tuple[str, int, int]],
    ) -> str:
        kind = f.get("t", "normal")
        text = f.text or ""
        if kind == "dataTable":
            # a what-if table: its formula is the input cells it runs on
            return f"=TABLE({f.get('r1', '')},{f.get('r2', '')})"
        if kind != "shared":
            return "=" + text
        si = f.get("si", "")
        if text:
            shared[si] = (text, row, col)
            return "=" + text
        if si not in shared:
            raise Unreadable(
                f"unreadable (cell {ref} fills a shared formula never given)"
            )
        master, mrow, mcol = shared[si]
        return "=" + shift(master, row - mrow, col - mcol)

    def _cell(
        self,
        node: ET.Element,
        ref: str,
        row: int,
        col: int,
        shared: dict[str, tuple[str, int, int]],
    ) -> dict | None:
        main = self.main
        t = node.get("t", "n")
        f = node.find(f"{main}f")
        formula = None if f is None else self._formula(f, ref, row, col, shared)
        v = node.find(f"{main}v")
        raw = None if v is None else (v.text or "")
        style = _int(node.get("s", "0"), "a style index")
        shows, indent = self.formats.shows(style), self.formats.indent(style)
        if t == "inlineStr":
            inline = node.find(f"{main}is")
            if inline is None:
                return (
                    None
                    if formula is None
                    else region(ref, None, "", formula, shows, indent)
                )
            return region(ref, "s", _text(inline, main), formula, shows, indent)
        if raw is None or (raw == "" and t not in ("str", "s")):
            # no stored value: a formula never calculated, or a styled empty cell
            return (
                None
                if formula is None
                else region(ref, None, "", formula, shows, indent)
            )
        if t == "s":
            i = _int(raw, "a shared string index")
            if not 0 <= i < len(self.strings):
                raise Unreadable(
                    f"unreadable (cell {ref} names string {i} of {len(self.strings)})"
                )
            kind, text = "s", self.strings[i]
        elif t == "str":
            kind, text = "s", unescape(raw)
        elif t == "e":
            kind, text = "e", raw
        elif t == "b":
            if raw not in ("0", "1", "true", "false"):
                raise Unreadable(f"unreadable (cell {ref} holds {raw!r} as a boolean)")
            kind, text = shown(raw in ("1", "true"))
        elif t == "d":
            try:
                kind, text = shown(dt.datetime.fromisoformat(raw))
            except ValueError as exc:
                raise Unreadable(
                    f"unreadable (cell {ref} holds {raw!r} as a date)"
                ) from exc
        elif t == "n":
            try:
                number = float(raw)
            except ValueError as exc:
                raise Unreadable(
                    f"unreadable (cell {ref} holds {raw!r} as a number)"
                ) from exc
            fmt = self.formats.kind(style)
            kind, text = shown(
                _date(number, self.date1904, fmt) if fmt.date else number
            )
        else:
            raise Unreadable(f"unreadable (cell {ref} has an unknown type {t!r})")
        return region(ref, kind, text, formula, shows, indent)


@contextmanager
def open_book(path: Path) -> Iterator[_Workbook]:
    """The workbook's sheet names, and each sheet's rows on demand."""
    book = _Workbook(path)
    try:
        yield book
    finally:
        book.close()


def read(path: Path) -> dict[str, dict]:
    """Every sheet's reading whole, by name, in workbook order."""
    with open_book(path) as book:
        return {
            name: READER
            | book.found
            | {"regions": [c for _, row in book.rows(name) for c in row]}
            for name in book.names
        }
