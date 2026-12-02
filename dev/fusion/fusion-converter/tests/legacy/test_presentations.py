# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""A presentation read twice (C56 pptx and odp row, task 22.1): each slide
one flowing unit, `sl1`, `sl2`…, its blocks read in order and its speaker
notes after them — a pptx by our own PresentationML reader and python-pptx,
an odp by our own ODF reader and LibreOffice (written again as pptx, read
by python-pptx); render.py renders one marker per slide."""

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
import read
from document_md import render
from readers import Unreadable, odf_text, ooxml_pptx, python_pptx_reader

# doc-converter's command line ships as fusion-converter's converter.py
CONVERTER = (
    Path(__file__).resolve().parents[5]
    / "plugins/fusion/skills/fusion-converter/scripts/converter.py"
)
SCRIPTS = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-converter"
    / "scripts"
    / "engine"
)
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "application/vnd.openxmlformats-officedocument.presentationml"
TABLE = "http://schemas.openxmlformats.org/drawingml/2006/table"
NS = f'xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}"'


def ap(
    text: str = "", lvl: int | None = None, ppr: str = "", runs: str | None = None
) -> str:
    attrs = f' lvl="{lvl}"' if lvl is not None else ""
    props = f"<a:pPr{attrs}>{ppr}</a:pPr>" if attrs or ppr else ""
    body = (
        runs if runs is not None else (f"<a:r><a:t>{text}</a:t></a:r>" if text else "")
    )
    return f"<a:p>{props}{body}</a:p>"


def sp(*paragraphs: str, ph: str | None = None, sid: int = 2) -> str:
    kind = "" if ph is None else ("<p:ph/>" if ph == "" else f'<p:ph type="{ph}"/>')
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name="s{sid}"/><p:cNvSpPr/><p:nvPr>{kind}'
        f"</p:nvPr></p:nvSpPr><p:spPr/><p:txBody><a:bodyPr/><a:lstStyle/>"
        f"{''.join(paragraphs) or '<a:p/>'}</p:txBody></p:sp>"
    )


def tc(*paragraphs: str, attrs: str = "") -> str:
    return f"<a:tc{attrs}><a:txBody><a:bodyPr/>{''.join(paragraphs) or '<a:p/>'}</a:txBody></a:tc>"


def table(*rows: list[str], sid: int = 9) -> str:
    cols = max(len(r) for r in rows)
    grid = "".join('<a:gridCol w="100"/>' for _ in range(cols))
    body = "".join(f'<a:tr h="100">{"".join(r)}</a:tr>' for r in rows)
    return (
        f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{sid}" name="t{sid}"/>'
        "<p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr><p:xfrm/>"
        f'<a:graphic><a:graphicData uri="{TABLE}"><a:tbl><a:tblGrid>{grid}</a:tblGrid>'
        f"{body}</a:tbl></a:graphicData></a:graphic></p:graphicFrame>"
    )


def group(*shapes: str) -> str:
    return (
        '<p:grpSp><p:nvGrpSpPr><p:cNvPr id="20" name="g"/><p:cNvGrpSpPr/><p:nvPr/>'
        f"</p:nvGrpSpPr><p:grpSpPr/>{''.join(shapes)}</p:grpSp>"
    )


def _tree(shapes: str) -> str:
    return (
        '<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
        f"</p:nvGrpSpPr><p:grpSpPr/>{shapes}</p:spTree></p:cSld>"
    )


def notes(*paragraphs: str) -> str:
    """A notes slide as PowerPoint writes one: the slide's picture, the
    notes' body, the slide number."""
    return (
        sp(ph="sldImg", sid=2).replace(
            "<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody>", ""
        )
        + sp(*paragraphs, ph="body", sid=3)
        + sp(
            '<a:p><a:fld id="{1}" type="slidenum"><a:t>2</a:t></a:fld></a:p>',
            ph="sldNum",
            sid=4,
        )
    )


