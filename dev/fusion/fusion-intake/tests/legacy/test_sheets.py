# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Workbooks as sources (C89, twin C76; C88 for sheets): every sheet is a
unit (`s1…`), read cell by cell by two independent readers — our own
SpreadsheetML reader and openpyxl. Each cell is its stored value, rendered
one canonical way; a formula sits beside its cached value.

The workbooks here are hand-written XML: no writer library shapes them, so
neither reader reads back what its own library wrote."""

import json
import sys
import zipfile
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
from readers import cells, openpyxl_reader, sheetml  # noqa: E402

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
SHEET_REL = f"{REL}/worksheet"
STRICT_MAIN = "http://purl.oclc.org/ooxml/spreadsheetml/main"
STRICT_REL = "http://purl.oclc.org/ooxml/officeDocument/relationships"

# style 0 General · 1 a date-time code · 2 `0%` · 3 time only · 4 elapsed hours · 5 built-in 14
# · 6 a quoted `day` · 7 built-in `0.00%` · 8 built-in text `@` · 9 a coded percent, red when
# negative · 10 built-in `#,##0.00` · 11 a quoted `%` · 12 built-in elapsed `[h]:mm:ss`
# · 13 indented two levels, applied · 14 indented one level, `applyAlignment` unsaid
STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="{MAIN}">
<numFmts count="5">
<numFmt numFmtId="164" formatCode="yyyy\\-mm\\-dd\\ hh:mm"/>
<numFmt numFmtId="165" formatCode="[h]:mm"/>
<numFmt numFmtId="166" formatCode="&quot;day&quot; 0"/>
<numFmt numFmtId="167" formatCode="0.0%;[Red]\\-0.0%"/>
<numFmt numFmtId="168" formatCode="&quot;%&quot; 0"/>
</numFmts>
<cellXfs count="15">
<xf numFmtId="0"/><xf numFmtId="164" applyNumberFormat="1"/><xf numFmtId="9" applyNumberFormat="1"/>
<xf numFmtId="20" applyNumberFormat="1"/><xf numFmtId="165" applyNumberFormat="1"/>
<xf numFmtId="14" applyNumberFormat="1"/><xf numFmtId="166" applyNumberFormat="1"/>
<xf numFmtId="10" applyNumberFormat="1"/><xf numFmtId="49" applyNumberFormat="1"/>
<xf numFmtId="167" applyNumberFormat="1"/><xf numFmtId="4" applyNumberFormat="1"/>
<xf numFmtId="168" applyNumberFormat="1"/><xf numFmtId="46" applyNumberFormat="1"/>
<xf numFmtId="0" applyAlignment="1"><alignment indent="2"/></xf><xf numFmtId="0"><alignment indent="1"/></xf>
</cellXfs>
</styleSheet>"""


def workbook(
    path: Path,
    sheets: dict[str, str],
    strings: list[str] | None = None,
    date1904: bool = False,
    states: dict[str, str] | None = None,
    strict: bool = False,
    cols: dict[str, str] | None = None,
    merges: dict[str, list[str]] | None = None,
    formats: dict[str, str] | None = None,
) -> Path:
    """An xlsx whose sheets hold the given `<sheetData>` rows, written by
    hand; `strings` are raw `<si>` bodies. `strict`: ECMA-376's Strict
    flavour, the same parts under its own namespaces. `cols`: a sheet's raw
    `<col>` elements; `merges`: its merged ranges; `formats`: its raw
    `<sheetFormatPr>` attributes."""
    if strict:
        loose = workbook(
            path.with_name(f"loose-{path.name}"),
            sheets,
            strings,
            date1904,
            states,
            cols=cols,
            merges=merges,
            formats=formats,
        )
        with zipfile.ZipFile(loose) as a, zipfile.ZipFile(path, "w") as b:
            for n in a.namelist():
                b.writestr(
                    n,
                    a.read(n)
                    .replace(MAIN.encode(), STRICT_MAIN.encode())
                    .replace(REL.encode(), STRICT_REL.encode()),
                )
        return path
    states, cols, merges, formats = (
        states or {},
        cols or {},
        merges or {},
        formats or {},
    )
    names = list(sheets)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            (
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
                + "".join(
                    f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
                    'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                    for i in range(1, len(names) + 1)
                )
                + "</Types>"
            ),
        )
        z.writestr(
            "_rels/.rels",
            (
                f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{PKG}">'
                f'<Relationship Id="rId1" Type="{REL}/officeDocument" Target="xl/workbook.xml"/>'
                "</Relationships>"
            ),
        )
        pr = '<workbookPr date1904="1"/>' if date1904 else "<workbookPr/>"
        z.writestr(
            "xl/workbook.xml",
            (
                f'<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="{MAIN}" xmlns:r="{REL}">{pr}<sheets>'
                + "".join(
                    f'<sheet name="{n}" sheetId="{i}" r:id="rId{i}"'
                    + (f' state="{states[n]}"' if n in states else "")
                    + "/>"
                    for i, n in enumerate(names, 1)
                )
                + "</sheets></workbook>"
            ),
        )
        z.writestr(
            "xl/_rels/workbook.xml.rels",
            (
                f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="{PKG}">'
                + "".join(
                    f'<Relationship Id="rId{i}" Type="{SHEET_REL}" Target="worksheets/sheet{i}.xml"/>'
                    for i in range(1, len(names) + 1)
                )
                + f'<Relationship Id="rS" Type="{REL}/styles" Target="styles.xml"/>'
                f'<Relationship Id="rT" Type="{REL}/sharedStrings" Target="sharedStrings.xml"/>'
                "</Relationships>"
            ),
        )
        z.writestr("xl/styles.xml", STYLES)
        sst = strings or []
        z.writestr(
            "xl/sharedStrings.xml",
            (
                f'<?xml version="1.0" encoding="UTF-8"?><sst xmlns="{MAIN}" count="{len(sst)}" uniqueCount="{len(sst)}">'
                + "".join(f"<si>{s}</si>" for s in sst)
                + "</sst>"
            ),
        )
        for i, n in enumerate(names, 1):
            z.writestr(
                f"xl/worksheets/sheet{i}.xml",
                (
                    f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="{MAIN}">'
                    + (f"<sheetFormatPr {formats[n]}/>" if n in formats else "")
                    + (f"<cols>{cols[n]}</cols>" if n in cols else "")
                    + f"<sheetData>{sheets[n]}</sheetData>"
                    + (
                        f'<mergeCells count="{len(merges[n])}">'
                        + "".join(f'<mergeCell ref="{m}"/>' for m in merges[n])
                        + "</mergeCells>"
                        if n in merges
                        else ""
                    )
                    + "</worksheet>"
                ),
            )
    return path


