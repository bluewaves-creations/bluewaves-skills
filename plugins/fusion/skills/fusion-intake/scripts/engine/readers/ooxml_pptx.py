# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""Our own PresentationML reader (ECMA-376 Part 1 §19): a pptx read from its
XML with the standard library alone, independent of python-pptx.

The slides are read in the order the presentation lists them
(`p:sldIdLst`), never by their part names; each slide is one flowing unit
(task 22.1), its blocks in the order its shape tree holds them — the order
python-pptx yields them in. A block is a paragraph of a shape's text, or a
table cell; a group is read into. A title placeholder is a heading 1, a
subtitle a heading 2, a paragraph of a body placeholder a list item at its
level unless it says it has no bullet, any other paragraph a paragraph.
Then the slide's speaker notes, the notes slide's body placeholder, one
paragraph each, located `n1`, `n2`…

A run's content is spelled as python-pptx spells it once its line break
is read as one: `a:br` is a line break, a field's text is text, a table
cell's paragraphs are joined by line breaks, empty ones too. What neither
reader reads is a chart's or a diagram's text (a graphic frame that holds
no table).

What the file cannot back is refused as `Unreadable`, naming the fault; a
fault of our own code still crashes visibly."""

import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from pathlib import Path

from readers import Unreadable
from readers.sheetml import _broken, _part, _rels, _xml

READER = {
    "reader": "own PresentationML",
    "engine": "ooxml-pptx",
    "version": "1",
    "lineage": "ooxml-pptx",
}

_P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
# the Strict flavour of ECMA-376 names the same parts under its own namespaces
_STRICT_P = "{http://purl.oclc.org/ooxml/presentationml/main}"
_STRICT_A = "{http://purl.oclc.org/ooxml/drawingml/main}"
_STRICT_R = "{http://purl.oclc.org/ooxml/officeDocument/relationships}"
_MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
_HEADINGS = {"title": "heading 1", "ctrTitle": "heading 1", "subTitle": "heading 2"}
# §19.7.10: a placeholder of no type is an object's, a body's kin
_BODIES = {"body", "obj"}


class _Names:
    """The namespaces a part is written in: Transitional or Strict."""

    def __init__(self, root: ET.Element) -> None:
        strict = root.tag.startswith(_STRICT_P)
        self.p, self.a, self.r = (
            (_STRICT_P, _STRICT_A, _STRICT_R) if strict else (_P, _A, _R)
        )


def _placeholder(shape: ET.Element, n: _Names) -> str | None:
    """The placeholder type a shape takes (`title`, `body`…); None when it is none."""
    for props in shape:
        if props.tag in (f"{n.p}nvSpPr", f"{n.p}nvGraphicFramePr", f"{n.p}nvPicPr"):
            ph = props.find(f"{n.p}nvPr/{n.p}ph")
            return None if ph is None else ph.get("type", "obj")
    return None


def _paragraph(node: ET.Element, n: _Names) -> str:
    out = []
    for child in node:
        if child.tag in (f"{n.a}r", f"{n.a}fld"):
            t = child.find(f"{n.a}t")
            out.append(t.text or "" if t is not None else "")
        elif child.tag == f"{n.a}br":
            out.append("\n")
    return "".join(out)


def _level(node: ET.Element, n: _Names) -> int:
    ppr = node.find(f"{n.a}pPr")
    raw = ppr.get("lvl", "0") if ppr is not None else "0"
    return min(int(raw), 8) + 1 if raw.isascii() and raw.isdigit() else 1


def _bulletless(node: ET.Element, n: _Names) -> bool:
    ppr = node.find(f"{n.a}pPr")
    return ppr is not None and ppr.find(f"{n.a}buNone") is not None


class _Slide:
    def __init__(self, n: _Names) -> None:
        self.n = n
        self.regions: list[dict] = []
        self.count = 0

    def _ref(self) -> str:
        self.count += 1
        return str(self.count)

    def tree(self, node: ET.Element) -> None:
        n = self.n
        for child in node:
            tag = child.tag
            if tag == f"{n.p}sp":
                self._shape(child)
            elif tag == f"{n.p}grpSp":
                self.tree(child)
            elif tag == f"{n.p}graphicFrame":
                table = child.find(f"{n.a}graphic/{n.a}graphicData/{n.a}tbl")
                if table is not None:
                    self._table(table)
            elif tag == f"{_MC}AlternateContent":
                # of alternate content, the first choice alone: its fallback
                # is the same shapes again (§M.2)
                choice = child.find(f"{_MC}Choice")
                if choice is not None:
                    self.tree(choice)

    def _shape(self, shape: ET.Element) -> None:
        n = self.n
        body = shape.find(f"{n.p}txBody")
        if body is None:
            return
        kind = _placeholder(shape, n)
        for para in body.findall(f"{n.a}p"):
            text = _paragraph(para, n)
            if not text.strip():
                continue
            if kind in _HEADINGS:
                role = _HEADINGS[kind]
            elif kind in _BODIES and not _bulletless(para, n):
                role = f"list {_level(para, n)}"
            else:
                role = "paragraph"
            self.regions.append({"ref": self._ref(), "role": role, "text": text})

    def _table(self, table: ET.Element) -> None:
        n = self.n
        name = f"t{self._ref()}"
        for r, row in enumerate(table.findall(f"{n.a}tr"), 1):
            # §21.1.3.16: every grid column has its a:tc, a merged one's
            # continuation flagged — the cell is read where its merge starts
            for c, cell in enumerate(row.findall(f"{n.a}tc"), 1):
                if cell.get("hMerge") in ("1", "true") or cell.get("vMerge") in (
                    "1",
                    "true",
                ):
                    continue
                body = cell.find(f"{n.a}txBody")
                text = (
                    "\n".join(_paragraph(p, n) for p in body.findall(f"{n.a}p"))
                    if body is not None
                    else ""
                )
                if text.strip():
                    self.regions.append(
                        {
                            "ref": f"{name}.r{r}c{c}",
                            "role": f"cell r{r}c{c}",
                            "text": text,
                        }
                    )


def _notes(root: ET.Element, n: _Names) -> list[dict]:
    """The notes slide's body placeholder, one paragraph per block."""
    tree = root.find(f"{n.p}cSld/{n.p}spTree")
    for shape in tree.iter(f"{n.p}sp") if tree is not None else ():
        if _placeholder(shape, n) == "body":
            body = shape.find(f"{n.p}txBody")
            texts = (
                [_paragraph(p, n) for p in body.findall(f"{n.a}p")]
                if body is not None
                else []
            )
            return [
                {"ref": f"n{i}", "role": "paragraph", "text": t}
                for i, t in enumerate((t for t in texts if t.strip()), 1)
            ]
    return []


