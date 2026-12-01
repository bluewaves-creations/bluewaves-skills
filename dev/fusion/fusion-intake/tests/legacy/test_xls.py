# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Legacy Excel workbooks (`.xls`) as sources (C89, twin C76): each sheet is
read by xlrd and by LibreOffice, which writes the file again as xlsx for our
SpreadsheetML reader — two independent parses of the binary records. xlrd
reads no formula, and says so.

The workbooks here are written with xlwt, a writer neither reader shares."""

import datetime as dt
import shutil
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-intake"
    / "scripts"
    / "engine"
)
sys.path.insert(0, str(SCRIPTS_DIR))

import read  # noqa: E402
import readers  # noqa: E402
from readers import Unreadable, libreoffice_xls, xlrd_reader  # noqa: E402
from readers.cells import written  # noqa: E402

xlwt = pytest.importorskip("xlwt")


def budget(path: Path) -> Path:
    """C76's cells, as xls stores them; a sheet hiding a row and a column and
    merging B4:C5; a hidden sheet."""
    wb = xlwt.Workbook(encoding="utf-8")
    ws = wb.add_sheet("Budget")
    for c, h in enumerate(
        ["Taux", "Horodatage", "Lien", "Actif", "Ville", "Heure", "Durée"]
    ):
        ws.write(0, c, h)
    ws.write(1, 0, 0.123456789)
    ws.write(
        1,
        1,
        dt.datetime(2025, 3, 1, 14, 30),
        xlwt.easyxf(num_format_str="yyyy-mm-dd hh:mm"),
    )
    ws.row(1).set_cell_error(2, "#REF!")
    ws.write(1, 3, True)
    ws.write(1, 4, "Métropole")
    ws.write(1, 5, 0.5, xlwt.easyxf(num_format_str="hh:mm"))
    ws.write(1, 6, 1.5, xlwt.easyxf(num_format_str="[h]:mm"))
    notes = wb.add_sheet("Notes")
    notes.write(0, 0, "caché")
    notes.row(0).hidden = True
    notes.write(1, 0, "visible")
    notes.col(3).hidden = True
    notes.write_merge(3, 4, 1, 2, "fusionné")
    archive = wb.add_sheet("Archive")
    archive.write(0, 0, "Ancien")
    archive.visibility = 1
    wb.save(str(path))
    return path


def cells(reader, path: Path) -> dict[str, dict[str, tuple]]:
    with reader.open_book(path) as book:
        return {
            name: {
                c["ref"]: (c["type"], c["text"], c.get("formula"))
                for _, row in book.rows(name)
                for c in row
            }
            for name in book.names
        }


def shapes(reader, path: Path) -> dict[str, dict]:
    with reader.open_book(path) as book:
        return {name: written(book.shape(name)) for name in book.names}


EXPECTED = {
    "Budget": {
        "A1": ("s", "Taux", None),
        "B1": ("s", "Horodatage", None),
        "C1": ("s", "Lien", None),
        "D1": ("s", "Actif", None),
        "E1": ("s", "Ville", None),
        "F1": ("s", "Heure", None),
        "G1": ("s", "Durée", None),
        "A2": ("n", "0.123456789", None),
        "B2": ("d", "2025-03-01 14:30", None),
        "C2": ("e", "#REF!", None),
        "D2": ("b", "TRUE", None),
        "E2": ("s", "Métropole", None),
        "F2": ("d", "12:00", None),
        "G2": ("d", "36:00:00", None),
    },
    "Notes": {
        "A1": ("s", "caché", None),
        "A2": ("s", "visible", None),
        "B4": ("s", "fusionné", None),
    },
    "Archive": {"A1": ("s", "Ancien", None)},
}
SHAPES = {
    "Budget": {},
    "Notes": {"hidden_rows": ["1"], "hidden_columns": ["D"], "merged": ["B4:C5"]},
    "Archive": {"state": "hidden"},
}


def test_an_xls_is_a_workbook():
    assert readers.family(Path("a.XLS")) is readers.SHEETS
    assert read.sheet_readers(Path("a.xls")) == [xlrd_reader, libreoffice_xls]


def test_xlrd_reads_every_cell_as_stored(tmp_path):
    assert cells(xlrd_reader, budget(tmp_path / "budget.xls")) == EXPECTED


def test_xlrd_reads_what_each_sheet_hides_and_merges(tmp_path):
    assert shapes(xlrd_reader, budget(tmp_path / "budget.xls")) == SHAPES


def test_xlrd_says_it_reads_no_formula():
    assert xlrd_reader.READER["abstains"] == ["formula"]


def test_a_broken_xls_is_unreadable(tmp_path):
    path = tmp_path / "x.xls"
    path.write_bytes(b"\xd0\xcf\x11\xe0 not a compound file")
    with pytest.raises(Unreadable, match="unreadable"):
        xlrd_reader.open_book(path).__enter__()


@pytest.mark.soffice
def test_libreoffice_reads_the_same_cells_and_shapes(tmp_path):
    path = budget(tmp_path / "budget.xls")
    assert cells(libreoffice_xls, path) == EXPECTED
    assert shapes(libreoffice_xls, path) == SHAPES


@pytest.mark.soffice
def test_libreoffice_names_its_version(tmp_path):
    with libreoffice_xls.open_book(budget(tmp_path / "budget.xls")) as book:
        assert book.found["version"][0].isdigit()


def test_a_constant_libreoffice_wrote_as_a_formula_is_no_formula():
    for cell in (
        {"ref": "C2", "type": "e", "text": "#REF!", "formula": "=#REF!"},
        {"ref": "D2", "type": "b", "text": "TRUE", "formula": "=TRUE()"},
    ):
        assert libreoffice_xls._constant(cell)
    for cell in (
        {"ref": "C2", "type": "e", "text": "#DIV/0!", "formula": "=1/0"},
        {"ref": "D2", "type": "b", "text": "TRUE", "formula": "=A1>0"},
        {"ref": "E2", "type": "n", "text": "1", "formula": "=1"},
    ):
        assert not libreoffice_xls._constant(cell)


@pytest.mark.soffice
def test_a_formula_is_libreoffices_alone(tmp_path):
    # an xls with a formula and its cached result, as LibreOffice writes one
    wb = xlwt.Workbook()
    ws = wb.add_sheet("S")
    ws.write(0, 0, 21)
    ws.write(0, 1, xlwt.Formula("A1*2"))
    src = tmp_path / "f.xls"
    wb.save(str(src))
    out = tmp_path / "out"
    out.mkdir()
    xlsx = libreoffice_xls.convert(src, out)
    # LibreOffice recalculates xlwt's formula and stores 42 in the xls it writes
    import subprocess

    exe = shutil.which("soffice")
    subprocess.run(
        [
            exe,
            f"-env:UserInstallation={(out / 'p').as_uri()}",
            "--headless",
            "--convert-to",
            "xls",
            "--outdir",
            str(out / "xls"),
            str(xlsx),
        ],
        check=True,
        capture_output=True,
    )
    path = out / "xls" / "f.xls"
    theirs = cells(libreoffice_xls, path)["S"]
    ours = cells(xlrd_reader, path)["S"]
    assert theirs["B1"] == ("n", "42", "=A1*2")
    assert ours["B1"] == ("n", "42", None)


def test_without_libreoffice_an_xls_lands_single_reader(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    path = budget(tmp_path / "budget.xls")
    out = tmp_path / "budget.readings.jsonl"
    assert read.main(["--input", str(path), "--out", str(out)]) == 0
    units = read.load_record(out)["units"]
    assert {r["reader"] for u in units for r in u["readings"]} == {"xlrd"}
    err = capsys.readouterr().err
    assert "LibreOffice abstains: unreadable (LibreOffice is not installed" in err


@pytest.mark.soffice
def test_read_py_reads_an_xls_twice(tmp_path):
    path = budget(tmp_path / "budget.xls")
    out = tmp_path / "budget.readings.jsonl"
    assert read.main(["--input", str(path), "--out", str(out)]) == 0
    units = read.load_record(out)["units"]
    assert [u["name"] for u in units] == ["Budget", "Notes", "Archive"]
    for unit in units:
        xl, lo = unit["readings"]
        assert (xl["reader"], lo["reader"]) == ("xlrd", "LibreOffice")
        assert xl["abstains"] == ["formula"] and "abstains" not in lo
        assert xl["regions"] == lo["regions"]


ERRORS = ["#NULL!", "#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#N/A"]


@pytest.mark.soffice
def test_no_error_or_boolean_constant_comes_back_as_a_formula(tmp_path):
    """R15-2: Calc writes every error constant back as a formula, `=#REF!`
    or `=NA()` whatever the error, and booleans as `=TRUE()`/`=FALSE()`."""
    wb = xlwt.Workbook()
    ws = wb.add_sheet("S")
    # by BIFF code: xlwt spells #N/A its own way
    for c, code in enumerate([0, 7, 15, 23, 29, 36, 42]):
        ws.row(0).set_cell_error(c, code)
    ws.write(1, 0, True)
    ws.write(1, 1, False)
    path = tmp_path / "errors.xls"
    wb.save(str(path))
    got = cells(libreoffice_xls, path)["S"]
    assert got == cells(xlrd_reader, path)["S"]
    assert [got[f"{chr(65 + c)}1"] for c in range(7)] == [
        ("e", e, None) for e in ERRORS
    ]
    assert (got["A2"], got["B2"]) == (("b", "TRUE", None), ("b", "FALSE", None))


def _dated(path: Path, date1904: bool) -> Path:
    wb = xlwt.Workbook()
    wb.dates_1904 = date1904
    ws = wb.add_sheet("S")
    ymd = xlwt.easyxf(num_format_str="yyyy-mm-dd")
    ws.write(0, 0, 0.5, xlwt.easyxf(num_format_str="mm:ss"))
    ws.write(0, 1, 0.5, xlwt.easyxf(num_format_str="hh:mm"))
    ws.write(0, 2, 0.5, xlwt.easyxf(num_format_str="yyyy-mm-dd hh:mm"))
    ws.write(1, 0, 59, ymd)
    ws.write(1, 1, 60, ymd)
    ws.write(1, 2, 61, ymd)
    ws.write(1, 3, -1, ymd)
    wb.save(str(path))
    return path


def test_a_1904_time_of_day_is_a_time(tmp_path):
    """R15-7: in the 1904 system serial 0 is a day, 1904-01-01 — a format
    printing no day shows only the time."""
    got = cells(xlrd_reader, _dated(tmp_path / "mac.xls", True))["S"]
    assert (got["A1"], got["B1"]) == (("d", "12:00", None), ("d", "12:00", None))
    assert got["C1"] == ("d", "1904-01-01 12:00", None)


def test_a_serial_no_calendar_holds_stays_its_number(tmp_path):
    """R15-10: serial 60 is Lotus's 1900-02-29, a day that never was, and a
    negative serial no day at all: each stays the number it is."""
    got = cells(xlrd_reader, _dated(tmp_path / "pc.xls", False))["S"]
    assert [got[r] for r in ("A2", "B2", "C2", "D2")] == [
        ("d", "1900-02-28", None),
        ("n", "60", None),
        ("d", "1900-03-01", None),
        ("n", "-1", None),
    ]


@pytest.mark.soffice
@pytest.mark.parametrize("date1904", [False, True], ids=["1900", "1904"])
def test_libreoffice_and_xlrd_read_dates_alike(tmp_path, date1904):
    path = _dated(tmp_path / "d.xls", date1904)
    assert cells(libreoffice_xls, path) == cells(xlrd_reader, path)


def test_the_source_records_tell_a_formula_from_a_constant(tmp_path):
    """RR15-2: a FORMULA record is a formula, a BOOLERR one a constant."""
    wb = xlwt.Workbook(encoding="utf-8")
    ws = wb.add_sheet("Données")
    ws.write(0, 0, 21)
    ws.write(0, 1, xlwt.Formula("A1*2"))
    ws.row(1).set_cell_error(0, 42)
    wb.add_sheet("Vide")
    path = tmp_path / "f.xls"
    wb.save(str(path))
    assert libreoffice_xls.formula_cells(path) == {
        "Données": frozenset({(1, 2)}),
        "Vide": frozenset(),
    }


def test_records_that_cannot_be_read_name_no_formula(tmp_path):
    path = tmp_path / "x.xls"
    path.write_bytes(b"not a compound file")
    assert libreoffice_xls.formula_cells(path) == {}


@pytest.mark.soffice
def test_a_real_error_formula_is_kept(tmp_path):
    """RR15-2: `=NA()` is a formula a chart's gaps are made with — only
    where the source holds a constant is Calc's formula dropped."""
    import subprocess

    import openpyxl

    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "S"
    sheet["A1"] = "=NA()"
    xlsx = tmp_path / "f.xlsx"
    book.save(xlsx)
    out = tmp_path / "xls"
    subprocess.run(
        [
            shutil.which("soffice"),
            f"-env:UserInstallation={(tmp_path / 'p').as_uri()}",
            "--headless",
            "--convert-to",
            "xls",
            "--outdir",
            str(out),
            str(xlsx),
        ],
        check=True,
        capture_output=True,
    )
    got = cells(libreoffice_xls, out / "f.xls")["S"]
    assert got["A1"] == ("e", "#N/A", "=NA()")