# C76's five cells, as Excel stores them
C76 = (
    '<row r="1">'
    '<c r="A1"><v>0.123456789</v></c>'
    '<c r="B1" s="1"><v>45717.604166666664</v></c>'
    '<c r="C1" t="e"><v>#REF!</v></c>'
    '<c r="D1"><f>SUM(B2:B9)</f><v>1482</v></c>'
    '<c r="E1"><f>A1*2</f></c>'
    "</row>"
)


def cells_of(reading: dict) -> dict[str, dict]:
    return {
        r["ref"]: {k: v for k, v in r.items() if k not in ("ref", "bbox")}
        for r in reading["regions"]
    }


def first(reading: dict[str, dict]) -> dict:
    return next(iter(reading.values()))


def both(path: Path) -> list[dict[str, dict]]:
    return [sheetml.read(path), openpyxl_reader.read(path)]


C76_CELLS = {
    "A1": {"type": "n", "text": "0.123456789"},
    "B1": {"type": "d", "text": "2025-03-01 14:30", "format": "date"},
    "C1": {"type": "e", "text": "#REF!"},
    "D1": {"type": "n", "text": "1482", "formula": "=SUM(B2:B9)"},
    "E1": {"type": None, "text": "", "formula": "=A1*2"},
}


@pytest.mark.parametrize(
    "reader", [sheetml, openpyxl_reader], ids=["sheetml", "openpyxl"]
)
def test_each_reader_reads_c76s_five_cells_as_stored(tmp_path, reader):
    xlsx = workbook(tmp_path / "budget.xlsx", {"Data": C76})
    reading = first(reader.read(xlsx))
    assert cells_of(reading) == C76_CELLS
    # a cell is placed by its reference: no box, not even a null one (14 B a cell)
    assert all("bbox" not in r for r in reading["regions"])


def test_the_two_readers_are_independent_lineages(tmp_path):
    xlsx = workbook(tmp_path / "budget.xlsx", {"Data": C76})
    own, other = (first(r) for r in both(xlsx))
    assert own["lineage"] != other["lineage"]
    assert own["reader"] and other["reader"] and own["version"] and other["version"]


def test_strings_shared_inline_rich_and_phonetic(tmp_path):
    strings = [
        "<t>Métropole</t>",
        # rich runs join; the phonetic guide is not part of the text
        '<r><t>Total </t></r><r><rPr><b/></rPr><t xml:space="preserve">net </t></r>'
        '<rPh sb="0" eb="1"><t>ソウ</t></rPh>',
        "<t>  spaced  </t>",
    ]
    rows = (
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
        '<c r="C1" t="s"><v>2</v></c>'
        '<c r="D1" t="inlineStr"><is><t>€ ’ inline</t></is></c>'
        '<c r="E1" t="b"><v>1</v></c><c r="F1" t="b"><v>0</v></c>'
        '<c r="G1" t="str"><f>"a"&amp;"b"</f><v>ab</v></c></row>'
    )
    for reading in both(workbook(tmp_path / "s.xlsx", {"S": rows}, strings)):
        got = cells_of(first(reading))
        assert got["A1"] == {"type": "s", "text": "Métropole"}
        assert got["B1"] == {"type": "s", "text": "Total net "}
        assert got["C1"] == {"type": "s", "text": "  spaced  "}
        assert got["D1"] == {"type": "s", "text": "€ ’ inline"}
        assert got["E1"] == {"type": "b", "text": "TRUE"}
        assert got["F1"] == {"type": "b", "text": "FALSE"}
        assert got["G1"] == {"type": "s", "text": "ab", "formula": '="a"&"b"'}


def test_an_escaped_character_is_read_as_the_character(tmp_path):
    # ECMA-376 ST_Xstring: `_x000D_` is a carriage return; `_x005F_` escapes a literal `_x`
    xlsx = workbook(
        tmp_path / "e.xlsx",
        {"S": '<row r="1"><c r="A1" t="s"><v>0</v></c></row>'},
        ["<t>a_x000D_b _x005F_x0041_</t>"],
    )
    assert cells_of(first(sheetml.read(xlsx)))["A1"]["text"] == "a\rb _x0041_"


def test_an_empty_string_result_is_a_string_to_us_and_unknown_to_openpyxl(tmp_path):
    """openpyxl reads `<v></v>` as no value at all: it cannot tell an empty
    result from none, so it gives no type — never "no stored result"."""
    rows = '<row r="1"><c r="A1" t="str"><f>IF(1,"",2)</f><v></v></c></row>'
    own, other = (first(r) for r in both(workbook(tmp_path / "x.xlsx", {"S": rows})))
    assert cells_of(own)["A1"] == {"type": "s", "text": "", "formula": '=IF(1,"",2)'}
    assert cells_of(other)["A1"] == {"type": None, "text": "", "formula": '=IF(1,"",2)'}


def test_a_shared_formula_is_translated_for_every_cell(tmp_path):
    rows = (
        '<row r="2"><c r="B2"><f t="shared" ref="B2:B4" si="0">'
        "A2*2+$A$1+SUM(A2:A3)+'My Sheet'!A2+LOG10(A2)+LEN(\"A2\")+A:A+$C2+C$1</f>"
        "<v>1</v></c></row>"
        '<row r="3"><c r="B3"><f t="shared" si="0"/><v>2</v></c></row>'
        '<row r="4"><c r="B4"><f t="shared" si="0"/><v>3</v></c></row>'
    )
    expected = {
        "B2": "=A2*2+$A$1+SUM(A2:A3)+'My Sheet'!A2+LOG10(A2)+LEN(\"A2\")+A:A+$C2+C$1",
        "B3": "=A3*2+$A$1+SUM(A3:A4)+'My Sheet'!A3+LOG10(A3)+LEN(\"A2\")+A:A+$C3+C$1",
        "B4": "=A4*2+$A$1+SUM(A4:A5)+'My Sheet'!A4+LOG10(A4)+LEN(\"A2\")+A:A+$C4+C$1",
    }
    for reading in both(workbook(tmp_path / "f.xlsx", {"S": rows})):
        got = cells_of(first(reading))
        assert {ref: c["formula"] for ref, c in got.items()} == expected


