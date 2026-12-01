# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""Our own WordprocessingML reader (ECMA-376 Part 1 §17): a docx read from
its XML with the standard library alone, independent of python-docx.

The body is read in order, one region per block: a paragraph, a heading, a
list item, or a table cell, each with its locator (`ref`) and its role
(`heading 2`, `list 1`, `cell r2c3`, `paragraph`), never a box — a flowing
document has no page (ADR "A flowing document: one unit, aligned in
sequence"). What a reader shows of a paragraph is every run it holds: a
tracked insertion, a hyperlink, a smart tag, a field's result, a content
control and an equation are text; a deletion, a move away and a field's
instruction are not. A run's content is spelled as python-docx spells it
(`w:tab` is a tab, `w:br` a line break, a page break nothing), so the two
readers part on what they read, never on notation.

What the file cannot back is refused as `Unreadable`, naming the fault; a
fault of our own code still crashes visibly."""

import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Iterator
from pathlib import Path

from readers import Unreadable
from readers.sheetml import _broken, _part, _rels, _xml

READER = {
    "reader": "own WordprocessingML",
    "engine": "ooxml-docx",
    "version": "1",
    "lineage": "ooxml-docx",
}

_TRANSITIONAL = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
# the Strict flavour of ECMA-376 names the same parts under its own namespace
_STRICT = "{http://purl.oclc.org/ooxml/wordprocessingml/main}"
_MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
_MATH = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
# §17.3.1.20: level 9 is body text, never a heading
_BODY_LEVEL = 9


class _Styles:
    """Each paragraph style's heading level and list level, through its
    `basedOn` chain (§17.7.4.3): the nearest style that says, says."""

    def __init__(self, root: ET.Element | None, w: str) -> None:
        self.w = w
        self.styles: dict[str, ET.Element] = {}
        for style in root.iter(f"{w}style") if root is not None else ():
            if style.get(f"{w}type", "paragraph") == "paragraph":
                self.styles[style.get(f"{w}styleId", "")] = style

    def _chain(self, style_id: str) -> Iterator[ET.Element]:
        seen: set[str] = set()
        while style_id in self.styles and style_id not in seen:
            seen.add(style_id)
            style = self.styles[style_id]
            yield style
            based = style.find(f"{self.w}basedOn")
            style_id = based.get(f"{self.w}val", "") if based is not None else ""

    def heading(self, style_id: str) -> int | None:
        for style in self._chain(style_id):
            level = _outline(style.find(f"{self.w}pPr"), self.w)
            if level is not None:
                return level
            name = style.find(f"{self.w}name")
            words = (
                (name.get(f"{self.w}val", "") if name is not None else "")
                .lower()
                .split()
            )
            # a built-in heading by its name alone, as docx-js writes one
            if (
                len(words) == 2
                and words[0] == "heading"
                and words[1] in tuple("123456789")
            ):
                return int(words[1])
        return None

    def numbered(self, style_id: str) -> ET.Element | None:
        for style in self._chain(style_id):
            ppr = style.find(f"{self.w}pPr")
            num = ppr.find(f"{self.w}numPr") if ppr is not None else None
            if num is not None:
                return num
        return None


def _outline(ppr: ET.Element | None, w: str) -> int | None:
    """A heading's level from an outline level: 0–8 are headings 1–9."""
    lvl = ppr.find(f"{w}outlineLvl") if ppr is not None else None
    if lvl is None:
        return None
    raw = lvl.get(f"{w}val", "")
    level = int(raw) if raw.isascii() and raw.isdigit() else _BODY_LEVEL
    return None if level >= _BODY_LEVEL else level + 1


def _val(node: ET.Element | None, w: str, default: int) -> int:
    raw = node.get(f"{w}val", "") if node is not None else ""
    return int(raw) if raw.isascii() and raw.isdigit() else default


class _Document:
    def __init__(self, root: ET.Element, styles: _Styles, w: str) -> None:
        self.root, self.styles, self.w = root, styles, w
        self.regions: list[dict] = []
        self.count = 0

    def _ref(self) -> str:
        self.count += 1
        return str(self.count)

    def body(self) -> list[dict]:
        body = self.root.find(f"{self.w}body")
        if body is None:
            raise Unreadable("unreadable (no body in word/document.xml)")
        self._blocks(body)
        return self.regions

    def _blocks(self, container: ET.Element) -> None:
        w = self.w
        for child in container:
            if child.tag == f"{w}p":
                self._paragraph(child)
            elif child.tag == f"{w}tbl":
                self._table(child)
            elif child.tag == f"{w}sdt":
                content = child.find(f"{w}sdtContent")
                if content is not None:
                    self._blocks(content)
            elif child.tag in (f"{w}customXml", f"{w}ins", f"{w}moveTo"):
                # a wrapper around blocks: what it holds is the body's
                self._blocks(child)

    def _paragraph(self, node: ET.Element) -> None:
        boxes: list[ET.Element] = []
        text = "".join(self._inline(node, boxes))
        if text.strip():
            self.regions.append(
                {"ref": self._ref(), "role": self._role(node), "text": text}
            )
        # a text box is read after the paragraph that anchors it, once
        for box in boxes:
            self._blocks(box)

    def _role(self, node: ET.Element) -> str:
        w = self.w
        ppr = node.find(f"{w}pPr")
        style = ppr.find(f"{w}pStyle") if ppr is not None else None
        style_id = style.get(f"{w}val", "") if style is not None else ""
        level = _outline(ppr, w)
        if level is None:
            level = self.styles.heading(style_id)
        if level is not None:
            return f"heading {level}"
        num = ppr.find(f"{w}numPr") if ppr is not None else None
        if num is None:
            num = self.styles.numbered(style_id)
        # §17.9.18: numId 0 takes the numbering away
        if num is not None and _val(num.find(f"{w}numId"), w, 0) != 0:
            return f"list {min(_val(num.find(f'{w}ilvl'), w, 0), 8) + 1}"
        return "paragraph"

    def _inline(self, node: ET.Element, boxes: list[ET.Element]) -> Iterator[str]:
        w = self.w
        for child in node:
            tag = child.tag
            if tag == f"{w}r":
                yield from self._run(child, boxes)
            elif tag in (f"{w}del", f"{w}moveFrom", f"{w}pPr"):
                # deleted, or moved away: no longer the document's text
                continue
            elif tag == f"{w}sdt":
                content = child.find(f"{w}sdtContent")
                if content is not None:
                    yield from self._inline(content, boxes)
            elif tag == f"{_MATH}t":
                yield child.text or ""
            elif tag.startswith(_MATH) or tag in (
                f"{w}hyperlink",
                f"{w}smartTag",
                f"{w}fldSimple",
                f"{w}ins",
                f"{w}moveTo",
                f"{w}customXml",
                f"{w}dir",
                f"{w}bdo",
            ):
                yield from self._inline(child, boxes)

    def _run(self, run: ET.Element, boxes: list[ET.Element]) -> Iterator[str]:
        w = self.w
        for child in run:
            tag = child.tag
            if tag == f"{w}t":
                yield child.text or ""
            elif tag in (f"{w}tab", f"{w}ptab"):
                yield "\t"
            elif tag == f"{w}br":
                # a page or column break moves the text, it adds none
                yield (
                    "\n"
                    if child.get(f"{w}type", "textWrapping") == "textWrapping"
                    else ""
                )
            elif tag == f"{w}cr":
                yield "\n"
            elif tag == f"{w}noBreakHyphen":
                yield "-"
            elif tag in (f"{w}drawing", f"{w}pict", f"{_MC}AlternateContent"):
                boxes += _text_boxes(child, w)

    def _table(self, node: ET.Element) -> None:
        w = self.w
        table = f"t{self._ref()}"
        for r, row in enumerate(_rows(node, w), 1):
            trpr = row.find(f"{w}trPr")
            col = 1 + _val(
                trpr.find(f"{w}gridBefore") if trpr is not None else None, w, 0
            )
            for cell in _cells(row, w):
                tcpr = cell.find(f"{w}tcPr")
                span = max(
                    1,
                    _val(tcpr.find(f"{w}gridSpan") if tcpr is not None else None, w, 1),
                )
                merge = tcpr.find(f"{w}vMerge") if tcpr is not None else None
                # a continued vertical merge holds nothing of its own: the cell above shows
                if merge is None or merge.get(f"{w}val") == "restart":
                    text = self._cell_text(cell)
                    if text.strip():
                        self.regions.append(
                            {
                                "ref": f"{table}.r{r}c{col}",
                                "role": f"cell r{r}c{col}",
                                "text": text,
                            }
                        )
                col += span

    def _cell_text(self, cell: ET.Element) -> str:
        """A cell's paragraphs, one per line, and a table inside it cell by
        cell: a table has no place in another's grid, so it reads into it."""
        inner = _Document(cell, self.styles, self.w)
        inner._blocks(cell)
        return "\n".join(r["text"] for r in inner.regions)


def _rows(table: ET.Element, w: str) -> Iterator[ET.Element]:
    for child in table:
        if child.tag == f"{w}tr":
            yield child
        elif child.tag in (f"{w}sdt", f"{w}customXml"):
            content = child.find(f"{w}sdtContent") if child.tag == f"{w}sdt" else child
            if content is not None:
                yield from _rows(content, w)


def _cells(row: ET.Element, w: str) -> Iterator[ET.Element]:
    for child in row:
        if child.tag == f"{w}tc":
            yield child
        elif child.tag in (f"{w}sdt", f"{w}customXml"):
            content = child.find(f"{w}sdtContent") if child.tag == f"{w}sdt" else child
            if content is not None:
                yield from _cells(content, w)


def _text_boxes(node: ET.Element, w: str) -> list[ET.Element]:
    """The outermost text boxes in a drawing: of alternate content, the
    first choice alone — its fallback is the same box again (§M.2)."""
    if node.tag == f"{_MC}AlternateContent":
        choice = node.find(f"{_MC}Choice")
        return _text_boxes(choice, w) if choice is not None else []
    found = []
    for child in node:
        if child.tag == f"{w}txbxContent":
            found.append(child)
        else:
            found += _text_boxes(child, w)
    return found


def read(path: Path) -> dict:
    """The document's reading: every block of its body, in order."""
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
            raise Unreadable("unreadable (no document in the package)")
        root = _xml(_part(z, office), office)
        w = _STRICT if root.tag.startswith(_STRICT) else _TRANSITIONAL
        by_type = {t.rsplit("/", 1)[-1]: p for t, p in _rels(z, office).values()}
        styles = by_type.get("styles")
        styled = (
            _xml(_part(z, styles), styles)
            if styles is not None and styles in z.NameToInfo
            else None
        )
        return READER | {"regions": _Document(root, _Styles(styled, w), w).body()}