@pytest.mark.parametrize(
    ("code", "shown"),
    [
        ("mmm", "1904-01-01 12:00"),
        ("mm", "1904-01-01 12:00"),
        ("mmmm yy", "1904-01-01 12:00"),
        ("h:mm AM/PM", "12:00"),
        ("h:mm A/P", "12:00"),
        ("mm:ss", "12:00"),
        ("hh:mm", "12:00"),
    ],
)
def test_a_1904_serial_below_1_shows_its_day_only_if_its_format_does(
    tmp_path, code, shown
):
    """RR15-3, RR15-4: a lone `m` is a month, the `M` of AM/PM is none."""
    wb = xlwt.Workbook()
    wb.dates_1904 = True
    wb.add_sheet("S").write(0, 0, 0.5, xlwt.easyxf(num_format_str=code))
    path = tmp_path / "f.xls"
    wb.save(str(path))
    assert cells(xlrd_reader, path)["S"]["A1"] == ("d", shown, None)


def test_am_pm_prints_no_month():
    from readers import sheetml

    assert not sheetml._date_code("h:mm AM/PM").day
    assert not sheetml._date_code("[$-409]h:mm:ss AM/PM").day
    assert sheetml._date_code("mmm d, h:mm AM/PM").day


@pytest.mark.parametrize(
    ("body", "biff8", "name"),
    [
        (b"\0\0\0\0\0\0" + bytes([6]) + b"Sheet1", False, "Sheet1"),
        (b"\0\0\0\0\0\0" + bytes([6]) + "Donnée".encode("cp1252"), False, "Donnée"),
        (b"\0\0\0\0\0\0" + bytes([6, 0]) + b"Feuil1", True, "Feuil1"),
        (
            b"\0\0\0\0\0\0" + bytes([6, 1]) + "Données"[:6].encode("utf-16-le"),
            True,
            "Donnée",
        ),
    ],
    ids=["biff5", "biff5 accent", "biff8 low bytes", "biff8 utf-16"],
)
def test_a_sheet_name_is_read_as_its_biff_writes_it(body, biff8, name):
    """RR15b-4: BIFF5 has no flags byte — read as BIFF8, `Sheet1` lost its
    first letter, and every real `=NA()` in an Excel 95 file was dropped."""
    assert libreoffice_xls.sheet_name(body, biff8, "cp1252") == name


