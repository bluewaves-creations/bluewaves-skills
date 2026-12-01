# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""odt and rtf read twice (C56 odt and rtf rows, task 21.3): an odt by our
own ODF reader and pandoc, an rtf by striprtf and pandoc — each block in
reading order, one region each, as a docx's readers lay them out."""

import shutil
import zipfile
from pathlib import Path

import pytest

import read
from document_md import render
from readers import Unreadable, odf_text, pandoc, striprtf_reader

needs_pandoc = pytest.mark.skipif(
    shutil.which("pandoc") is None, reason="pandoc not on PATH"
)

NS = (
    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
    'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
    'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
    'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
    'xmlns:xlink="http://www.w3.org/1999/xlink" '
    'xmlns:loext="urn:org:documentfoundation:names:experimental:office:xmlns:loext:1.0"'
)


def odt(
    path: Path, body: str, mimetype: str = "application/vnd.oasis.opendocument.text"
) -> Path:
    """An OpenDocument text package: its mimetype first and stored (ODF 1.3 Part 2 §3.3)."""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), mimetype)
        z.writestr(
            "META-INF/manifest.xml",
            (
                '<?xml version="1.0" encoding="UTF-8"?><manifest:manifest '
                'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
                f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{mimetype}"/>'
                '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
                '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'
                "</manifest:manifest>"
            ),
        )
        z.writestr(
            "content.xml",
            (
                f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {NS} office:version="1.3">'
                f"<office:body><office:text>{body}</office:text></office:body></office:document-content>"
            ),
        )
        z.writestr(
            "styles.xml",
            (
                f'<?xml version="1.0" encoding="UTF-8"?><office:document-styles {NS} '
                'office:version="1.3"><office:styles/></office:document-styles>'
            ),
        )
    return path


def p(text: str) -> str:
    return f"<text:p>{text}</text:p>"


def blocks(reading: dict) -> list[tuple[str, str]]:
    return [(r["role"], r["text"]) for r in reading["regions"]]


@pytest.fixture
def make(tmp_path):
    def _make(body: str, **kw) -> Path:
        return odt(tmp_path / "note.odt", body, **kw)

    return _make


TABLE = (
    '<table:table><table:table-column table:number-columns-repeated="3"/>'
    "<table:table-header-rows><table:table-row>"
    f"<table:table-cell>{p('Région')}</table:table-cell>"
    f"<table:table-cell>{p('Ventes')}</table:table-cell>"
    f"<table:table-cell>{p('Part')}</table:table-cell></table:table-row></table:table-header-rows>"
    "<table:table-row>"
    f'<table:table-cell table:number-rows-spanned="2">{p("Nord")}</table:table-cell>'
    f"<table:table-cell>{p('7 200')}</table:table-cell>"
    f"<table:table-cell>{p('57 %')}</table:table-cell></table:table-row>"
    "<table:table-row><table:covered-table-cell/>"
    f"<table:table-cell>{p('5 350')}</table:table-cell>"
    f"<table:table-cell>{p('43 %')}</table:table-cell></table:table-row>"
    "<table:table-row>"
    f'<table:table-cell table:number-columns-spanned="2">{p("Total")}</table:table-cell>'
    f"<table:covered-table-cell/><table:table-cell>{p('100 %')}</table:table-cell>"
    "</table:table-row></table:table>"
)
NOTE = (
    '<text:h text:outline-level="1">Bilan 2026</text:h>'
    + p(
        "Le chiffre d&apos;affaires atteint 12<text:s/>550 €, en hausse de "
        '<text:span text:style-name="T1">4,9 %</text:span>.'
    )
    + '<text:h text:outline-level="2">Priorités</text:h>'
    + "<text:list><text:list-item>"
    + p("Ouvrir 3 magasins")
    + "<text:list><text:list-item>"
    + p("dont 1 à Lille")
    + "</text:list-item></text:list>"
    + "</text:list-item><text:list-item>"
    + p("Réduire les délais de 12 %")
    + "</text:list-item></text:list>"
    + p(
        'Détail en ligne : <text:a xlink:href="https://example.org/bilan">bilan 2026</text:a>'
    )
    + TABLE
    + p("Validé le 2 octobre 2026.")
)


# --- our own ODF reader -------------------------------------------------------


