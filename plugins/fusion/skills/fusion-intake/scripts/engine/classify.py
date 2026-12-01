# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A sheet classified as knowledge or dataset from its own structure (twin
C90), read from its readings record — never from the source again, and
never changing how it was read.

Each reading is classified on its own, a reader that abstains on formulas
taking them from the one that reads them (as the document shows them). The
signals a reading raises:

    one header row · header rows: N · no header row
                       the content rows above the first row holding a value
                       that is no text (years rising one by one, `2024 |
                       2025` stored as numbers, still label a header); text
                       alone, its first row
    uniform columns · mixed columns: D
                       every column below the header storing one kind
    unique IDs: A · no unique IDs
                       a column with a value on every record row, told apart:
                       codes (`CMD-0001`, `007`) in any order, whole numbers
                       only as a rising sequence (a count may be distinct by
                       chance), never a computed value, over 10 rows or more
    subtotal rows: 5, 8  a SUM, SUBTOTAL or AGGREGATE over other rows of its
                       own column, above or below; it is no record, so holds
                       no ID
    indented labels: A   some labels of a column indented, others not: by
                       leading spaces or by their style alone
    assumption cells: B2 a constant (or a cell of another sheet, or a
                       defined name) that formulas of two other rows or more
                       name by itself
    phrases: B           a column holding phrases (30 characters or more,
                       with a space) in most record rows
    free text: B         a column holding prose (60 or more) in most of them
    tables: 2            blocks parted by an empty row, each a header row (two
                       texts or more) over rows of two cells or more; or runs
                       of two columns or more parted by an empty column, each
                       two rows tall or more

The form: prose is knowledge, whatever else holds. A key column is what
makes records: without one, knowledge, the side whose mistake costs least
(ADR "Knowledge or dataset"). With one, a dataset when its header is one row,
its columns each of one kind and no subtotal, indented label, assumption or
column of phrases stands; anything less points both ways and is ambiguous,
judged (C92) — as is a sheet of two tables or more, or one whose readings
classify apart.

