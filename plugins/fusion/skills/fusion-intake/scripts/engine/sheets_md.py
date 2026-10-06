# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A sheet's library document from its readings record (`read.py`'s JSON
Lines), never from a library's display of the file (C89–C92, twins C76–C79).

The record is the only input: each cell is the text the first reader wrote
for it — the value as the file stores it — and a formula sits beside it,
taken from the first reader that reads formulas (xlrd does not; LibreOffice
does). Rendering never reconciles: `shaping verify` compares the readers
and stamps each `<!-- sheet N -->` marker with what they agreed on.

What a sheet hides, merges or holds ragged is said in the table itself, so
an agent reading the document sees it without the record. A sheet waiting
for judgment (C93, twin C80) shows no cell at all: whatever cell it showed
would be one candidate's, guessed.

The record is read twice — once for each sheet's width, once to write its
rows — so no sheet is ever held whole, however many blocks it spans."""

import hashlib
import json
import re
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

SCHEMA = "shaping.readings/1"
# every source a sheet record can be of: read.py's SHEETS family
SHEET_SUFFIXES = frozenset({".xlsx", ".xlsm", ".xls", ".csv", ".tsv"})

_UNIT = re.compile(r"s([1-9][0-9]*)(?:r([1-9][0-9]*))?")
_REF = re.compile(r"([A-Z]{1,3})([1-9][0-9]*)")
_SPAN = re.compile(r"([A-Z]{1,3})([1-9][0-9]*):([A-Z]{1,3})([1-9][0-9]*)")
_NEWLINE = re.compile(r"\r\n|\r|\n")


class RecordError(ValueError):
    """A readings record this renderer cannot render: not one, cut short, or
    not of the source at hand."""


def _column(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _letters(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def _ref(ref: str) -> tuple[int, int]:
    """(row, column) of `B12`."""
    m = _REF.fullmatch(ref)
    if m is None:
        raise RecordError(f"cell reference {ref!r} is no cell")
    return int(m[2]), _column(m[1])


def _rows(runs: list[str]) -> set[int]:
    """`["2", "7:9"]` → {2, 7, 8, 9}."""
    out: set[int] = set()
    for run in runs:
        first, _, last = run.partition(":")
        out.update(range(int(first), int(last or first) + 1))
    return out


def _columns(runs: list[str]) -> set[int]:
    """`["D", "F:H"]` → {4, 6, 7, 8}."""
    out: set[int] = set()
    for run in runs:
        first, _, last = run.partition(":")
        out.update(range(_column(first), _column(last or first) + 1))
    return out


def text(value: str) -> str:
    """A cell's text, safe in a table row: a `|` cannot end the cell, a line
    break cannot end the row, and a `<` cannot open a marker or a tag. A
    backslash is doubled, so one before a `|` never escapes it away."""
    value = value.replace("\\", "\\\\").replace("|", "\\|").replace("<", "&lt;")
    return _NEWLINE.sub("<br>", value)


def code(formula: str) -> str:
    """A formula as one code span: fenced past its longest run of backticks,
    padded when it starts or ends with one; its `|` escaped, as a table
    cell's code span needs (GFM)."""
    longest = max((len(run) for run in re.findall(r"`+", formula)), default=0)
    fence = "`" * (longest + 1)
    pad = " " if formula.startswith("`") or formula.endswith("`") else ""
    body = _NEWLINE.sub(" ", formula.replace("|", "\\|"))
    return f"{fence}{pad}{body}{pad}{fence}"


def _cell(cell: dict | None, formula: str | None, merge: str | None) -> str:
    parts = []
    if cell is not None and cell.get("type") is not None:
        parts.append(text(cell.get("text", "")))
    if formula is not None:
        parts.append(code(formula))
        if cell is None or cell.get("type") is None:
            parts.append("(no stored result)")
    if merge is not None:
        parts.append(f"(merged {merge})")
    return " ".join(parts)


def _judgment(reading: dict) -> str:
    """What a reading waiting for judgment says in place of its cells."""
    candidates = reading["candidates"]
    if all("delimiter" in c for c in candidates):
        named = ", ".join("tab" if c["delimiter"] == "\t" else code(c["delimiter"])
                          for c in candidates)
        return f"Not converted: its delimiter waits for judgment (candidates: {named})."
    named = ", ".join(c["encoding"] for c in candidates)
    return f"Not converted: its code page waits for judgment (candidates: {named})."


def _units(path: Path) -> Iterator[dict]:
    """The record's units, in order, each checked as a sheet's; refused when
    it is no record, or cut short before its counting last line."""
    count, units, last = None, 0, None
    with path.open(encoding="utf-8") as lines:
        head = next(lines, "")
        try:
            schema = json.loads(head).get("schema")
        except (json.JSONDecodeError, AttributeError):
            schema = None
        if schema != SCHEMA:
            raise RecordError(f"{path.name}: not a {SCHEMA} record")
        for line in lines:
            if count is not None:
                raise RecordError(f"{path.name}: a line follows its count")
            entry = json.loads(line)
            if set(entry) == {"units"}:
                count = entry["units"]
                continue
            m = _UNIT.fullmatch(str(entry.get("id")))
            if entry.get("kind") != "sheet" or m is None:
                raise RecordError(f"{path.name}: unit {entry.get('id')} is no sheet")
            n = int(m[1])
            if last is not None and n < last:
                raise RecordError(f"{path.name}: sheet {n} comes after sheet {last}")
            last = n
            units += 1
            yield entry | {"_sheet": n}
    if count != units:
        raise RecordError(f"{path.name}: the record is cut short "
                          f"({units} units, counted {count})")


