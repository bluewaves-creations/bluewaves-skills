# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""pandoc as the second reader of an odt or an rtf (ADR 2026-10-04,
readers per family): the file read by pandoc into its own document tree
(`pandoc -t json`, the pandoc-types AST), laid out as our readers lay a
document out — one region per paragraph, heading, list item or table cell,
in reading order, each with its locator and its role.

pandoc is a binary on PATH, never bundled: where it is absent, the file is
read by one reader alone. What it drops is its own reading: a note is not
read (as ours reads none yet), an image's description neither, and an
element it does not know (LibreOffice's content control) is lost by it and
disputed beside our reading, never smoothed over."""

import json
import re
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path

from readers import Unreadable

LINEAGE = "pandoc"
# the formats pandoc reads for us, by suffix
FORMATS = {".odt": "odt", ".rtf": "rtf"}
_DEEPEST = 9
# pandoc reads RTF's `\\deleted` as struck text, which a strike is too
_DELETED = re.compile(rb"\\deleted(?![a-z0-9])")
# pandoc 3.12 reads a code page it lacks as cp1252, warning only (R21-5)
_CODE_PAGE = re.compile(r"Unsupported code page (\d+)")
# a pandoc that hangs must not hang the night's run with it
_TIMEOUT = 3600
_QUOTES = {"SingleQuote": ("‘", "’"), "DoubleQuote": ("“", "”")}


def available() -> bool:
    return shutil.which("pandoc") is not None


def _version() -> str:
    run = subprocess.run(
        ["pandoc", "--version"], capture_output=True, text=True, encoding="utf-8"
    )
    words = run.stdout.split()
    return words[1] if len(words) > 1 and words[0] == "pandoc" else "unknown"


def _inlines(items: list) -> Iterator[str]:
    for item in items:
        kind, c = item["t"], item.get("c")
        if kind == "Str":
            yield c
        elif kind in ("Space", "SoftBreak"):
            yield " "
        elif kind == "LineBreak":
            yield "\n"
        elif kind in (
            "Emph",
            "Strong",
            "Underline",
            "Strikeout",
            "Superscript",
            "Subscript",
            "SmallCaps",
        ):
            yield from _inlines(c)
        elif kind in ("Span", "Cite"):
            yield from _inlines(c[1])
        elif kind == "Link":
            yield from _inlines(c[1])
        elif kind == "Quoted":
            opening, closing = _QUOTES.get(c[0]["t"], ('"', '"'))
            yield opening + "".join(_inlines(c[1])) + closing
        elif kind in ("Code", "Math"):
            yield c[1]
        # a Note, an Image and a RawInline are no text of the paragraph


def _text(blocks: list) -> str:
    """Blocks inside a table cell, one per line."""
    return "\n".join(r["text"] for r in _Blocks(blocks).regions)


class _Blocks:
    def __init__(self, block_list: list | None = None) -> None:
        self.regions: list[dict] = []
        self.count = 0
        if block_list is not None:
            self.walk(block_list)

    def _add(self, role: str, text: str) -> None:
        self.count += 1
        if text.strip():
            self.regions.append({"ref": f"b{self.count}", "role": role, "text": text})

    def walk(self, blocks: list, depth: int = 0) -> None:
        for block in blocks:
            kind, c = block["t"], block.get("c")
            if kind in ("Para", "Plain"):
                self._add(
                    f"list {min(depth, _DEEPEST)}" if depth else "paragraph",
                    "".join(_inlines(c)),
                )
            elif kind == "Header":
                self._add(f"heading {min(c[0], _DEEPEST)}", "".join(_inlines(c[2])))
            elif kind in ("BulletList", "OrderedList"):
                for item in c if kind == "BulletList" else c[1]:
                    self.walk(item, depth + 1)
            elif kind in ("BlockQuote",):
                self.walk(c, depth)
            elif kind == "Div":
                self.walk(c[-1], depth)
            elif kind == "Figure":
                # its caption, then its body, as a Table's (R21-11)
                self.walk(c[1][1], depth)
                self.walk(c[2], depth)
            elif kind == "LineBlock":
                self._add("paragraph", "\n".join("".join(_inlines(line)) for line in c))
            elif kind == "CodeBlock":
                self._add("paragraph", c[1])
            elif kind == "DefinitionList":
                for term, definitions in c:
                    self._add("paragraph", "".join(_inlines(term)))
                    for definition in definitions:
                        self.walk(definition, depth)
            elif kind == "Table":
                self._table(c)

    def _table(self, c: list) -> None:
        _, caption, _, head, bodies, foot = c
        self.walk(caption[1])
        self.count += 1
        table = f"t{self.count}"
        rows = [*head[1]]
        for body in bodies:
            rows += [*body[2], *body[3]]
        rows += foot[1]
        # a cell spanning rows takes its columns in the rows below it
        taken: dict[tuple[int, int], bool] = {}
        for r, row in enumerate(rows, 1):
            col = 1
            for cell in row[1]:
                _, _, rowspan, colspan, blocks = cell
                while taken.get((r, col)):
                    col += 1
                text = _text(blocks)
                if text.strip():
                    self.regions.append(
                        {
                            "ref": f"{table}.r{r}c{col}",
                            "role": f"cell r{r}c{col}",
                            "text": text,
                        }
                    )
                for dr in range(rowspan):
                    for dc in range(colspan):
                        taken[(r + dr, col + dc)] = True
                col += colspan


def read(path: Path) -> dict:
    """The document's reading, as pandoc reads it."""
    fmt = FORMATS.get(path.suffix.lower())
    if fmt is None:
        raise ValueError(f"{path.name}: pandoc reads no {path.suffix} for us")
    if fmt == "rtf" and _DELETED.search(path.read_bytes()):
        raise Unreadable("unreadable (pandoc reads a tracked deletion as struck text)")
    try:
        # an absolute path: one starting with `-` would read as an option (R21-14)
        run = subprocess.run(
            ["pandoc", "--from", fmt, "--to", "json", str(path.resolve())],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=_TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        raise Unreadable(f"too large to read (pandoc ran past {_TIMEOUT} s)") from exc
    if m := _CODE_PAGE.search(run.stderr):
        raise Unreadable(
            f"unreadable (pandoc: unsupported code page {m[1]}, read as another)"
        )
    if run.returncode != 0:
        why = (run.stderr.strip().splitlines() or [f"exit {run.returncode}"])[-1]
        raise Unreadable(f"unreadable (pandoc: {why})")
    try:
        tree = json.loads(run.stdout)
    except json.JSONDecodeError as exc:
        raise Unreadable(f"unreadable (pandoc wrote no document tree: {exc})") from exc
    return {
        "reader": "pandoc",
        "engine": "pandoc",
        "version": _version(),
        "lineage": LINEAGE,
        "regions": _Blocks(tree["blocks"]).regions,
    }