def test_a_shared_formula_shifted_across_columns(tmp_path):
    rows = (
        '<row r="1"><c r="B1"><f t="shared" ref="B1:D1" si="3">A1+A$1+$A1</f><v>1</v></c>'
        '<c r="C1"><f t="shared" si="3"/><v>1</v></c>'
        '<c r="D1"><f t="shared" si="3"/><v>1</v></c></row>'
    )
    for reading in both(workbook(tmp_path / "g.xlsx", {"S": rows})):
        got = {ref: c["formula"] for ref, c in cells_of(first(reading)).items()}
        assert got == {"B1": "=A1+A$1+$A1", "C1": "=B1+B$1+$A1", "D1": "=C1+C$1+$A1"}


def test_an_array_formula_sits_on_its_first_cell_and_the_rest_hold_values(tmp_path):
    rows = (
        '<row r="1"><c r="A1"><f t="array" ref="A1:A2">B1:B2*2</f><v>2</v></c></row>'
        '<row r="2"><c r="A2"><v>4</v></c></row>'
    )
    for reading in both(workbook(tmp_path / "a.xlsx", {"S": rows})):
        got = cells_of(first(reading))
        assert got["A1"] == {"type": "n", "text": "2", "formula": "=B1:B2*2"}
        assert got["A2"] == {"type": "n", "text": "4"}


@pytest.mark.parametrize(
    ("style", "stored", "text"),
    [
        (1, "45717.604166666664", "2025-03-01 14:30"),
        (5, "45717", "2025-03-01"),
        (3, "0.6041666666666666", "14:30"),
        (4, "1.5625", "37:30:00"),
        (1, "45717.60417824074", "2025-03-01 14:30:01"),
        (5, "59", "1900-02-28"),
        (5, "61", "1900-03-01"),
        # a quoted word holding `d` is no date: the code prints a number
        (6, "12", "12"),
        (2, "0.05", "0.05"),
    ],
    ids=[
        "date-time",
        "built-in date",
        "time",
        "elapsed",
        "seconds",
        "before 1900 leap",
        "after 1900 leap",
        "quoted d",
        "percent",
    ],
)
def test_dates_follow_the_number_format(tmp_path, style, stored, text):
    rows = f'<row r="1"><c r="A1" s="{style}"><v>{stored}</v></c></row>'
    for reading in both(workbook(tmp_path / "d.xlsx", {"S": rows})):
        assert cells_of(first(reading))["A1"]["text"] == text


def test_a_1904_workbook_shifts_its_dates(tmp_path):
    rows = (
        '<row r="1"><c r="B1" s="5"><v>44256</v></c><c r="C1" s="5"><v>1</v></c></row>'
    )
    for reading in both(workbook(tmp_path / "m.xlsx", {"S": rows}, date1904=True)):
        got = cells_of(first(reading))
        assert got["B1"]["text"] == "2025-03-02"
        assert got["C1"]["text"] == "1904-01-02"


def test_the_1904_systems_day_zero_is_a_date_openpyxl_reads_as_a_time(tmp_path):
    """Serial 0 is 1904-01-01 in the 1904 system; openpyxl takes every
    serial below 1 for a time of day. The readers disagree, and the notary
    sends the cell to judgment — never a guess."""
    rows = '<row r="1"><c r="A1" s="5"><v>0</v></c></row>'
    own, other = (
        cells_of(first(r))["A1"]["text"]
        for r in both(workbook(tmp_path / "z.xlsx", {"S": rows}, date1904=True))
    )
    assert (own, other) == ("1904-01-01", "00:00")


@pytest.mark.parametrize(
    ("style", "stored", "shows"),
    [
        (0, "12", None),
        (1, "45717.604166666664", "date"),
        (2, "0.05", "percent"),
        (3, "0.6041666666666666", "time"),
        (4, "1.5625", "duration"),
        (5, "45717", "date"),
        (6, "12", None),
        (7, "0.05", "percent"),
        (9, "-0.05", "percent"),
        (10, "1234.5", None),
        (11, "12", None),
        (12, "0.5", "duration"),
    ],
    ids=[
        "general",
        "date-time",
        "percent",
        "time",
        "elapsed",
        "built-in date",
        "quoted day",
        "built-in percent",
        "coded percent",
        "grouped",
        "quoted percent",
        "built-in elapsed",
    ],
)
def test_each_reader_records_what_a_cells_format_shows(tmp_path, style, stored, shows):
    """C95: `0.05` in `0%` stays the number 0.05, and the card shows it as a
    percent — so the readers record what the format shows, beside the value."""
    rows = f'<row r="1"><c r="A1" s="{style}"><v>{stored}</v></c></row>'
    for reading in both(workbook(tmp_path / "f.xlsx", {"S": rows})):
        assert cells_of(first(reading))["A1"].get("format") == shows


@pytest.mark.parametrize(
    ("style", "indent"),
    [(0, None), (13, 2), (14, 1)],
    ids=["flush", "two levels", "applyAlignment unsaid"],
)
def test_each_reader_records_the_indent_a_style_sets(tmp_path, style, indent):
    """Gaps 18.1: a P&L indents its labels by style (§18.8.1), its text
    flush; the readers record the indent, as they record a format."""
    rows = f'<row r="1"><c r="A1" s="{style}" t="inlineStr"><is><t>Achats</t></is></c></row>'
    for reading in both(workbook(tmp_path / "i.xlsx", {"S": rows})):
        assert cells_of(first(reading))["A1"].get("indent") == indent


