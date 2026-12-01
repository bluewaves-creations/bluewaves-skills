# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A cell's canonical text: one spelling per stored value, so two readers
that found the same value write the same text, and a renderer prints it as
the file stores it — never as a library displays it. Pure functions, stdlib
only."""

from __future__ import annotations

import datetime as dt
import math
from collections.abc import Callable, Iterable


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


def spans(numbers: Iterable[int], label: Callable[[int], str] = str) -> list[str]:
    """Rows or columns as their runs, in order: 2, 7, 8, 9 are `2` and `7:9`."""
    runs: list[list[int]] = []
    for n in sorted(set(numbers)):
        if runs and n == runs[-1][-1] + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    return [
        label(r[0]) if len(r) == 1 else f"{label(r[0])}:{label(r[-1])}" for r in runs
    ]
