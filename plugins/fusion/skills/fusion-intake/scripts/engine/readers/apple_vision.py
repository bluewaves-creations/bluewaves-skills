# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "ocrmac>=1.0.1; sys_platform == 'darwin'"]
# ///
"""Apple Vision OCR as a reader — pixels, not the font table.

macOS only, detected before use: off a Mac the reader is simply absent (no
reading, no log line). VNRecognizeTextRequest returns one observation per
text line, boxed normalized with the origin bottom-left as (x, y, w, h).
"""

import platform
import sys
from pathlib import Path

import pymupdf

from readers import clamp_box

READER, ENGINE, LINEAGE = "Apple OCR", "apple-vision", "apple-vision-ocr"
# One fixed setting: a second DPI would be the same lineage, never a second reader.
DPI = 200
LANGUAGES = ["fr-FR", "en-US"]


def is_mac() -> bool:
    return sys.platform == "darwin" and platform.mac_ver()[0] != ""


def available() -> bool:
    return is_mac()


def read_pdf(path: Path) -> dict[int, dict]:
    """1-based page number -> reading; pages where Vision sees no text are absent."""
    from ocrmac import ocrmac  # pyobjc exists only on macOS
    from PIL import Image

    version = platform.mac_ver()[0]
    out: dict[int, dict] = {}
    with pymupdf.open(path) as doc:
        for number, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=DPI, alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            lines = ocrmac.text_from_image(image, recognition_level="accurate",
                                           language_preference=LANGUAGES)
            regions = []
            for text, _confidence, (x, y, w, h) in lines:
                text = text.strip()
                if text:
                    regions.append({"bbox": clamp_box(x, 1.0 - y - h, x + w, 1.0 - y), "text": text})
            if regions:
                out[number] = {"reader": READER, "engine": ENGINE, "version": version,
                               "lineage": LINEAGE, "regions": regions}
    return out
