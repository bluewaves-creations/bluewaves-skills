# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""Readers — each reads a source alone and names itself.

A reading is `{"reader", "engine", "version", "lineage", "regions"}`; every
region is `{"bbox", "text"}` with `bbox` in SPACE. Readers never compare
each other: deciding agreement is the notary's (`shaping verify`), so a
reader that sees nothing abstains rather than emitting an empty reading.
Two settings of one engine share a lineage — the notary counts lineages,
not readings.

The pixel readers (Apple OCR, Qwen), the second estimator and the judge
see a source through `open_source`: its units as pictures, numbered from 1.
"""

from pathlib import Path
from typing import Self

import pymupdf
from PIL import Image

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
    return (max(0.0, box[0] - CROP_MARGIN), max(0.0, box[1] - CROP_MARGIN),
            min(1.0, box[2] + CROP_MARGIN), min(1.0, box[3] + CROP_MARGIN))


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
        out.append(clamp_box((b.x0 - rect.x0) / rect.width, (b.y0 - rect.y0) / rect.height,
                             (b.x1 - rect.x0) / rect.width, (b.y1 - rect.y0) / rect.height))
    return out


class PdfSource:
    """A PDF's pages: unit n is page n."""

    prefix, kind = "p", "page"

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
        clip = pymupdf.Rect(rect.x0 + x0 * rect.width, rect.y0 + y0 * rect.height,
                            rect.x0 + x1 * rect.width, rect.y0 + y1 * rect.height)
        return page.get_pixmap(dpi=CROP_DPI, clip=clip, alpha=False).tobytes("png")

    def picture(self, n: int, dpi: int) -> Image.Image:
        """The page as an OCR engine reads it, rendered at `dpi`."""
        pix = self._doc[n - 1].get_pixmap(dpi=dpi, alpha=False)
        return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

    def figures(self, n: int) -> list[list[float]]:
        return figures(self._doc[n - 1])


def open_source(path: Path) -> PdfSource:
    return PdfSource(path)
