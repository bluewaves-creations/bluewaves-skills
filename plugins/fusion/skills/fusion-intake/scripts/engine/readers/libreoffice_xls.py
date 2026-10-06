# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""LibreOffice as the second reader of a legacy Excel workbook (`.xls`):
its own BIFF filter parses the file and writes it again as xlsx, which our
SpreadsheetML reader then reads (C89, twin C76). Its lineage is
LibreOffice's — the parse that can go wrong is its — so it stands beside
xlrd as an independent reading, and its formulas are the only ones read.

LibreOffice runs headless, in a profile of its own, so a LibreOffice the
person has open is never touched. Where it is not installed it abstains,
and the workbook lands single reader (C62).

Calc has no error or boolean constant: it writes an xls's error cell back
as a bare error formula (`=#REF!` whatever the error, `=NA()` for `#N/A`),
and its TRUE as `=TRUE()`. Such a formula on its own constant is dropped,
so none is invented; a formula that truly became `=#REF!` keeps its value
and loses only that text."""

import re
import shutil
import subprocess
import tempfile
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from readers import Unreadable, sheetml

READER = {"reader": "LibreOffice", "engine": "libreoffice", "version": "unknown",
          "lineage": "libreoffice"}

_TIMEOUT = 300


def _soffice() -> str:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if exe is None:
        raise Unreadable("unreadable (LibreOffice is not installed: no soffice on PATH)")
    return exe


def _version(xlsx: Path) -> str:
    """The version LibreOffice signs its xlsx with (`docProps/app.xml`,
    `LibreOffice/26.8.0.3$…`): no second launch to ask it."""
    try:
        with zipfile.ZipFile(xlsx) as z:
            app = z.read("docProps/app.xml").decode("utf-8", "replace")
    except (KeyError, zipfile.BadZipFile, OSError):
        return "unknown"
    m = re.search(r"<Application>LibreOffice/([0-9][0-9.]*)", app)
    return m[1] if m else "unknown"


def convert(path: Path, out: Path) -> Path:
    """`path` written again as xlsx by LibreOffice, under `out`."""
    exe = _soffice()
    profile = out / "profile"
    try:
        run = subprocess.run([exe, f"-env:UserInstallation={profile.as_uri()}", "--headless",
                              "--convert-to", "xlsx", "--outdir", str(out), str(path)],
                             capture_output=True, text=True, timeout=_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise Unreadable(f"unreadable (LibreOffice took over {_TIMEOUT} s)") from exc
    xlsx = out / f"{path.stem}.xlsx"
    if run.returncode != 0 or not xlsx.is_file():
        why = (run.stderr.strip().splitlines() or ["no xlsx written"])[-1]
        raise Unreadable(f"unreadable (LibreOffice could not convert it: {why})")
    return xlsx


# what Calc writes for an error constant, whatever the error: `=#REF!`
# over a `#DIV/0!` too (measured, review R15-2), and `=NA()` for `#N/A`
_ERROR_FORMULAS = frozenset(["=#NULL!", "=#DIV/0!", "=#VALUE!", "=#REF!", "=#NAME?", "=#NUM!",
                             "=#N/A", "=NA()"])


def _constant(cell: dict) -> bool:
    """A formula LibreOffice wrote for a constant: a bare error on an error
    cell, or the boolean the cell holds, and nothing else."""
    formula = cell.get("formula")
    return (cell["type"] == "e" and formula in _ERROR_FORMULAS
            or cell["type"] == "b" and formula == f"={cell['text']}()")


class _Book:
    """Our reader's view of LibreOffice's xlsx, constants unformulated."""

    def __init__(self, book, version: str) -> None:
        self._book = book
        self.names: list[str] = book.names
        self.found: dict[str, object] = {"version": version}

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        for row, found in self._book.rows(name):
            yield row, [{k: v for k, v in c.items() if k != "formula"} if _constant(c) else c
                        for c in found]

    def shape(self, name: str):
        return self._book.shape(name)


@contextmanager
def open_book(path: Path) -> Iterator[_Book]:
    """The workbook as LibreOffice wrote it again, read by our reader."""
    with tempfile.TemporaryDirectory(prefix="libreoffice-xls-") as tmp:
        xlsx = convert(path.resolve(), Path(tmp))
        version = _version(xlsx)
        with sheetml.open_book(xlsx) as book:
            yield _Book(book, version)
