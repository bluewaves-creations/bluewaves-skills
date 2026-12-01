# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""Our own ODF text reader (ODF 1.3 Part 3, §5 and §9): an odt read from
its `content.xml` with the standard library alone, independent of pandoc.

The body is read in order, one region per block, as our WordprocessingML
reader lays a docx out (`readers.ooxml_docx`): a paragraph, a heading (its
outline level), a list item (its depth), or a table cell on the table's
grid, each with its locator and its role. A paragraph's text is every text
node it holds, whatever element wraps it — a span, a link, a field, an
extension such as LibreOffice's content control — save what is no text of
the paragraph: a note, an annotation, a ruby's reading. `text:s` is its
spaces, `text:tab` a tab, `text:line-break` a line break. A deletion lives
in the tracked changes, never in the body, and is not read; a text box is
read after the paragraph that anchors it. Notes and annotations wait for
their own reading (batch 23).

An odp is read alike, page by page (`slides`, task 22.1): each page's
frames and shapes in the order they stand, a title frame's text a heading 1,
a subtitle's a heading 2, an outline's lists at their depth; then the
page's `presentation:notes`, its notes frame alone, one paragraph per block
(`n1`, `n2`…). What a page holds, whatever it repeats, is on one budget
with the whole presentation's.

What the file cannot back is refused as `Unreadable`, naming the fault; a
fault of our own code still crashes visibly."""

import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from pathlib import Path

from readers import Unreadable
from readers.sheetml import _broken, _part, _xml

READER = {
    "reader": "own ODF",
    "engine": "odf-text",
    "version": "1",
    "lineage": "odf-text",
}

_OFFICE = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
_TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
_TABLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
_DRAW = "{urn:oasis:names:tc:opendocument:xmlns:drawing:1.0}"
_SVG = "{urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0}"
_PRESENTATION = "{urn:oasis:names:tc:opendocument:xmlns:presentation:1.0}"
# a presentation frame's class (ODF 1.3 Part 3 §19.405): its text's role
_CLASSES = {"title": "heading 1", "subtitle": "heading 2"}
# a role's level runs 1–9; ODF allows outline levels to 10
_DEEPEST = 9
# a table past the grid a spreadsheet holds is no text document's: a 3 KB
# file repeating a row 10^8 times would hold every copy (R21-7)
_MAX_ROW, _MAX_COL = 1_048_576, 16_384
# the cells a table's repeats may copy, past the first of each: rows and
# columns capped apart still multiply (R21b-1) — a real document repeats a
# blank, never a hundred thousand filled cells
_COPIES = 100_000
# and the text those copies hold: a table inside a repeated cell is copied whole
_COPIED_TEXT = 10_000_000
# in a paragraph, no text of it: a note's citation and body, a comment, a
# ruby's reading; a drawing's title and description
_NOT_TEXT = frozenset(
    {
        f"{_TEXT}note",
        f"{_OFFICE}annotation",
        f"{_OFFICE}annotation-end",
        f"{_TEXT}ruby-text",
        f"{_SVG}title",
        f"{_SVG}desc",
    }
)
# in the body, no block of it: the tracked changes keep deleted text, an
# index its template, the declarations their names
_NOT_BLOCKS = frozenset(
    {
        f"{_TEXT}tracked-changes",
        f"{_OFFICE}forms",
        f"{_TEXT}sequence-decls",
        f"{_TEXT}variable-decls",
        f"{_TEXT}user-field-decls",
        f"{_TEXT}dde-connection-decls",
        f"{_TEXT}index-title-template",
        f"{_TABLE}table-column",
        f"{_TABLE}table-columns",
        f"{_TABLE}table-header-columns",
        # a page's notes are read after it, its shapes' names never
        f"{_PRESENTATION}notes",
        f"{_SVG}title",
        f"{_SVG}desc",
    }
)


def _count(node: ET.Element, attr: str) -> int:
    raw = node.get(attr, "1")
    return int(raw) if raw.isascii() and raw.isdigit() and int(raw) > 0 else 1


class _Document:
    def __init__(self, copied: list[int] | None = None) -> None:
        self.regions: list[dict] = []
        self.count = 0
        # [cells, characters] copied by repeats, for the whole document: a
        # budget per table let many tables in a small file reach a gigabyte (R21c-2)
        self.copied = copied if copied is not None else [0, 0]

    def _ref(self) -> str:
        self.count += 1
        return str(self.count)

    def blocks(self, container: ET.Element, depth: int = 0) -> None:
        for child in container:
            tag = child.tag
            if tag in _NOT_BLOCKS or tag.endswith("-source"):
                # an index's `*-source` is its template, never its content
                continue
            if tag == f"{_TEXT}p":
                self._paragraph(
                    child, f"list {min(depth, _DEEPEST)}" if depth else "paragraph"
                )
            elif tag == f"{_TEXT}h":
                level = min(_count(child, f"{_TEXT}outline-level"), _DEEPEST)
                self._paragraph(child, f"heading {level}")
            elif tag == f"{_TEXT}list":
                for item in child:
                    if item.tag in (f"{_TEXT}list-item", f"{_TEXT}list-header"):
                        self.blocks(item, depth + 1)
            elif tag == f"{_TABLE}table":
                self._table(child)
            else:
                # a section, an index's body, an extension: what it holds is the body's
                self.blocks(child, depth)

    def _paragraph(self, node: ET.Element, role: str) -> None:
        boxes: list[ET.Element] = []
        text = "".join(_inline(node, boxes, self.copied))
        if text.strip():
            self.regions.append({"ref": self._ref(), "role": role, "text": text})
        # a text box is read after the paragraph that anchors it
        for box in boxes:
            self.blocks(box)

    def _table(self, node: ET.Element) -> None:
        table = f"t{self._ref()}"
        # a cell spanning rows covers the cells below it: they hold nothing
        r = 0
        for row in _rows(node):
            repeat = _count(row, f"{_TABLE}number-rows-repeated")
            # a cell repeated across columns is read once
            cells = [
                (
                    self._cell_text(cell) if cell.tag == f"{_TABLE}table-cell" else "",
                    times,
                )
                for cell, times in _cells(row)
            ]
            texts = [text for text, times in cells for _ in range(times)]
            filled = sum(1 for t in texts if t.strip())
            if not filled:
                # empty rows, however many repeated, place nothing (R21b-6)
                r += repeat
                continue
            # each filled cell once is the file's own text; the rest are copies
            own = [text for text, _ in cells if text.strip()]
            self.copied[0] += filled * repeat - len(own)
            self.copied[1] += sum(len(t) for t in texts if t.strip()) * repeat - sum(
                len(t) for t in own
            )
            if (
                r + repeat > _MAX_ROW
                or self.copied[0] > _COPIES
                or self.copied[1] > _COPIED_TEXT
            ):
                raise Unreadable(
                    f"too large to read (repeats copying past {_COPIES:,} cells or "
                    f"{_COPIED_TEXT:,} characters, or a table past {_MAX_ROW:,} rows)"
                )
            for _ in range(repeat):
                r += 1
                for col, text in enumerate(texts, 1):
                    if text.strip():
                        self.regions.append(
                            {
                                "ref": f"{table}.r{r}c{col}",
                                "role": f"cell r{r}c{col}",
                                "text": text,
                            }
                        )

    def _cell_text(self, cell: ET.Element) -> str:
        """A cell's blocks, one per line: a table inside it reads into it."""
        inner = _Document(self.copied)
        inner.blocks(cell)
        return "\n".join(r["text"] for r in inner.regions)


