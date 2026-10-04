# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Readers and the readings record (C88): each reader reads alone, names its
engine/version/lineage, and boxes regions in the one declared space."""

import hashlib
import json
import sys
from pathlib import Path

import pymupdf
import pytest

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import read  # noqa: E402
from readers import apple_vision, textlayer  # noqa: E402

needs_mac = pytest.mark.skipif(not apple_vision.is_mac(), reason="Apple Vision needs macOS")

WORD = "Métropole"


def _pdf(path: Path, pages: list[list[tuple[float, float, str]]]) -> Path:
    """A PDF whose text sits at known points — the ground truth for boxes."""
    doc = pymupdf.open()
    for items in pages:
        page = doc.new_page(width=595, height=842)
        for x, y, text in items:
            page.insert_text((x, y), text, fontsize=28)
    doc.save(path)
    return path


@pytest.fixture
def two_page_pdf(tmp_path):
    return _pdf(tmp_path / "two.pdf", [
        [(60, 120, WORD), (60, 700, "Total -4,9 %")],
        [(300, 400, "Page deux")],
    ])


def _iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    area = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / area if area else 0.0


def _region(reading, needle):
    return next(r for r in reading["regions"] if needle in r["text"])


class TestTextLayer:
    def test_reading_names_engine_version_lineage(self, two_page_pdf):
        readings = textlayer.read_pdf(two_page_pdf)
        first = readings[1]
        assert first["reader"] == "text layer"
        assert first["engine"] == "pymupdf"
        assert first["version"] == pymupdf.VersionBind
        assert first["lineage"] == "pdf-text"

    def test_boxes_are_page_fractions_from_the_top_left(self, two_page_pdf):
        reading = textlayer.read_pdf(two_page_pdf)[1]
        top, bottom = _region(reading, WORD), _region(reading, "-4,9")
        for r in (top, bottom):
            assert all(0.0 <= v <= 1.0 for v in r["bbox"])
            x0, y0, x1, y1 = r["bbox"]
            assert x0 < x1 and y0 < y1
        # y grows downward: text inserted at y=120pt sits above y=700pt
        assert top["bbox"][1] < 0.2 < 0.8 < bottom["bbox"][3]

    def test_a_page_without_text_is_not_read(self, tmp_path):
        # an empty text layer is no reading of the page — the reader abstains
        pdf = _pdf(tmp_path / "blank.pdf", [[(60, 120, "x")], []])
        readings = textlayer.read_pdf(pdf)
        assert set(readings) == {1}


class TestAppleVision:
    def test_off_mac_the_reader_is_absent(self, monkeypatch):
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        assert apple_vision.available() is False

    @needs_mac
    def test_reading_names_engine_version_lineage(self, two_page_pdf):
        reading = apple_vision.read_pdf(two_page_pdf)[1]
        assert reading["reader"] == "Apple OCR"
        assert reading["engine"] == "apple-vision"
        assert reading["version"]  # the macOS version that served Vision
        assert reading["lineage"] == "apple-vision-ocr"

    @needs_mac
    def test_same_word_boxes_overlap_across_readers(self, two_page_pdf):
        # pins the one space: a flipped y-axis or a raw (x, y, w, h) box
        # would put Vision's box far from the text layer's
        text_box = _region(textlayer.read_pdf(two_page_pdf)[1], WORD)["bbox"]
        vision_box = _region(apple_vision.read_pdf(two_page_pdf)[1], WORD)["bbox"]
        assert _iou(text_box, vision_box) >= 0.5


class TestReadingsRecord:
    def _run(self, args, capsys):
        code = read.main(args)
        out = capsys.readouterr()
        return code, out

    def test_record_shape(self, two_page_pdf, tmp_path, capsys):
        out = tmp_path / "r.json"
        code, _ = self._run(["--input", str(two_page_pdf), "--out", str(out)], capsys)
        assert code == 0
        rec = json.loads(out.read_text(encoding="utf-8"))
        assert rec["schema"] == "shaping.readings/1"
        assert rec["space"] == "page-unit-tl"
        assert rec["policy"] == "local-preferred"
        assert rec["source"]["path"] == str(two_page_pdf)
        assert len(rec["source"]["sha256"]) == 64
        assert [u["id"] for u in rec["units"]] == ["p1", "p2"]
        assert all(u["kind"] == "page" for u in rec["units"])
        for u in rec["units"]:
            for r in u["readings"]:
                assert set(r) == {"reader", "engine", "version", "lineage", "regions"}
                for g in r["regions"]:
                    assert set(g) == {"bbox", "text"}

    @needs_mac
    def test_on_this_mac_every_page_has_two_lineages(self, two_page_pdf, tmp_path, capsys):
        out = tmp_path / "r.json"
        self._run(["--input", str(two_page_pdf), "--out", str(out)], capsys)
        rec = json.loads(out.read_text(encoding="utf-8"))
        for u in rec["units"]:
            assert sorted(r["lineage"] for r in u["readings"]) == ["apple-vision-ocr", "pdf-text"]

    def test_off_mac_one_reading_and_silence(self, two_page_pdf, tmp_path, capsys, monkeypatch):
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        out = tmp_path / "r.json"
        code, streams = self._run(["--input", str(two_page_pdf), "--out", str(out)], capsys)
        assert code == 0
        assert streams.out == "" and streams.err == ""
        rec = json.loads(out.read_text(encoding="utf-8"))
        assert all([r["lineage"] for r in u["readings"]] == ["pdf-text"] for u in rec["units"])

    def test_policy_is_recorded(self, two_page_pdf, tmp_path, capsys):
        out = tmp_path / "r.json"
        self._run(["--input", str(two_page_pdf), "--out", str(out), "--policy", "local-only"], capsys)
        assert json.loads(out.read_text(encoding="utf-8"))["policy"] == "local-only"

    def test_a_type_without_a_reader_is_refused_by_name(self, tmp_path, capsys):
        src = tmp_path / "interview.m4a"
        src.write_bytes(b"\0")
        out = tmp_path / "r.json"
        code, streams = self._run(["--input", str(src), "--out", str(out)], capsys)
        assert code == 2
        assert "interview.m4a" in streams.err
        assert not out.exists()

    def test_an_unreadable_pdf_is_refused_without_a_record(self, tmp_path, capsys):
        src = tmp_path / "corrupt.pdf"
        src.write_bytes(b"%PDF-1.7 not really")
        out = tmp_path / "r.json"
        code, streams = self._run(["--input", str(src), "--out", str(out)], capsys)
        assert code == 1
        assert "corrupt.pdf" in streams.err and "unreadable" in streams.err
        assert "Traceback" not in streams.err
        assert not out.exists()

    def test_an_encrypted_pdf_is_refused_as_encrypted(self, tmp_path, capsys):
        src = tmp_path / "offre.pdf"
        doc = pymupdf.open()
        doc.new_page().insert_text((60, 120), "secret", fontsize=28)
        doc.save(src, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="u", owner_pw="o")
        out = tmp_path / "r.json"
        code, streams = self._run(["--input", str(src), "--out", str(out)], capsys)
        assert code == 1
        assert "offre.pdf: encrypted" in streams.err
        assert "Traceback" not in streams.err
        assert not out.exists()

    def test_a_page_no_reader_could_read_is_still_listed(self, tmp_path, capsys, monkeypatch):
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        pdf = _pdf(tmp_path / "blank.pdf", [[(60, 120, "x")], []])
        out = tmp_path / "r.json"
        self._run(["--input", str(pdf), "--out", str(out)], capsys)
        units = json.loads(out.read_text(encoding="utf-8"))["units"]
        assert [(u["id"], len(u["readings"])) for u in units] == [("p1", 1), ("p2", 0)]

    def test_the_hash_is_the_source_bytes_and_no_temp_file_remains(self, two_page_pdf, tmp_path, capsys):
        out = tmp_path / "r.json"
        self._run(["--input", str(two_page_pdf), "--out", str(out)], capsys)
        rec = json.loads(out.read_text(encoding="utf-8"))
        assert rec["source"]["sha256"] == hashlib.sha256(two_page_pdf.read_bytes()).hexdigest()
        assert [p.name for p in tmp_path.iterdir() if p.name.endswith(".tmp")] == []