class TestOdf:
    def test_names_itself(self, make):
        reading = odf_text.read(make(p("Bonjour")))
        assert {k: reading[k] for k in ("reader", "engine", "lineage")} == {
            "reader": "own ODF",
            "engine": "odf-text",
            "lineage": "odf-text",
        }

    def test_headings_paragraphs_and_lists(self, make):
        assert blocks(odf_text.read(make(NOTE)))[:6] == [
            ("heading 1", "Bilan 2026"),
            (
                "paragraph",
                "Le chiffre d'affaires atteint 12 550 €, en hausse de 4,9 %.",
            ),
            ("heading 2", "Priorités"),
            ("list 1", "Ouvrir 3 magasins"),
            ("list 2", "dont 1 à Lille"),
            ("list 1", "Réduire les délais de 12 %"),
        ]

    def test_a_table_on_its_grid(self, make):
        cells = [b for b in blocks(odf_text.read(make(TABLE)))]
        assert cells == [
            ("cell r1c1", "Région"),
            ("cell r1c2", "Ventes"),
            ("cell r1c3", "Part"),
            ("cell r2c1", "Nord"),
            ("cell r2c2", "7 200"),
            ("cell r2c3", "57 %"),
            ("cell r3c2", "5 350"),
            ("cell r3c3", "43 %"),
            ("cell r4c1", "Total"),
            ("cell r4c3", "100 %"),
        ]

    def test_spaces_tabs_and_breaks(self, make):
        body = p(
            'a<text:s text:c="3"/>b<text:tab/>c<text:line-break/>d<text:soft-page-break/>e'
        )
        assert blocks(odf_text.read(make(body))) == [("paragraph", "a   b\tc\nde")]

    def test_what_is_no_text_of_the_paragraph(self, make):
        body = p(
            'Voir<text:note text:note-class="footnote"><text:note-citation>1</text:note-citation>'
            "<text:note-body>" + p("Note 44") + "</text:note-body></text:note> la suite"
            "<office:annotation><text:p>Commentaire 8</text:p></office:annotation>."
        )
        assert blocks(odf_text.read(make(body))) == [("paragraph", "Voir la suite.")]

    def test_an_element_it_does_not_know_still_gives_its_text(self, make):
        # LibreOffice's content control: pandoc drops the paragraph, we never do
        body = p(
            '<loext:content-control loext:plain-text="true">Validé 2026</loext:content-control>'
        )
        assert blocks(odf_text.read(make(body))) == [("paragraph", "Validé 2026")]

    def test_a_tracked_deletion_is_no_text(self, make):
        body = (
            '<text:tracked-changes><text:changed-region text:id="c1"><text:deletion>'
            + p("supprimé 11 000")
            + "</text:deletion></text:changed-region></text:tracked-changes>"
            + p('Ventes <text:change text:change-id="c1"/>12 550')
        )
        assert blocks(odf_text.read(make(body))) == [("paragraph", "Ventes 12 550")]

    def test_a_section_and_a_table_of_contents_give_their_content_not_their_template(
        self, make
    ):
        body = (
            '<text:section text:name="S1">' + p("Dans la section 3") + "</text:section>"
            "<text:table-of-content><text:table-of-content-source>"
            "<text:index-title-template>Sommaire</text:index-title-template>"
            "</text:table-of-content-source><text:index-body>"
            + p("Bilan 2026\t1")
            + "</text:index-body></text:table-of-content>"
        )
        assert blocks(odf_text.read(make(body))) == [
            ("paragraph", "Dans la section 3"),
            ("paragraph", "Bilan 2026\t1"),
        ]

    def test_a_text_box_is_read_after_its_paragraph(self, make):
        body = p(
            "Voir<draw:frame><draw:text-box>"
            + p("Encadré 77")
            + "</draw:text-box></draw:frame>"
        ) + p("Après")
        assert blocks(odf_text.read(make(body))) == [
            ("paragraph", "Voir"),
            ("paragraph", "Encadré 77"),
            ("paragraph", "Après"),
        ]

    def test_no_zip_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.odt"
        bad.write_bytes(b"not a zip")
        with pytest.raises(Unreadable, match="unreadable"):
            odf_text.read(bad)

    def test_a_package_with_no_text_body_is_unreadable(self, tmp_path):
        # a spreadsheet named .odt: its body is office:spreadsheet
        bad = tmp_path / "note.odt"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet")
            z.writestr(
                "content.xml",
                f"<office:document-content {NS}><office:body>"
                "<office:spreadsheet/></office:body></office:document-content>",
            )
        with pytest.raises(Unreadable, match="no text body"):
            odf_text.read(bad)

    def test_a_package_with_no_content_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.odt"
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        with pytest.raises(Unreadable, match="no part content.xml"):
            odf_text.read(bad)


# --- striprtf ------------------------------------------------------------------