def _record(rid: int, body: bytes) -> bytes:
    import struct

    return struct.pack("<HH", rid, len(body)) + body


@pytest.mark.parametrize(
    ("version", "page", "codec"),
    [
        (0x0500, 32768, "mac_roman"),
        (0x0500, 10000, "mac_roman"),
        (0x0500, 1252, "cp1252"),
        (0x0500, 10029, "mac_latin2"),
    ],
)
def test_an_excel_95_workbooks_formulas_are_found_under_its_sheet_names(
    monkeypatch, tmp_path, version, page, codec
):
    """RR15c-3, RR15c-4: BIFF5's version and code page come from the
    globals' BOF and CODEPAGE, and a Mac page reads the name LibreOffice
    reads."""
    import struct

    name = "Données".encode(codec)
    sheet = (
        _record(0x0809, struct.pack("<HH", version, 0x10))
        + _record(0x0006, struct.pack("<HH", 0, 0) + b"\0" * 16)
        + _record(0x000A, b"")
    )
    head_len = sum(
        len(r)
        for r in (
            _record(0x0809, struct.pack("<HH", version, 0x05)),
            _record(0x0042, struct.pack("<H", page)),
            _record(0x0085, b"\0" * 6 + bytes([len(name)]) + name),
            _record(0x000A, b""),
        )
    )
    stream = (
        _record(0x0809, struct.pack("<HH", version, 0x05))
        + _record(0x0042, struct.pack("<H", page))
        + _record(
            0x0085, struct.pack("<I", head_len) + b"\0\0" + bytes([len(name)]) + name
        )
        + _record(0x000A, b"")
        + sheet
    )

    class Doc:
        def __init__(self, *_, **__): ...

        def get_named_stream(self, what):
            return stream if what == "Book" else None

    monkeypatch.setattr(libreoffice_xls.compdoc, "CompDoc", Doc)
    path = tmp_path / "x.xls"
    path.write_bytes(b"")
    assert libreoffice_xls.formula_cells(path) == {"Données": frozenset({(1, 1)})}


