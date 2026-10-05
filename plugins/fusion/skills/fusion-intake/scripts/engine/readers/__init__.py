# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0"]
# ///
"""Readers — each reads a source alone and names itself.

A reading is `{"reader", "engine", "version", "lineage", "regions"}`; every
region is `{"bbox", "text"}` with `bbox` in SPACE. Readers never compare
each other: deciding agreement is the notary's (`shaping verify`), so a
reader that sees nothing abstains rather than emitting an empty reading.
Two settings of one engine share a lineage — the notary counts lineages,
not readings.
"""

import pymupdf

# Page fractions (0–1) of width and height, origin top-left, corners
# [x0, y0, x1, y1]. Every reader converts into it; nothing downstream does.
SPACE = "page-unit-tl"


def clamp_box(x0: float, y0: float, x1: float, y1: float) -> list[float]:
    """A box in SPACE — glyph overhang may poke past the page edge."""
    return [min(1.0, max(0.0, v)) for v in (x0, y0, x1, y1)]


DPI, CROP_DPI = 150, 200
# a stretch's box hugs its glyphs; a little page around it keeps their edges
CROP_MARGIN = 0.01


def page_image(page: pymupdf.Page, box: list[float] | None) -> bytes:
    """The PNG a model is shown: the whole page, or the stretch at `box`
    with a margin, sharper since it is smaller."""
    if box is None:
        return page.get_pixmap(dpi=DPI, alpha=False).tobytes("png")
    rect = page.rect
    x0, y0, x1, y1 = (max(0.0, box[0] - CROP_MARGIN), max(0.0, box[1] - CROP_MARGIN),
                      min(1.0, box[2] + CROP_MARGIN), min(1.0, box[3] + CROP_MARGIN))
    clip = pymupdf.Rect(rect.x0 + x0 * rect.width, rect.y0 + y0 * rect.height,
                        rect.x0 + x1 * rect.width, rect.y0 + y1 * rect.height)
    return page.get_pixmap(dpi=CROP_DPI, clip=clip, alpha=False).tobytes("png")