RTF = (
    r"{\rtf1\ansi\ansicpg1252\deff0{\fonttbl{\f0 Arial;}}"
    r"{\pard Bilan 2026\par}"
    r"{\pard Le chiffre d'affaires atteint 12 550 \'80, en hausse de 4,9 %.\par}"
    r"{\pard Ouvrir 3 magasins\par}"
    r"\trowd\cellx1000\cellx2000\cellx3000"
    r"\pard\intbl R\'e9gion\cell Ventes\cell Part\cell\row"
    r"\trowd\cellx1000\cellx2000\cellx3000"
    r"\pard\intbl Nord\cell 7 200\cell 57 %\cell\row"
    r"\trowd\cellx1000\cellx2000\cellx3000"
    r"\pard\intbl \cell 5 350\cell 43 %\cell\row"
    r"{\pard Valid\'e9 le 2 octobre 2026.\par}}"
)


class TestStriprtf:
    def _read(self, tmp_path, text: str = RTF, encoding: str = "ascii"):
        path = tmp_path / "note.rtf"
        path.write_bytes(text.encode(encoding))
        return striprtf_reader.read(path)

    def test_names_itself(self, tmp_path):
        reading = self._read(tmp_path)
        assert {k: reading[k] for k in ("reader", "engine", "lineage")} == {
            "reader": "striprtf",
            "engine": "striprtf",
            "lineage": "striprtf",
        }

    def test_paragraphs_and_a_table_row_by_row(self, tmp_path):
        assert blocks(self._read(tmp_path)) == [
            ("paragraph", "Bilan 2026"),
            (
                "paragraph",
                "Le chiffre d'affaires atteint 12 550 €, en hausse de 4,9 %.",
            ),
            ("paragraph", "Ouvrir 3 magasins"),
            ("cell r1c1", "Région"),
            ("cell r1c2", "Ventes"),
            ("cell r1c3", "Part"),
            ("cell r2c1", "Nord"),
            ("cell r2c2", "7 200"),
            ("cell r2c3", "57 %"),
            ("cell r3c2", "5 350"),
            ("cell r3c3", "43 %"),
            ("paragraph", "Validé le 2 octobre 2026."),
        ]

    def test_no_rtf_header_is_unreadable(self, tmp_path):
        with pytest.raises(Unreadable, match="no RTF header"):
            self._read(tmp_path, "Bilan 2026")

    def test_a_byte_its_code_page_cannot_decode_is_unreadable(self, tmp_path):
        # cp1252 leaves 0x81 unassigned: no character is a guess
        with pytest.raises(Unreadable, match="unreadable"):
            self._read(tmp_path, r"{\rtf1\ansi\ansicpg1252 Bilan \'81}")


# --- pandoc --------------------------------------------------------------------


@needs_pandoc
class TestPandoc:
    def test_names_itself_and_its_version(self, make):
        reading = pandoc.read(make(p("Bonjour")))
        assert {k: reading[k] for k in ("reader", "engine", "lineage")} == {
            "reader": "pandoc",
            "engine": "pandoc",
            "lineage": "pandoc",
        }
        assert reading["version"][0].isdigit()

    def test_reads_an_odt_as_our_reader_does(self, make):
        path = make(NOTE)
        ours, theirs = odf_text.read(path), pandoc.read(path)
        assert [r["text"].replace("  ", " ") for r in theirs["regions"]] == [
            r["text"] for r in ours["regions"]
        ]

    def test_reads_an_rtf_as_striprtf_does(self, tmp_path):
        path = tmp_path / "note.rtf"
        path.write_bytes(RTF.encode("ascii"))
        theirs = [r["text"] for r in pandoc.read(path)["regions"]]
        assert theirs == [r["text"] for r in striprtf_reader.read(path)["regions"]]

    def test_a_file_pandoc_cannot_read_is_unreadable(self, tmp_path):
        bad = tmp_path / "note.odt"
        bad.write_bytes(b"not a zip")
        with pytest.raises(Unreadable, match="pandoc"):
            pandoc.read(bad)


# --- read.py and the rendering ---------------------------------------------------


class TestRead:
    @needs_pandoc
    def test_an_odt_is_one_document_read_by_both(self, make):
        (unit,) = read.read_document(make(NOTE))
        assert (unit["id"], unit["kind"]) == ("d1", "document")
        assert [r["reader"] for r in unit["readings"]] == ["own ODF", "pandoc"]

    @needs_pandoc
    def test_an_rtf_is_one_document_read_by_both(self, tmp_path):
        path = tmp_path / "note.rtf"
        path.write_bytes(RTF.encode("ascii"))
        (unit,) = read.read_document(path)
        assert [r["reader"] for r in unit["readings"]] == ["striprtf", "pandoc"]

    def test_without_pandoc_one_reader_reads_and_says_why(
        self, make, monkeypatch, capsys
    ):
        monkeypatch.setattr(pandoc, "available", lambda: False)
        (unit,) = read.read_document(make(NOTE))
        assert [r["reader"] for r in unit["readings"]] == ["own ODF"]
        assert (
            "pandoc is not installed: own ODF reads it alone" in capsys.readouterr().err
        )


