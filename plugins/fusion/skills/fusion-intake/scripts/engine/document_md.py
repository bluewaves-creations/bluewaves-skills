#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A flowing document's library body, rendered from its readings record
(task 21.2): the marker `shaping verify` stamps, then every block our own
reader read, in order — headings, paragraphs, list items, and each table
on its grid (GFM). The reading rendered is the one that reads structure:
ours of a docx or an odt, pandoc's of an rtf (striprtf's is flat text); the
other renders only where that one is absent.

What a block holds is text, never markup: a paragraph opening on `#`, `-`
or `1.`, a `<` or a `&`, stays the characters it is. A line break inside a
paragraph is a hard break; a line's spaces around it are layout, dropped.

Given the notary's record (`--verification`), each stretch a verdict
decided for the reader not rendered shows that reader's blocks (R21-3): in
place of the stretch, or where it stands when the rendered reader read
nothing there. `rendered_from` and `decided` name, in the front matter,
what the body shows, for `shaping verify` to hold to its verdicts."""

import json
import re
from collections.abc import Iterator
from pathlib import Path

from sheets_md import RecordError, text as cell_text

# the readers whose structure is rendered, first to last
STRUCTURAL = ("ooxml-docx", "ooxml-pptx", "odf-text", "pandoc", "python-docx", "python-pptx",
              "libreoffice", "striprtf")
# a unit's marker word, by its kind; its number is its id's
_MARKERS = {"document": ("document", "d"), "slide": ("slide", "sl")}
_CELL = re.compile(r"cell r([1-9][0-9]*)c([1-9][0-9]*)")
_LEVEL = re.compile(r"(heading|list) ([1-9])")
# what CommonMark reads as a block's start, and only that (R21-10): a
# heading or a list marker before a space, a quote, a fence, a line of
# rule or underline marks, a table row, a link reference definition — a
# figure opening a line (`-5 %`, `4.9 %`, `#5`) stays as a search finds it
_OPENS = re.compile(r"(?:#{1,6}|[-+*])(?:[ \t]|$)|>|```|~~~|[|\[]|[-=_*][-=_*\s]*$")
_ORDERED = re.compile(r"([0-9]{1,9})([.)])(?=[ \t]|$)")
# an image is fetched when the document is viewed: its `![` stays text
_IMAGE = re.compile(r"!\[")
_CLOSING = re.compile(r"(^|\s)(#+)\s*$")


def _units(record: Path) -> Iterator[dict]:
    try:
        with record.open(encoding="utf-8") as lines:
            next(lines)
            for line in lines:
                unit = json.loads(line)
                if isinstance(unit, dict) and "kind" in unit:
                    yield unit
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, StopIteration) as exc:
        raise RecordError(f"{record.name}: no readings record") from exc


def _escaped(value: str) -> str:
    return value.replace("\\", "\\\\").replace("&", "&amp;").replace("<", "&lt;")


def _line(line: str) -> str:
    # trailing spaces would make a hard break of their own
    line = _IMAGE.sub("!\\\\[", _escaped(line.strip(" \t")))
    if _OPENS.match(line):
        return "\\" + line
    if m := _ORDERED.match(line):
        return f"{m[1]}\\{line[len(m[1]):]}"
    return line


def _paragraph(value: str, indent: str = "") -> str:
    lines = [_line(x) for x in value.splitlines() if x.strip()]
    return ("\\\n" + indent).join(lines)


def _heading(level: int, value: str) -> str:
    title = " ".join(_IMAGE.sub("!\\\\[", _escaped(x.strip()))
                     for x in value.splitlines() if x.strip())
    # a closing run of `#` would be read as the heading's end, not its text
    title = _CLOSING.sub(lambda m: f"{m[1]}{m[2][:-1]}\\#", title)
    return f"{'#' * level} {title}"


def _table(cells: list[dict]) -> str:
    grid: dict[tuple[int, int], str] = {}
    for cell in cells:
        m = _CELL.fullmatch(cell["role"])
        if m:
            grid[(int(m[1]), int(m[2]))] = cell["text"]
    rows = max(r for r, _ in grid)
    cols = max(c for _, c in grid)
    lines = []
    for r in range(1, rows + 1):
        # an image is fetched on view, in a cell as anywhere (R21b-7)
        lines.append("| " + " | ".join(_IMAGE.sub("!\\\\[", cell_text(grid.get((r, c), "")))
                                       for c in range(1, cols + 1)) + " |")
        if r == 1:
            lines.append("| " + " | ".join(["---"] * cols) + " |")
    return "\n".join(lines)


def _chunks(regions: list[dict], slide: bool) -> Iterator[tuple[str, str]]:
    """(kind, markdown) for each block or table, in order."""
    i = 0
    while i < len(regions):
        region = regions[i]
        role = region["role"]
        if _CELL.fullmatch(role):
            table = region["ref"].split(".")[0]
            j = i
            while (j < len(regions) and _CELL.fullmatch(regions[j]["role"])
                   and regions[j]["ref"].split(".")[0] == table):
                j += 1
            yield "table", _table(regions[i:j])
            i = j
            continue
        m = _LEVEL.fullmatch(role)
        if slide and region["ref"].startswith("n"):
            # a slide's speaker note (22.1): quoted, so it never reads as the slide's text
            yield "note", "> " + _paragraph(region["text"], "> ")
        elif m and m[1] == "heading":
            yield "heading", _heading(int(m[2]), region["text"])
        elif m:
            indent = "  " * (int(m[2]) - 1)
            yield "list", f"{indent}- " + _paragraph(region["text"], indent + "  ")
        else:
            yield "paragraph", _paragraph(region["text"])
        i += 1


def _rendered(regions: list[dict], slide: bool = False) -> str:
    out, last = "", None
    for kind, chunk in _chunks(regions, slide):
        if not chunk:
            continue
        # a list's items follow each other: a blank line would loosen it; a
        # note's paragraphs stay in one quote
        joint = "\n" if kind == last == "list" else "\n>\n" if kind == last == "note" else "\n\n"
        out += ("" if last is None else joint) + chunk
        last = kind
    return out


def _shown(unit: dict) -> dict | None:
    """The reading rendered: the one that reads structure, first to last."""
    return min(unit.get("readings") or [], default=None,
               key=lambda r: STRUCTURAL.index(r["lineage"])
               if r.get("lineage") in STRUCTURAL else len(STRUCTURAL))


def rendered_from(record: Path) -> str | None:
    """The reader whose reading the body shows."""
    shown = next((_shown(u) for u in _units(record)), None)
    return shown["reader"] if shown is not None else None


def _verdicts(record: Path, verification: Path | None) -> dict[str, list[dict]]:
    """Each unit's verdicts that decide a stretch for the reader not shown,
    from the notary's record of this very source."""
    if verification is None:
        return {}
    try:
        verified = json.loads(verification.read_text(encoding="utf-8"))
        with record.open(encoding="utf-8") as lines:
            source = json.loads(next(lines))["source"]["sha256"]
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError,
            StopIteration) as exc:
        raise RecordError(f"{verification.name}: no verification record") from exc
    if not isinstance(verified, dict) or verified.get("schema") != "shaping.verification/1":
        raise RecordError(f"{verification.name}: no verification record")
    if (verified.get("source") or {}).get("sha256") != source:
        raise RecordError(f"{verification.name} verifies another source than {record.name} reads")
    shown = {u["id"]: (_shown(u) or {}).get("reader") for u in _units(record)}
    out: dict[str, list[dict]] = {}
    for unit in verified.get("units") or []:
        for v in unit.get("judged") or [] if isinstance(unit, dict) else []:
            if (isinstance(v, dict) and v.get("verdict") is not None and not v.get("overruled")
                    and v.get("kind", "reading") == "reading" and isinstance(v.get("ref"), str)
                    and v["verdict"] != shown.get(unit.get("id"))):
                out.setdefault(unit["id"], []).append(v)
    return out