@pytest.mark.soffice
def test_rows_hidden_by_default_and_collapsed_groups_read_alike(tmp_path):
    # 16.2: an xls says it hides rows by default in DEFAULTROWHEIGHT (fDyZero),
    # which xlrd reads from the file and LibreOffice carries into its xlsx
    import subprocess
    from test_sheets import _hiding

    subprocess.run(
        [
            shutil.which("soffice"),
            f"-env:UserInstallation={(tmp_path / 'p').as_uri()}",
            "--headless",
            "--convert-to",
            "xls",
            "--outdir",
            str(tmp_path / "xls"),
            str(_hiding(tmp_path)),
        ],
        check=True,
        capture_output=True,
    )
    path = tmp_path / "xls" / "hiding.xls"
    expected = [
        {"default_rows": "hidden", "hidden_rows": ["5"]},
        {"hidden_rows": ["2:4"], "hidden_columns": ["B:C"]},
    ]
    for reader in (xlrd_reader, libreoffice_xls):
        with reader.open_book(path) as book:
            assert [written(book.shape(n)) for n in book.names] == expected, reader


def _formatted(path: Path, date1904: bool = False) -> Path:
    wb = xlwt.Workbook(encoding="utf-8")
    wb.dates_1904 = date1904
    ws = wb.add_sheet("S")
    for c, (value, code) in enumerate(
        [
            (0.05, "0%"),
            (0.05, "0.00%"),
            ("007", "@"),
            (0.5, "hh:mm"),
            (1.5, "[h]:mm"),
            (45717, "yyyy-mm-dd"),
            (1234.5, "#,##0.00"),
            (12, "General"),
        ]
    ):
        ws.write(0, c, value, xlwt.easyxf(num_format_str=code))
    wb.save(str(path))
    return path