The record is read twice, a sheet never held whole: once for where each
header ends and what formulas name, once for its columns. Stdlib only."""

import hashlib
import itertools
import re
from array import array
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from sheets_md import _letters, _ref, _units, is_delimited

# fewer rows than this cannot show a key: a short column is distinct by chance
KEY_ROWS = 10
SHOWN = 5
# a figure in a delimited field, whatever its marks: `1 234,5`, `-12.5`
_FIGURE = re.compile(r"[+\-−]?\d+(?:[  '’.,]\d+)*")
_WHOLE = re.compile(r"[1-9]\d*")
_CODE = re.compile(r"(?=\S*\d)(?=\S*[^\W\d_])\S{1,40}|0\d+")
_PROSE = re.compile(r"(?=.*\s).{60,}", re.DOTALL)
_PHRASE = re.compile(r"(?=.*\s).{30,}", re.DOTALL)
# a header's years stored as numbers (`2024 | 2025`): whole, 1900 to 2100
_YEAR = re.compile(r"19\d\d|20\d\d|2100")
# a formula read token by token (R18c-4): a string, a quoted sheet, an
# external book, an error literal, a structured reference, a word — and what
# follows a word says what it is: `(` a function, `!` a sheet, `[` a table
_TOKEN = re.compile(
    r"""(?P<string>"(?:[^"]|"")*")
    |(?P<quoted>'(?:[^']|'')+'!)
    |(?P<book>\[[0-9]+\](?:[^\W\d][\w.]*)?!)
    |(?P<error>\#(?:NULL!|DIV/0!|VALUE!|REF!|NAME\?|NUM!|N/A|SPILL!|CALC!|GETTING_DATA))
    |(?P<word>[\w.\\$]+)
    |(?P<other>.)""",
    re.VERBOSE | re.DOTALL | re.IGNORECASE,
)
_PREFIXES = re.compile(r"_xl(?:fn|ws|pm)\.", re.IGNORECASE)
_CELL_WORD = re.compile(r"\$?[A-Za-z]{1,3}\$?[0-9]+")
# an R1C1 reference: `R1C1`, `R[-1]C`, `RC[2]` (R18d-3)
_R1C1 = re.compile(r"R(?:\[-?[0-9]+\]|[0-9]+)?C(?:\[-?[0-9]+\]|[0-9]+)?(?![\w.(!\[])")
_COLUMN_WORD = re.compile(r"\$?[A-Za-z]{1,3}")
_BINDERS = {
    "LET": 2,
    "LAMBDA": 1,
}  # every 2nd argument of LET binds, every one of LAMBDA but the last


def _skip_brackets(formula: str, at: int) -> int:
    """The index past the balanced `[…]` opening at `at`."""
    depth = 0
    for i in range(at, len(formula)):
        depth += {"[": 1, "]": -1}.get(formula[i], 0)
        if depth == 0:
            return i + 1
    return len(formula)


def _labels(formula: str) -> set[str]:
    """The defined names a formula names — `TauxTVA`, `Hyp!TauxTVA`,
    `'Mes hyp'!TauxTVA`, `[1]!TauxTVA` — never a cell (A1 or R1C1), a range,
    a number, a function, a table, a string, an error, a boolean, or a name
    a LET or LAMBDA binds, inside that very call (R18d-3)."""
    found: set[str] = set()
    # each open call: [binder step or 0, argument index, argument started, names it binds]
    calls: list[list] = []
    sheet, braces = "", 0
    at = 1 if formula.startswith("=") else 0
    while at < len(formula):
        m = _TOKEN.match(formula, at)
        if m is None:
            break
        kind, value, at = m.lastgroup, m.group(), m.end()
        if kind in ("quoted", "book"):
            sheet = value
            continue
        if kind == "word":
            word = _PREFIXES.sub("", value)
            nxt = formula[at : at + 1]
            prev = formula[m.start() - 1 : m.start()]
            starts = bool(calls) and not calls[-1][2]
            if calls:
                calls[-1][2] = 1
            if nxt == "(":
                calls.append([_BINDERS.get(word.upper(), 0), 0, 0, set()])
                at += 1
            elif nxt == "!":
                sheet, at = word + "!", at + 1
                continue
            elif nxt == "[" and not _R1C1.match(formula, m.start()):
                at = _skip_brackets(formula, at)
            elif (
                starts
                and nxt == ","
                and calls[-1][0]
                and calls[-1][1] % calls[-1][0] == 0
            ):
                calls[-1][3].add(word)
            elif r1c1 := _R1C1.match(formula, m.start()):
                at = r1c1.end()
            elif not (
                word[:1].isdigit()
                or word[:1] in "$."
                and word[1:2].isdigit()
                or _CELL_WORD.fullmatch(word)
                or word.upper() in _BOOLEANS
                or (_COLUMN_WORD.fullmatch(word) and ":" in (nxt, prev))
                or prev == ":"
                or nxt == ":"
                or not sheet
                and any(word in call[3] for call in calls)
            ):
                found.add(sheet + word)
            sheet = ""
            continue
        sheet = ""
        # any token but a separator starts its argument: `LET(x+1, …)` binds nothing
        if calls and value not in " ,()":
            calls[-1][2] = 1
        if value == "{":
            braces += 1
        elif value == "}":
            braces = max(braces - 1, 0)
        elif value == "[":
            at = _skip_brackets(formula, at - 1)
        elif value == "(":
            calls.append([0, 0, 0, set()])
        elif value == ")" and calls:
            calls.pop()
        elif value == "," and calls and not braces:
            # an array constant's commas part no arguments (R18d-2)
            calls[-1][1] += 1
            calls[-1][2] = 0
    return found


_BOOLEANS = {"TRUE", "FALSE"}
_STRING = re.compile(r'"(?:[^"]|"")*"')
# `$B$2`, `Hypothèses!B2`, `'Mes taux'!$B$2`, `B3:B9` — never a function's name (`LOG10(`)
_REFERENCE = re.compile(
    r"(?<![\w.$!])((?:'(?:[^']|'')+'|[^\W\d][\w.]*)!)?\$?([A-Z]{1,3})\$?([1-9]\d*)"
    r"(?::\$?([A-Z]{1,3})\$?([1-9]\d*))?(?![\w(!])"
)
_TOTAL = re.compile(r"\b(?:SUM|SUBTOTAL|AGGREGATE)\(", re.IGNORECASE)

Rows = dict[int, list[tuple[int, dict]]]


class Form(NamedTuple):
    form: str  # knowledge | dataset | ambiguous
    signals: list[str]


def _kind(cell: dict, delimited: bool) -> str | None:
    """What a cell stores, as its column's kind: None for an empty cell or
    an error, which says nothing of its column."""
    kind, text = cell.get("type"), cell.get("text") or ""
    if kind == "e" or (kind is None and not text):
        return None
    if kind in ("n", "d", "b"):
        return kind
    return "n" if delimited and _FIGURE.fullmatch(text) else "s"


def _indent(cell: dict) -> int:
    indent = cell.get("indent")
    return indent if isinstance(indent, int) and not isinstance(indent, bool) else 0


def _key(cell: dict) -> str | None:
    """`int` for a whole number, `code` for a code, None for neither."""
    text = cell.get("text") or ""
    if cell.get("formula") is not None or cell.get("type") not in ("n", "s"):
        return None
    if _WHOLE.fullmatch(text):
        return "int"
    return "code" if cell["type"] == "s" and _CODE.fullmatch(text) else None


def _years(cells: list[tuple[int, dict]], delimited: bool, headed: set[int]) -> bool:
    """A row whose values that are no text are years labelling its columns:
    two or more, whole, rising one by one from left to right, none computed —
    a header Excel keeps as numbers (Gaps 18.1), never a first record. A
    column a text row above already labels holds no label here: `2019 | 2020`
    under `Début | Fin` is a span, the first record (R20-2); a title or a
    group label over some of them labels none alone (R20b-1)."""
    found = [(col, c) for col, c in cells if _kind(c, delimited) not in ("s", None)]
    if (
        len(found) < 2
        or all(col in headed for col, _ in found)
        or any(
            c.get("formula") is not None
            or c.get("type") not in ("n", "s")
            or not _YEAR.fullmatch(c.get("text") or "")
            for _, c in found
        )
    ):
        return False
    years = [int(c["text"]) for _, c in sorted(found, key=lambda x: x[0])]
    return all(b == a + 1 for a, b in itertools.pairwise(years))


def _shown(items: list[str]) -> str:
    more = len(items) - SHOWN
    return ", ".join(items[:SHOWN]) + (f" and {more} more" if more > 0 else "")


def _columns(cols: list[int]) -> str:
    return ", ".join(_letters(c) for c in sorted(cols))


def _order(name: str) -> tuple[str, int, int]:
    sheet, _, ref = name.rpartition("!")
    return (sheet, *_ref(ref))


class _Column:
    """What one column holds below the header, a row at a time."""

    def __init__(self) -> None:
        self.kinds: set[str] = set()
        self.key: str | None = "?"  # until its first value
        self.keyed = 0  # record rows holding a key value
        self.last = 0
        self.hashes = array("Q")
        self.indented = self.flush = self.prose = self.phrases = 0

    def see(self, cell: dict, kind: str | None, record: bool) -> None:
        if kind is not None:
            self.kinds.add(kind)
        text = cell.get("text") or ""
        if kind == "s":
            # indented by its text, or by its style alone (`<alignment indent="1"/>`)
            if text.strip() and (text[:1].isspace() or _indent(cell) > 0):
                self.indented += 1
            else:
                self.flush += 1
            if _PROSE.fullmatch(text):
                self.prose += 1
            if _PHRASE.fullmatch(text):
                self.phrases += 1
        if record and self.key is not None:
            self._keyed(cell, text)

    def _keyed(self, cell: dict, text: str) -> None:
        key = _key(cell)
        if key is None or self.key not in ("?", key):
            self.key = None
            return
        self.key, self.keyed = key, self.keyed + 1
        if key == "int":
            value = int(text)
            if value <= self.last:
                self.key = None
            self.last = value
        else:
            # 8 bytes a value: a 320,000-row column stays a few megabytes
            digest = hashlib.blake2b(text.encode("utf-8"), digest_size=8).digest()
            self.hashes.append(int.from_bytes(digest, "big"))

    def unique(self, records: int) -> bool:
        if self.keyed != records or self.key not in ("int", "code"):
            return False
        # a rising sequence is told apart already
        seen = sorted(self.hashes)
        return all(a != b for a, b in itertools.pairwise(seen))


class _Reading:
    """One reading of one sheet, over all of its blocks."""

    def __init__(self, delimited: bool) -> None:
        self.delimited = delimited
        self.first_value: int | None = None
        self.content = 0  # content rows above the first value
        self.headed: set[int] = set()  # the columns those rows label
        self.first_content = self.last_content = 0
        # a cell named by itself → the row first naming it, or -1 once others do
        self.named: dict[str, int] = {}
        # a defined name → the row first naming it, or -1 once another does
        self.labels: dict[str, int] = {}
        self.constants: set[str] = set()
        self.columns: dict[int, _Column] = {}
        self.records = 0
        self.subtotals: list[int] = []
        # tables one under another: the block being read, and those that were
        self.block_last = 0
        self.block_header = self.block_rows = False
        self.stacked = 0
        # tables side by side: how many rows each column holds
        self.held: dict[int, int] = {}

    def scan(self, rows: Rows) -> None:
        """Pass 1: where the header ends, and what formulas name."""
        for row in sorted(rows):
            for col, cell in rows[row]:
                if cell.get("formula") is not None:
                    self._names(row, cell["formula"])
            if self.first_value is not None:
                continue
            kinds = [_kind(c, self.delimited) for _, c in rows[row]]
            if any(k not in ("s", None) for k in kinds) and not _years(
                rows[row], self.delimited, self.headed
            ):
                self.first_value = row
            elif any(kinds):
                self.content += 1
                self.first_content = self.first_content or row
                self.headed |= {
                    col for col, c in rows[row] if _kind(c, self.delimited) == "s"
                }
                self.last_content = row

    def _names(self, row: int, formula: str) -> None:
        here = set()
        bare = _STRING.sub('""', formula)
        for label in _labels(formula):
            first = self.labels.setdefault(label, row)
            if first not in (-1, row):
                self.labels[label] = -1
        for m in _REFERENCE.finditer(bare):
            sheet, left, top, right, _ = m.groups()
            if right is not None or (sheet is None and int(top) == row):
                continue
            name = f"{sheet or ''}{left}{top}"
            if name in here:
                continue
            here.add(name)
            first = self.named.setdefault(name, row)
            if first not in (-1, row):
                self.named[name] = -1

    @property
    def header(self) -> int:
        if self.first_value is not None:
            return self.content
        return 1 if self.content else 0

    def take(self, rows: Rows) -> None:
        """Pass 2: every row below the header."""
        last_header = (
            self.last_content if self.first_value is not None else self.first_content
        )
        for row in sorted(rows):
            cells = rows[row]
            self._block(row, cells)
            subtotal = False
            for col, cell in cells:
                if cell.get("formula") is not None:
                    subtotal |= self._subtotal(row, col, cell["formula"])
                elif (
                    cell.get("type") == "n"
                    and self.named.get(name := f"{_letters(col)}{row}") == -1
                ):
                    self.constants.add(name)
            if row <= last_header:
                continue
            if subtotal:
                self.subtotals.append(row)
            else:
                self.records += 1
            for col, cell in cells:
                self.columns.setdefault(col, _Column()).see(
                    cell, _kind(cell, self.delimited), not subtotal
                )

    def _block(self, row: int, cells: list[tuple[int, dict]]) -> None:
        kinds = [_kind(c, self.delimited) for _, c in cells]
        filled = [k for k in kinds if k is not None]
        if not filled:
            return
        for col, _ in cells:
            self.held[col] = self.held.get(col, 0) + 1
        if self.block_last and row > self.block_last + 1:
            self._close()
        self.block_last = row
        if not self.block_header:
            self.block_header = len(filled) >= 2 and all(k == "s" for k in filled)
        elif len(filled) >= 2:
            self.block_rows = True

    def _close(self) -> None:
        self.stacked += self.block_header and self.block_rows
        self.block_header = self.block_rows = False

    def tables(self) -> int:
        """The most tables found one under another, or side by side."""
        self._close()
        groups, run, tall = 0, [], 0
        for col in sorted(self.held) + [None]:
            if col is not None and (not run or col == run[-1] + 1):
                run.append(col)
                tall = max(tall, self.held[col])
                continue
            groups += len(run) >= 2 and tall >= 2
            run, tall = ([col], self.held[col]) if col is not None else ([], 0)
        return max(self.stacked, groups)

    @staticmethod
    def _subtotal(row: int, col: int, formula: str) -> bool:
        bare = _STRING.sub('""', formula)
        if not _TOTAL.search(bare):
            return False
        here = _letters(col)
        return any(
            m[1] is None and m[2] == m[4] == here and not int(m[3]) <= row <= int(m[5])
            for m in _REFERENCE.finditer(bare)
            if m[4] is not None
        )

    def form(self) -> Form:
        if not self.columns and not self.content:
            return Form("knowledge", ["no cells"])
        header = self.header
        signals = [
            "one header row"
            if header == 1
            else f"header rows: {header}"
            if header
            else "no header row"
        ]
        mixed = [c for c, col in self.columns.items() if len(col.kinds) > 1]
        signals.append(
            f"mixed columns: {_columns(mixed)}" if mixed else "uniform columns"
        )
        keys = sorted(
            c
            for c, col in self.columns.items()
            if self.records >= KEY_ROWS and col.unique(self.records)
        )
        signals.append(f"unique IDs: {_letters(keys[0])}" if keys else "no unique IDs")
        if self.subtotals:
            signals.append(f"subtotal rows: {_shown([str(r) for r in self.subtotals])}")
        if indented := [
            c for c, col in self.columns.items() if col.indented >= 2 and col.flush
        ]:
            signals.append(f"indented labels: {_columns(indented)}")
        assumed = sorted(
            (
                n
                for n, first in self.named.items()
                if first == -1 and ("!" in n or n in self.constants)
            ),
            key=_order,
        )
        assumed += sorted(n for n, first in self.labels.items() if first == -1)
        if assumed:
            signals.append(f"assumption cells: {_shown(assumed)}")
        prose = [
            c for c, col in self.columns.items() if col.prose * 2 > self.records > 0
        ]
        phrases = [
            c
            for c, col in self.columns.items()
            if col.phrases * 2 > self.records > 0 and c not in prose
        ]
        if phrases:
            signals.append(f"phrases: {_columns(phrases)}")
        knowledge = bool(self.subtotals or indented or assumed or phrases)
        if (tables := self.tables()) > 1:
            signals.append(f"tables: {tables}")
        if prose:
            signals.append(f"free text: {_columns(prose)}")
            return Form("knowledge", signals)
        if tables > 1:
            return Form("ambiguous", signals)
        if not keys:
            return Form("knowledge", signals)
        clean = header == 1 and not mixed and not knowledge
        return Form("dataset" if clean else "ambiguous", signals)


def _cells(unit: dict) -> list[list[dict]]:
    """Each reading's cells, a reader abstaining on formulas given those of
    the first reader that reads them."""
    readings = unit.get("readings") or []
    reader = next((r for r in readings if "formula" not in r.get("abstains", [])), {})
    formulas = {
        c["ref"]: c["formula"]
        for c in reader.get("regions", [])
        if c.get("formula") is not None
    }
    return [
        [
            c | {"formula": formulas[c["ref"]]} if c["ref"] in formulas else c
            for c in r.get("regions", [])
        ]
        if "formula" in r.get("abstains", [])
        else r.get("regions", [])
        for r in readings
    ]


def _by_row(cells: list[dict]) -> Rows:
    rows: Rows = {}
    for cell in cells:
        row, col = _ref(cell["ref"])
        rows.setdefault(row, []).append((col, cell))
    return rows


def _sheets(path: Path) -> Iterator[tuple[int, list[Rows]]]:
    """Each unit's sheet number and its readings' rows, in order — but for a
    unit no reader read, or one still waiting for its pick."""
    for unit in _units(path):
        readings = unit.get("readings") or []
        if readings and not any(r.get("candidates") for r in readings):
            yield unit["_sheet"], [_by_row(cells) for cells in _cells(unit)]


def classify(path: Path) -> dict[int, Form]:
    """Each sheet's form, by number. A sheet no reader read, or one waiting
    for its pick (C80), is not classified: no cell of it is known yet."""
    delimited = is_delimited(path)
    state: dict[int, list[_Reading]] = {}
    for n, readings in _sheets(path):
        mine = state.setdefault(n, [_Reading(delimited) for _ in readings])
        for reading, rows in zip(mine, readings):
            reading.scan(rows)
    for n, readings in _sheets(path):
        for reading, rows in zip(state[n], readings):
            reading.take(rows)
    out = {}
    for n, readings in state.items():
        first, *others = [r.form() for r in readings]
        if any(f != first for f in others):
            first = Form("ambiguous", first.signals + ["readers classify apart"])
        out[n] = first
    return out
