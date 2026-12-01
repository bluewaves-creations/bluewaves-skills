# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Readers — each reads a source alone and names itself.

Readers never compare each other, so a reader that sees nothing abstains
rather than emitting an empty reading. Two settings of one engine share a
lineage: independence is counted in lineages, not readings. A workbook's
units are its sheets, a document's its one flow, a presentation's its
slides; each is read as text, never as a picture.
"""

import ast
from pathlib import Path
from typing import NamedTuple


class Family(NamedTuple):
    """What a source's units are: their id prefix and kind."""

    prefix: str
    kind: str


# a workbook's units are its sheets, read cell by cell — no pixels at all;
# a delimited file is a workbook of one sheet
SHEETS = Family("s", "sheet")
# a flowing document has no page: one unit, its blocks read in order (21.1)
DOCUMENTS = Family("d", "document")
# a presentation flows slide by slide: one unit each, read as a document is (22.1)
PRESENTATIONS = Family("sl", "slide")
WORKBOOKS = {".xlsx", ".xlsm"}
WORD_PROCESSING = {".docx", ".odt", ".rtf"}
SLIDE_SHOWS = {".pptx", ".odp"}
DELIMITED = {".csv", ".tsv"}
LEGACY_WORKBOOKS = {".xls"}


class Unreadable(Exception):
    """A supported source that cannot be read; the message is the reason."""


class NotAPick(Unreadable):
    """A person's pick (`--dialect`) the file does not wait for: never read
    under, never abstained on — the run is refused."""


def label(kind: str, value: str) -> str:
    """A pick as a candidate is named: `delimiter ';'`, `encoding
    cp1252` — one spelling, however the pick was written (R16-4)."""
    return f"delimiter {value!r}" if kind == "delimiter" else f"encoding {value}"


def picks(labels) -> dict[str, str]:
    """`delimiter ';'` and `encoding cp1252` — the labels candidates are
    shown under — as {"delimiter": ";", "encoding": "cp1252"}."""
    found: dict[str, str] = {}
    for label in labels:
        kind, _, name = label.partition(" ")
        try:
            value = ast.literal_eval(name) if kind == "delimiter" else name
        except (ValueError, SyntaxError):
            value = None
        if (
            kind not in ("delimiter", "encoding")
            or not isinstance(value, str)
            or not value
        ):
            raise NotAPick(
                f"{label!r} is not a pick (`delimiter ';'`, `encoding cp1252`)"
            )
        if kind in found:
            raise NotAPick(f"two picks of its {kind}")
        found[kind] = value
    return found


def family(path: Path) -> Family | None:
    """The one place a file's type is told: None when nothing here reads it."""
    suffix = path.suffix.lower()
    if suffix in WORKBOOKS or suffix in DELIMITED or suffix in LEGACY_WORKBOOKS:
        return SHEETS
    if suffix in WORD_PROCESSING:
        return DOCUMENTS
    if suffix in SLIDE_SHOWS:
        return PRESENTATIONS
    return None