@pytest.mark.parametrize(
    ("raw", "indent"),
    [("1.5", 1), ("-1", None), ("deux", None), ("nan", None)],
    ids=["a fraction", "negative", "no number", "not a number"],
)
def test_an_indent_out_of_schema_never_makes_a_workbook_unreadable(
    tmp_path, raw, indent
):
    # R20-5: a cosmetic attribute (xsd:unsignedInt) read as openpyxl reads it,
    # whole levels, or as none — never the whole workbook refused for it
    styles = STYLES.replace('<alignment indent="1"/>', f'<alignment indent="{raw}"/>')
    rows = '<row r="1"><c r="A1" s="14" t="inlineStr"><is><t>Achats</t></is></c></row>'
    path = workbook(tmp_path / "i.xlsx", {"S": rows})
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    parts["xl/styles.xml"] = styles.encode()
    with zipfile.ZipFile(path, "w") as z:
        for n, data in parts.items():
            z.writestr(n, data)
    with sheetml.open_book(path) as book:
        ((_, (cell,)),) = list(book.rows("S"))
    assert cell.get("indent") == indent
    if raw in ("1.5", "nan"):
        # values openpyxl loads: its reader records the same indent, never a traceback (R20b-2)
        with openpyxl_reader.open_book(path) as book:
            ((_, (cell,)),) = list(book.rows("S"))
        assert cell.get("indent") == indent


def test_a_text_format_is_recorded_on_a_text_cell_and_a_formula_with_no_result(
    tmp_path,
):
    rows = (
        '<row r="1"><c r="A1" s="8" t="inlineStr"><is><t>007</t></is></c>'
        '<c r="B1" s="2"><f>A2/A3</f></c></row>'
    )
    for reading in both(workbook(tmp_path / "t.xlsx", {"S": rows})):
        got = cells_of(first(reading))
        assert got["A1"] == {"type": "s", "text": "007", "format": "text"}
        assert got["B1"] == {
            "type": None,
            "text": "",
            "formula": "=A2/A3",
            "format": "percent",
        }


def test_each_reader_says_a_workbook_is_on_the_1904_date_system(tmp_path):
    rows = '<row r="1"><c r="A1" s="5"><v>1</v></c></row>'
    for reading in both(workbook(tmp_path / "mac.xlsx", {"S": rows}, date1904=True)):
        assert first(reading)["date1904"] is True
    for reading in both(workbook(tmp_path / "pc.xlsx", {"S": rows})):
        assert "date1904" not in first(reading)


def test_the_record_says_the_date_system_on_every_reading(tmp_path):
    rows = "".join(
        f'<row r="{r}"><c r="A{r}" s="5"><v>{r}</v></c></row>' for r in range(1, 1200)
    )
    xlsx = workbook(tmp_path / "mac.xlsx", {"S": rows, "T": ""}, date1904=True)
    out = tmp_path / "mac.readings.jsonl"
    assert read.main(["--input", str(xlsx), "--out", str(out)]) == 0
    units = read.load_record(out)["units"]
    assert [u["id"] for u in units] == ["s1r1", "s1r1001", "s2"]
    assert all(r["date1904"] is True for u in units for r in u["readings"])


@pytest.mark.parametrize(
    ("stored", "text"),
    [
        ("12", "12"),
        ("12.0", "12"),
        ("-0", "0"),
        ("1E+20", "1e+20"),
        ("1.5E-7", "1.5e-07"),
        ("0.1", "0.1"),
        ("123456789012", "123456789012"),
        ("0.30000000000000004", "0.30000000000000004"),
    ],
)
def test_a_number_is_written_one_way_whatever_its_stored_spelling(
    tmp_path, stored, text
):
    rows = f'<row r="1"><c r="A1"><v>{stored}</v></c></row>'
    for reading in both(workbook(tmp_path / "n.xlsx", {"S": rows})):
        assert cells_of(first(reading))["A1"] == {"type": "n", "text": text}


def test_every_sheet_is_a_unit_in_workbook_order_even_empty(tmp_path):
    xlsx = workbook(
        tmp_path / "w.xlsx",
        {
            "Data": C76,
            "Vide": "",
            "Notes": (
                '<row r="3"><c r="B3" t="inlineStr"><is><t>ok</t></is></c></row>'
            ),
        },
    )
    for reading in both(xlsx):
        assert list(reading) == ["Data", "Vide", "Notes"]
        assert reading["Vide"]["regions"] == []
        assert [r["ref"] for r in reading["Notes"]["regions"]] == ["B3"]


def test_cells_come_in_row_then_column_order(tmp_path):
    rows = (
        '<row r="2"><c r="B2"><v>1</v></c><c r="AA2"><v>2</v></c></row>'
        '<row r="10"><c r="A10"><v>3</v></c></row>'
    )
    for reading in both(workbook(tmp_path / "o.xlsx", {"S": rows})):
        assert [r["ref"] for r in first(reading)["regions"]] == ["B2", "AA2", "A10"]


def test_a_cell_without_a_reference_takes_the_next_column(tmp_path):
    # ECMA-376 makes `r` optional: a cell follows the one before it in its row
    rows = '<row r="4"><c><v>1</v></c><c><v>2</v></c></row><row><c><v>3</v></c></row>'
    for reading in both(workbook(tmp_path / "r.xlsx", {"S": rows})):
        assert [r["ref"] for r in first(reading)["regions"]] == ["A4", "B4", "A5"]


def test_read_writes_a_sheet_per_unit_read_by_both(tmp_path):
    xlsx = workbook(tmp_path / "budget.xlsx", {"Data": C76, "Notes": ""})
    out = tmp_path / "budget.readings.json"
    assert read.main(["--input", str(xlsx), "--out", str(out)]) == 0
    record = read.load_record(out)
    assert [(u["id"], u["kind"], u["name"]) for u in record["units"]] == [
        ("s1", "sheet", "Data"),
        ("s2", "sheet", "Notes"),
    ]
    # within 1,000 rows a sheet is one unit, the whole sheet
    assert not any("rows" in u for u in record["units"])
    assert [len(u["readings"]) for u in record["units"]] == [2, 2]
    assert cells_of(record["units"][0]["readings"][0]) == C76_CELLS


def test_a_workbook_is_the_sheet_family():
    for name in ("budget.xlsx", "MACROS.XLSM"):
        assert readers.family(Path(name)) is readers.SHEETS
    assert readers.SHEETS.kind == "sheet" and readers.SHEETS.prefix == "s"


