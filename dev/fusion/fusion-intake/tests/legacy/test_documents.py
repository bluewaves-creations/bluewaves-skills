# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""A flowing document read twice (C56 docx row, task 21.2): our own
WordprocessingML reader and python-docx each read every block alone, in
reading order; convert.py renders the library document from our reading."""

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

import read
from document_md import decided, render
from sheets_md import RecordError
from readers import Unreadable, ooxml_docx, python_docx_reader

SCRIPTS = Path(__file__).parent.parent / "scripts"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
STRICT_W = "http://purl.oclc.org/ooxml/wordprocessingml/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
STRICT_R = "http://purl.oclc.org/ooxml/officeDocument/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "application/vnd.openxmlformats-officedocument.wordprocessingml"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
WPS = "http://schemas.microsoft.com/office/word/2010/wordprocessingShape"
MATH = "http://schemas.openxmlformats.org/officeDocument/2006/math"

STYLES = ('<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
          '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>'
          '<w:basedOn w:val="Normal"/><w:pPr><w:outlineLvl w:val="0"/></w:pPr></w:style>'
          # a heading by its name alone, as docx-js writes one
          '<w:style w:type="paragraph" w:styleId="Titre2"><w:name w:val="heading 2"/></w:style>'
          # a heading by outline level, inherited through basedOn
          '<w:style w:type="paragraph" w:styleId="Chapitre"><w:name w:val="Chapitre"/>'
          '<w:basedOn w:val="Heading1"/></w:style>'
          '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/></w:style>'
          '<w:style w:type="paragraph" w:styleId="Puce"><w:name w:val="Puce"/>'
          '<w:pPr><w:numPr><w:numId w:val="3"/></w:numPr></w:pPr></w:style>')


def p(text: str = "", style: str | None = None, ppr: str = "", runs: str | None = None) -> str:
    props = (f'<w:pStyle w:val="{style}"/>' if style else "") + ppr
    body = runs if runs is not None else (f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'
                                          if text else "")
    return f"<w:p>{f'<w:pPr>{props}</w:pPr>' if props else ''}{body}</w:p>"


def tc(*paragraphs: str, props: str = "") -> str:
    return f"<w:tc>{f'<w:tcPr>{props}</w:tcPr>' if props else ''}{''.join(paragraphs) or '<w:p/>'}</w:tc>"


def tbl(*rows: str) -> str:
    return f"<w:tbl><w:tblGrid><w:gridCol/><w:gridCol/><w:gridCol/></w:tblGrid>{''.join(rows)}</w:tbl>"


def tr(*cells: str, props: str = "") -> str:
    return f"<w:tr>{f'<w:trPr>{props}</w:trPr>' if props else ''}{''.join(cells)}</w:tr>"


def docx(path: Path, body: str, styles: str = STYLES, strict: bool = False) -> Path:
    """A document stored part by part, as Word lays one out."""
    w, r = (STRICT_W, STRICT_R) if strict else (W, R)
    parts = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/word/document.xml" ContentType="{CT}.document.main+xml"/>'
            f'<Override PartName="/word/styles.xml" ContentType="{CT}.styles+xml"/></Types>'),
        "_rels/.rels": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PKG}">'
            f'<Relationship Id="rId1" Type="{r}/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"),
        "word/_rels/document.xml.rels": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PKG}">'
            f'<Relationship Id="rIdS" Type="{r}/styles" Target="styles.xml"/>'
            f'<Relationship Id="rIdL" Type="{r}/hyperlink" Target="https://example.org" '
            'TargetMode="External"/></Relationships>'),
        "word/document.xml": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="{w}" '
            f'xmlns:r="{r}" xmlns:mc="{MC}" xmlns:wps="{WPS}" xmlns:m="{MATH}">'
            f"<w:body>{body}<w:sectPr/></w:body></w:document>"),
        "word/styles.xml": (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                            f'<w:styles xmlns:w="{w}">{styles}</w:styles>'),
    }
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return path


def blocks(reading: dict) -> list[tuple[str, str]]:
    return [(r["role"], r["text"]) for r in reading["regions"]]


@pytest.fixture
def make(tmp_path):
    def _make(body: str, **kw) -> Path:
        return docx(tmp_path / "note.docx", body, **kw)
    return _make


# --- our own reader ----------------------------------------------------------

class TestOwnReader:
    def test_names_itself(self, make):
        reading = ooxml_docx.read(make(p("Bonjour")))
        assert {k: reading[k] for k in ("reader", "engine", "lineage")} == {
            "reader": "own WordprocessingML", "engine": "ooxml-docx", "lineage": "ooxml-docx"}

    def test_headings_by_outline_level_by_name_and_through_based_on(self, make):
        reading = ooxml_docx.read(make(p("Bilan", "Heading1") + p("Ventes", "Titre2")
                                       + p("Chapitre un", "Chapitre") + p("Titre", "Title")
                                       + p("Corps")))
        assert blocks(reading) == [("heading 1", "Bilan"), ("heading 2", "Ventes"),
                                   ("heading 1", "Chapitre un"), ("paragraph", "Titre"),
                                   ("paragraph", "Corps")]

    def test_a_direct_outline_level_makes_a_heading(self, make):
        reading = ooxml_docx.read(make(p("Annexe", ppr='<w:outlineLvl w:val="2"/>')
                                       + p("Corps", ppr='<w:outlineLvl w:val="9"/>')))
        assert blocks(reading) == [("heading 3", "Annexe"), ("paragraph", "Corps")]

    def test_list_items_by_numbering_direct_or_from_the_style(self, make):
        num = '<w:numPr><w:ilvl w:val="{}"/><w:numId w:val="1"/></w:numPr>'
        reading = ooxml_docx.read(make(
            p("Un", ppr=num.format(0)) + p("Un a", ppr=num.format(1)) + p("Puce", "Puce")
            # numId 0 takes the numbering away (§17.9.18)
            + p("Plus une liste", ppr='<w:numPr><w:ilvl w:val="0"/><w:numId w:val="0"/></w:numPr>')))
        assert blocks(reading) == [("list 1", "Un"), ("list 2", "Un a"), ("list 1", "Puce"),
                                   ("paragraph", "Plus une liste")]

    def test_run_content_as_python_docx_spells_it(self, make):
        runs = ('<w:r><w:t>a</w:t><w:tab/><w:t>b</w:t><w:br/><w:t>c</w:t><w:br w:type="page"/>'
                '<w:t>d</w:t><w:cr/><w:t>e</w:t><w:noBreakHyphen/><w:t>f</w:t><w:softHyphen/>'
                '<w:t>g</w:t><w:ptab w:relativeTo="margin" w:alignment="right" w:leader="none"/>'
                '<w:t>h</w:t></w:r>')
        assert blocks(ooxml_docx.read(make(p(runs=runs)))) == [("paragraph", "a\tb\ncd\ne-fg\th")]

    def test_every_run_a_paragraph_holds_and_none_it_deleted(self, make):
        runs = ('<w:r><w:t xml:space="preserve">Ventes </w:t></w:r>'
                '<w:ins w:id="1" w:author="a"><w:r><w:t>12 550</w:t></w:r></w:ins>'
                '<w:del w:id="2" w:author="a"><w:r><w:delText>11 000</w:delText></w:r></w:del>'
                '<w:moveFrom w:id="3" w:author="a"><w:r><w:t>parti 8</w:t></w:r></w:moveFrom>'
                '<w:moveTo w:id="4" w:author="a"><w:r><w:t xml:space="preserve"> venu 6</w:t></w:r></w:moveTo>'
                '<w:hyperlink r:id="rIdL"><w:r><w:t xml:space="preserve"> site 42</w:t></w:r></w:hyperlink>'
                '<w:smartTag w:uri="u" w:element="e"><w:r><w:t xml:space="preserve"> tag 7</w:t></w:r></w:smartTag>'
                '<w:fldSimple w:instr="PAGE"><w:r><w:t xml:space="preserve"> champ 9</w:t></w:r></w:fldSimple>'
                '<w:sdt><w:sdtContent><w:r><w:t xml:space="preserve"> contrôle 5</w:t></w:r></w:sdtContent></w:sdt>'
                '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> PAGE </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t xml:space="preserve"> page 3</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r>')
        assert blocks(ooxml_docx.read(make(p(runs=runs)))) == [
            ("paragraph", "Ventes 12 550 venu 6 site 42 tag 7 champ 9 contrôle 5 page 3")]

    def test_an_equation_is_read(self, make):
        runs = ('<w:r><w:t xml:space="preserve">Soit </w:t></w:r>'
                '<m:oMath><m:r><m:t>x=42</m:t></m:r></m:oMath>')
        assert blocks(ooxml_docx.read(make(p(runs=runs)))) == [("paragraph", "Soit x=42")]

    def test_blocks_inside_content_controls_and_custom_xml(self, make):
        body = (f"<w:sdt><w:sdtPr/><w:sdtContent>{p('Dans un contrôle 33')}</w:sdtContent></w:sdt>"
                f'<w:customXml w:element="x">{p("Balisé 4")}</w:customXml>')
        assert blocks(ooxml_docx.read(make(body))) == [("paragraph", "Dans un contrôle 33"),
                                                      ("paragraph", "Balisé 4")]

    def test_an_empty_paragraph_is_no_block(self, make):
        assert blocks(ooxml_docx.read(make(p() + p("  ") + p("Fin")))) == [("paragraph", "Fin")]

    def test_a_text_box_is_read_once_after_its_paragraph(self, make):
        box = ('<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wps:wsp><wps:txbx>'
               f'<w:txbxContent>{p("Encadré 77")}</w:txbxContent></wps:txbx></wps:wsp></w:drawing>'
               '</mc:Choice><mc:Fallback><w:pict><w:txbxContent>'
               f'{p("Encadré 77")}</w:txbxContent></w:pict></mc:Fallback></mc:AlternateContent></w:r>')
        reading = ooxml_docx.read(make(p(runs='<w:r><w:t>Voir</w:t></w:r>' + box) + p("Après")))
        assert blocks(reading) == [("paragraph", "Voir"), ("paragraph", "Encadré 77"),
                                   ("paragraph", "Après")]

    def test_a_table_cell_by_cell_on_its_grid(self, make):
        body = tbl(tr(tc(p("Large"), props='<w:gridSpan w:val="2"/>'), tc(p("C"))),
                   tr(tc(p("Haut 1"), props='<w:vMerge w:val="restart"/>'), tc(p("x 2")),
                      tc(p("y 3"))),
                   # a continued merge holds nothing of its own; a cell of two paragraphs
                   tr(tc(props="<w:vMerge/>"), tc(p("x 4")), tc(p("y 5"), p("y 6"))),
                   # a row starting past the grid's first column
                   tr(tc(p("z 7")), props='<w:gridBefore w:val="2"/>'),
                   tr(tc(), tc(p("vide à gauche")), tc()))
        assert blocks(ooxml_docx.read(make(body))) == [
            ("cell r1c1", "Large"), ("cell r1c3", "C"),
            ("cell r2c1", "Haut 1"), ("cell r2c2", "x 2"), ("cell r2c3", "y 3"),
            ("cell r3c2", "x 4"), ("cell r3c3", "y 5\ny 6"),
            ("cell r4c3", "z 7"), ("cell r5c2", "vide à gauche")]

    def test_a_table_inside_a_cell_is_read_into_it(self, make):
        inner = tbl(tr(tc(p("dedans 1")), tc(p("dedans 2"))))
        body = tbl(tr(tc(p("Avant"), inner)))
        assert blocks(ooxml_docx.read(make(body))) == [("cell r1c1", "Avant\ndedans 1\ndedans 2")]

    def test_each_block_has_a_locator_of_its_own(self, make):
        body = p("Un") + tbl(tr(tc(p("a")), tc(p("b")))) + p("Deux") + tbl(tr(tc(p("c"))))
        refs = [r["ref"] for r in ooxml_docx.read(make(body))["regions"]]
        assert len(set(refs)) == len(refs) == 5
        # a table's cells share its locator, before the cell: the renderer groups them by it
        assert refs[1].split(".")[0] == refs[2].split(".")[0] != refs[4].split(".")[0]

    def test_strict_ooxml_reads_alike(self, make, tmp_path):
        body = p("Bilan 12", "Heading1")
        strict = ooxml_docx.read(docx(tmp_path / "strict.docx", body, strict=True))
        assert blocks(strict) == [("heading 1", "Bilan 12")]

    def test_no_zip_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.docx"
        bad.write_bytes(b"not a zip")
        with pytest.raises(Unreadable, match="unreadable"):
            ooxml_docx.read(bad)

    def test_a_package_with_no_document_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.docx"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("[Content_Types].xml", "<Types/>")
        with pytest.raises(Unreadable, match="no document"):
            ooxml_docx.read(bad)

    def test_broken_xml_is_unreadable(self, make, tmp_path):
        path = make(p("Bilan"))
        broken = tmp_path / "broken.docx"
        with zipfile.ZipFile(path) as src, zipfile.ZipFile(broken, "w") as z:
            for info in src.infolist():
                data = src.read(info)
                z.writestr(info, data[:-20] if info.filename == "word/document.xml" else data)
        with pytest.raises(Unreadable, match="word/document.xml"):
            ooxml_docx.read(broken)


# --- python-docx --------------------------------------------------------------

PLAIN = (p("Bilan 2026", "Heading1") + p("Le chiffre atteint 12 550 €.")
         + p("Un", ppr='<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>')
         + tbl(tr(tc(p("Large"), props='<w:gridSpan w:val="2"/>'), tc(p("C"))),
               tr(tc(p("Haut 1"), props='<w:vMerge w:val="restart"/>'), tc(p("x 2")), tc(p("y 3"))),
               tr(tc(props="<w:vMerge/>"), tc(p("x 4")), tc(p("y 5"), p("y 6"))))
         + f"<w:sdt><w:sdtPr/><w:sdtContent>{p('Dans un contrôle 33')}</w:sdtContent></w:sdt>"
         + p("Fin 99"))


class TestPythonDocx:
    def test_names_itself(self, make):
        reading = python_docx_reader.read(make(p("Bonjour")))
        assert {k: reading[k] for k in ("reader", "engine", "lineage")} == {
            "reader": "python-docx", "engine": "python-docx", "lineage": "python-docx"}

    def test_reads_the_text_our_reader_reads(self, make):
        path = make(PLAIN)
        ours, theirs = ooxml_docx.read(path), python_docx_reader.read(path)
        assert [r["text"] for r in theirs["regions"]] == [r["text"] for r in ours["regions"]]
        assert blocks(theirs)[:2] == [("heading 1", "Bilan 2026"),
                                      ("paragraph", "Le chiffre atteint 12 550 €.")]

    def test_a_merged_cell_is_read_once(self, make):
        path = make(PLAIN)
        cells = [b for b in blocks(python_docx_reader.read(path)) if b[0].startswith("cell")]
        assert cells == [("cell r1c1", "Large"), ("cell r1c3", "C"), ("cell r2c1", "Haut 1"),
                         ("cell r2c2", "x 2"), ("cell r2c3", "y 3"), ("cell r3c2", "x 4"),
                         ("cell r3c3", "y 5\ny 6")]

    def test_it_skips_a_tracked_insertion_as_python_docx_does(self, make):
        # the very loss a second reader is there to show
        runs = ('<w:r><w:t xml:space="preserve">Ventes </w:t></w:r>'
                '<w:ins w:id="1" w:author="a"><w:r><w:t>12 550</w:t></w:r></w:ins>')
        assert blocks(python_docx_reader.read(make(p(runs=runs)))) == [("paragraph", "Ventes ")]

    def test_a_file_python_docx_refuses_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.docx"
        bad.write_bytes(b"not a zip")
        with pytest.raises(Unreadable, match="python-docx"):
            python_docx_reader.read(bad)


# --- read.py ------------------------------------------------------------------

def _read(path: Path, out: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / "read.py"), "--input", str(path),
                           "--out", str(out), "--policy", "local-only", *extra],
                          capture_output=True, text=True, encoding="utf-8")


class TestRead:
    def test_one_document_unit_read_by_both(self, make, tmp_path):
        out = tmp_path / "note.readings.jsonl"
        run = _read(make(PLAIN), out)
        assert run.returncode == 0, run.stderr
        record = read.load_record(out)
        (unit,) = record["units"]
        assert (unit["id"], unit["kind"]) == ("d1", "document")
        assert [r["reader"] for r in unit["readings"]] == ["own WordprocessingML", "python-docx"]
        assert all(set(region) == {"ref", "role", "text"}
                   for r in unit["readings"] for region in r["regions"])

    def test_a_reader_that_fails_abstains_and_says_why(self, make, monkeypatch, capsys):
        def refuse(path):
            raise Unreadable("unreadable (python-docx: refused)")
        monkeypatch.setattr(python_docx_reader, "read", refuse)
        (unit,) = read.read_document(make(PLAIN))
        assert [r["reader"] for r in unit["readings"]] == ["own WordprocessingML"]
        assert "python-docx abstains: unreadable (python-docx: refused)" in capsys.readouterr().err

    def test_no_reader_reading_it_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.docx"
        bad.write_bytes(b"not a zip")
        run = _read(bad, tmp_path / "out.jsonl")
        assert run.returncode == 1
        assert "unreadable" in run.stderr

    def test_no_third_reader_for_a_document(self, make, tmp_path):
        regions = tmp_path / "r.json"
        regions.write_text("[]", encoding="utf-8")
        run = _read(make(PLAIN), tmp_path / "out.jsonl", "--regions", str(regions))
        assert run.returncode == 2
        assert "no third reader for a document" in run.stderr


# --- rendering ----------------------------------------------------------------

def _record(path: Path, regions: list[dict], reader: str = "own WordprocessingML") -> Path:
    meta = {"reader": reader, "engine": "e", "version": "1",
            "lineage": "ooxml-docx" if reader.startswith("own") else "python-docx"}
    lines = [{"schema": "shaping.readings/1", "space": "page-unit-tl", "policy": "local-only",
              "source": {"path": "note.docx", "sha256": "0" * 64}},
             {"id": "d1", "kind": "document", "readings": [meta | {"regions": regions}]},
             {"units": 1}]
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
                    encoding="utf-8")
    return path


def _blocks(*items: tuple[str, str, str]) -> list[dict]:
    return [{"ref": ref, "role": role, "text": text} for ref, role, text in items]


class TestRender:
    def test_headings_paragraphs_and_lists(self, tmp_path):
        record = _record(tmp_path / "r.jsonl", _blocks(
            ("1", "heading 1", "Bilan"), ("2", "paragraph", "Le total : 12 550 €."),
            ("3", "list 1", "Un"), ("4", "list 2", "Un a"), ("5", "list 1", "Deux"),
            ("6", "heading 2", "Suite")))
        assert render(record) == ("<!-- document 1 -->\n\n# Bilan\n\nLe total : 12 550 €.\n\n"
                                  "- Un\n  - Un a\n- Deux\n\n## Suite\n")

    def test_text_that_markdown_would_read_as_markup_stays_text(self, tmp_path):
        record = _record(tmp_path / "r.jsonl", _blocks(
            ("1", "paragraph", "# pas un titre"), ("2", "paragraph", "1. pas une liste"),
            ("3", "paragraph", "<!-- page 3 --> & <b>"), ("4", "paragraph", "    retrait"),
            ("5", "paragraph", "ligne\nsuivante"), ("6", "paragraph", "- tiret\n> cité")))
        assert render(record) == (
            "<!-- document 1 -->\n\n\\# pas un titre\n\n1\\. pas une liste\n\n"
            "&lt;!-- page 3 --> &amp; &lt;b>\n\nretrait\n\nligne\\\nsuivante\n\n"
            "\\- tiret\\\n\\> cité\n")

    def test_a_table_on_its_grid(self, tmp_path):
        record = _record(tmp_path / "r.jsonl", _blocks(
            ("1", "paragraph", "Avant"),
            ("t1.r1c1", "cell r1c1", "Large"), ("t1.r1c3", "cell r1c3", "C"),
            ("t1.r2c1", "cell r2c1", "Haut | 1"), ("t1.r2c2", "cell r2c2", "x 2"),
            ("t1.r3c3", "cell r3c3", "y 5\ny 6"),
            ("t2.r1c1", "cell r1c1", "seul")))
        assert render(record) == (
            "<!-- document 1 -->\n\nAvant\n\n"
            "| Large |  | C |\n| --- | --- | --- |\n| Haut \\| 1 | x 2 |  |\n|  |  | y 5<br>y 6 |\n\n"
            "| seul |\n| --- |\n")

    def test_python_docx_renders_when_our_reader_abstained(self, tmp_path):
        record = _record(tmp_path / "r.jsonl", _blocks(("b1", "paragraph", "Seul lu")),
                         reader="python-docx")
        assert render(record) == "<!-- document 1 -->\n\nSeul lu\n"

    def test_a_document_nobody_read_is_its_marker_alone(self, tmp_path):
        path = tmp_path / "r.jsonl"
        lines = [{"schema": "shaping.readings/1", "space": "page-unit-tl", "policy": "local-only",
                  "source": {"path": "note.docx", "sha256": "0" * 64}},
                 {"id": "d1", "kind": "document", "readings": []}, {"units": 1}]
        path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        assert render(path) == "<!-- document 1 -->\n"


# --- convert.py ---------------------------------------------------------------

def test_convert_renders_a_docx_from_its_readings(make, tmp_path):
    source = make(PLAIN)
    readings = tmp_path / "note.readings.jsonl"
    assert _read(source, readings).returncode == 0
    out = tmp_path / "out"
    run = subprocess.run([sys.executable, str(SCRIPTS / "convert.py"), "--input", str(source),
                          "--readings", str(readings), "--output", str(out),
                          "--project-root", str(tmp_path), "--no-report"],
                         capture_output=True, text=True, encoding="utf-8",
                         env={"SOURCE_DATE_EPOCH": "1791331200", "PATH": "/usr/bin:/bin"})
    assert run.returncode == 0, run.stdout + run.stderr
    text = (out / "note.md").read_text(encoding="utf-8")
    assert f"readings_sha256: {hashlib.sha256(readings.read_bytes()).hexdigest()}\n" in text
    assert "source_file: note.docx\n" in text
    assert "\n<!-- document 1 -->\n\n# Bilan 2026\n\nLe chiffre atteint 12 550 €.\n\n- Un\n" in text
    assert "| Large |  | C |\n" in text
    assert text.endswith("Dans un contrôle 33\n\nFin 99\n")


class TestReviewBatch21:
    def test_python_docx_abstains_on_a_part_it_cannot_parse(self, make, tmp_path):
        # R21-1: lxml's XMLSyntaxError is no ValueError — it escaped as a traceback
        path = make(PLAIN)
        broken = tmp_path / "broken.docx"
        with zipfile.ZipFile(path) as src, zipfile.ZipFile(broken, "w") as z:
            for info in src.infolist():
                data = src.read(info)
                z.writestr(info, data[:-30] if info.filename == "word/document.xml" else data)
        with pytest.raises(Unreadable, match="python-docx"):
            python_docx_reader.read(broken)

    def test_python_docx_abstains_on_a_document_with_no_body(self, tmp_path):
        path = docx(tmp_path / "note.docx", "")
        with zipfile.ZipFile(path) as src:
            parts = {i.filename: src.read(i) for i in src.infolist()}
        parts["word/document.xml"] = parts["word/document.xml"].replace(
            b"<w:body><w:sectPr/></w:body>", b"")
        with zipfile.ZipFile(path, "w") as z:
            for name, data in parts.items():
                z.writestr(name, data)
        with pytest.raises(Unreadable, match="no body"):
            python_docx_reader.read(path)


class TestEscapedAsMarkdownReadsIt:
    """R21-10: what CommonMark would read as markup is escaped, and only that:
    a figure opening a line stays the figure a search finds."""

    @pytest.mark.parametrize("text, shown", [
        ("4.9 % de hausse", "4.9 % de hausse"), ("-5 % sur un an", "-5 % sur un an"),
        ("#5 du classement", "#5 du classement"), ("+3 points", "+3 points"),
        ("- tiret", "\\- tiret"), ("* étoile", "\\* étoile"), ("+ plus", "\\+ plus"),
        ("1. un", "1\\. un"), ("2) deux", "2\\) deux"), ("## titre", "\\## titre"),
        ("---", "\\---"), ("===", "\\==="), ("_ _ _", "\\_ _ _"),
        ("```code", "\\```code"), ("~~~", "\\~~~"), ("> cité", "\\> cité"),
        ("| a | b |", "\\| a | b |"),
        # a link reference definition vanishes, a remote image is fetched on view
        ("[1]: https://example.com/source", "\\[1]: https://example.com/source"),
        ("Voir ![logo](https://tracker.example/p.png)", "Voir !\\[logo](https://tracker.example/p.png)"),
    ])
    def test_a_paragraph(self, tmp_path, text, shown):
        record = _record(tmp_path / "r.jsonl", _blocks(("1", "paragraph", text)))
        assert render(record) == f"<!-- document 1 -->\n\n{shown}\n"


# --- a verdict rendered over its stretch (R21-3) ----------------------------------

OURS = {"reader": "own WordprocessingML", "engine": "ooxml-docx", "version": "1",
        "lineage": "ooxml-docx"}
THEIRS = {"reader": "python-docx", "engine": "python-docx", "version": "1.2.0",
          "lineage": "python-docx"}


def _two(path: Path, ours: list[dict], theirs: list[dict]) -> Path:
    lines = [{"schema": "shaping.readings/1", "space": "page-unit-tl", "policy": "local-only",
              "source": {"path": "note.docx", "sha256": "0" * 64}},
             {"id": "d1", "kind": "document",
              "readings": [OURS | {"regions": ours}, THEIRS | {"regions": theirs}]},
             {"units": 1}]
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
                    encoding="utf-8")
    return path


def _verified(path: Path, *judged: dict) -> Path:
    path.write_text(json.dumps({"schema": "shaping.verification/1", "document": "note.md",
                                "source": {"path": "note.docx", "sha256": "0" * 64},
                                "units": [{"id": "d1", "kind": "document",
                                           "judged": list(judged)}]}), encoding="utf-8")
    return path


def _judged(ref, reader, blocks, before=None, overruled=False):
    return {"ref": ref, "verdict": reader, "value": "", "by": "human", "who": "Ada",
            "overruled": overruled, "blocks": blocks, **({"before": before} if before else {})}


class TestRenderedVerdicts:
    def test_a_verdict_for_the_other_reader_renders_its_blocks_over_the_stretch(self, tmp_path):
        record = _two(tmp_path / "r.jsonl",
                      _blocks(("1", "heading 1", "Bilan"), ("2", "paragraph", "Total  €"),
                              ("3", "paragraph", "Fin")),
                      _blocks(("b1", "heading 1", "Bilan"), ("b2", "paragraph", "Total 12 €"),
                              ("b3", "paragraph", "Fin")))
        verified = _verified(tmp_path / "v.json", _judged(
            "2", "python-docx", {"own WordprocessingML": ["2"], "python-docx": ["b2"]}))
        decisions = decided(record, verified)
        assert decisions == [{"unit": "d1", "place": "2", "reader": "python-docx"}]
        # the shown reading keeps its role, the picked reader gives the text
        assert render(record, verified) == ("<!-- document 1 -->\n\n# Bilan\n\nTotal 12 €\n\n"
                                            "Fin\n")

    def test_a_stretch_the_shown_reader_never_read_is_put_where_it_stands(self, tmp_path):
        record = _two(tmp_path / "r.jsonl",
                      _blocks(("1", "paragraph", "Un"), ("2", "paragraph", "Trois")),
                      _blocks(("b1", "paragraph", "Un"), ("b2", "paragraph", "Deux 2"),
                              ("b3", "paragraph", "Trois")))
        verified = _verified(tmp_path / "v.json", _judged(
            "+b2", "python-docx", {"own WordprocessingML": [], "python-docx": ["b2"]},
            {"own WordprocessingML": "2"}))
        assert render(record, verified) == "<!-- document 1 -->\n\nUn\n\nDeux 2\n\nTrois\n"

    def test_a_stretch_cut_apart_renders_the_picked_blocks_whole(self, tmp_path):
        record = _two(tmp_path / "r.jsonl",
                      _blocks(("1", "paragraph", "Un 1 deux 3")),
                      _blocks(("b1", "list 1", "Un 1"), ("b2", "list 1", "deux 2")))
        verified = _verified(tmp_path / "v.json", _judged(
            "1", "python-docx", {"own WordprocessingML": ["1"], "python-docx": ["b1", "b2"]}))
        assert render(record, verified) == "<!-- document 1 -->\n\n- Un 1\n- deux 2\n"

    def test_a_verdict_for_the_shown_reader_or_overruled_changes_nothing(self, tmp_path):
        record = _two(tmp_path / "r.jsonl", _blocks(("1", "paragraph", "Total 12 €")),
                      _blocks(("b1", "paragraph", "Total  €")))
        span = {"own WordprocessingML": ["1"], "python-docx": ["b1"]}
        verified = _verified(tmp_path / "v.json", _judged("1", "own WordprocessingML", span),
                             _judged("1", "python-docx", span, overruled=True))
        assert decided(record, verified) == []
        assert render(record, verified) == render(record)

    def test_a_verdict_naming_a_block_the_readings_lack_is_refused(self, tmp_path):
        record = _two(tmp_path / "r.jsonl", _blocks(("1", "paragraph", "Un")),
                      _blocks(("b1", "paragraph", "Un 1")))
        verified = _verified(tmp_path / "v.json", _judged(
            "1", "python-docx", {"own WordprocessingML": ["1"], "python-docx": ["b9"]}))
        with pytest.raises(RecordError, match="b9"):
            render(record, verified)


def test_convert_names_the_reading_shown_and_the_decisions_rendered(make, tmp_path):
    source = make(p(runs='<w:r><w:t xml:space="preserve">Ventes </w:t></w:r>'
                    '<w:ins w:id="1" w:author="a"><w:r><w:t>12 550</w:t></w:r></w:ins>'))
    readings = tmp_path / "note.readings.jsonl"
    assert _read(source, readings).returncode == 0
    sha = json.loads(readings.read_text(encoding="utf-8").splitlines()[0])["source"]["sha256"]
    verified = tmp_path / "note.json"
    verified.write_text(json.dumps({"schema": "shaping.verification/1", "document": "note.md",
                                    "source": {"path": "note.docx", "sha256": sha},
                                    "units": [{"id": "d1", "kind": "document", "judged": [
                                        _judged("1", "python-docx",
                                                {"own WordprocessingML": ["1"],
                                                 "python-docx": ["b1"]})]}]}), encoding="utf-8")
    out = tmp_path / "out"
    run = subprocess.run([sys.executable, str(SCRIPTS / "convert.py"), "--input", str(source),
                          "--readings", str(readings), "--verification", str(verified),
                          "--output", str(out), "--project-root", str(tmp_path), "--no-report"],
                         capture_output=True, text=True, encoding="utf-8")
    assert run.returncode == 0, run.stdout + run.stderr
    text = (out / "note.md").read_text(encoding="utf-8")
    assert "rendered_from: own WordprocessingML\n" in text
    assert "decided:\n- unit: d1\n  place: '1'\n  reader: python-docx\n" in text
    assert text.endswith("<!-- document 1 -->\n\nVentes\n")


class TestReviewBatch21b:
    def test_a_cell_decided_for_the_other_reader_stays_in_its_table(self, tmp_path):
        # R21b-2: the picked cell kept its reader's table locator and cut the table in three
        record = _two(tmp_path / "r.jsonl",
                      _blocks(("t2.r1c1", "cell r1c1", "Région"), ("t2.r1c2", "cell r1c2", "Ventes"),
                              ("t2.r2c1", "cell r2c1", "Nord"), ("t2.r3c1", "cell r3c1", "Sud"),
                              ("t2.r3c2", "cell r3c2", "5 350")),
                      _blocks(("b2.r1c1", "cell r1c1", "Région"), ("b2.r1c2", "cell r1c2", "Ventes"),
                              ("b2.r2c1", "cell r2c1", "Nord"), ("b2.r2c2", "cell r2c2", "7 200"),
                              ("b2.r3c1", "cell r3c1", "Sud"), ("b2.r3c2", "cell r3c2", "5 350")))
        verified = _verified(tmp_path / "v.json", _judged(
            "+b2.r2c2", "python-docx", {"own WordprocessingML": [], "python-docx": ["b2.r2c2"]},
            {"own WordprocessingML": "t2.r3c1"}))
        assert render(record, verified) == (
            "<!-- document 1 -->\n\n| Région | Ventes |\n| --- | --- |\n| Nord | 7 200 |\n"
            "| Sud | 5 350 |\n")

    def test_an_image_stays_text_in_a_heading_and_a_cell(self, tmp_path):
        # R21b-7
        record = _record(tmp_path / "r.jsonl", _blocks(
            ("1", "heading 1", "Bilan ![p](https://tracker.example/h.png)"),
            ("t2.r1c1", "cell r1c1", "![c](https://tracker.example/c.png)")))
        assert render(record) == ("<!-- document 1 -->\n\n# Bilan !\\[p](https://tracker.example/h.png)"
                                  "\n\n| !\\[c](https://tracker.example/c.png) |\n| --- |\n")

    def test_python_docx_abstains_on_a_document_part_it_cannot_place(self, make, tmp_path,
                                                                     monkeypatch):
        # R21b-5: a document element python-docx knows no body of
        class Bare:
            element = object()
        monkeypatch.setattr(python_docx_reader.docx, "Document", lambda path: Bare())
        with pytest.raises(Unreadable, match="no body"):
            python_docx_reader.read(make(PLAIN))


class TestReviewBatch21c:
    def test_a_picked_cell_never_takes_a_place_the_body_shows(self, tmp_path):
        # R21c-1: striprtf numbers cells as they come, pandoc keeps spans — the
        # picked r2c3 was pandoc's `57 %`, and the table kept one of the two
        record = _two(tmp_path / "r.jsonl",
                      _blocks(("t1.r1c1", "cell r1c1", "Région"), ("t1.r1c3", "cell r1c3", "Part"),
                              ("t1.r2c1", "cell r2c1", "Nord"), ("t1.r2c3", "cell r2c3", "57 %")),
                      _blocks(("b1.r1c1", "cell r1c1", "Région"), ("b1.r1c2", "cell r1c2", "Part"),
                              ("b1.r2c1", "cell r2c1", "Nord"), ("b1.r2c2", "cell r2c2", "57 %"),
                              ("b1.r2c3", "cell r2c3", "7 200")))
        verified = _verified(tmp_path / "v.json", _judged(
            "+b1.r2c3", "python-docx", {"own WordprocessingML": [], "python-docx": ["b1.r2c3"]}))
        body = render(record, verified)
        assert "57 %" in body and "7 200" in body