def pptx(
    path: Path,
    slides: list[str],
    notes_of: dict[int, str] | None = None,
    order: list[int] | None = None,
) -> Path:
    """A presentation stored part by part; `order`: the slides as the
    presentation lists them (default: as numbered)."""
    notes_of = notes_of or {}
    order = order or list(range(1, len(slides) + 1))
    types = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="{CT}.slide+xml"/>'
        for i in range(1, len(slides) + 1)
    )
    types += "".join(
        f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" '
        f'ContentType="{CT}.notesSlide+xml"/>'
        for i in notes_of
    )
    parts = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/ppt/presentation.xml" ContentType="{CT}.presentation.main+xml"/>'
            f"{types}</Types>"
        ),
        "_rels/.rels": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PKG}">'
            f'<Relationship Id="rId1" Type="{R}/officeDocument" Target="ppt/presentation.xml"/>'
            "</Relationships>"
        ),
        "ppt/_rels/presentation.xml.rels": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PKG}">'
            + "".join(
                f'<Relationship Id="rS{i}" Type="{R}/slide" Target="slides/slide{i}.xml"/>'
                for i in range(1, len(slides) + 1)
            )
            + "</Relationships>"
        ),
        "ppt/presentation.xml": (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation {NS}>'
            "<p:sldIdLst>"
            + "".join(f'<p:sldId id="{255 + i}" r:id="rS{i}"/>' for i in order)
            + '</p:sldIdLst><p:sldSz cx="9144000" cy="6858000"/><p:notesSz cx="6858000" '
            'cy="9144000"/></p:presentation>'
        ),
    }
    for i, shapes in enumerate(slides, 1):
        parts[f"ppt/slides/slide{i}.xml"] = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {NS}>{_tree(shapes)}</p:sld>'
        )
        if i in notes_of:
            parts[f"ppt/slides/_rels/slide{i}.xml.rels"] = (
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="{PKG}">'
                f'<Relationship Id="rN" Type="{R}/notesSlide" '
                f'Target="../notesSlides/notesSlide{i}.xml"/></Relationships>'
            )
            parts[f"ppt/notesSlides/notesSlide{i}.xml"] = (
                f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:notes {NS}>'
                f"{_tree(notes_of[i])}</p:notes>"
            )
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return path


def blocks(slide: list[dict]) -> list[tuple[str, str, str]]:
    return [(r["ref"], r["role"], r["text"]) for r in slide]


SALES = (
    sp(ap("Ventes"), ph="title")
    + sp(
        ap("Nord : 7 200 €"),
        ap("dont Lille : 2 100 €", lvl=1),
        ap("Sud : 5 350 €"),
        ph="body",
        sid=3,
    )
    + sp(ap("Source : comptabilité"), sid=4)
    + table([tc(ap("Région")), tc(ap("Part"))], [tc(ap("Nord")), tc(ap("57 %"))])
)
DECK = [
    sp(ap("Comité Q3"), ph="ctrTitle") + sp(ap("Octobre 2026"), ph="subTitle", sid=3),
    SALES,
]
NOTES = {2: notes(ap("Rappeler la hausse de 4,9 %."), ap("Puis passer au budget."))}


@pytest.fixture
def make(tmp_path):
    def _make(slides=DECK, notes_of=NOTES, **kw) -> Path:
        return pptx(tmp_path / "comite-q3.pptx", slides, notes_of, **kw)

    return _make


# --- our own reader ----------------------------------------------------------


