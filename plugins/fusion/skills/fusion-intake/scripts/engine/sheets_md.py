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
import unicodedata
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
    """A cell's text, or a name, safe in a table row or a heading: a `|`
    cannot end the cell, a line break cannot end the row, and a `<` cannot
    open a marker or a tag. A backslash is doubled, so one before a `|`
    never escapes it away; a `&` is written `&amp;`, so a stored `&lt;`
    never reads as `<` (R16-9)."""
    value = (value.replace("&", "&amp;").replace("\\", "\\\\").replace("|", "\\|")
             .replace("<", "&lt;"))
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


def _named(candidate: dict) -> str:
    """A candidate as the document names it: a delimiter in a code span
    (a tab by name), a code page by its name."""
    if "delimiter" in candidate:
        return "tab" if candidate["delimiter"] == "\t" else code(candidate["delimiter"])
    return candidate["encoding"]


def _picked(reading: dict) -> Iterator[str]:
    """What a person picked that the file was read under (16.4)."""
    for pick in reading.get("chosen", []):
        among = pick["candidates"]
        kind = "delimiter" if "delimiter" in among[0] else "encoding"
        mine = next((c for c in among
                     if pick["label"] == (f"delimiter {c['delimiter']!r}" if kind == "delimiter"
                                          else f"encoding {c['encoding']}")), None)
        if mine is None:
            raise RecordError(f"{pick['label']} is none of its candidates")
        yield (f"Read under {'delimiter' if kind == 'delimiter' else 'code page'} "
               f"{_named(mine)}, as a person picked it among "
               f"{', '.join(_named(c) for c in among)}.\n\n")


def _judgment(reading: dict) -> str:
    """What a reading waiting for judgment says in place of its cells."""
    candidates = reading["candidates"]
    if all("delimiter" in c for c in candidates):
        named = ", ".join(_named(c) for c in candidates)
        return f"Not converted: its delimiter waits for judgment (candidates: {named})."
    named = ", ".join(_named(c) for c in candidates)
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


def sha256(path: Path) -> str:
    """A file's sha256, read a megabyte at a time: a record runs to hundreds."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_source(record: Path, source: Path) -> None:
    """Refused unless `record` reads `source`, byte for byte, by its hash."""
    with record.open(encoding="utf-8") as lines:
        try:
            recorded = json.loads(next(lines, ""))["source"]["sha256"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise RecordError(f"{record.name}: not a {SCHEMA} record") from exc
    if sha256(source) != recorded:
        raise RecordError(f"{record.name} reads another source than {source.name}")


def _slug(name: str) -> str:
    folded = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")


def is_delimited(path: Path) -> bool:
    """Read by a delimited file's reader — ours or DuckDB, which reads nothing
    else (R17b-2) — whatever the file's suffix (a `.txt` of tab text, 18.4).
    `shaping verify` settles `locales` only from ours."""
    return any(r.get("engine") in ("delimited", "duckdb")
               for unit in _units(path) for r in unit.get("readings") or [])


def dataset_names(path: Path, stem: str) -> dict[int, str]:
    """Each sheet's dataset file name, `stem` the document's: told apart over
    every sheet of the workbook — never over those one call writes, so a name
    never depends on the call (R17-3); a delimited file's is `stem` alone."""
    sheets: dict[int, str] = {}
    for unit in _units(path):
        sheets.setdefault(unit["_sheet"], unit.get("name", ""))
    if is_delimited(path):
        return {n: stem for n in sheets}
    slugs = {n: _slug(name) or f"sheet-{n}" for n, name in sheets.items()}
    taken = list(slugs.values())
    names = {n: f"{stem}-{s}" + (f"-{n}" if taken.count(s) > 1 else "") for n, s in slugs.items()}
    # a numbered name may still meet a neighbour's own (`Parts` 1 and `Parts 1`):
    # numbered again until no two sheets share a file (R19-2)
    while len(set(names.values())) < len(names):
        seen: dict[str, int] = {}
        for n in sorted(names):
            if names[n] in seen:
                names[n] = f"{names[n]}-{n}"
            seen.setdefault(names[n], n)
    return names


# a marker as `shaping verify` finds one: a line of its own, stamped or bare
_MARKER_LINE = re.compile(r" {0,3}<!-- sheet (\d+)( rows \d+–\d+)?(?: · [^\n]*?)? -->[ \t]*")


