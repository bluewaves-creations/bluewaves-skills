# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "pillow-heif>=1.0"]
# ///
"""Readers — each reads a source alone and names itself.

A reading is `{"reader", "engine", "version", "lineage", "regions"}`; every
region is `{"bbox", "text"}` with `bbox` in SPACE. Readers never compare
each other, so a reader that sees nothing abstains rather than emitting an
empty reading. Two settings of one engine share a lineage: independence is
counted in lineages, not readings.

The pixel reader (Apple OCR) sees a source through `open_source`: its units
as pictures, numbered from 1.
"""

import ast
import io
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple, Self, TypeVar

import pymupdf
from PIL import Image, ImageOps

# Page fractions (0–1) of width and height, origin top-left, corners
# [x0, y0, x1, y1]. Every reader converts into it; nothing downstream does.
SPACE = "page-unit-tl"


def clamp_box(x0: float, y0: float, x1: float, y1: float) -> list[float]:
    """A box in SPACE — glyph overhang may poke past the page edge."""
    return [min(1.0, max(0.0, v)) for v in (x0, y0, x1, y1)]


DPI, CROP_DPI = 150, 200
# a stretch's box hugs its glyphs; a little page around it keeps their edges
CROP_MARGIN = 0.01
# a figure smaller than this share of the page is a logo or an icon, never a chart
FIGURE_MIN = 0.04
# the axis ticks and category labels are text set beside the drawing, not in
# it: a word this near (a share of the page) belongs to the figure
FIGURE_MARGIN = 0.05


def _margined(box: list[float]) -> tuple[float, float, float, float]:
    return (
        max(0.0, box[0] - CROP_MARGIN),
        max(0.0, box[1] - CROP_MARGIN),
        min(1.0, box[2] + CROP_MARGIN),
        min(1.0, box[3] + CROP_MARGIN),
    )


