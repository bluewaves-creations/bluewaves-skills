# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "python-pptx==1.0.2"]
# ///
"""python-pptx as a pptx's second reader (ADR 2026-10-04, readers per
family): each slide's shapes as python-pptx yields them — a paragraph of a
shape's text frame, a table cell's text — then its notes' text frame, one
paragraph per block (`n1`, `n2`…), as our own reader lays a slide out
(`readers.ooxml_pptx`). A group is read into; a merged cell is read where
it starts, never where it is spanned.

python-pptx spells a line break as a vertical tab: it is read as the line
break it is, so the two readers part on what they read, never on notation.
What python-pptx yields is left to it alone: a shape held in alternate
content it does not yield is disputed beside our reading, never smoothed
over.

An odp's second reader is LibreOffice: it writes the presentation again as
pptx, read here (`read_through_libreoffice`), its lineage LibreOffice's,
since its parse is the one that can go wrong. Roles are told from the
placeholder (a title, a subtitle) and the paragraph's level; never
compared — our reader's are rendered."""

import tempfile
import zipfile
from pathlib import Path

import pptx
from lxml import etree
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.exc import PythonPptxError
from pptx.shapes.group import GroupShape

from readers import Unreadable, libreoffice

READER = {
    "reader": "python-pptx",
    "engine": "python-pptx",
    "version": getattr(pptx, "__version__", "unknown"),
    "lineage": "python-pptx",
}

_HEADINGS = {
    PP_PLACEHOLDER.TITLE: "heading 1",
    PP_PLACEHOLDER.CENTER_TITLE: "heading 1",
    PP_PLACEHOLDER.SUBTITLE: "heading 2",
}


def _text(value: str) -> str:
    return value.replace("\v", "\n")


def _role(shape, paragraph) -> str:
    kind = shape.placeholder_format.type if shape.is_placeholder else None
    if kind in _HEADINGS:
        return _HEADINGS[kind]
    return f"list {paragraph.level + 1}" if paragraph.level else "paragraph"


class _Slide:
    def __init__(self) -> None:
        self.regions: list[dict] = []
        self.count = 0

    def shapes(self, shapes) -> None:
        for shape in shapes:
            # by its class: `shape_type` raises on a shape of no preset geometry
            if isinstance(shape, GroupShape):
                self.shapes(shape.shapes)
            elif getattr(shape, "has_table", False):
                self._table(shape.table)
            elif shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    if paragraph.text.strip():
                        self.count += 1
                        self.regions.append(
                            {
                                "ref": f"b{self.count}",
                                "role": _role(shape, paragraph),
                                "text": _text(paragraph.text),
                            }
                        )

    def _table(self, table) -> None:
        self.count += 1
        name = f"b{self.count}"
        for r, row in enumerate(table.rows, 1):
            for c, cell in enumerate(row.cells, 1):
                if cell.is_spanned or not cell.text.strip():
                    continue
                self.regions.append(
                    {
                        "ref": f"{name}.r{r}c{c}",
                        "role": f"cell r{r}c{c}",
                        "text": _text(cell.text),
                    }
                )


def _slides(presentation) -> list[list[dict]]:
    out = []
    for slide in presentation.slides:
        reading = _Slide()
        reading.shapes(slide.shapes)
        # has_notes_slide asks; notes_slide would make one
        frame = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None
        texts = [p.text for p in frame.paragraphs] if frame is not None else []
        reading.regions += [
            {"ref": f"n{i}", "role": "paragraph", "text": _text(t)}
            for i, t in enumerate((t for t in texts if t.strip()), 1)
        ]
        out.append(reading.regions)
    return out


def read(path: Path) -> dict:
    """The presentation's reading, as python-pptx reads it: each slide's blocks."""
    try:
        # python-pptx raises what it will on a file it cannot open — a zip
        # error, a missing part, a content type it refuses, lxml's parse
        # error on a cut part: the file's fault
        presentation = pptx.Presentation(str(path))
        slides = _slides(presentation)
    except (
        ValueError,
        KeyError,
        OSError,
        zipfile.BadZipFile,
        PythonPptxError,
        etree.LxmlError,
    ) as exc:
        raise Unreadable(
            f"unreadable (python-pptx: {exc.__class__.__name__}: {exc})"
        ) from exc
    return READER | {"slides": slides}


def read_through_libreoffice(path: Path) -> dict:
    """An odp's reading, as LibreOffice writes it again as pptx."""
    with tempfile.TemporaryDirectory(prefix="libreoffice-odp-") as tmp:
        written = libreoffice.convert(path.resolve(), Path(tmp), "pptx")
        version = libreoffice.version(written)
        reading = read(written)
    return reading | {
        "reader": "LibreOffice",
        "engine": "libreoffice",
        "version": version,
        "lineage": "libreoffice",
    }
