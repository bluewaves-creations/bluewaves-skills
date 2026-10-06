# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""A sheet's content digest (C100, twin C101; `shaping verify` computes it
alike, in shaping/verify/content.py): sha256 over its verified cells —
row, column, type, value, formula, status — and the structure verified with
them. It is taken over what was verified, never over a file's bytes, so a
dataset rewritten by another DuckDB, or a sheet moved between knowledge and
dataset (C93), keeps it. Pure functions, stdlib only.

The canonical form, version 1, is one compact JSON array per line:

    ["shaping.content/1"]
    then, block by block, in the record's order:
    ["block", [first, last] | null, <sha256 of its undisputed cells' lines>]
    ["cell", row, "B", type, text, formula, status]   each disputed cell
    ["structure", {part: [runs]}]                       what it verified
    ["structure dispute", [[reader, reading], …]]       each still open

A cell line is `["cell", row, letter, type, text, formula, status]`, cells
by row then column. An undisputed cell is confirmed, or `single reader`;
a disputed one is `judged by human` or `judged by model` with the value its
verdict picked, or `unresolved` with no value. Undisputed cells are hashed
apart because the notary cuts each block to its disputes as it loads,
before any verdict is known. Both sides are held to one vector
(tests/fixtures_content)."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable

VERSION = "shaping.content/1"

# (row, column, type, text, formula, status)
Cell = tuple[int, int, str | None, str, str | None, str]


def letters(n: int) -> str:
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out


def line(item: list) -> str:
    return json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n"


def cell_line(row: int, col: int, kind: str | None, text: str, formula: str | None,
              status: str) -> str:
    return line(["cell", row, letters(col), kind, text, formula, status])


def part(cells: Iterable[Cell]) -> str:
    """sha256 of a block's undisputed cells, by row then column."""
    digest = hashlib.sha256()
    for row, col, kind, text, formula, status in sorted(cells, key=lambda c: (c[0], c[1])):
        digest.update(cell_line(row, col, kind, text, formula, status).encode("utf-8"))
    return digest.hexdigest()


class Sheet:
    """A sheet's digest, fed block by block in the record's order."""

    def __init__(self) -> None:
        self._digest = hashlib.sha256(line([VERSION]).encode("utf-8"))

    def block(self, rows: tuple[int, int] | None, undisputed: str, disputed: Iterable[Cell],
              structure: dict[str, list[str]], disputes: Iterable[dict[str, str]]) -> None:
        lines = [line(["block", list(rows) if rows else None, undisputed])]
        lines += [cell_line(*c) for c in sorted(disputed, key=lambda c: (c[0], c[1]))]
        lines.append(line(["structure", {k: structure[k] for k in sorted(structure)}]))
        lines += [line(["structure dispute", sorted([r, t] for r, t in d.items())])
                  for d in disputes]
        for text in lines:
            self._digest.update(text.encode("utf-8"))

    def hexdigest(self) -> str:
        return self._digest.hexdigest()
