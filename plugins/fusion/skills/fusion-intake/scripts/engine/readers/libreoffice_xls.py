# /// script
# requires-python = ">=3.11"
# dependencies = ["xlrd==2.0.2"]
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
and its TRUE as `=TRUE()`. The xls itself tells a constant from a formula
(a BOOLERR record or a FORMULA one): such a formula is dropped only where
the source holds none, so none is invented and a real `=NA()` is kept
(RR15-2). A source whose records cannot be scanned drops them all.

LibreOffice writes every number with 15 significant digits, in xlsx and
ods alike (measured, review R15-8): a stored 0.30000000000000004, or 1/3,
reads apart from xlrd. Ruled: such a cell is a dispute for judgment —
no tolerance lets two readers agree on a rounded value."""

import io
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from xlrd import compdoc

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


_FORMULA, _BOUNDSHEET, _EOF, _BOF, _CODEPAGE = 0x0006, 0x0085, 0x000A, 0x0809, 0x0042


# CODEPAGE 1200 is UTF-16, 32768 the Mac's Roman, 32769 Windows-1252 (MS-XLS);
# the Mac's own pages by their number, as Python names them (RR15c-3, RR15d-3)
_PAGES = {1200: "utf-16-le", 32768: "mac_roman", 32769: "cp1252", 10000: "mac_roman",
          10006: "mac_greek", 10007: "mac_cyrillic", 10029: "mac_latin2", 10079: "mac_iceland",
          10081: "mac_turkish"}


def _codec(page: int) -> str:
    # any other is a Windows code page by number
    return _PAGES.get(page, f"cp{page}")


def sheet_name(body: bytes, biff8: bool, codec: str) -> str:
    """A BOUNDSHEET record's sheet name: BIFF8's short string (a length, a
    flags byte, then UTF-16 or its low bytes alone), or BIFF5's (a length,
    then bytes in the workbook's code page — RR15b-4)."""
    count = body[6]
    if not biff8:
        try:
            return body[7:7 + count].decode(codec)
        except (LookupError, UnicodeDecodeError):
            return body[7:7 + count].decode("cp1252", "replace")
    if len(body) < 8:
        return ""
    wide = body[7] & 1
    return body[8:8 + count * (2 if wide else 1)].decode("utf-16-le" if wide else "latin-1",
                                                         "replace")


def _records(stream: bytes, at: int) -> Iterator[tuple[int, bytes]]:
    """BIFF records from `at` to the next EOF: (id, body)."""
    while at + 4 <= len(stream):
        rid, size = struct.unpack_from("<HH", stream, at)
        yield rid, stream[at + 4:at + 4 + size]
        at += 4 + size
        if rid == _EOF:
            return


def formula_cells(path: Path) -> dict[str, frozenset[tuple[int, int]]]:
    """Each worksheet's formula cells, (row, column) from 1, by the source
    xls's own records; a sheet whose name or records cannot be read is
    left out."""
    try:
        doc = compdoc.CompDoc(path.read_bytes(), logfile=io.StringIO())
        stream = doc.get_named_stream("Workbook") or doc.get_named_stream("Book")
    except Exception:  # noqa: BLE001 — a source xlrd cannot open is the other reader's finding
        return {}
    if not stream:
        return {}
    found: dict[str, frozenset[tuple[int, int]]] = {}
    biff8, codec = True, "cp1252"
    for rid, body in _records(stream, 0):
        if rid == _BOF and len(body) >= 2:
            biff8 = struct.unpack_from("<H", body)[0] == 0x0600
        elif rid == _CODEPAGE and len(body) >= 2:
            codec = _codec(struct.unpack_from("<H", body)[0])
        if rid != _BOUNDSHEET or len(body) < 7:
            continue
        (offset,) = struct.unpack_from("<I", body)
        name = sheet_name(body, biff8, codec)
        found[name] = frozenset((r + 1, c + 1) for rid2, cell in _records(stream, offset)
                                if rid2 == _FORMULA and len(cell) >= 4
                                for r, c in [struct.unpack_from("<HH", cell)])
    return found


class _Book:
    """Our reader's view of LibreOffice's xlsx, constants unformulated."""

    def __init__(self, book, version: str, formulas: dict[str, frozenset[tuple[int, int]]]
                 ) -> None:
        self._book = book
        self._formulas = formulas
        self.names: list[str] = book.names
        self.found: dict[str, object] = {"version": version} | book.found

    def rows(self, name: str) -> Iterator[tuple[int, list[dict]]]:
        real = self._formulas.get(name, frozenset())
        for row, found in self._book.rows(name):
            yield row, [{k: v for k, v in c.items() if k != "formula"}
                        if _constant(c) and sheetml._cell_ref(c["ref"]) not in real else c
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
            yield _Book(book, version, formula_cells(path))