@pytest.mark.parametrize(
    "content", [b"not a zip at all", b"PK\x03\x04broken"], ids=["not a zip", "cut zip"]
)
def test_a_workbook_that_is_no_zip_is_unreadable(tmp_path, capsys, content):
    xlsx = tmp_path / "bad.xlsx"
    xlsx.write_bytes(content)
    out = tmp_path / "bad.json"
    assert read.main(["--input", str(xlsx), "--out", str(out)]) == 1
    assert "unreadable" in capsys.readouterr().err
    assert not out.exists()


def test_a_zip_with_no_workbook_is_unreadable(tmp_path, capsys):
    xlsx = tmp_path / "empty.xlsx"
    with zipfile.ZipFile(xlsx, "w") as z:
        z.writestr("hello.txt", "hi")
    assert read.main(["--input", str(xlsx), "--out", str(tmp_path / "o.json")]) == 1
    assert "unreadable" in capsys.readouterr().err


@pytest.mark.parametrize(
    "bad",
    [
        '<row r="1"><c r="A1" t="s"><v>7</v></c></row>',
        '<row r="1"><c r="A1" t="s"><v>x</v></c></row>',
        '<row r="1"><c r="1A"><v>1</v></c></row>',
        '<row r="1"><c r="A1"><v>1',
    ],
    ids=[
        "string index past the table",
        "string index not a number",
        "bad reference",
        "cut XML",
    ],
)
def test_our_reader_names_a_broken_sheet_unreadable(tmp_path, bad):
    xlsx = workbook(tmp_path / "b.xlsx", {"S": bad}, ["<t>only</t>"])
    with pytest.raises(readers.Unreadable, match="unreadable"):
        sheetml.read(xlsx)


def test_canonical_text_of_python_values():
    import datetime as dt

    assert cells.shown(True) == ("b", "TRUE")
    assert cells.shown(3) == ("n", "3")
    assert cells.shown(None) == (None, "")
    assert cells.shown(dt.datetime(2025, 3, 1, 14, 30, 0, 500_000)) == (
        "d",
        "2025-03-01 14:30:00.500",
    )
    assert cells.shown(dt.time(0, 0)) == ("d", "00:00")
    assert cells.shown(dt.timedelta(days=-1, hours=1)) == ("d", "-23:00:00")


def test_a_strict_workbook_is_read_by_ours_while_openpyxl_abstains(tmp_path, capsys):
    """openpyxl reads a Strict-flavour workbook as holding no sheet. That
    empty answer is no reading: it abstains, says so, and every sheet lands
    single reader rather than confirmed by an empty agreement."""
    xlsx = workbook(tmp_path / "strict.xlsx", {"Data": C76}, strict=True)
    assert cells_of(first(sheetml.read(xlsx))) == C76_CELLS
    with pytest.raises(readers.Unreadable, match="openpyxl found no sheet"):
        openpyxl_reader.read(xlsx)
    out = tmp_path / "strict.json"
    assert read.main(["--input", str(xlsx), "--out", str(out)]) == 0
    assert "openpyxl abstains" in capsys.readouterr().err
    unit = read.load_record(out)["units"][0]
    assert [r["reader"] for r in unit["readings"]] == ["own SpreadsheetML"]


def test_a_workbook_listing_no_sheet_is_unreadable(tmp_path):
    xlsx = workbook(tmp_path / "none.xlsx", {})
    with pytest.raises(readers.Unreadable, match="lists no sheet"):
        sheetml.read(xlsx)


def test_a_text_starting_with_an_equals_sign_is_text(tmp_path):
    xlsx = workbook(
        tmp_path / "eq.xlsx",
        {"S": '<row r="1"><c r="A1" t="s"><v>0</v></c></row>'},
        ["<t>=not a formula</t>"],
    )
    for reading in both(xlsx):
        assert cells_of(first(reading))["A1"] == {"type": "s", "text": "=not a formula"}


def test_a_carriage_return_is_read_as_one_by_both(tmp_path):
    # Excel and XlsxWriter write a cell's CR as `_x000D_`; openpyxl hands it back undecoded
    rows = (
        '<row r="1"><c r="A1" t="s"><v>0</v></c>'
        '<c r="B1" t="inlineStr"><is><t>c_x000D_\nd</t></is></c>'
        '<c r="C1" t="str"><f>A1</f><v>a_x000D_\nb</v></c></row>'
    )
    for reading in both(
        workbook(tmp_path / "cr.xlsx", {"S": rows}, ["<t>a_x000D_\nb</t>"])
    ):
        got = cells_of(first(reading))
        assert (got["A1"]["text"], got["B1"]["text"], got["C1"]["text"]) == (
            "a\r\nb",
            "c\r\nd",
            "a\r\nb",
        )


def test_a_time_in_a_1904_workbook_is_a_time(tmp_path):
    # a time-only format shows no date part, whatever the date system
    rows = '<row r="1"><c r="A1" s="3"><v>0.6041666666666666</v></c></row>'
    for reading in both(workbook(tmp_path / "t.xlsx", {"S": rows}, date1904=True)):
        assert cells_of(first(reading))["A1"]["text"] == "14:30"


def _rewrite(xlsx: Path, part: str, change) -> Path:
    """The workbook with one part's bytes changed — or gone, when `change`
    returns None."""
    out = xlsx.with_name(f"broken-{xlsx.name}")
    with zipfile.ZipFile(xlsx) as a, zipfile.ZipFile(out, "w") as b:
        for n in a.namelist():
            data = a.read(n) if n != part else change(a.read(n))
            if data is not None:
                b.writestr(n, data)
    return out