def figures(page: pymupdf.Page) -> list[list[float]]:
    """Boxes (in SPACE) around what may be a chart: clustered line-art and
    images, overlapping ones merged, with the words set beside them."""
    rect = page.rect
    boxes = [pymupdf.Rect(r) for r in page.cluster_drawings()]
    boxes += [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
    boxes = [b & rect for b in boxes]
    merged: list[pymupdf.Rect] = []
    for b in boxes:
        # a box joining two merged ones joins them too
        while (other := next((m for m in merged if m.intersects(b)), None)) is not None:
            merged.remove(other)
            b = b | other
        merged.append(b)
    words = [pymupdf.Rect(w[:4]) for w in page.get_text("words")]
    dx, dy = FIGURE_MARGIN * rect.width, FIGURE_MARGIN * rect.height
    out = []
    for b in sorted(merged, key=lambda b: (b.y0, b.x0)):
        if b.width * b.height < FIGURE_MIN * rect.width * rect.height:
            continue
        near = b + (-dx, -dy, dx, dy)
        for w in words:
            if w.intersects(near):
                b = b | w
        out.append(
            clamp_box(
                (b.x0 - rect.x0) / rect.width,
                (b.y0 - rect.y0) / rect.height,
                (b.x1 - rect.x0) / rect.width,
                (b.y1 - rect.y0) / rect.height,
            )
        )
    return out


class Family(NamedTuple):
    """What a source's units are: their id prefix and kind, and whether a
    text layer reads them beside the pixels."""

    prefix: str
    kind: str
    text_layer: bool


PAGES = Family("p", "page", text_layer=True)
FRAMES = Family("f", "frame", text_layer=False)
# a workbook's units are its sheets, read cell by cell — no pixels at all;
# a delimited file is a workbook of one sheet
SHEETS = Family("s", "sheet", text_layer=False)
# a flowing document has no page: one unit, its blocks read in order (21.1)
DOCUMENTS = Family("d", "document", text_layer=False)
# a presentation flows slide by slide: one unit each, read as a document is (22.1)
PRESENTATIONS = Family("sl", "slide", text_layer=False)
WORKBOOKS = {".xlsx", ".xlsm"}
WORD_PROCESSING = {".docx", ".odt", ".rtf"}
SLIDE_SHOWS = {".pptx", ".odp"}
DELIMITED = {".csv", ".tsv"}
LEGACY_WORKBOOKS = {".xls"}


class PdfSource:
    """A PDF's pages: unit n is page n."""

    family = PAGES

    def __init__(self, path: Path) -> None:
        self._doc = pymupdf.open(path)

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._doc.close()

    def __len__(self) -> int:
        return self._doc.page_count

    def png(self, n: int, box: list[float] | None = None) -> bytes:
        """The PNG a model is shown: the whole page, or the stretch at `box`
        with a margin, sharper since it is smaller."""
        page = self._doc[n - 1]
        if box is None:
            return page.get_pixmap(dpi=DPI, alpha=False).tobytes("png")
        rect = page.rect
        x0, y0, x1, y1 = _margined(box)
        clip = pymupdf.Rect(
            rect.x0 + x0 * rect.width,
            rect.y0 + y0 * rect.height,
            rect.x0 + x1 * rect.width,
            rect.y0 + y1 * rect.height,
        )
        return page.get_pixmap(dpi=CROP_DPI, clip=clip, alpha=False).tobytes("png")

    def picture(self, n: int, dpi: int) -> Image.Image:
        """The page as an OCR engine reads it, rendered at `dpi`."""
        pix = self._doc[n - 1].get_pixmap(dpi=dpi, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

    def figures(self, n: int) -> list[list[float]]:
        return figures(self._doc[n - 1])


# a TIFF's or HEIF's frames are pages of content; a JPEG's other frames (MPO)
# are the same shot again, as a preview or a depth map, and an animated PNG's
# are an animation whose first frame is what any viewer shows (R13-11)
IMAGES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".heic", ".heif"}
_ONE_FRAME = {".jpg", ".jpeg", ".png"}
_HEIF = {".heic", ".heif"}
# what goes over the wire: at most a 2048×2048 frame's pixels, whatever the
# shape — enough to read print; a bound on the long side would shrink a tall
# receipt to a smear (batch-13 review R13-4). OCR here reads every pixel
MODEL_PIXELS = 2048 * 2048
# 16-bit greys, which RGB conversion would clip to white
_DEEP = {"I", "I;16", "I;16B", "I;16L", "I;16N"}


class Unreadable(Exception):
    """A supported source that cannot be read; the message is the reason."""


class NotAPick(Unreadable):
    """A person's pick (`--dialect`) the file does not wait for: never read
    under, never abstained on — the run is refused."""


def label(kind: str, value: str) -> str:
    """A pick as a candidate is named: `delimiter ';'`, `encoding
    cp1252` — one spelling, however the pick was written (R16-4)."""
    return f"delimiter {value!r}" if kind == "delimiter" else f"encoding {value}"


def picks(labels) -> dict[str, str]:
    """`delimiter ';'` and `encoding cp1252` — the labels candidates are
    shown under — as {"delimiter": ";", "encoding": "cp1252"}."""
    found: dict[str, str] = {}
    for label in labels:
        kind, _, name = label.partition(" ")
        try:
            value = ast.literal_eval(name) if kind == "delimiter" else name
        except (ValueError, SyntaxError):
            value = None
        if (
            kind not in ("delimiter", "encoding")
            or not isinstance(value, str)
            or not value
        ):
            raise NotAPick(
                f"{label!r} is not a pick (`delimiter ';'`, `encoding cp1252`)"
            )
        if kind in found:
            raise NotAPick(f"two picks of its {kind}")
        found[kind] = value
    return found


# the scripts' floor is 3.11: no PEP 695 type parameters
T = TypeVar("T")
_ORIENTATION = 0x0112


def _decoded(decode: Callable[[], T]) -> T:
    """`decode` is a single call into Pillow — open, count, seek, or load and
    orient — so whatever it raises is the file's: Pillow and its plugins
    raise any class on a malformed file (KeyError for a codec it lacks,
    RuntimeError from pillow-heif, SyntaxError for a broken EXIF block), and
    a list of them only names the ones seen so far (batch-13 review R13-15,
    R13-21). Our own checks run outside it, so a fault of ours stays a fault."""
    try:
        return decode()
    except (Image.DecompressionBombError, MemoryError):
        # a small file that inflates past memory, or a valid frame this
        # machine cannot hold: neither is a broken file (R13-23)
        raise Unreadable("too large to read") from None
    except Exception as exc:
        raise Unreadable(f"unreadable ({type(exc).__name__}: {exc})") from exc


class NeedsLibrary(Exception):
    """A type this machine has no decoder for; the message names it."""


def _upright(frame: Image.Image) -> Image.Image:
    """The frame, already turned upright, as printed: flattened on white
    (black words on a clear ground vanish on black), 16-bit greys scaled."""
    if frame.mode in _DEEP:
        # convert("L") clips a 16-bit grey to white: scale it down instead
        frame = frame.convert("I").point(lambda v: v / 257).convert("L")
    if frame.mode in ("RGBA", "LA", "PA") or "transparency" in frame.info:
        rgba = frame.convert("RGBA")
        ground = Image.new("RGB", rgba.size, "white")
        ground.paste(rgba, mask=rgba.getchannel("A"))
        return ground
    return frame.convert("RGB")


def _bounded(image: Image.Image) -> bytes:
    area = image.width * image.height
    if area > MODEL_PIXELS:
        scale = (MODEL_PIXELS / area) ** 0.5
        # floor, never round: the area must stay within the bound — and a
        # side kept at 1 px makes the other give way (R13-19)
        w, h = max(1, int(image.width * scale)), max(1, int(image.height * scale))
        if w * h > MODEL_PIXELS:
            w, h = (w, MODEL_PIXELS // w) if w <= h else (MODEL_PIXELS // h, h)
        image = image.resize((w, h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


class ImageSource:
    """An image's frames: unit n is frame n, upright."""

    family = FRAMES

    def __init__(self, path: Path) -> None:
        suffix = path.suffix.lower()
        if suffix in _HEIF:
            try:
                from pillow_heif import register_heif_opener
            except ImportError:
                raise NeedsLibrary("needs pillow-heif") from None
            register_heif_opener()
        self._image = _decoded(lambda: Image.open(path))
        try:
            # counting walks every frame's header: a broken one is said here
            self._count = (
                1
                if suffix in _ONE_FRAME
                else _decoded(lambda: getattr(self._image, "n_frames", 1))
            )
        except Unreadable:
            self._image.close()
            raise
        # one frame decoded at a time: a 100-page TIFF never sits in memory whole
        self._frame: tuple[int, Image.Image] | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self._image.close()

    def __len__(self) -> int:
        return self._count

    def picture(self, n: int, dpi: int) -> Image.Image:
        """Frame n at its own resolution: an image has no DPI to render at."""
        if self._frame is None or self._frame[0] != n:
            _decoded(lambda: self._image.seek(n - 1))
            self._refuse_scrambled()
            # turned by its orientation tag: reading the tag decodes EXIF, so
            # it is Pillow's work too, and loads the pixels with it
            turned = _decoded(lambda: ImageOps.exif_transpose(self._image))
            self._frame = (n, _upright(turned))
        return self._frame[1]

    def _refuse_scrambled(self) -> None:
        turned = getattr(self._image, "tag_v2", {}).get(_ORIENTATION)
        # Pillow's own raw decoder, not the Compression tag: TIFF reads a
        # missing tag as uncompressed, and Pillow takes this path all the
        # same (batch-13 review R13-25)
        if turned in (5, 6, 7, 8) and any(
            tile[0] == "raw" for tile in self._image.tile
        ):
            # Pillow 12.3's mmap fast path maps a single raw tile at the turned
            # size, not the stored one: grey, RGBA, CMYK and palette frames
            # come out scrambled, past repair after load. Every raw turned
            # frame is refused, multi-strip ones Pillow reads right included:
            # a check on Pillow's internals would break with them (R13-5,
            # R13-20, R13-30)
            raise Unreadable(
                f"unreadable (an uncompressed TIFF stored turned, orientation "
                f"{turned}: re-save it compressed or upright)"
            )

    def png(self, n: int, box: list[float] | None = None) -> bytes:
        frame = self.picture(n, DPI)
        if box is None:
            return _bounded(frame)
        x0, y0, x1, y1 = _margined(box)
        w, h = frame.size
        return _bounded(
            frame.crop((round(x0 * w), round(y0 * h), round(x1 * w), round(y1 * h)))
        )

    def figures(self, n: int) -> list[list[float]]:
        # a frame is one picture, as a scanned page is: asked once, whole
        # (ADR 2026-10-06 "a scanned page")
        return [[0.0, 0.0, 1.0, 1.0]]


Source = PdfSource | ImageSource


def family(path: Path) -> Family | None:
    """The one place a file's type is told: None when nothing here reads it."""
    suffix = path.suffix.lower()
    if suffix in WORKBOOKS or suffix in DELIMITED or suffix in LEGACY_WORKBOOKS:
        return SHEETS
    if suffix in WORD_PROCESSING:
        return DOCUMENTS
    if suffix in SLIDE_SHOWS:
        return PRESENTATIONS
    return FRAMES if suffix in IMAGES else PAGES if suffix == ".pdf" else None


def open_source(path: Path) -> Source:
    """A source's units as pictures: a PDF's pages or an image's frames. A
    workbook has none — its cells are read as text."""
    fam = family(path)
    if fam is FRAMES:
        return ImageSource(path)
    if fam is PAGES:
        return PdfSource(path)
    raise ValueError(
        f"{path.name}: no pictures for a {fam.kind if fam else 'unsupported'} source"
    )