def check_source(record: Path, source: Path) -> None:
    """Refused unless `record` reads `source`, byte for byte, by its hash."""
    with record.open(encoding="utf-8") as lines:
        try:
            recorded = json.loads(next(lines, ""))["source"]["sha256"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise RecordError(f"{record.name}: not a {SCHEMA} record") from exc
    digest = hashlib.sha256()
    with source.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    if digest.hexdigest() != recorded:
        raise RecordError(f"{record.name} reads another source than {source.name}")


class _Sheet(NamedTuple):
    """What one pass over a sheet's units finds before any row is written."""
    name: str
    width: int
    hidden_columns: frozenset[int]
    state: str
    waiting: str | None
    unread: bool
    rows: bool


class _Rows(NamedTuple):
    """One unit's rows to write, in order, and what its cells hold."""
    rows: list[int]
    cells: dict[tuple[int, int], dict]
    formulas: dict[tuple[int, int], str]
    merges: dict[tuple[int, int], str]
    flags: dict[int, list[str]]


def _unit_rows(unit: dict) -> _Rows:
    """Every row of one unit holding a cell, or something said of the row.
    Values are the first reader's; a formula comes from the first reader
    that reads formulas, beside a cell the first reader holds — a cell
    only the other reader holds is the notary's to dispute, never shown."""
    readings = unit.get("readings") or []
    if not readings or readings[0].get("candidates"):
        return _Rows([], {}, {}, {}, {})
    first = readings[0]
    cells = {_ref(c["ref"]): c for c in first.get("regions", [])}
    reader = next((r for r in readings if "formula" not in r.get("abstains", [])), {})
    formulas = {key: c["formula"] for c in reader.get("regions", [])
                if c.get("formula") is not None and (key := _ref(c["ref"])) in cells}
    merges: dict[tuple[int, int], str] = {}
    for span in first.get("merged", []):
        m = _SPAN.fullmatch(span)
        if m is None:
            raise RecordError(f"merged range {span!r} is no range")
        merges[(int(m[2]), _column(m[1]))] = span
    flags: dict[int, list[str]] = {}
    for flag, key in (("hidden", "hidden_rows"), ("fewer fields", "shorter_rows"),
                      ("more fields", "longer_rows")):
        for row in sorted(_rows(first.get(key, []))):
            flags.setdefault(row, []).append(flag)
    rows = sorted({r for r, _ in cells} | {r for r, _ in merges} | set(flags))
    return _Rows(rows, cells, formulas, merges, flags)


def _plan(path: Path) -> dict[int, _Sheet]:
    """Each sheet's width and standing, over all of its blocks."""
    plans: dict[int, _Sheet] = {}
    for unit in _units(path):
        readings = unit.get("readings") or []
        first = readings[0] if readings else {}
        found = _unit_rows(unit)
        hidden = frozenset(_columns(first.get("hidden_columns", [])))
        width = max([c for _, c in found.cells] + [c for _, c in found.merges]
                    + [_column(m[3]) for s in found.merges.values() if (m := _SPAN.fullmatch(s))]
                    + list(hidden), default=0)
        before = plans.get(unit["_sheet"])
        plans[unit["_sheet"]] = _Sheet(
            unit.get("name", ""), max(width, before.width if before else 0),
            hidden | (before.hidden_columns if before else frozenset()),
            first.get("state", "visible"),
            _judgment(first) if first.get("candidates") else None,
            not readings, bool(found.rows) or bool(before and before.rows))
    return plans


def _line(values: list[str]) -> str:
    """A table row; an empty cell is `| |`."""
    return "|" + "".join(f" {v} |" if v else " |" for v in values) + "\n"


def render(path: Path) -> Iterator[str]:
    """The document's sheet sections, each opening on its `<!-- sheet N -->`
    marker, one chunk at a time."""
    plans = _plan(path)
    current = None
    for unit in _units(path):
        n = unit["_sheet"]
        sheet = plans[n]
        if n != current:
            yield "" if current is None else "\n"
            yield f"<!-- sheet {n} -->\n\n## {sheet.name}\n\n"
            if sheet.state != "visible":
                yield "Hidden sheet.\n\n" if sheet.state == "hidden" else "Very hidden sheet.\n\n"
            if sheet.unread:
                yield "Not converted: no reader could read it.\n"
            elif sheet.waiting is not None:
                yield sheet.waiting + "\n"
            elif not sheet.rows:
                yield "No cells.\n"
            else:
                yield _line(["", *(_letters(c) + (" (hidden)" if c in sheet.hidden_columns else "")
                                   for c in range(1, sheet.width + 1))])
                yield "|---" * (sheet.width + 1) + "|\n"
            current = n
        found = _unit_rows(unit)
        for row in found.rows:
            flags = found.flags.get(row)
            label = f"{row} ({', '.join(flags)})" if flags else str(row)
            yield _line([label, *(_cell(found.cells.get((row, c)), found.formulas.get((row, c)),
                                        found.merges.get((row, c)))
                                  for c in range(1, sheet.width + 1))])