def _rows(node: ET.Element) -> Iterator[ET.Element]:
    for child in node:
        if child.tag == f"{_TABLE}table-row":
            yield child
        elif child.tag in (
            f"{_TABLE}table-header-rows",
            f"{_TABLE}table-rows",
            f"{_TABLE}table-row-group",
        ):
            yield from _rows(child)


def _cells(row: ET.Element) -> Iterator[tuple[ET.Element, int]]:
    """Each cell with the columns it repeats over. A cell spanning columns
    is followed by the covered cells it spans (§9.1.5): each takes one."""
    columns = 0
    for cell in row:
        if cell.tag in (f"{_TABLE}table-cell", f"{_TABLE}covered-table-cell"):
            times = _count(cell, f"{_TABLE}number-columns-repeated")
            columns += times
            if columns > _MAX_COL:
                raise Unreadable(
                    f"too large to read (a table past {_MAX_COL:,} columns)"
                )
            yield cell, times


def _inline(
    node: ET.Element, boxes: list[ET.Element], copied: list[int]
) -> Iterator[str]:
    yield node.text or ""
    for child in node:
        tag = child.tag
        if tag == f"{_TEXT}s":
            spaces = _count(child, f"{_TEXT}c")
            # a run of spaces is text the file never spelled out: charged, as copies are (R21d-1)
            copied[1] += spaces - 1
            if copied[1] > _COPIED_TEXT:
                raise Unreadable(
                    f"too large to read (spaces and repeats past "
                    f"{_COPIED_TEXT:,} characters)"
                )
            yield " " * spaces
        elif tag == f"{_TEXT}tab":
            yield "\t"
        elif tag == f"{_TEXT}line-break":
            yield "\n"
        elif tag == f"{_DRAW}text-box":
            boxes.append(child)
        elif tag not in _NOT_TEXT:
            yield from _inline(child, boxes, copied)
        yield child.tail or ""


def _page(page: ET.Element, copied: list[int]) -> list[dict]:
    """A slide's blocks in the order its shapes stand, then its notes' (`n1`…)."""
    doc = _Document(copied)
    for shape in page:
        start = len(doc.regions)
        doc.blocks([shape])
        role = _CLASSES.get(shape.get(f"{_PRESENTATION}class", ""))
        if role is not None:
            for region in doc.regions[start:]:
                if region["role"] == "paragraph":
                    region["role"] = role
    notes = _Document(copied)
    for shape in page.findall(f"{_PRESENTATION}notes/{_DRAW}frame"):
        if shape.get(f"{_PRESENTATION}class") == "notes":
            notes.blocks(shape)
    # a note is one paragraph, whatever list it stood in (22.1)
    return doc.regions + [
        {"ref": f"n{i}", "role": "paragraph", "text": r["text"]}
        for i, r in enumerate(notes.regions, 1)
    ]


def read(path: Path) -> dict:
    """The document's reading: every block of its text body, in order — or a
    presentation's, each page's blocks (`slides`)."""
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError, ValueError, EOFError) as exc:
        # what zipfile raises on a file that is no zip, or a cut one
        raise _broken(exc, path.name) from exc
    with z:
        root = _xml(_part(z, "content.xml"), "content.xml")
    shows = root.find(f"{_OFFICE}body/{_OFFICE}presentation")
    if shows is not None:
        copied = [0, 0]
        return READER | {
            "slides": [_page(page, copied) for page in shows.findall(f"{_DRAW}page")]
        }
    body = root.find(f"{_OFFICE}body/{_OFFICE}text")
    if body is None:
        raise Unreadable("unreadable (no text body in content.xml)")
    doc = _Document()
    doc.blocks(body)
    return READER | {"regions": doc.regions}