def decided(record: Path, verification: Path | None) -> list[dict]:
    """What the body renders over its shown reading: each stretch's unit
    and place, and the reader whose blocks it shows there."""
    return [{"unit": unit, "place": v["ref"], "reader": v["verdict"]}
            for unit, found in _verdicts(record, verification).items() for v in found]


def _over(unit: dict, shown: dict, verdicts: list[dict]) -> list[dict]:
    """The shown reading's blocks, each decided stretch's in the picked
    reader's blocks: as many, they keep the shown blocks' roles."""
    regions = list(shown["regions"])
    index = {r["ref"]: i for i, r in enumerate(regions)}
    by_reader = {r["reader"]: {x["ref"]: x for x in r["regions"]}
                 for r in unit.get("readings") or []}
    changes = []
    for v in verdicts:
        blocks = v.get("blocks") or {}
        theirs = by_reader.get(v["verdict"], {})
        try:
            picked = [theirs[ref] for ref in blocks.get(v["verdict"], [])]
            span = [index[ref] for ref in blocks.get(shown["reader"], [])]
            before = (v.get("before") or {}).get(shown["reader"])
            at = min(span) if span else index[before] if before is not None else len(regions)
        except KeyError as exc:
            raise RecordError(f"the verdict at {v['ref']} names block {exc.args[0]}, which "
                              "the readings do not hold") from exc
        new = ([regions[i] | {"text": x["text"]} for i, x in zip(sorted(span), picked, strict=True)]
               if len(span) == len(picked) else _placed(regions, at, span, picked))
        changes.append((at, len(span), new))
    # from the last stretch to the first: each splice leaves the others' places
    for at, length, new in sorted(changes, key=lambda c: c[0], reverse=True):
        regions[at:at + length] = new
    return regions


