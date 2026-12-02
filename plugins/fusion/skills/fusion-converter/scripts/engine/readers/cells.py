# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A cell's value as both sheet readers write it — one canonical text per
value, so two readings of a cell compare exactly (C76, twin C89).

The readers stay independent: each finds the cell's value in the file its
own way, and only this last step, from a Python value to its text, is
shared. A cell region is `{"ref", "type", "text"}` — placed by its
reference, so it carries no box — plus `"formula"` when the cell holds
one. `type` is n (number), s (text), b (boolean), e (error) or d (date,
time or duration), and None when there is no stored value; `"format"`
says what the cell's number format shows, when it is no plain number."""

import re
from typing import NamedTuple

# a value's canonical text lives in content.py (stdlib alone), re-exported here
from content import number, shown, spans

__all__ = [
    "STATES",
    "BrokenText",
    "Shape",
    "letters",
    "levels",
    "number",
    "region",
    "shown",
    "spans",
    "unescape",
    "written",
]

# ST_Xstring (ECMA-376 §22.9.2.19): a character XML cannot carry is written
# `_xHHHH_`, and `_x005F_` escapes the `_` of a literal `_xHHHH_`
_ESCAPE = re.compile(r"_x([0-9A-Fa-f]{4})_")


class BrokenText(ValueError):
    """An escaped string that decodes to half a character."""


def unescape(text: str) -> str:
    """A stored string as it reads: `_x000D_` is a carriage return. A
    character past the BMP comes as a surrogate pair."""
    out = _ESCAPE.sub(lambda m: chr(int(m[1], 16)), text)
    if not any("\ud800" <= ch <= "\udfff" for ch in out):
        return out
    try:
        return out.encode("utf-16", "surrogatepass").decode("utf-16")
    except UnicodeDecodeError as exc:
        raise BrokenText("a string holds half of a character") from exc


def levels(raw: object) -> int:
    """An indent in whole levels, as openpyxl loads it (`1.5` is 1). It only
    styles a cell: out of its schema (`nan`, `deux`, negative) it indents
    nothing, and never makes a workbook unreadable (R20-5, R20b-2)."""
    try:
        return max(0, int(float(str(raw if raw is not None else 0))))
    except (ValueError, OverflowError):
        return 0


def region(
    ref: str,
    kind: str | None,
    text: str,
    formula: str | None,
    shows: str | None = None,
    indent: int = 0,
) -> dict:
    """`shows`: one of FORMATS, or None for General and any other number.
    `indent`: the indent its style sets (ECMA-376 §18.8.1, one level three
    spaces wide), written only when there is one — a style says of a sheet's
    form what leading spaces say (Gaps 18.1), never what it holds."""
    out: dict = {"ref": ref, "type": kind, "text": text}
    if formula is not None:
        out["formula"] = formula
    if shows is not None:
        out["format"] = shows
    if indent > 0:
        out["indent"] = indent
    return out


# --- a sheet's structure (C77, twin C90) ---------------------------------------

STATES = ("visible", "hidden", "veryHidden")
# the grid ECMA-376 allows
_MAX_ROW = 1_048_576


class Shape(NamedTuple):
    """What a sheet hides and merges, as a reader found it: rows and
    columns by number, each merge as (top, left, bottom, right). A
    delimited file's rows with more or fewer fields than its header are
    ragged (C92); `unplaced`: the reader found them but cannot say which
    rows they are. `default_rows` is `hidden` when every row the sheet does
    not list is hidden (`zeroHeight`): a part of its own, never a run of
    rows to the grid's end."""

    state: str = "visible"
    hidden_rows: frozenset[int] = frozenset()
    hidden_columns: frozenset[int] = frozenset()
    merged: frozenset[tuple[int, int, int, int]] = frozenset()
    longer_rows: frozenset[int] = frozenset()
    shorter_rows: frozenset[int] = frozenset()
    unplaced: bool = False
    default_rows: str = "visible"


def letters(n: int) -> str:
    """A column's letters: 1 is A, 27 is AA."""
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def written(shape: Shape, rows: tuple[int, int] | None = None) -> dict:
    """The shape as both readers write it, each part only when it holds
    something. `rows`: a block's first and last row — it then carries its
    own hidden and ragged rows and the merges whose first cell sits in it,
    whatever they span; the state, the default rows and the hidden columns
    are the sheet's, on every block."""
    first, last = rows or (1, _MAX_ROW)
    hidden = spans(r for r in shape.hidden_rows if first <= r <= last)
    columns = spans(shape.hidden_columns, letters)
    merges = [
        f"{letters(left)}{top}:{letters(right)}{bottom}"
        for top, left, bottom, right in sorted(shape.merged)
        if first <= top <= last
    ]
    longer = spans(r for r in shape.longer_rows if first <= r <= last)
    shorter = spans(r for r in shape.shorter_rows if first <= r <= last)
    return (
        ({} if shape.state == "visible" else {"state": shape.state})
        | (
            {}
            if shape.default_rows == "visible"
            else {"default_rows": shape.default_rows}
        )
        | ({"hidden_rows": hidden} if hidden else {})
        | ({"hidden_columns": columns} if columns else {})
        | ({"merged": merges} if merges else {})
        | ({"longer_rows": longer} if longer else {})
        | ({"shorter_rows": shorter} if shorter else {})
        # on every block: the reader cannot say which block holds them
        | ({"unplaced": ["longer_rows", "shorter_rows"]} if shape.unplaced else {})
    )
