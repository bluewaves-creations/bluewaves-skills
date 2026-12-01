# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A sheet's content digest (C100, twin C101; `shaping verify` computes it
alike, in shaping/verify/content.py): sha256 over its verified cells —
row, column, type, value, formula, status — and the structure verified with
them. It is taken over what was verified, never over a file's bytes, so a
dataset rewritten by another DuckDB, or a sheet moved between knowledge and
dataset (C93), keeps it. Pure functions, stdlib only.

The canonical form, version 1, is one compact JSON array per line:

    ["shaping.content/1"]
    then, block by block, in the record's order:
    ["block", [first, last] | null, <sha256 of its undisputed cells' lines>]
    ["cell", row, "B", type, text, formula, status]   each disputed cell
    ["structure", {part: [runs]}]                       what it verified
    ["structure dispute", [[reader, reading], …]]       each still open

A cell line is `["cell", row, letter, type, text, formula, status]`, cells
by row then column. An undisputed cell is confirmed, or `single reader`;
a disputed one is `judged by human` or `judged by model` with the value its
verdict picked, or `unresolved` with no value. Undisputed cells are hashed
apart because the notary cuts each block to its disputes as it loads,
before any verdict is known. Both sides are held to one vector
(tests/fixtures_content)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
from collections.abc import Callable, Iterable

VERSION = "shaping.content/1"

# (row, column, type, text, formula, status)
Cell = tuple[int, int, str | None, str, str | None, str]


# a float holds every integer up to here exactly: beyond it, `int()` would
# print digits the file never stored
_EXACT = 2**53


def number(x: float) -> str:
    """`12` and `12.0` are one stored number: an integral value prints
    bare, any other as Python's shortest round-trip repr."""
    if math.isfinite(x) and x.is_integer() and abs(x) < _EXACT:
        return str(int(x))
    return repr(float(x))


def _clock(t: dt.time | dt.datetime) -> str:
    """HH:MM, with seconds and milliseconds only when the value has them."""
    out = f"{t.hour:02d}:{t.minute:02d}"
    if t.second or t.microsecond:
        out += f":{t.second:02d}"
    if t.microsecond:
        out += f".{t.microsecond // 1000:03d}"
    return out


def _elapsed(d: dt.timedelta) -> str:
    """A duration in hours past 24, as `[h]:mm:ss` prints it."""
    ms = round(d.total_seconds() * 1000)
    sign, ms = ("-", -ms) if ms < 0 else ("", ms)
    s, ms = divmod(ms, 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{sign}{h}:{m:02d}:{s:02d}" + (f".{ms:03d}" if ms else "")


def shown(value: object) -> tuple[str | None, str]:
    """(type, text) of a value a reader found, one canonical way — the
    readers write a cell so, and the files give one back so (R17-4); an error
    is the reader's to type, since its code is a text to Python."""
    if value is None:
        return None, ""
    # bool before number: True is an int to Python
    if isinstance(value, bool):
        return "b", "TRUE" if value else "FALSE"
    if isinstance(value, (int, float)):
        return "n", number(float(value))
    if isinstance(value, dt.datetime):
        midnight = not (value.hour or value.minute or value.second or value.microsecond)
        return "d", value.date().isoformat() + ("" if midnight else " " + _clock(value))
    if isinstance(value, dt.date):
        return "d", value.isoformat()
    if isinstance(value, dt.time):
        return "d", _clock(value)
    if isinstance(value, dt.timedelta):
        return "d", _elapsed(value)
    if isinstance(value, str):
        return "s", value
    raise TypeError(f"no canonical text for a {type(value).__name__}")


# what a cell's number format shows its value as, beyond a plain number (C95):
# `0.05` in `0%` is the number 0.05, shown as a percent
FORMATS = ("percent", "date", "time", "duration", "text")


def letters(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def spans(numbers: Iterable[int], label: Callable[[int], str] = str) -> list[str]:
    """Rows or columns as their runs, in order: 2, 7, 8, 9 are `2` and `7:9`."""
    runs: list[list[int]] = []
    for n in sorted(set(numbers)):
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return [label(r[0]) if len(r) == 1 else f"{label(r[0])}:{label(r[-1])}" for r in runs]


def line(item: list) -> str:
    return json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n"


def cell_line(row: int, col: int, kind: str | None, text: str, formula: str | None,
              status: str) -> str:
    return line(["cell", row, letters(col), kind, text, formula, status])


def part(cells: Iterable[Cell]) -> str:
    """sha256 of a block's undisputed cells, by row then column."""
    digest = hashlib.sha256()
    for row, col, kind, text, formula, status in sorted(cells, key=lambda c: (c[0], c[1])):
        digest.update(cell_line(row, col, kind, text, formula, status).encode("utf-8"))
    return digest.hexdigest()


class Sheet:
    """A sheet's digest, fed block by block in the record's order."""

    def __init__(self) -> None:
        self._digest = hashlib.sha256(line([VERSION]).encode("utf-8"))

    def block(self, rows: tuple[int, int] | None, undisputed: str, disputed: Iterable[Cell],
              structure: dict[str, list[str]], disputes: Iterable[dict[str, str]]) -> None:
        lines = [line(["block", list(rows) if rows else None, undisputed])]
        lines += [cell_line(*c) for c in sorted(disputed, key=lambda c: (c[0], c[1]))]
        lines.append(line(["structure", {k: structure[k] for k in sorted(structure)}]))
        lines += [line(["structure dispute", sorted([r, t] for r, t in d.items())])
                  for d in disputes]
        for text in lines:
            self._digest.update(text.encode("utf-8"))

    def hexdigest(self) -> str:
        return self._digest.hexdigest()