def test_an_rtf_renders_from_pandoc_where_it_read(tmp_path):
    import json

    record = tmp_path / "r.jsonl"
    flat = {
        "reader": "striprtf",
        "engine": "striprtf",
        "version": "0.0.33",
        "lineage": "striprtf",
        "regions": [{"ref": "1", "role": "paragraph", "text": "• Un"}],
    }
    shaped = {
        "reader": "pandoc",
        "engine": "pandoc",
        "version": "3.12",
        "lineage": "pandoc",
        "regions": [{"ref": "b1", "role": "list 1", "text": "Un"}],
    }
    lines = [
        {
            "schema": "fusion.readings/1",
            "space": "page-unit-tl",
            "source": {"path": "note.rtf", "sha256": "0" * 64},
        },
        {"id": "d1", "kind": "document", "readings": [flat, shaped]},
        {"units": 1},
    ]
    record.write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
        encoding="utf-8",
    )
    assert render(record) == "<!-- document 1 -->\n\n- Un\n"


class TestReviewBatch21:
    def test_a_repeated_row_past_the_grid_is_too_large_to_read(self, make):
        # R21-7: a 3 KB file asking a row 10^8 times
        row = (
            '<table:table><table:table-row table:number-rows-repeated="100000000">'
            f"<table:table-cell>{p('x 1')}</table:table-cell></table:table-row></table:table>"
        )
        with pytest.raises(Unreadable, match="too large to read"):
            odf_text.read(make(row))

    def test_a_repeated_column_past_the_grid_is_too_large_to_read(self, make):
        row = (
            "<table:table><table:table-row><table:table-cell "
            f'table:number-columns-repeated="20000">{p("x 1")}</table:table-cell>'
            "</table:table-row></table:table>"
        )
        with pytest.raises(Unreadable, match="too large to read"):
            odf_text.read(make(row))

    def test_a_repeated_cell_is_each_column_it_fills(self, make):
        row = (
            '<table:table><table:table-row table:number-rows-repeated="2"><table:table-cell '
            f'table:number-columns-repeated="2">{p("x 1")}</table:table-cell>'
            "</table:table-row></table:table>"
        )
        assert blocks(odf_text.read(make(row))) == [
            ("cell r1c1", "x 1"),
            ("cell r1c2", "x 1"),
            ("cell r2c1", "x 1"),
            ("cell r2c2", "x 1"),
        ]

    def test_a_tracked_deletion_in_an_rtf_is_no_text(self, tmp_path):
        # R21-6: `\deleted` text was read as the document's, by both readers
        path = tmp_path / "note.rtf"
        path.write_bytes(
            rb"{\rtf1\ansi\ansicpg1252{\*\revtbl{Unknown;}{Reviewer;}}"
            rb"\pard Le total atteint {\deleted\revauth1 12 550} {\revised 13 100}"
            rb" euros.\par\pard Puis \deleted retir\'e9 4\deleted0 gard\'e9 5.\par}"
        )
        assert [r["text"] for r in striprtf_reader.read(path)["regions"]] == [
            "Le total atteint  13 100 euros.",
            "Puis gardé 5.",
        ]

    @needs_pandoc
    def test_pandoc_abstains_on_a_tracked_rtf_deletion(self, tmp_path):
        # it reads a deletion as struck text, which a strike also is: it cannot tell
        path = tmp_path / "note.rtf"
        path.write_bytes(rb"{\rtf1\ansi Le total {\deleted 12 550} 13 100.\par}")
        with pytest.raises(Unreadable, match="tracked deletion"):
            pandoc.read(path)

    @needs_pandoc
    def test_pandoc_abstains_on_a_code_page_it_cannot_decode(self, tmp_path):
        # R21-5: pandoc 3.12 reads cp1251 as cp1252 and only warns
        path = tmp_path / "note.rtf"
        path.write_bytes(rb"{\rtf1\ansi\ansicpg1251 \'c4\'e0 5\par}")
        with pytest.raises(Unreadable, match="code page 1251"):
            pandoc.read(path)
        assert [r["text"] for r in striprtf_reader.read(path)["regions"]] == ["Да 5"]

    @needs_pandoc
    def test_a_path_like_an_option_is_still_a_path(self, tmp_path, monkeypatch):
        # R21-14
        monkeypatch.chdir(tmp_path)
        path = Path("-note.rtf")
        path.write_bytes(rb"{\rtf1\ansi Bilan 12\par}")
        assert [r["text"] for r in pandoc.read(path)["regions"]] == ["Bilan 12"]