@pytest.mark.parametrize(
    ("part", "change"),
    [
        ("xl/worksheets/sheet1.xml", lambda b: None),
        (
            "xl/sharedStrings.xml",
            lambda b: b.replace(b'encoding="UTF-8"', b'encoding="no-such"'),
        ),
        (
            "xl/worksheets/sheet1.xml",
            lambda b: b.replace(b'encoding="UTF-8"', b'encoding="no-such"'),
        ),
        (
            "xl/styles.xml",
            lambda b: b.replace(b'encoding="UTF-8"', b'encoding="no-such"'),
        ),
        (
            "xl/workbook.xml",
            lambda b: b.replace(b'encoding="UTF-8"', b'encoding="no-such"'),
        ),
    ],
    ids=[
        "a listed sheet missing",
        "strings in an unknown encoding",
        "a sheet in an unknown encoding",
        "styles in an unknown encoding",
        "the workbook in an unknown encoding",
    ],
)
def test_a_package_its_parts_cannot_back_is_unreadable(tmp_path, part, change):
    xlsx = _rewrite(
        workbook(tmp_path / "p.xlsx", {"S": C76}, ["<t>x</t>"]), part, change
    )
    with pytest.raises(readers.Unreadable, match="unreadable"):
        sheetml.read(xlsx)


# --- large sheets: row blocks, streamed (ADR "A 320k-row sheet, measured") ---


def _numbers(rows) -> str:
    return "".join(f'<row r="{r}"><c r="A{r}"><v>{r}</v></c></row>' for r in rows)


def _read(tmp_path, xlsx) -> tuple[int, dict | None]:
    out = tmp_path / "w.readings.jsonl"
    code = read.main(["--input", str(xlsx), "--out", str(out)])
    return code, read.load_record(out) if out.exists() else None


def test_a_sheet_past_1000_rows_reads_as_row_blocks(tmp_path):
    xlsx = workbook(
        tmp_path / "big.xlsx",
        {"Orders": _numbers(range(1, 25_001)), "Notes": _numbers([1])},
    )
    code, record = _read(tmp_path, xlsx)
    assert code == 0
    units = [(u["id"], u["name"], u.get("rows")) for u in record["units"]]
    assert len(units) == 26
    assert units[:2] == [
        ("s1r1", "Orders", [1, 1_000]),
        ("s1r1001", "Orders", [1_001, 2_000]),
    ]
    assert units[-2:] == [
        ("s1r24001", "Orders", [24_001, 25_000]),
        ("s2", "Notes", None),
    ]
    counts = [[len(r["regions"]) for r in u["readings"]] for u in record["units"]]
    assert counts == [[1_000, 1_000]] * 25 + [[1, 1]]
    last = record["units"][24]["readings"][0]["regions"]
    assert (last[0]["ref"], last[-1]["ref"]) == ("A24001", "A25000")


def test_a_block_with_no_cell_is_not_listed(tmp_path):
    xlsx = workbook(tmp_path / "sparse.xlsx", {"S": _numbers([3, 45_000])})
    _, record = _read(tmp_path, xlsx)
    assert [(u["id"], u["rows"]) for u in record["units"]] == [
        ("s1r1", [1, 1_000]),
        ("s1r44001", [44_001, 45_000]),
    ]


def test_the_record_is_json_lines_one_unit_per_line(tmp_path):
    xlsx = workbook(tmp_path / "big.xlsx", {"S": _numbers(range(1, 1_002))})
    _read(tmp_path, xlsx)
    head, *units, end = (
        (tmp_path / "w.readings.jsonl").read_text(encoding="utf-8").split("\n")[:-1]
    )
    assert set(json.loads(head)) == {"schema", "space", "source"}
    assert [json.loads(u)["id"] for u in units] == ["s1r1", "s1r1001"]
    # the last line counts the units: a record cut between two is never a shorter one
    assert json.loads(end) == {"units": 2}


def test_a_reader_lacking_a_block_reads_it_empty(tmp_path):
    """Both readers read the sheet: one finding nothing in a block is a
    reading of it, never an absence that would leave it single reader."""

    class Book:
        names = ["S"]

        def __init__(self, rows):
            self._rows = rows

        def rows(self, name):
            return iter(self._rows)

        def shape(self, name):
            return cells.Shape()

    ours = Book(
        [
            (5, [cells.region("A5", "n", "5", None)]),
            (12_000, [cells.region("A12000", "n", "1", None)]),
        ]
    )
    theirs = Book([(5, [cells.region("A5", "n", "5", None)])])
    units = list(
        read.sheet_units([(sheetml.READER, ours), (openpyxl_reader.READER, theirs)])
    )
    assert [(u["id"], [len(r["regions"]) for r in u["readings"]]) for u in units] == [
        ("s1r1", [1, 1]),
        ("s1r11001", [1, 0]),
    ]


def test_rows_out_of_order_are_refused_by_our_reader(tmp_path, capsys):
    """openpyxl's read-only parse skips a row that comes back after a later
    one; ours refuses the file, naming it, and openpyxl reads alone."""
    xlsx = workbook(tmp_path / "o.xlsx", {"S": _numbers([1, 12_000, 5])})
    code, record = _read(tmp_path, xlsx)
    assert code == 0
    assert "own SpreadsheetML abstains: unreadable (row 5 comes after row 12000)" in (
        capsys.readouterr().err
    )
    assert {r["reader"] for u in record["units"] for r in u["readings"]} == {"openpyxl"}


def test_a_reader_failing_mid_workbook_abstains_from_all_of_it(tmp_path, capsys):
    """Sheet 1 reads, then our reader meets a shared formula never given:
    its reading of sheet 1 is withdrawn too — a reader that could not read
    the file vouches for none of it."""
    bad = '<row r="1"><c r="A1"><f t="shared" si="0"/><v>3</v></c></row>'
    xlsx = workbook(tmp_path / "m.xlsx", {"Fine": C76, "Bad": bad})
    code, record = _read(tmp_path, xlsx)
    assert code == 0
    assert "own SpreadsheetML abstains" in capsys.readouterr().err
    assert [[r["reader"] for r in u["readings"]] for u in record["units"]] == [
        ["openpyxl"],
        ["openpyxl"],
    ]
    assert not list(tmp_path.glob(".*.tmp"))


def test_a_workbook_both_readers_fail_on_writes_nothing(tmp_path, capsys):
    xlsx = workbook(
        tmp_path / "x.xlsx", {"S": '<row r="1"><c r="1A"><v>1</v></c></row>'}
    )
    code, record = _read(tmp_path, xlsx)
    assert code == 1 and record is None
    assert not list(tmp_path.glob(".*.tmp"))