def _slides(z: zipfile.ZipFile, presentation: str) -> Iterator[list[dict]]:
    root = _xml(_part(z, presentation), presentation)
    n = _Names(root)
    rels = _rels(z, presentation)
    listed = root.find(f"{n.p}sldIdLst")
    for sld in listed if listed is not None else ():
        rid = sld.get(f"{n.r}id", "")
        if rid not in rels or rels[rid][1] not in z.NameToInfo:
            raise Unreadable(
                f"unreadable (the presentation lists slide {rid!r}, which the "
                "package lacks)"
            )
        name = rels[rid][1]
        slide_root = _xml(_part(z, name), name)
        sn = _Names(slide_root)
        slide = _Slide(sn)
        tree = slide_root.find(f"{sn.p}cSld/{sn.p}spTree")
        if tree is not None:
            slide.tree(tree)
        notes = next(
            (p for t, p in _rels(z, name).values() if t.endswith("/notesSlide")), None
        )
        if notes is not None and notes in z.NameToInfo:
            notes_root = _xml(_part(z, notes), notes)
            slide.regions += _notes(notes_root, _Names(notes_root))
        yield slide.regions


def read(path: Path) -> dict:
    """The presentation's reading: each slide's blocks, in the presentation's order."""
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError, ValueError, EOFError) as exc:
        # what zipfile raises on a file that is no zip, or a cut one
        raise _broken(exc, path.name) from exc
    with z:
        office = next(
            (p for t, p in _rels(z, "").values() if t.endswith("/officeDocument")), None
        )
        if office is None or office not in z.NameToInfo:
            raise Unreadable("unreadable (no presentation in the package)")
        return READER | {"slides": list(_slides(z, office))}