class TestOwnReader:
    def test_names_itself(self, make):
        reading = ooxml_pptx.read(make())
        assert {k: reading[k] for k in ("reader", "engine", "lineage")} == {
            "reader": "own PresentationML",
            "engine": "ooxml-pptx",
            "lineage": "ooxml-pptx",
        }

    def test_each_slide_its_blocks_then_its_notes(self, make):
        one, two = ooxml_pptx.read(make())["slides"]
        assert blocks(one) == [
            ("1", "heading 1", "Comité Q3"),
            ("2", "heading 2", "Octobre 2026"),
        ]
        assert blocks(two) == [
            ("1", "heading 1", "Ventes"),
            ("2", "list 1", "Nord : 7 200 €"),
            ("3", "list 2", "dont Lille : 2 100 €"),
            ("4", "list 1", "Sud : 5 350 €"),
            ("5", "paragraph", "Source : comptabilité"),
            ("t6.r1c1", "cell r1c1", "Région"),
            ("t6.r1c2", "cell r1c2", "Part"),
            ("t6.r2c1", "cell r2c1", "Nord"),
            ("t6.r2c2", "cell r2c2", "57 %"),
            # the notes' body alone: the slide's picture and its number are no notes
            ("n1", "paragraph", "Rappeler la hausse de 4,9 %."),
            ("n2", "paragraph", "Puis passer au budget."),
        ]

    def test_slides_in_the_order_the_presentation_lists_them(self, make):
        slides = ooxml_pptx.read(make(order=[2, 1]))["slides"]
        assert [s[0]["text"] for s in slides] == ["Ventes", "Comité Q3"]

    def test_a_bulletless_body_paragraph_and_an_untyped_placeholder(self, make):
        (slide,) = ooxml_pptx.read(
            make([sp(ap("Seul", ppr="<a:buNone/>"), ap("Puce"), ph="")], {})
        )["slides"]
        assert blocks(slide) == [("1", "paragraph", "Seul"), ("2", "list 1", "Puce")]

    def test_a_break_a_field_and_a_group(self, make):
        runs = (
            "<a:r><a:t>Total</a:t></a:r><a:br/><a:r><a:t>12 550 €</a:t></a:r>"
            '<a:fld id="{2}" type="datetime1"><a:t>08/10/2026</a:t></a:fld>'
        )
        (slide,) = ooxml_pptx.read(
            make([group(sp(ap(runs=runs)), sp(ap("Dans le groupe"), sid=5))], {})
        )["slides"]
        assert [r["text"] for r in slide] == [
            "Total\n12 550 €08/10/2026",
            "Dans le groupe",
        ]

    def test_a_merged_cell_is_read_where_it_starts(self, make):
        rows = (
            [tc(ap("Large"), attrs=' gridSpan="2"'), tc(attrs=' hMerge="1"')],
            [tc(ap("Haut"), attrs=' rowSpan="2"'), tc(ap("x 1"), ap(""), ap("x 2"))],
            [tc(attrs=' vMerge="1"'), tc(ap("y 3"))],
        )
        (slide,) = ooxml_pptx.read(make([table(*rows)], {}))["slides"]
        assert blocks(slide) == [
            ("t1.r1c1", "cell r1c1", "Large"),
            ("t1.r2c1", "cell r2c1", "Haut"),
            ("t1.r2c2", "cell r2c2", "x 1\n\nx 2"),
            ("t1.r3c2", "cell r3c2", "y 3"),
        ]

    def test_a_slide_of_no_text_is_an_empty_reading(self, make):
        assert ooxml_pptx.read(make([""], {}))["slides"] == [[]]

    @pytest.mark.parametrize(
        "data, why",
        [
            (b"not a zip", "unreadable"),
            (None, "lists slide 'rS2', which the package lacks"),
        ],
    )
    def test_what_the_file_cannot_back_is_unreadable(self, make, tmp_path, data, why):
        path = make()
        if data is None:
            with zipfile.ZipFile(path) as z:
                kept = {
                    n: z.read(n) for n in z.namelist() if n != "ppt/slides/slide2.xml"
                }
            with zipfile.ZipFile(path, "w") as z:
                for name, body in kept.items():
                    z.writestr(name, body)
        else:
            path.write_bytes(data)
        with pytest.raises(Unreadable, match=why):
            ooxml_pptx.read(path)


# --- python-pptx --------------------------------------------------------------


class TestPythonPptx:
    def test_reads_the_same_text_slide_by_slide(self, make):
        ours = ooxml_pptx.read(make())["slides"]
        theirs = python_pptx_reader.read(make())
        assert theirs["reader"] == theirs["lineage"] == "python-pptx"
        assert [[r["text"] for r in s] for s in theirs["slides"]] == [
            [r["text"] for r in s] for s in ours
        ]
        # its own locators: notes are located `n…` alike
        assert [r["ref"] for r in theirs["slides"][1]][-2:] == ["n1", "n2"]

    def test_a_line_break_is_a_line_break(self, make):
        runs = "<a:r><a:t>Total</a:t></a:r><a:br/><a:r><a:t>12 550 €</a:t></a:r>"
        (slide,) = python_pptx_reader.read(make([sp(ap(runs=runs))], {}))["slides"]
        assert slide[0]["text"] == "Total\n12 550 €"

    def test_a_file_python_pptx_cannot_open_is_unreadable(self, tmp_path):
        bad = tmp_path / "deck.pptx"
        bad.write_bytes(b"PK\x03\x04 cut")
        with pytest.raises(Unreadable, match="python-pptx"):
            python_pptx_reader.read(bad)