FORMATS = {
    "A1": "percent",
    "B1": "percent",
    "C1": "text",
    "D1": "time",
    "E1": "duration",
    "F1": "date",
    "G1": None,
    "H1": None,
}


def formats(reader, path: Path) -> tuple[dict[str, str | None], object]:
    with reader.open_book(path) as book:
        return (
            {c["ref"]: c.get("format") for _, row in book.rows("S") for c in row},
            book.found.get("date1904"),
        )


def test_xlrd_records_what_each_cells_format_shows(tmp_path):
    assert formats(xlrd_reader, _formatted(tmp_path / "f.xls")) == (FORMATS, None)
    assert formats(xlrd_reader, _formatted(tmp_path / "m.xls", True)) == (FORMATS, True)


@pytest.mark.soffice
@pytest.mark.parametrize("date1904", [False, True], ids=["1900", "1904"])
def test_libreoffice_records_formats_and_the_date_system_as_xlrd_does(
    tmp_path, date1904
):
    path = _formatted(tmp_path / "f.xls", date1904)
    assert formats(libreoffice_xls, path) == formats(xlrd_reader, path)


def _indented(path: Path) -> Path:
    """Labels indented by their style, as xls keeps it (an XF's indent level)."""
    wb = xlwt.Workbook(encoding="utf-8")
    ws = wb.add_sheet("P&L")
    style = xlwt.XFStyle()
    style.alignment.inde = 2
    ws.write(0, 0, "Charges")
    ws.write(1, 0, "Achats", style)
    wb.save(str(path))
    return path


def _indents(reader, path: Path) -> dict[str, int | None]:
    with reader.open_book(path) as book:
        return {c["ref"]: c.get("indent") for _, row in book.rows("P&L") for c in row}


def test_xlrd_records_the_indent_a_style_sets(tmp_path):
    # Gaps 18.1: a style's indent, as the xlsx readers record it
    assert _indents(xlrd_reader, _indented(tmp_path / "pnl.xls")) == {
        "A1": None,
        "A2": 2,
    }


@pytest.mark.soffice
def test_libreoffice_records_the_indent_alike(tmp_path):
    assert _indents(libreoffice_xls, _indented(tmp_path / "pnl.xls")) == {
        "A1": None,
        "A2": 2,
    }