def _placed(regions: list[dict], at: int, span: list[int], picked: list[dict]) -> list[dict]:
    """A picked reader's cells, in the table they land in: under the shown
    table's locator, each on its own place on the grid — under their
    reader's locator the renderer would cut the table around them (R21b-2).
    Readers number a row apart where one keeps a span the other does not:
    a picked cell never takes a place the body shows, so where one would,
    the picked cells keep a table of their own (R21c-1)."""
    near = [regions[i] for i in (at, at - 1) if 0 <= i < len(regions)
            and _CELL.fullmatch(regions[i]["role"])]
    places = [_CELL.fullmatch(b["role"]) for b in picked]
    if not near or not any(places):
        return picked
    table = near[0]["ref"].split(".")[0]
    taken = {(int(m[1]), int(m[2])) for i, r in enumerate(regions)
             if i not in span and r["ref"].split(".")[0] == table
             and (m := _CELL.fullmatch(r["role"]))}
    if any(m is not None and (int(m[1]), int(m[2])) in taken for m in places):
        return picked
    return [b | {"ref": f"{table}.r{m[1]}c{m[2]}"} if m is not None else b
            for b, m in zip(picked, places, strict=True)]


def render(record: Path, verification: Path | None = None) -> str:
    """The body of the document `record` reads: one marker per unit, then
    its blocks, with each verdict the notary's record holds rendered."""
    verdicts = _verdicts(record, verification)
    out = []
    for unit in _units(record):
        word, prefix = _MARKERS[unit["kind"]]
        number = unit["id"].removeprefix(prefix)
        shown = _shown(unit)
        regions = _over(unit, shown, verdicts.get(unit["id"], [])) if shown is not None else []
        body = _rendered(regions, unit["kind"] == "slide")
        out.append(f"<!-- {word} {number} -->\n" + (f"\n{body}\n" if body else ""))
    return "\n".join(out)