# --- read.py ------------------------------------------------------------------


def _read(path: Path, out: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPTS / "read.py"),
            "--input",
            str(path),
            "--out",
            str(out),
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


class TestRead:
    def test_one_unit_per_slide_read_by_both(self, make, tmp_path):
        out = tmp_path / "comite-q3.readings.jsonl"
        run = _read(make(), out)
        assert run.returncode == 0, run.stderr
        units = read.load_record(out)["units"]
        assert [(u["id"], u["kind"]) for u in units] == [
            ("sl1", "slide"),
            ("sl2", "slide"),
        ]
        assert all(
            [r["reader"] for r in u["readings"]]
            == ["own PresentationML", "python-pptx"]
            for u in units
        )
        assert all(
            set(region) == {"ref", "role", "text"}
            for u in units
            for r in u["readings"]
            for region in r["regions"]
        )

    def test_a_reader_that_fails_abstains_and_says_why(self, make, monkeypatch, capsys):
        def refuse(path):
            raise Unreadable("unreadable (python-pptx: refused)")

        monkeypatch.setattr(python_pptx_reader, "read", refuse)
        units = read.read_document(make())
        assert [[r["reader"] for r in u["readings"]] for u in units] == [
            ["own PresentationML"],
            ["own PresentationML"],
        ]
        assert (
            "python-pptx abstains: unreadable (python-pptx: refused)"
            in capsys.readouterr().err
        )

    def test_a_slide_one_reader_lacks_is_read_by_the_other_alone(
        self, make, monkeypatch, capsys
    ):
        real = python_pptx_reader.read
        monkeypatch.setattr(
            python_pptx_reader,
            "read",
            lambda path: real(path) | {"slides": real(path)["slides"][:1]},
        )
        units = read.read_document(make())
        assert [[r["reader"] for r in u["readings"]] for u in units] == [
            ["own PresentationML", "python-pptx"],
            ["own PresentationML"],
        ]
        assert (
            "own PresentationML reads 2 slides, python-pptx 1"
            in capsys.readouterr().err
        )

    def test_a_presentation_of_no_slide_is_unreadable(self, make, tmp_path):
        run = _read(make([], {}), tmp_path / "out.jsonl")
        assert run.returncode == 1
        assert "no slide to read" in run.stderr


# --- odp ----------------------------------------------------------------------

ODF_NS = (
    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
    'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
    'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
    'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
    'xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" '
    'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
    'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"'
)
ODP = "application/vnd.oasis.opendocument.presentation"


def frame(cls: str | None, inner: str) -> str:
    # a placeholder as Impress writes one: of a class, in a presentation style
    attr = f' presentation:class="{cls}" presentation:style-name="pr1"' if cls else ""
    return (
        f'<draw:frame{attr} draw:layer="layout" svg:x="1cm" svg:y="1cm" svg:width="20cm" svg:height="3cm">'
        f"{inner}</draw:frame>"
    )


def box(*paragraphs: str) -> str:
    return f"<draw:text-box>{''.join(paragraphs)}</draw:text-box>"


def tp(text: str) -> str:
    return f"<text:p>{text}</text:p>"


def outline(*items: str) -> str:
    return (
        "<text:list>"
        + "".join(f"<text:list-item>{i}</text:list-item>" for i in items)
        + "</text:list>"
    )


