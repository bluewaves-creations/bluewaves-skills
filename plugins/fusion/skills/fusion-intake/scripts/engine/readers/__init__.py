# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Readers — each reads a source alone and names itself.

A reading is `{"reader", "engine", "version", "lineage", "regions"}`; every
region is `{"bbox", "text"}` with `bbox` in SPACE. Readers never compare
each other: deciding agreement is the notary's (`shaping verify`), so a
reader that sees nothing abstains rather than emitting an empty reading.
Two settings of one engine share a lineage — the notary counts lineages,
not readings.
"""

# Page fractions (0–1) of width and height, origin top-left, corners
# [x0, y0, x1, y1]. Every reader converts into it; nothing downstream does.
SPACE = "page-unit-tl"


def clamp_box(x0: float, y0: float, x1: float, y1: float) -> list[float]:
    """A box in SPACE — glyph overhang may poke past the page edge."""
    return [min(1.0, max(0.0, v)) for v in (x0, y0, x1, y1)]