def test_a_workbook_has_no_pages_to_count(tmp_path):
    # a page or frame count of a workbook would crash: its units are its sheets
    xlsx = workbook(tmp_path / "budget.xlsx", {"Data": C76})
    with pytest.raises(read.Refused, match="no pages or frames to count"):
        read.units_of(xlsx)


# --- hidden sheets, rows and columns; merged ranges (C77, twin C90) -----------

SHAPED = (
    '<row r="1"><c r="A1"><v>1</v></c><c r="B1" t="inlineStr"><is><t>Total</t></is></c></row>'
    '<row r="2" hidden="1"><c r="A2"><v>2</v></c></row>'
    '<row r="7" hidden="true"><c r="A7"><v>7</v></c></row>'
    '<row r="8" hidden="1"/><row r="9" hidden="1"><c r="A9"><v>9</v></c></row>'
    '<row r="10" hidden="0"><c r="A10"><v>10</v></c></row>'
)
SHAPED_COLS = (
    '<col min="3" max="3" width="0" hidden="1"/><col min="4" max="4" width="9"/>'
    '<col min="5" max="6" hidden="1"/>'
)


def _shaped(tmp_path) -> Path:
    return workbook(
        tmp_path / "shaped.xlsx",
        {"Data": SHAPED, "Secret": _numbers([1]), "Vault": _numbers([1])},
        states={"Secret": "hidden", "Vault": "veryHidden"},
        cols={"Data": SHAPED_COLS},
        merges={"Data": ["E5:F6", "B1:C2"]},
    )


@pytest.mark.parametrize(
    "reader", [sheetml, openpyxl_reader], ids=["sheetml", "openpyxl"]
)
def test_each_reader_reads_hidden_rows_columns_and_merges(tmp_path, reader):
    with reader.open_book(_shaped(tmp_path)) as book:
        assert cells.written(book.shape("Data")) == {
            "hidden_rows": ["2", "7:9"],
            "hidden_columns": ["C", "E:F"],
            "merged": ["B1:C2", "E5:F6"],
        }
        assert cells.written(book.shape("Secret")) == {"state": "hidden"}
        assert cells.written(book.shape("Vault")) == {"state": "veryHidden"}


# rows hidden by default (16.2): Excel writes a sheet hiding most of its rows as
# `zeroHeight`, every row it does not list hidden — LibreOffice's import reads
# a listed row by its own `hidden` alone (oox sheetdatacontext, worksheethelper)
DEFAULT_HIDDEN = (
    '<row r="1" ht="15" customHeight="1"><c r="A1"><v>1</v></c></row>'
    '<row r="4" ht="15" customHeight="1"><c r="A4"><v>4</v></c></row>'
    '<row r="5" hidden="1"><c r="A5"><v>5</v></c></row>'
)
# an outline group collapsed under its summary row: Excel hides the detail
# rows and columns (`hidden`) and marks the summary `collapsed`
COLLAPSED = (
    '<row r="1"><c r="A1"><v>1</v></c></row>'
    + "".join(
        f'<row r="{r}" outlineLevel="1" hidden="1"><c r="A{r}"><v>{r}</v></c></row>'
        for r in (2, 3, 4)
    )
    + '<row r="5" collapsed="1"><c r="A5"><v>5</v></c></row>'
)
COLLAPSED_COLS = '<col min="2" max="3" outlineLevel="1" hidden="1"/><col min="4" max="4" collapsed="1"/>'


def _hiding(tmp_path) -> Path:
    return workbook(
        tmp_path / "hiding.xlsx",
        {"Default": DEFAULT_HIDDEN, "Outline": COLLAPSED},
        formats={"Default": 'defaultRowHeight="15" zeroHeight="1"'},
        cols={"Outline": COLLAPSED_COLS},
    )


@pytest.mark.parametrize(
    "reader", [sheetml, openpyxl_reader], ids=["sheetml", "openpyxl"]
)
def test_each_reader_reads_rows_hidden_by_default_and_collapsed_groups(
    tmp_path, reader
):
    with reader.open_book(_hiding(tmp_path)) as book:
        assert cells.written(book.shape("Default")) == {
            "default_rows": "hidden",
            "hidden_rows": ["5"],
        }
        assert cells.written(book.shape("Outline")) == {
            "hidden_rows": ["2:4"],
            "hidden_columns": ["B:C"],
        }


def test_rows_hidden_by_default_stay_one_unit_and_mark_every_block(tmp_path):
    # never listed row by row: a 3-row sheet would become a thousand blocks
    _, record = _read(tmp_path, _hiding(tmp_path))
    default = record["units"][0]
    assert default["id"] == "s1"
    assert [r["default_rows"] for r in default["readings"]] == ["hidden", "hidden"]
    shape = cells.Shape(default_rows="hidden", hidden_rows=frozenset({5}))
    assert cells.written(shape, (1_001, 2_000)) == {"default_rows": "hidden"}


def test_a_merged_range_keeps_its_value_once(tmp_path):
    # the cells a merge covers hold nothing: the value is its first cell's
    for reading in both(_shaped(tmp_path)):
        refs = [r["ref"] for r in reading["Data"]["regions"]]
        assert "B1" in refs and not {"C1", "B2", "C2"} & set(refs)


def test_the_record_carries_each_sheets_structure(tmp_path):
    _, record = _read(tmp_path, _shaped(tmp_path))
    data, secret, vault = record["units"]
    for r in data["readings"]:
        assert (r["hidden_rows"], r["hidden_columns"], r["merged"]) == (
            ["2", "7:9"],
            ["C", "E:F"],
            ["B1:C2", "E5:F6"],
        )
        assert "state" not in r
    assert [r["state"] for r in secret["readings"]] == ["hidden", "hidden"]
    assert [r["state"] for r in vault["readings"]] == ["veryHidden", "veryHidden"]


