# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A cell's value as both sheet readers write it — one canonical text per
value, so the notary compares cells exactly (C76, twin C89).

The readers stay independent: each finds the cell's value in the file its
own way, and only this last step, from a Python value to its text, is
shared. A cell region is `{"ref", "type", "text"}` — placed by its
reference, so it carries no box — plus `"formula"` when the cell holds
one. `type` is n (number), s (text), b (boolean), e (error) or d (date,
time or duration), and None when there is no stored value."""

import datetime as dt
import math
import re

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
    """(type, text) of a value a reader found; an error is the reader's to
    type, since its code is a text to Python."""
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


def region(ref: str, kind: str | None, text: str, formula: str | None) -> dict:
    out: dict = {"ref": ref, "type": kind, "text": text}
    if formula is not None:
        out["formula"] = formula
    return out