def test_a_figure_caption_is_read():
    # R21-11: a Figure's caption, as a Table's
    tree = [
        {
            "t": "Figure",
            "c": [
                ["", [], []],
                [
                    None,
                    [
                        {
                            "t": "Plain",
                            "c": [
                                {"t": "Str", "c": "Graphique"},
                                {"t": "Space"},
                                {"t": "Str", "c": "3"},
                            ],
                        }
                    ],
                ],
                [{"t": "Plain", "c": [{"t": "Str", "c": "corps"}]}],
            ],
        }
    ]
    assert [r["text"] for r in pandoc._Blocks(tree).regions] == ["Graphique 3", "corps"]


class TestReviewBatch21b:
    def test_cells_repeated_both_ways_stop_at_a_budget_of_copies(self, make):
        # R21b-1: 100 columns × 30,000 rows passed both caps, near 1 GB
        row = (
            '<table:table><table:table-row table:number-rows-repeated="30000"><table:table-cell '
            f'table:number-columns-repeated="100">{p("x 1")}</table:table-cell>'
            "</table:table-row></table:table>"
        )
        with pytest.raises(Unreadable, match="too large to read"):
            odf_text.read(make(row))

    def test_empty_rows_repeated_to_the_grid_place_nothing(self, make):
        # R21b-6: the shape Calc writes after a table's content
        table = (
            "<table:table><table:table-row>"
            f"<table:table-cell>{p('x 1')}</table:table-cell></table:table-row>"
            '<table:table-row table:number-rows-repeated="1048576"><table:table-cell/>'
            "</table:table-row></table:table>"
        )
        assert blocks(odf_text.read(make(table))) == [("cell r1c1", "x 1")]

    def test_plain_ends_a_tracked_deletion(self, tmp_path):
        # R21b-4: `\plain` resets every character property, `\deleted` with them
        path = tmp_path / "note.rtf"
        path.write_bytes(
            rb"{\rtf1\ansi Le total \deleted 12 550\plain  13 100 euros.\par}"
        )
        assert [r["text"] for r in striprtf_reader.read(path)["regions"]] == [
            "Le total  13 100 euros."
        ]

    def test_binary_data_is_never_read_as_groups(self, tmp_path):
        path = tmp_path / "note.rtf"
        path.write_bytes(rb"{\rtf1\ansi {\deleted A \bin3 }}} B}\par Suite 7\par}")
        assert [r["text"] for r in striprtf_reader.read(path)["regions"]] == ["Suite 7"]


class TestReviewBatch21c:
    def test_the_copy_budget_is_the_whole_document(self, make):
        # R21c-2: each table just under its own budget, 30 of them near 1 GB
        table = (
            '<table:table><table:table-row table:number-rows-repeated="99"><table:table-cell '
            f'table:number-columns-repeated="1000">{p("x 1")}</table:table-cell>'
            "</table:table-row></table:table>"
        )
        with pytest.raises(Unreadable, match="too large to read"):
            odf_text.read(make(table * 30))

    def test_a_table_inside_a_cell_counts_against_the_same_budget(self, make):
        inner = (
            '<table:table><table:table-row table:number-rows-repeated="99"><table:table-cell '
            f'table:number-columns-repeated="1000">{p("x 1")}</table:table-cell>'
            "</table:table-row></table:table>"
        )
        outer = (
            "<table:table><table:table-row>"
            + "".join(f"<table:table-cell>{inner}</table:table-cell>" for _ in range(3))
            + "</table:table-row></table:table>"
        )
        with pytest.raises(Unreadable, match="too large to read"):
            odf_text.read(make(outer))

    def test_binary_data_cut_short_is_unreadable(self, tmp_path):
        # R21c-4: a `\binN` past the file's end
        path = tmp_path / "note.rtf"
        path.write_bytes(rb"{\rtf1\ansi Bilan \bin900 abc")
        with pytest.raises(Unreadable, match="unreadable"):
            striprtf_reader.read(path)


def test_a_run_of_spaces_past_the_budget_is_too_large_to_read(make):
    # R21d-1: `text:s/@text:c` asked 500,000,000 spaces of a 3 KB file
    with pytest.raises(Unreadable, match="too large to read"):
        odf_text.read(make(p('a<text:s text:c="500000000"/>b')))