def test_a_block_carries_its_own_rows_merges_and_the_sheets_columns(tmp_path):
    rows = _numbers(range(1, 2_501)).replace(
        '<row r="1500">', '<row r="1500" hidden="1">'
    )
    xlsx = workbook(
        tmp_path / "big.xlsx",
        {"S": rows},
        cols={"S": '<col min="2" max="2" hidden="1"/>'},
        merges={"S": ["A5:A6", "A1000:B1001"]},
    )
    _, record = _read(tmp_path, xlsx)
    shapes = [
        {k: r.get(k) for k in ("hidden_rows", "hidden_columns", "merged")}
        for u in record["units"]
        for r in u["readings"][:1]
    ]
    assert shapes == [
        # a merge belongs to the block its first cell sits in, whatever it spans
        {
            "hidden_rows": None,
            "hidden_columns": ["B"],
            "merged": ["A5:A6", "A1000:B1001"],
        },
        {"hidden_rows": ["1500"], "hidden_columns": ["B"], "merged": None},
        {"hidden_rows": None, "hidden_columns": ["B"], "merged": None},
    ]


@pytest.mark.parametrize(
    "bad",
    [
        {"merges": {"S": ["C2:B1"]}},
        {"merges": {"S": ["B1:XFE2"]}},
        {"states": {"S": "invisible"}},
        {"cols": {"S": '<col min="0" max="2" hidden="1"/>'}},
        {"merges": {"S": ["B2:"]}},
        {"rows": '<row r="0" hidden="1"/>'},
        {"rows": '<row r="2000000" hidden="1"/>'},
    ],
    ids=[
        "a merge backwards",
        "a merge off the grid",
        "an unknown state",
        "a column zero",
        "a merge cut after its colon",
        "a hidden row zero",
        "a hidden row past the grid",
    ],
)
def test_our_reader_names_a_broken_structure_unreadable(tmp_path, bad):
    # R14-11, R14-12: refused here, as openpyxl refuses them — never a block off the grid
    rows = _numbers([1]) + bad.pop("rows", "")
    xlsx = workbook(tmp_path / "b.xlsx", {"S": rows}, **bad)
    with (
        pytest.raises(readers.Unreadable, match="unreadable"),
        sheetml.open_book(xlsx) as book,
    ):
        book.shape("S")


def test_openpyxl_abstains_when_its_sheet_parser_moved(tmp_path, monkeypatch, capsys):
    """Read-only openpyxl keeps no merges, no hidden rows or columns: they
    come from its own sheet parser, which is not public. If a release moves
    it, openpyxl abstains and says why — never a sheet read without them."""
    monkeypatch.delattr(openpyxl_reader._reader, "WorkSheetParser")
    code, record = _read(tmp_path, _shaped(tmp_path))
    assert code == 0
    assert "openpyxl abstains" in capsys.readouterr().err
    assert {r["reader"] for u in record["units"] for r in u["readings"]} == {
        "own SpreadsheetML"
    }


# --- batch-14 review --------------------------------------------------------------


def test_the_last_block_ends_at_the_grids_last_row(tmp_path):
    # R14-2: a block of 1,000 from row 1,048,001 would end past the grid
    xlsx = workbook(tmp_path / "edge.xlsx", {"S": _numbers([1, 1_048_576])})
    _, record = _read(tmp_path, xlsx)
    assert [u["rows"] for u in record["units"]] == [[1, 1_000], [1_048_001, 1_048_576]]


def test_a_block_holding_only_structure_is_listed(tmp_path):
    """R14-3: a hidden row or a merge in rows where no cell sits is still
    read — kept, it says what the sheet hides there (C77 edge)."""
    rows = _numbers([1, 1_500]) + '<row r="3000" hidden="1"/>'
    xlsx = workbook(tmp_path / "s.xlsx", {"S": rows}, merges={"S": ["B5000:C5001"]})
    _, record = _read(tmp_path, xlsx)
    got = [
        (
            u["id"],
            [len(r["regions"]) for r in u["readings"]],
            {
                k: u["readings"][0].get(k)
                for k in ("hidden_rows", "merged")
                if k in u["readings"][0]
            },
        )
        for u in record["units"]
    ]
    assert got == [
        ("s1r1", [1, 1], {}),
        ("s1r1001", [1, 1], {}),
        ("s1r2001", [0, 0], {"hidden_rows": ["3000"]}),
        ("s1r4001", [0, 0], {"merged": ["B5000:C5001"]}),
    ]


@pytest.mark.parametrize(
    "reader", [sheetml, openpyxl_reader], ids=["sheetml", "openpyxl"]
)
def test_a_merge_of_one_cell_is_a_range_of_one(tmp_path, reader):
    # R14-4: rare and harmless — never a reason to give up the workbook
    xlsx = workbook(tmp_path / "m.xlsx", {"S": _numbers([2])}, merges={"S": ["B2"]})
    with reader.open_book(xlsx) as book:
        assert cells.written(book.shape("S")) == {"merged": ["B2:B2"]}


@pytest.mark.parametrize(
    "bad",
    [
        {"cols": {"S": '<col min="3" max="16385" hidden="1"/>'}},
        {"merges": {"S": ["B1:XFE2"]}},
    ],
    ids=["columns past XFD", "a merge past XFD"],
)
def test_openpyxl_abstains_on_a_structure_off_the_grid(tmp_path, bad):
    # R14-4: alone, it would write `C:XFE`, which the notary refuses whole
    xlsx = workbook(tmp_path / "g.xlsx", {"S": _numbers([1])}, **bad)
    with (
        pytest.raises(readers.Unreadable, match="off the grid"),
        openpyxl_reader.open_book(xlsx) as book,
    ):
        book.shape("S")


def test_a_chartsheet_is_listed_and_read_empty_by_both(tmp_path):
    # Gaps 14.x review: both readers' chartsheet branches, through read.py.
    # openpyxl writes it — a chartsheet needs a drawing and a chart part,
    # and these are what any reader of it is tested on, never its cells
    import openpyxl
    from openpyxl.chart import BarChart, Reference

    wb = openpyxl.Workbook()
    wb.active.title = "Data"
    wb.active.append([1])
    chart = BarChart()
    chart.add_data(Reference(wb.active, min_col=1, min_row=1, max_row=1))
    wb.create_chartsheet("Chart1").add_chart(chart)
    wb.save(path := tmp_path / "c.xlsx")
    units = list(read.read_sheets(path))
    assert [(u["id"], u["name"]) for u in units] == [("s1", "Data"), ("s2", "Chart1")]
    assert [r["reader"] for r in units[1]["readings"]] == [
        "own SpreadsheetML",
        "openpyxl",
    ]
    assert all(r["regions"] == [] for r in units[1]["readings"])