def section_sizes(document: Path) -> dict[int, int]:
    """Each sheet's section of a document, in UTF-8 bytes: from its first
    marker to the next sheet's, every marker counted bare, so a stamp never
    moves a sheet past the ceiling (shaping-rooms C91). The notary measures
    alike (its `verify/ceiling.py`); both are held to one vector."""
    sizes: dict[int, int] = {}
    current = None
    with document.open(encoding="utf-8", newline="") as lines:
        for line in lines:
            body = line.rstrip("\r\n")
            if m := _MARKER_LINE.fullmatch(body):
                current = int(m[1])
                line = f"<!-- sheet {m[1]}{m[2] or ''} -->" + line[len(body):]
            if current is not None:
                sizes[current] = sizes.get(current, 0) + len(line.encode("utf-8"))
    return sizes


class _Sheet(NamedTuple):
    """What one pass over a sheet's units finds before any row is written:
    its width, the columns it hides, and every merge of it — a merge may
    cover rows of a later block than the one its first cell sits in."""
    width: int
    hidden_columns: frozenset[int]
    merges: tuple[tuple[int, int, int, int, str], ...]


class _Rows(NamedTuple):
    """One unit's rows to write, in order, and what its cells hold."""
    rows: list[int]
    cells: dict[tuple[int, int], dict]
    formulas: dict[tuple[int, int], str]
    flags: dict[int, list[str]]


def _merges(reading: dict) -> list[tuple[int, int, int, int, str]]:
    """(top, left, bottom, right, span) of each merge the reading holds."""
    out = []
    for span in reading.get("merged", []):
        m = _SPAN.fullmatch(span)
        if m is None:
            raise RecordError(f"merged range {span!r} is no range")
        out.append((int(m[2]), _column(m[1]), int(m[4]), _column(m[3]), span))
    return out


def _unit_rows(unit: dict) -> _Rows:
    """Every row of one unit holding a cell, or something said of the row.
    Values are the first reader's; a formula comes from the first reader
    that reads formulas, beside a cell the first reader holds — a cell
    only the other reader holds is the notary's to dispute, never shown."""
    readings = unit.get("readings") or []
    if not readings or readings[0].get("candidates"):
        return _Rows([], {}, {}, {})
    first = readings[0]
    cells = {_ref(c["ref"]): c for c in first.get("regions", [])}
    reader = next((r for r in readings if "formula" not in r.get("abstains", [])), {})
    formulas = {key: c["formula"] for c in reader.get("regions", [])
                if c.get("formula") is not None and (key := _ref(c["ref"])) in cells}
    flags: dict[int, list[str]] = {}
    for flag, key in (("hidden", "hidden_rows"), ("fewer fields", "shorter_rows"),
                      ("more fields", "longer_rows")):
        for row in sorted(_rows(first.get(key, []))):
            flags.setdefault(row, []).append(flag)
    starts = {top for top, *_ in _merges(first)}
    rows = sorted({r for r, _ in cells} | starts | set(flags))
    return _Rows(rows, cells, formulas, flags)


def _plan(path: Path) -> dict[int, _Sheet]:
    """Each sheet's width, hidden columns and merges, over all of its blocks."""
    plans: dict[int, _Sheet] = {}
    for unit in _units(path):
        readings = unit.get("readings") or []
        first = readings[0] if readings and not readings[0].get("candidates") else {}
        found = _unit_rows(unit)
        merges = _merges(first)
        hidden = frozenset(_columns(first.get("hidden_columns", [])))
        # what is hidden past the last cell widens nothing: Excel hides F:XFD
        # to tidy a sheet, and the table would run 16,384 columns (R16-3)
        width = max([c for _, c in found.cells] + [right for *_, right, _ in merges], default=0)
        before = plans.get(unit["_sheet"], _Sheet(0, frozenset(), ()))
        plans[unit["_sheet"]] = _Sheet(max(width, before.width), hidden | before.hidden_columns,
                                       before.merges + tuple(merges))
    return plans


def _runs(columns: list[int]) -> str:
    """Columns as their runs: 3, 6, 7, 8 are `C, F:H`."""
    out: list[list[int]] = []
    for c in sorted(columns):
        if out and c == out[-1][-1] + 1:
            out[-1].append(c)
        else:
            out.append([c])
    return ", ".join(_letters(r[0]) if len(r) == 1 else f"{_letters(r[0])}:{_letters(r[-1])}"
                     for r in out)


def _line(values: list[str]) -> str:
    """A table row; an empty cell is `| |`."""
    return "|" + "".join(f" {v} |" if v else " |" for v in values) + "\n"