ODP_PAGES = [
    frame("title", box(tp("Comité Q3"))) + frame("subtitle", box(tp("Octobre 2026"))),
    frame("title", box(tp("Ventes")))
    + frame(
        "outline",
        box(
            outline(
                tp("Nord : 7 200 €") + outline(tp("dont Lille : 2 100 €")),
                tp("Sud : 5 350 €"),
            )
        ),
    )
    + '<draw:custom-shape svg:x="1cm" svg:y="9cm" svg:width="9cm" svg:height="1cm">'
    + tp("Source : comptabilité")
    + "</draw:custom-shape>"
    + frame(
        None,
        '<table:table><table:table-column table:number-columns-repeated="2"/>'
        "<table:table-row><table:table-cell>" + tp("Région") + "</table:table-cell>"
        "<table:table-cell>" + tp("Part") + "</table:table-cell></table:table-row>"
        "<table:table-row><table:table-cell>" + tp("Nord") + "</table:table-cell>"
        "<table:table-cell>" + tp("57 %") + "</table:table-cell></table:table-row>"
        "</table:table>",
    )
    + '<presentation:notes><draw:page-thumbnail presentation:class="page"/>'
    + frame(
        "notes", box(tp("Rappeler la hausse de 4,9 %."), tp("Puis passer au budget."))
    )
    + "</presentation:notes>",
]


def odp(path: Path, pages: list[str] = ODP_PAGES) -> Path:
    body = "".join(
        f'<draw:page draw:name="p{i}">{page}</draw:page>'
        for i, page in enumerate(pages, 1)
    )
    parts = {
        "mimetype": ODP,
        "META-INF/manifest.xml": (
            '<?xml version="1.0" encoding="UTF-8"?><manifest:manifest '
            'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
            f'<manifest:file-entry manifest:full-path="/" manifest:media-type="{ODP}"/>'
            '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
            '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'
            "</manifest:manifest>"
        ),
        "content.xml": (
            f'<?xml version="1.0" encoding="UTF-8"?><office:document-content {ODF_NS} '
            'office:version="1.3"><office:automatic-styles><style:style style:name="pr1" '
            'style:family="presentation"/></office:automatic-styles>'
            f"<office:body><office:presentation>{body}</office:presentation>"
            "</office:body></office:document-content>"
        ),
        "styles.xml": (
            f'<?xml version="1.0" encoding="UTF-8"?><office:document-styles {ODF_NS} '
            'office:version="1.3"><office:styles/></office:document-styles>'
        ),
    }
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return path


class TestOdp:
    def test_our_odf_reader_reads_each_page_then_its_notes(self, tmp_path):
        reading = odf_text.read(odp(tmp_path / "comite-q3.odp"))
        assert reading["reader"] == "own ODF"
        one, two = reading["slides"]
        assert blocks(one) == [
            ("1", "heading 1", "Comité Q3"),
            ("2", "heading 2", "Octobre 2026"),
        ]
        assert blocks(two) == [
            ("1", "heading 1", "Ventes"),
            ("2", "list 1", "Nord : 7 200 €"),
            ("3", "list 2", "dont Lille : 2 100 €"),
            ("4", "list 1", "Sud : 5 350 €"),
            ("5", "paragraph", "Source : comptabilité"),
            ("t6.r1c1", "cell r1c1", "Région"),
            ("t6.r1c2", "cell r1c2", "Part"),
            ("t6.r2c1", "cell r2c1", "Nord"),
            ("t6.r2c2", "cell r2c2", "57 %"),
            ("n1", "paragraph", "Rappeler la hausse de 4,9 %."),
            ("n2", "paragraph", "Puis passer au budget."),
        ]

    def test_an_odt_read_as_ever(self, tmp_path):
        # one reader of ODF for both: a text's reading keeps its shape
        assert "regions" in odf_text.read(_odt(tmp_path / "note.odt"))

    @pytest.mark.soffice
    def test_libreoffice_reads_what_ours_reads(self, tmp_path):
        source = odp(tmp_path / "comite-q3.odp")
        ours = odf_text.read(source)["slides"]
        theirs = python_pptx_reader.read_through_libreoffice(source)
        assert (theirs["reader"], theirs["lineage"]) == ("LibreOffice", "libreoffice")
        assert [[r["text"] for r in s] for s in theirs["slides"]] == [
            [r["text"] for r in s] for s in ours
        ]

    def test_libreoffice_absent_ours_reads_it_alone(
        self, tmp_path, monkeypatch, capsys
    ):
        monkeypatch.setattr(shutil, "which", lambda name: None)
        units = read.read_document(odp(tmp_path / "comite-q3.odp"))
        assert [[r["reader"] for r in u["readings"]] for u in units] == [
            ["own ODF"],
            ["own ODF"],
        ]
        assert (
            "LibreOffice is not installed: own ODF reads it alone"
            in capsys.readouterr().err
        )


