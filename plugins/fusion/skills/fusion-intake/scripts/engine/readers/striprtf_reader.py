# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "striprtf==0.0.33"]
# ///
"""striprtf as an rtf's first reader (ADR 2026-10-04, readers per family):
the text striprtf reads, decoded by the file's own code page (`\\ansicpg`),
laid out as blocks in reading order — a paragraph per line, a table cell
per field of a table row.

striprtf ends each table cell with `|` and each row with a line break, so
a line ending on `|` is a row: its fields are its cells, numbered on the
row as they come (striprtf keeps no span). A literal `|` closing a
paragraph would read as a row: the blocks it makes still hold the same
words and numbers, and those are what count, never the cut. A list's
bullet stays in its item's text, as striprtf prints it. Roles are never
compared; pandoc's are rendered when it read the file."""

import re
from pathlib import Path

from striprtf.striprtf import rtf_to_text

from readers import Unreadable

READER = {
    "reader": "striprtf",
    "engine": "striprtf",
    "version": "0.0.33",
    "lineage": "striprtf",
}


# a control word and its delimiting space; a control symbol; a group; a char
_TOKEN = re.compile(
    r"\\([a-zA-Z]+)(-?[0-9]+)? ?|\\'[0-9a-fA-F]{2}|\\.|[{}]|[^\\{}]+", re.S
)


def without_deletions(rtf: str) -> str:
    """The RTF with the text of its tracked deletions taken out (`\\deleted`,
    a revision mark): striprtf would read it as the document's (R21-6). A
    deletion holds through its group, until `\\deleted0`, or until `\\plain`
    resets every character property (R21b-4); control words in it stay, so a
    deleted paragraph's mark still ends a paragraph. `\\binN`'s N bytes are
    data, never groups or text."""
    out, stack, deleted, at = [], [], False, 0
    while (m := _TOKEN.match(rtf, at)) is not None:
        token, word = m[0], m[1]
        at = m.end()
        if word == "bin" and m[2] is not None and int(m[2]) > 0:
            # its bytes are skipped whole, kept outside a deletion
            data = rtf[at : at + int(m[2])]
            if len(data) < int(m[2]):
                # a cut file would read as a whole one (R21c-4)
                raise ValueError(f"\\bin{m[2]} runs past the file's end")
            at += len(data)
            if not deleted:
                out.append(token + data)
            continue
        if token == "{":
            stack.append(deleted)
        elif token == "}":
            deleted = stack.pop() if stack else False
        elif word == "deleted":
            deleted = m[2] != "0"
        elif word == "plain":
            deleted = False
        # a character, a hex char, an escaped brace, a Unicode char: its text;
        # `\\` before a line break is a paragraph's mark, as `\\par` is
        elif deleted and (
            word is None and token not in ("\\*", "\\\n", "\\\r") or word == "u"
        ):
            continue
        out.append(token)
    return "".join(out)


def _regions(text: str) -> list[dict]:
    regions: list[dict] = []
    table, row = 0, 0
    for n, line in enumerate(text.splitlines(), 1):
        if line.endswith("|"):
            if row == 0:
                table = n
            row += 1
            for c, cell in enumerate(line[:-1].split("|"), 1):
                if cell.strip():
                    regions.append(
                        {
                            "ref": f"t{table}.r{row}c{c}",
                            "role": f"cell r{row}c{c}",
                            "text": cell,
                        }
                    )
            continue
        row = 0
        if line.strip():
            regions.append({"ref": str(n), "role": "paragraph", "text": line})
    return regions


def read(path: Path) -> dict:
    """The document's reading, as striprtf reads it."""
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise Unreadable(f"unreadable ({exc.__class__.__name__}: {exc})") from exc
    if not raw.lstrip().startswith(b"{\\rtf"):
        raise Unreadable("unreadable (no RTF header)")
    try:
        # RTF is 7-bit: what lies past ASCII is spelled `\'hh`, decoded by the code page
        text = rtf_to_text(without_deletions(raw.decode("latin-1")), errors="strict")
    except (UnicodeDecodeError, ValueError, IndexError) as exc:
        raise Unreadable(
            f"unreadable (striprtf: {exc.__class__.__name__}: {exc})"
        ) from exc
    return READER | {"regions": _regions(text)}