class _Sweep:
    """The merges over each row, rows taken in order: a merge joins when
    its top row comes and leaves past its bottom one, so a row looks only
    at the merges over it — never at every merge of the sheet."""

    def __init__(self, merges: tuple[tuple[int, int, int, int, str], ...]) -> None:
        self._waiting = sorted(merges, reverse=True)
        self._over: list[tuple[int, int, int, int, str]] = []

    def at(self, row: int) -> list[tuple[int, int, int, int, str]]:
        while self._waiting and self._waiting[-1][0] <= row:
            self._over.append(self._waiting.pop())
        self._over = [m for m in self._over if m[2] >= row]
        return self._over


def _covering(over: list[tuple[int, int, int, int, str]], row: int, col: int
              ) -> tuple[str | None, str | None]:
    """(the merge whose first cell this is, the merge covering it otherwise)."""
    for top, left, _, right, span in over:
        if (row, col) == (top, left):
            return span, None
        if left <= col <= right:
            return None, span
    return None, None


def _body(unit: dict, sheet: _Sheet, sweep: _Sweep, blocked: bool) -> Iterator[str]:
    """One unit's part of its sheet: a table of its rows, or why there is none."""
    readings = unit.get("readings") or []
    if not readings:
        yield "Not converted: no reader could read it.\n"
        return
    if readings[0].get("candidates"):
        yield _judgment(readings[0]) + "\n"
        return
    found = _unit_rows(unit)
    if not found.rows:
        yield "No cells in these rows.\n" if blocked else "No cells.\n"
        return
    yield _line(["", *(_letters(c) + (" (hidden)" if c in sheet.hidden_columns else "")
                       for c in range(1, sheet.width + 1))])
    yield "|---" * (sheet.width + 1) + "|\n"
    for row in found.rows:
        flags = found.flags.get(row)
        values = [f"{row} ({', '.join(flags)})" if flags else str(row)]
        over = sweep.at(row)
        for col in range(1, sheet.width + 1):
            cell = found.cells.get((row, col))
            start, covered = _covering(over, row, col) if over else (None, None)
            shown = _cell(cell, found.formulas.get((row, col)), start)
            if covered is not None and shown:
                # LibreOffice keeps what a merge hides: kept beside it, never as its value
                shown += f" (covered by {covered})"
            values.append(shown)
        yield _line(values)


def render(path: Path, datasets: dict[int, str] | None = None,
           notes: dict[int, str] | None = None) -> Iterator[str]:
    """The document's sheet sections, one chunk at a time. Each sheet opens
    on its `<!-- sheet N -->` marker; a sheet read in row blocks opens each
    block on its own, `<!-- sheet N rows 1001–2000 -->`, so each carries
    its own block's status. A sheet in `datasets` (number → its file's name)
    names its dataset and its annex and shows no cell: its cells are the
    dataset's, and the notary still stamps each of its markers. `notes` says
    why one is stored so (C91: over the ceiling)."""
    datasets, notes = datasets or {}, notes or {}
    plans = _plan(path)
    current, sweep = None, _Sweep(())
    for unit in _units(path):
        n = unit["_sheet"]
        rows = unit.get("rows")
        marker = f"<!-- sheet {n}" + (f" rows {rows[0]}–{rows[1]}" if rows else "") + " -->\n\n"
        if n in datasets and n == current:
            yield "\n" + marker.rstrip("\n") + "\n"
            continue
        if n != current:
            yield ("" if current is None else "\n") + marker + f"## {text(unit.get('name', ''))}\n\n"
            first = (unit.get("readings") or [{}])[0]
            state = first.get("state", "visible")
            if state != "visible":
                yield "Hidden sheet.\n\n" if state == "hidden" else "Very hidden sheet.\n\n"
            if first.get("default_rows") == "hidden":
                yield "Rows hidden by default: a row the sheet does not list is hidden.\n\n"
            yield from _picked(first)
            if n in datasets:
                current = n
                why = f" — {notes[n]}" if n in notes else ""
                yield (f"Stored as a dataset: `_data/{datasets[n]}.parquet`, its cell annex "
                       f"`_data/{datasets[n]}.annex.parquet` beside it{why}.\n")
                continue
            if past := [c for c in plans[n].hidden_columns if c > plans[n].width]:
                yield f"Hidden columns past the table: {_runs(past)}.\n\n"
            current, sweep = n, _Sweep(plans[n].merges)
        else:
            yield "\n" + marker
        yield from _body(unit, plans[n], sweep, rows is not None)