def _odt(path: Path) -> Path:
    parts = {
        "mimetype": "application/vnd.oasis.opendocument.text",
        "content.xml": (
            f'<?xml version="1.0" encoding="UTF-8"?><office:document-content '
            f"{ODF_NS}><office:body><office:text>{tp('Bilan')}</office:text>"
            "</office:body></office:document-content>"
        ),
    }
    with zipfile.ZipFile(path, "w") as z:
        for name, text in parts.items():
            z.writestr(name, text)
    return path


# --- rendering ----------------------------------------------------------------

OURS = {
    "reader": "own PresentationML",
    "engine": "ooxml-pptx",
    "version": "1",
    "lineage": "ooxml-pptx",
}
THEIRS = {
    "reader": "python-pptx",
    "engine": "python-pptx",
    "version": "1.0.2",
    "lineage": "python-pptx",
}


def _slides(path: Path, *slides: tuple[list[dict], list[dict]]) -> Path:
    lines = [
        {
            "schema": "fusion.readings/1",
            "space": "page-unit-tl",
            "source": {"path": "comite-q3.pptx", "sha256": "0" * 64},
        },
        *(
            {
                "id": f"sl{n}",
                "kind": "slide",
                "readings": [OURS | {"regions": ours}, THEIRS | {"regions": theirs}],
            }
            for n, (ours, theirs) in enumerate(slides, 1)
        ),
        {"units": len(slides)},
    ]
    path.write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
        encoding="utf-8",
    )
    return path


def _blocks(*items: tuple[str, str, str]) -> list[dict]:
    return [{"ref": ref, "role": role, "text": text} for ref, role, text in items]


TITLE = _blocks(("1", "heading 1", "Comité Q3"), ("2", "heading 2", "Octobre 2026"))
SOLD = _blocks(
    ("1", "heading 1", "Ventes"),
    ("2", "list 1", "Nord : 7 200 €"),
    ("3", "list 1", "Sud : 5 350 €"),
    ("n1", "paragraph", "Rappeler la hausse\nde 4,9 %."),
    ("n2", "paragraph", "Puis le budget."),
)


class TestRender:
    def test_one_marker_per_slide_its_notes_quoted_after_it(self, tmp_path):
        record = _slides(tmp_path / "r.jsonl", (TITLE, TITLE), (SOLD, SOLD))
        assert render(record) == (
            "<!-- slide 1 -->\n\n# Comité Q3\n\n## Octobre 2026\n\n"
            "<!-- slide 2 -->\n\n# Ventes\n\n- Nord : 7 200 €\n- Sud : 5 350 €\n\n"
            "> Rappeler la hausse\\\n> de 4,9 %.\n>\n> Puis le budget.\n"
        )


# --- render.py ----------------------------------------------------------------


def test_convert_renders_a_pptx_from_its_readings(make, tmp_path):
    source = make()
    readings = tmp_path / "comite-q3.readings.jsonl"
    assert _read(source, readings).returncode == 0
    out = tmp_path / "out"
    run = subprocess.run(
        [
            sys.executable,
            str(CONVERTER),
            "convert",
            "--input",
            str(source),
            "--readings",
            str(readings),
            "--output",
            str(out),
            "--project-root",
            str(tmp_path),
            "--no-report",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={"SOURCE_DATE_EPOCH": "1791331200", "PATH": "/usr/bin:/bin"},
        check=False,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    text = (out / "comite-q3.md").read_text(encoding="utf-8")
    assert "type: presentation\n" in text
    assert "rendered_from: own PresentationML\n" in text
    assert (
        "\n<!-- slide 1 -->\n\n# Comité Q3\n\n## Octobre 2026\n\n<!-- slide 2 -->\n\n# Ventes\n"
        in text
    )
    assert text.endswith(
        "> Rappeler la hausse de 4,9 %.\n>\n> Puis passer au budget.\n"
    )
