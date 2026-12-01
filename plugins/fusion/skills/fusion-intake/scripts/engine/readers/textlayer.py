# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0"]
# ///
"""The PDF text layer as a reader — font-table decoding, no pixels.

Lineage `pdf-text`: independent of any OCR because it never sees the image.
"""

from pathlib import Path

import pymupdf

from readers import clamp_box

READER, ENGINE, LINEAGE = "text layer", "pymupdf", "pdf-text"


def read_pdf(path: Path) -> dict[int, dict]:
    """1-based page number -> reading; pages with no text are absent."""
    out: dict[int, dict] = {}
    with pymupdf.open(path) as doc:
        for number, page in enumerate(doc, start=1):
            rect = page.rect
            regions = []
            # blocks: (x0, y0, x1, y1, text, block_no, block_type); type 1 is an image
            for x0, y0, x1, y1, text, _, kind in page.get_text("blocks"):
                text = text.strip()
                if kind != 0 or not text:
                    continue
                regions.append(
                    {
                        "bbox": clamp_box(
                            (x0 - rect.x0) / rect.width,
                            (y0 - rect.y0) / rect.height,
                            (x1 - rect.x0) / rect.width,
                            (y1 - rect.y0) / rect.height,
                        ),
                        "text": text,
                    }
                )
            if regions:
                out[number] = {
                    "reader": READER,
                    "engine": ENGINE,
                    "version": pymupdf.VersionBind,
                    "lineage": LINEAGE,
                    "regions": regions,
                }
    return out
