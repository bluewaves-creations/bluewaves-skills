# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Images as sources (C56 image row, C61): every frame is a unit (`f1…`),
read upright by the pixels' two readers — Apple OCR on a Mac, and Qwen.
HTTP is stubbed — no test calls a model."""

import base64
import builtins
import io
import json
import struct
import sys
from pathlib import Path

import pymupdf
import pytest
from PIL import Image, PngImagePlugin, TiffImagePlugin

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import judge  # noqa: E402
import read  # noqa: E402
import readers  # noqa: E402
from readers import apple_vision, qwen  # noqa: E402

needs_mac = pytest.mark.skipif(not apple_vision.is_mac(), reason="Apple Vision needs macOS")
M5 = {"endpoint": "http://m5.local:8000/v1", "model": "qwen3.8-27b"}
# EXIF Orientation 6: the camera was turned; shown upright, the image turns 90° clockwise
ROTATED_RIGHT = 6


def _text(words: str, size: tuple[int, int] = (1200, 400)) -> Image.Image:
    """Black words on white, drawn by PyMuPDF so OCR has a real font to read."""
    doc = pymupdf.open()
    page = doc.new_page(width=size[0] / 2, height=size[1] / 2)
    page.insert_text((20, size[1] / 4 + 10), words, fontsize=36)
    pix = page.get_pixmap(dpi=144, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def _qwen(monkeypatch, tmp_path, answers: list[str]) -> list[dict]:
    """Qwen on the M5, answering in turn; returns the requests it was sent."""
    roles = tmp_path / "roles.yaml"
    roles.write_text(f"reader:\n  qwen:\n    - endpoint: {M5['endpoint']}\n      model: {M5['model']}\n",
                     encoding="utf-8")
    monkeypatch.setenv("SHAPING_ROLES", str(roles))
    made: list[dict] = []
    queue = list(answers)

    def _post(url, headers, body, timeout):
        made.append(body)
        return {"choices": [{"message": {"content": queue.pop(0) if queue else "NONE"}}]}

    monkeypatch.setattr(qwen, "_post", _post)
    return made


# each frame its own width, so a stub can tell which frame it was shown
WORDS = {1200: "Alpha 11", 1300: "Beta 22", 1400: "Gamma 33"}


def _frames(path: Path) -> Path:
    first, *rest = [_text(words, (width, 400)) for width, words in WORDS.items()]
    first.save(path, save_all=True, append_images=rest, compression="tiff_deflate")
    return path


def _seeing(monkeypatch, tmp_path) -> None:
    """Qwen on the M5 and a second estimator, each answering for the frame
    it is actually shown — never by call order (batch-13 review R13-3)."""
    import estimates
    import judges
    _qwen(monkeypatch, tmp_path, [])

    def _post(url, headers, body, timeout):
        words = WORDS[_shown(body).width]
        brief = body["messages"][0]["content"][0]["text"]
        said = words if brief == qwen.BRIEF else f"{words.split()[0]} | ≈5 | 0–10"
        return {"choices": [{"message": {"content": said}}]}

    second = judges.Judge.__new__(judges.Judge)
    object.__setattr__(second, "model", "claude-sonnet-5-5")

    def _call(found, png, system, text, schema, parse, label, strikes, what):
        words = WORDS[Image.open(io.BytesIO(png)).width]
        return parse(f"{words.split()[0]} | ≈6 | 0–10"), second, "claude-code:subscription"

    monkeypatch.setattr(qwen, "_post", _post)
    monkeypatch.setattr(judges, "judges", lambda policy: [second])
    monkeypatch.setattr(estimates.judges, "call", _call)


def _shown(body: dict) -> Image.Image:
    url = body["messages"][0]["content"][1]["image_url"]["url"]
    return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))


def _read(src: Path, tmp_path: Path, *extra: str) -> tuple[int, dict | None]:
    out = tmp_path / "r.json"
    code = read.main(["--input", str(src), "--out", str(out), "--policy", "local-only", *extra])
    return code, json.loads(out.read_text(encoding="utf-8")) if out.exists() else None


class TestFrames:
    @pytest.mark.parametrize("mac", [False, pytest.param(True, marks=needs_mac)])
    def test_every_frame_of_a_tiff_is_a_unit_read_by_two_readers(self, tmp_path, monkeypatch, mac):
        monkeypatch.setattr(apple_vision, "is_mac", lambda: mac)
        _seeing(monkeypatch, tmp_path)
        code, rec = _read(_frames(tmp_path / "scan.tiff"), tmp_path, "--policy", "cloud-ok")
        assert code == 0 and rec is not None
        assert [(u["id"], u["kind"]) for u in rec["units"]] == [("f1", "frame"), ("f2", "frame"),
                                                                ("f3", "frame")]
        for unit, words in zip(rec["units"], WORDS.values(), strict=True):
            lineages = sorted(r["lineage"] for r in unit["readings"])
            # no text layer: the pixels' readers alone, nothing made up for a missing one
            assert lineages == (["apple-vision-ocr", "qwen3.8-27b"] if mac else ["qwen3.8-27b"])
            # each reader, and each estimator, was shown this frame and no other
            for r in unit["readings"]:
                assert words in " ".join(g["text"] for g in r["regions"])
            assert [[v["label"] for v in e["values"]] for e in unit["estimates"]] \
                == [[words.split()[0]]] * 2

    def test_a_single_image_is_one_frame(self, tmp_path, monkeypatch):
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        _qwen(monkeypatch, tmp_path, ["Alpha 11"])
        _text("Alpha 11").save(tmp_path / "photo.png")
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        assert code == 0 and [u["id"] for u in rec["units"]] == ["f1"]

    def test_a_jpegs_preview_frames_are_not_pages(self, tmp_path):
        # a camera JPEG (MPO) carries the same shot again as a preview: one frame
        shot = _text("Alpha 11")
        shot.save(tmp_path / "photo.jpg", format="MPO", save_all=True, append_images=[shot.resize((300, 100))])
        assert Image.open(tmp_path / "photo.jpg").n_frames == 2
        with readers.open_source(tmp_path / "photo.jpg") as source:
            assert len(source) == 1

    def test_an_animated_pngs_frames_are_not_pages(self, tmp_path):
        # an animation, not a document: one frame, the one any viewer shows
        # first (batch-13 review R13-11)
        shot = _text("Alpha 11")
        shot.save(tmp_path / "anim.png", save_all=True, append_images=[_text("Beta 22")] * 11)
        assert Image.open(tmp_path / "anim.png").n_frames == 12
        with readers.open_source(tmp_path / "anim.png") as source:
            assert len(source) == 1

    def test_a_frame_is_one_figure_as_a_scanned_page_is(self, tmp_path, monkeypatch):
        # ADR "a scanned page": the whole frame is asked for estimates once
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        made = _qwen(monkeypatch, tmp_path, ["Alpha 11", "NONE"])
        _text("Alpha 11").save(tmp_path / "photo.png")
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        assert code == 0
        assert [body["messages"][0]["content"][0]["text"] for body in made] == [qwen.BRIEF,
                                                                                qwen.ESTIMATE_BRIEF]
        assert [e["values"] for e in rec["units"][0]["estimates"]] == [[]]


class TestUpright:
    def _rotated(self, path: Path) -> Path:
        # stored sideways, as a phone held on its side writes it
        exif = Image.Exif()
        exif[0x0112] = ROTATED_RIGHT
        _text("Alpha 11").rotate(90, expand=True).save(path, exif=exif)
        return path

    def test_a_rotated_jpg_is_shown_upright(self, tmp_path):
        with readers.open_source(self._rotated(tmp_path / "photo.jpg")) as source:
            picture = source.picture(1, readers.DPI)
            shown = Image.open(io.BytesIO(source.png(1)))
        for seen in (picture, shown):
            ink = Image.eval(seen.convert("L"), lambda v: 255 - v).getbbox()
            # level, and the words at the left where they were written: turned
            # the wrong way, they would sit at the right, upside down (R13-6)
            assert seen.width > seen.height and ink is not None and ink[2] < seen.width / 2

    @needs_mac
    def test_a_rotated_jpg_reads_upright(self, tmp_path):
        reading = apple_vision.read(self._rotated(tmp_path / "photo.jpg"))[1]
        (box,) = [g["bbox"] for g in reading["regions"] if g["text"] == "Alpha 11"]
        # Vision reads upside-down words too: where they sit says which way is up
        assert box[2] < 0.5


class TestPixels:
    def test_transparency_is_shown_on_white(self, tmp_path):
        # black words on a transparent ground: flattened on black they vanish
        words = _text("Alpha 11").convert("L")
        clear = Image.new("RGBA", words.size, (0, 0, 0, 0))
        clear.putalpha(words.point(lambda v: 255 - v))
        clear.save(tmp_path / "logo.png")
        with readers.open_source(tmp_path / "logo.png") as source:
            picture = source.picture(1, readers.DPI)
        assert picture.mode == "RGB" and picture.getpixel((0, 0)) == (255, 255, 255)
        assert min(picture.convert("L").getdata()) < 64

    def test_a_16_bit_scan_keeps_its_contrast(self, tmp_path):
        deep = _text("Alpha 11").convert("L").point(lambda v: v * 257, mode="I").convert("I;16")
        deep.save(tmp_path / "scan.tiff")
        with readers.open_source(tmp_path / "scan.tiff") as source:
            grey = source.picture(1, readers.DPI).convert("L")
        assert grey.getpixel((0, 0)) > 240 and min(grey.getdata()) < 64

    def test_a_large_photo_is_shown_to_a_model_at_a_bounded_size(self, tmp_path):
        _text("Alpha 11", size=(6000, 2000)).save(tmp_path / "big.png")
        with readers.open_source(tmp_path / "big.png") as source:
            whole = Image.open(io.BytesIO(source.png(1)))
            crop = Image.open(io.BytesIO(source.png(1, [0.0, 0.0, 0.5, 0.5])))
            # OCR reads every pixel: only what goes over the wire is bounded
            assert source.picture(1, readers.DPI).size == (6000, 2000)
        for shown in (whole, crop):
            assert shown.width * shown.height <= readers.MODEL_PIXELS
        # the bound costs no more than it must: the whole frame keeps its shape
        assert whole.width * whole.height > 0.98 * readers.MODEL_PIXELS
        assert abs(whole.width / whole.height - 3) < 0.01

    def test_a_tall_receipt_keeps_legible_lines(self, tmp_path):
        # a bound on the long side would show an 800×12000 receipt 137 px
        # wide, every number a smear (batch-13 review R13-4): bound the area
        Image.new("L", (800, 12000), 255).save(tmp_path / "receipt.png")
        with readers.open_source(tmp_path / "receipt.png") as source:
            shown = Image.open(io.BytesIO(source.png(1)))
        assert shown.width >= 500 and shown.width * shown.height <= readers.MODEL_PIXELS

    # each shape the 1-px floor once pushed past the bound (R13-24)
    @pytest.mark.parametrize("size", [(9_000_000, 1), (1, 9_000_000), (2, 9_000_000)])
    def test_even_a_one_pixel_strip_stays_within_the_bound(self, tmp_path, size):
        # the 1-px floor must not push the area past the bound (R13-19)
        Image.new("L", size, 255).save(tmp_path / "strip.png")
        with readers.open_source(tmp_path / "strip.png") as source:
            shown = Image.open(io.BytesIO(source.png(1)))
        assert shown.width * shown.height <= readers.MODEL_PIXELS

    def test_a_small_image_is_never_enlarged(self, tmp_path):
        _text("Alpha 11").save(tmp_path / "photo.png")
        with readers.open_source(tmp_path / "photo.png") as source:
            assert Image.open(io.BytesIO(source.png(1))).size == (1200, 400)

    def test_a_crop_is_the_stretch_with_a_margin(self, tmp_path):
        _text("Alpha 11").save(tmp_path / "photo.png")
        with readers.open_source(tmp_path / "photo.png") as source:
            crop = Image.open(io.BytesIO(source.png(1, [0.25, 0.25, 0.75, 0.75])))
        assert crop.size == (round(1200 * 0.52), round(400 * 0.52))


class TestRefusals:
    def test_a_corrupt_image_is_unreadable_without_a_record(self, tmp_path, capsys):
        (tmp_path / "photo.png").write_bytes(b"\x89PNG\r\n\x1a\n not really")
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        err = capsys.readouterr().err
        assert code == 1 and rec is None
        assert "photo.png: unreadable" in err and "Traceback" not in err

    @pytest.mark.parametrize("mac", [False, pytest.param(True, marks=needs_mac)])
    def test_a_truncated_image_is_unreadable(self, tmp_path, monkeypatch, capsys, mac):
        # with no pixel reader at all (ubuntu, no roles), nothing else decodes
        # the frames: a cut file must still never pass for an unread one
        monkeypatch.setattr(apple_vision, "is_mac", lambda: mac)
        buf = io.BytesIO()
        _text("Alpha 11").save(buf, format="PNG")
        (tmp_path / "photo.png").write_bytes(buf.getvalue()[: len(buf.getvalue()) // 2])
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        assert code == 1 and rec is None and "photo.png: unreadable" in capsys.readouterr().err

    @pytest.mark.parametrize("codec", [34712, 50002])
    def test_a_frame_in_a_codec_pillow_lacks_is_unreadable(self, tmp_path, capsys, codec):
        # JPEG 2000 / JPEG XL in the second frame: Pillow raises KeyError while
        # counting (batch-13 review R13-15)
        words = _text("Alpha 11").convert("L")
        words.save(tmp_path / "ok.tiff", save_all=True, append_images=[words], compression="packbits")
        data = bytearray((tmp_path / "ok.tiff").read_bytes())
        first = struct.unpack_from("<I", data, 4)[0]
        second = struct.unpack_from("<I", data, first + 2 + 12 * struct.unpack_from("<H", data, first)[0])
        second = second[0]
        for k in range(struct.unpack_from("<H", data, second)[0]):
            at = second + 2 + 12 * k
            if struct.unpack_from("<H", data, at)[0] == 0x0103:
                struct.pack_into("<H", data, at + 8, codec)
        (tmp_path / "scan.tiff").write_bytes(bytes(data))
        code, rec = _read(tmp_path / "scan.tiff", tmp_path)
        err = capsys.readouterr().err
        assert code == 1 and rec is None
        assert "scan.tiff: unreadable" in err and "Traceback" not in err

    def test_a_heic_frame_of_zero_size_is_unreadable(self, tmp_path, capsys):
        # pillow-heif raises RuntimeError on load (a fuzzed file, R13-15)
        src = tmp_path / "photo.heic"
        src.write_bytes((Path(__file__).parent / "fixtures_images" / "zero-size-frame.heic").read_bytes())
        code, rec = _read(src, tmp_path)
        err = capsys.readouterr().err
        assert code == 1 and rec is None and "photo.heic: unreadable" in err

    @pytest.mark.parametrize("raised", [KeyError(7), RuntimeError("codec"), IndexError(0),
                                        ZeroDivisionError()])
    def test_whatever_pillow_raises_on_a_frame_is_unreadable(self, tmp_path, monkeypatch, capsys,
                                                              raised):
        # the class, not a list: any failure inside Pillow's own decoding is
        # the file's, said by name (R13-15)
        _text("Alpha 11").save(tmp_path / "photo.png")

        def _load(self):
            raise raised

        monkeypatch.setattr(Image.Image, "load", _load)
        monkeypatch.setattr(PngImagePlugin.PngImageFile, "load", _load, raising=False)
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        assert code == 1 and rec is None and "photo.png: unreadable" in capsys.readouterr().err

    def test_a_file_whose_frames_cannot_be_counted_is_closed(self, tmp_path, monkeypatch):
        # the open handle must not outlive the refusal (R13-18)
        closed: list[bool] = []
        real = Image.Image.close
        monkeypatch.setattr(Image.Image, "close", lambda self: closed.append(True) or real(self))
        monkeypatch.setattr(TiffImagePlugin.TiffImageFile, "n_frames",
                            property(lambda self: (_ for _ in ()).throw(KeyError(34712))))
        words = _text("Alpha 11").convert("L")
        words.save(tmp_path / "scan.tiff", save_all=True, append_images=[words], compression="packbits")
        with pytest.raises(readers.Unreadable):
            readers.open_source(tmp_path / "scan.tiff")
        assert closed

    @pytest.mark.parametrize("cut", ["inside the second frame's header", "past the end"])
    @pytest.mark.parametrize("mac", [False, pytest.param(True, marks=needs_mac)])
    def test_a_broken_multi_frame_tiff_is_unreadable(self, tmp_path, monkeypatch, capsys, cut, mac):
        # counting frames walks every header: a broken one must be said, not
        # crash (batch-13 review R13-2)
        monkeypatch.setattr(apple_vision, "is_mac", lambda: mac)
        words = _text("Alpha 11").convert("L")
        words.save(tmp_path / "ok.tiff", save_all=True, append_images=[words], compression="packbits")
        data = bytearray((tmp_path / "ok.tiff").read_bytes())
        first = struct.unpack_from("<I", data, 4)[0]
        link = first + 2 + 12 * struct.unpack_from("<H", data, first)[0]
        second = struct.unpack_from("<I", data, link)[0]
        if cut == "past the end":
            struct.pack_into("<I", data, link, len(data) + 1000)
        else:
            data = data[: second + 6]
        (tmp_path / "scan.tiff").write_bytes(bytes(data))
        code, rec = _read(tmp_path / "scan.tiff", tmp_path)
        err = capsys.readouterr().err
        assert code == 1 and rec is None
        assert "scan.tiff: unreadable" in err and "Traceback" not in err

    @pytest.mark.parametrize("orientation", [5, 6, 7, 8])
    @pytest.mark.parametrize("mode", ["L", "I;16", "I", "RGB", "RGBA", "CMYK", "P", "1", "LA", "F"])
    def test_any_uncompressed_tiff_stored_turned_is_refused_by_name(self, tmp_path, capsys,
                                                                    orientation, mode):
        # Pillow 12.3 decodes many of these modes scrambled (grey, RGBA,
        # CMYK, palette), past repair after load. Which ones changes with
        # Pillow, so none is read: said, never read as garbage (batch-13
        # review R13-5, R13-16, R13-20)
        frame = _text("Alpha 11")
        frame = (frame.convert("L").point(lambda v: v * 257, mode="I").convert("I;16")
                 if mode == "I;16" else frame.convert(mode))
        frame.save(tmp_path / "scan.tiff", compression="raw", tiffinfo={0x0112: orientation})
        code, rec = _read(tmp_path / "scan.tiff", tmp_path)
        assert code == 1 and rec is None
        assert "scan.tiff: unreadable (an uncompressed TIFF stored turned" in capsys.readouterr().err

    @pytest.mark.parametrize("orientation", [5, 6, 7, 8])
    @pytest.mark.parametrize("mode", ["L", "RGBA", "CMYK"])
    def test_one_with_no_compression_tag_is_refused_too(self, tmp_path, capsys, orientation, mode):
        # TIFF 6.0: no Compression tag means uncompressed, and Pillow takes the
        # same scrambling path — what decides is the decoder Pillow chose, not
        # a tag describing it (batch-13 review R13-25)
        _text("Alpha 11").convert(mode).save(tmp_path / "ok.tiff", compression="raw",
                                             tiffinfo={0x0112: orientation})
        data = bytearray((tmp_path / "ok.tiff").read_bytes())
        first = struct.unpack_from("<I", data, 4)[0]
        for k in range(struct.unpack_from("<H", data, first)[0]):
            at = first + 2 + 12 * k
            if struct.unpack_from("<H", data, at)[0] == 0x0103:
                # retagged out of the way, in place: ascending order still holds
                struct.pack_into("<H", data, at, 0x0104)
        (tmp_path / "scan.tiff").write_bytes(bytes(data))
        assert 0x0103 not in Image.open(tmp_path / "scan.tiff").tag_v2
        code, rec = _read(tmp_path / "scan.tiff", tmp_path)
        assert code == 1 and rec is None
        assert "scan.tiff: unreadable (an uncompressed TIFF stored turned" in capsys.readouterr().err

    def test_a_fault_of_ours_is_never_blamed_on_the_file(self, tmp_path, monkeypatch):
        # only Pillow's decoding is guarded: a bug in our own flattening must
        # crash, not read as "unreadable" (batch-13 review R13-22, R13-26)
        _text("Alpha 11").save(tmp_path / "photo.png")

        def _bug(frame):
            raise ZeroDivisionError("ours")

        monkeypatch.setattr(readers, "_upright", _bug)
        with readers.open_source(tmp_path / "photo.png") as source, \
                pytest.raises(ZeroDivisionError, match="ours"):
            source.picture(1, readers.DPI)

    @pytest.mark.parametrize(("fmt", "name", "exif"), [
        ("PNG", "photo.png", b"ZZ\x00*\x00\x00\x00\x08"),
        ("HEIF", "photo.heic", b"Exif\x00\x00ZZ\x00*\x00\x00\x00\x08")])
    def test_a_broken_exif_block_is_unreadable_not_a_crash(self, tmp_path, monkeypatch, capsys,
                                                         fmt, name, exif):
        # reading the orientation is Pillow's decoding too: its SyntaxError on
        # a broken block is the file's, said by name (batch-13 review R13-21)
        from pillow_heif import register_heif_opener
        register_heif_opener()
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        _text("Alpha 11").save(tmp_path / name, fmt, exif=exif)
        code, rec = _read(tmp_path / name, tmp_path)
        err = capsys.readouterr().err
        assert code == 1 and rec is None
        assert f"{name}: unreadable" in err and "Traceback" not in err

    def test_running_out_of_memory_is_said_as_too_large(self, tmp_path, monkeypatch, capsys):
        # a valid frame this machine cannot hold is not a broken file (R13-23)
        _text("Alpha 11").save(tmp_path / "photo.png")

        def _load(self):
            raise MemoryError

        monkeypatch.setattr(PngImagePlugin.PngImageFile, "load", _load, raising=False)
        monkeypatch.setattr(Image.Image, "load", _load)
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        assert code == 1 and rec is None and "photo.png: too large to read" in capsys.readouterr().err

    @pytest.mark.parametrize("compression", ["packbits", "tiff_lzw", "tiff_deflate"])
    def test_a_compressed_tiff_stored_turned_reads_upright(self, tmp_path, compression):
        # the refusal is for Pillow's raw decoder alone: the advice it gives,
        # "re-save it compressed", must lead to a file that reads (R13-29)
        upright = _text("Alpha 11")
        upright.rotate(90, expand=True).save(tmp_path / "scan.tiff", compression=compression,
                                             tiffinfo={0x0112: 6})
        with readers.open_source(tmp_path / "scan.tiff") as source:
            seen = source.picture(1, readers.DPI)
        ink = Image.eval(seen.convert("L"), lambda v: 255 - v).getbbox()
        assert seen.size == upright.size and ink is not None and ink[2] < seen.width / 2

    @pytest.mark.parametrize("orientation", [1, 2, 3, 4])
    @pytest.mark.parametrize("compression", ["raw", "packbits"])
    def test_a_tiff_turned_any_other_way_is_read(self, tmp_path, monkeypatch, orientation, compression):
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        _qwen(monkeypatch, tmp_path, ["Alpha 11"])
        _text("Alpha 11").save(tmp_path / "scan.tiff", compression=compression,
                               tiffinfo={0x0112: orientation})
        code, rec = _read(tmp_path / "scan.tiff", tmp_path)
        assert code == 0 and [u["id"] for u in rec["units"]] == ["f1"]

    def test_an_image_too_large_to_decode_safely_is_refused(self, tmp_path, monkeypatch, capsys):
        _text("Alpha 11").save(tmp_path / "photo.png")
        # Pillow's own bomb guard, lowered so a small file trips it
        monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
        code, rec = _read(tmp_path / "photo.png", tmp_path)
        assert code == 1 and rec is None and "photo.png: too large to read" in capsys.readouterr().err

    @pytest.mark.parametrize("unit", ["p²", "p¹", "f³"])
    def test_a_unit_named_with_a_superscript_is_refused_not_crashed(self, tmp_path, capsys, unit):
        # `²`.isdigit() is True and int("²") raises (batch-13 review R13-12)
        doc = pymupdf.open()
        doc.new_page().insert_text((60, 120), "Alpha 11", fontsize=28)
        doc.save(tmp_path / "r.pdf")
        regions = tmp_path / "d.json"
        regions.write_text(json.dumps([{"unit": unit, "bbox": [0, 0, 1, 1], "readings": {}}]))
        code, rec = _read(tmp_path / "r.pdf", tmp_path, "--regions", str(regions))
        err = capsys.readouterr().err
        assert code == 2 and rec is None and "is no page of this source" in err and "Traceback" not in err

    def test_a_third_reading_of_an_image_is_refused_by_name(self, tmp_path, capsys):
        # Apple OCR and Qwen are already its two readers: Qwen again would be
        # the same lineage, and settle nothing
        _text("Alpha 11").save(tmp_path / "photo.png")
        regions = tmp_path / "d.json"
        regions.write_text(json.dumps([{"unit": "f1", "bbox": [0, 0, 1, 1], "readings": {}}]))
        code, rec = _read(tmp_path / "photo.png", tmp_path, "--regions", str(regions))
        assert code == 2 and rec is None
        assert "photo.png: no third reader for an image" in capsys.readouterr().err


class TestHeic:
    def test_heic_reads_through_pillow_heif(self, tmp_path, monkeypatch):
        import pillow_heif
        monkeypatch.setattr(apple_vision, "is_mac", lambda: False)
        made = _qwen(monkeypatch, tmp_path, ["Alpha 11"])
        pillow_heif.from_pillow(_text("Alpha 11")).save(tmp_path / "photo.heic", quality=90)
        code, rec = _read(tmp_path / "photo.heic", tmp_path)
        assert code == 0 and [u["id"] for u in rec["units"]] == ["f1"]
        assert [r["regions"] for r in rec["units"][0]["readings"]] == [[{"bbox": None, "text": "Alpha 11"}]]
        assert _shown(made[0]).size == (1200, 400)

    def test_heic_without_pillow_heif_is_refused_by_name(self, tmp_path, monkeypatch, capsys):
        real = builtins.__import__

        def _no_heif(name, *args, **kwargs):
            if name.startswith("pillow_heif"):
                raise ImportError(name)
            return real(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", _no_heif)
        (tmp_path / "photo.heic").write_bytes(b"\0" * 64)
        code, rec = _read(tmp_path / "photo.heic", tmp_path)
        assert code == 2 and rec is None
        assert "photo.heic: needs pillow-heif" in capsys.readouterr().err


class TestJudge:
    def test_each_disputed_frame_is_shown_to_the_judge(self, tmp_path, monkeypatch):
        import judges
        shown: list[int] = []
        monkeypatch.setattr(judges, "judges", lambda policy: ["a judge"])
        monkeypatch.setattr(judges, "ask", lambda found, png, readings, label, strikes:
                            shown.append(Image.open(io.BytesIO(png)).width) or None)
        entries = tmp_path / "d.json"
        entries.write_text(json.dumps([
            {"unit": f"f{n}", "bbox": [0.0, 0.0, 1.0, 1.0], "kind": "reading",
             "readings": {"Apple OCR": "x 1", "qwen3.8-27b": "x 7"}} for n in (3, 2)]))
        with pytest.raises(read.Refused, match="no judge answered"):
            judge.judge_source(_frames(tmp_path / "scan.tiff"), "cloud-ok", entries)
        assert shown == [1400, 1300]

    def test_a_frame_is_shown_to_the_judge(self, tmp_path, monkeypatch):
        import judges
        _text("Alpha 11").save(tmp_path / "photo.png")
        shown: list[bytes] = []
        monkeypatch.setattr(judges, "judges", lambda policy: ["a judge"])
        monkeypatch.setattr(judges, "ask", lambda found, png, readings, label, strikes:
                            shown.append(png) or None)
        entries = tmp_path / "d.json"
        entries.write_text(json.dumps([{"unit": "f1", "bbox": [0.0, 0.0, 0.5, 1.0], "kind": "reading",
                                        "readings": {"Apple OCR": "Alpha 11", "qwen3.8-27b": "Alpha 17"}}]))
        with pytest.raises(read.Refused, match="no judge answered"):
            judge.judge_source(tmp_path / "photo.png", "cloud-ok", entries)
        (png,) = shown
        assert Image.open(io.BytesIO(png)).size == (round(1200 * 0.51), 400)
