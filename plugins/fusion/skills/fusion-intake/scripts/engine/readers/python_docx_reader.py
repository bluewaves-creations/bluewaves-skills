# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "python-docx==1.2.0"]
# ///
"""python-docx as a docx's second reader (ADR 2026-10-04, readers per
family): each block as python-docx reads it — a paragraph's `text`, a
table cell's `text` — in reading order, one region each, as our own reader
lays them out (`readers.ooxml_docx`).

python-docx yields only the body's own paragraphs and tables, so a body's
content control (a table of contents is one) is opened here, and its
blocks handed to python-docx as the body's. What a paragraph holds is left
to python-docx alone: it reads runs and hyperlinks only, so a tracked
insertion, a field's result or an equation it skips is disputed beside
our reading, never smoothed over. A merged cell python-docx yields once per
grid column or row it spans is read once, where it starts.

Its role is told from the style's name: `Heading N` is a heading, all else
a paragraph. Roles are never compared; our reader's are rendered."""

import zipfile
from pathlib import Path

import docx
from docx.document import Document
from lxml import etree
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from readers import Unreadable

READER = {
    "reader": "python-docx",
    "engine": "python-docx",
    "version": getattr(docx, "__version__", "unknown"),
    "lineage": "python-docx",
}


def _blocks(document: Document, container) -> list[Paragraph | Table]:
    out: list[Paragraph | Table] = []
    for child in container.iterchildren():
        if child.tag == qn("w:p"):
            out.append(Paragraph(child, document))
        elif child.tag == qn("w:tbl"):
            out.append(Table(child, document))
        elif child.tag == qn("w:sdt"):
            content = child.find(qn("w:sdtContent"))
            if content is not None:
                out += _blocks(document, content)
    return out


def _role(paragraph: Paragraph) -> str:
    words = (paragraph.style.name if paragraph.style is not None else "").split()
    if len(words) == 2 and words[0] == "Heading" and words[1] in tuple("123456789"):
        return f"heading {words[1]}"
    return "paragraph"


def _regions(document: Document, body) -> list[dict]:
    regions: list[dict] = []
    for n, block in enumerate(_blocks(document, body), 1):
        if isinstance(block, Paragraph):
            if block.text.strip():
                regions.append(
                    {"ref": f"b{n}", "role": _role(block), "text": block.text}
                )
            continue
        # each cell's element held while the table is read: an element seen
        # again is the same cell, spanning a column or continuing a merge
        seen: dict[int, object] = {}
        for r, row in enumerate(block.rows, 1):
            for c, cell in enumerate(row.cells, 1):
                if id(cell._tc) in seen:
                    continue
                seen[id(cell._tc)] = cell._tc
                if cell.text.strip():
                    regions.append(
                        {
                            "ref": f"b{n}.r{r}c{c}",
                            "role": f"cell r{r}c{c}",
                            "text": cell.text,
                        }
                    )
    return regions


def read(path: Path) -> dict:
    """The document's reading, as python-docx reads it."""
    try:
        # python-docx raises what it will on a file it cannot open — a zip
        # error, a missing part, a content type it refuses, lxml's parse
        # error on a cut part (no ValueError, R21-1): the file's fault
        document = docx.Document(str(path))
        # a document element of another namespace has no body python-docx knows (R21b-5)
        body = getattr(document.element, "body", None)
    except (
        ValueError,
        KeyError,
        OSError,
        zipfile.BadZipFile,
        PackageNotFoundError,
        etree.LxmlError,
    ) as exc:
        raise Unreadable(
            f"unreadable (python-docx: {exc.__class__.__name__}: {exc})"
        ) from exc
    if body is None:
        raise Unreadable("unreadable (python-docx: no body in the document part)")
    return READER | {"regions": _regions(document, body)}
