#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["openpyxl>=3.1.0", "pymupdf>=1.28.2,<2", "pillow>=10.0.0", "python-pptx==1.0.2"]
# ///
"""The two folders the boundary set (C72) runs in: a plain folder holding the files its
queries name, and a Fusion bucket with those files in its inbox.

    uv run make_workspaces.py <dest>   →   <dest>/plain, <dest>/bucket
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "fusion-intake" / "tests"))
import make_fixtures as fx

BUCKET_CARD = """---
name: studio
kind: personal
description: The studio's working bucket.
fusion_version: "1.0"
created: 2026-07-10
---

The studio's bucket.

## Conventions

### Rules

### Delegations
"""


def plain(root: Path) -> None:
    # sources/ and library/ are common folder names: with no bucket here, they are the converter's
    for sub in ("docs", "exports", "book", "sources", "library"):
        (root / sub).mkdir(parents=True)
    fx.make_xlsx(root / "budget.xlsx")
    fx.make_text_pdf(root / "docs" / "contract-northwind.pdf")
    fx.make_docx(root / "docs" / "contract-acme.docx")
    fx.make_scanned_pdf(root / "scan.pdf")
    fx.make_pptx(root / "deck.pptx")
    fx.make_csv(root / "exports" / "stock.csv")
    fx.make_xlsx(root / "exports" / "scores.xlsx")
    fx.make_text_pdf(root / "report.pdf")
    fx.make_text_pdf(root / "application.pdf")
    fx.make_text_pdf(root / "sources" / "supplier-audit.pdf")
    fx.make_docx(root / "library" / "handbook.docx")
    (root / "notes.md").write_text(
        "# Q3 findings\n\nRevenue grew 12%.\n", encoding="utf-8"
    )
    for n in (1, 2):
        (root / "book" / f"chapter-{n}.md").write_text(
            f"# Chapter {n}\n\nText.\n", encoding="utf-8"
        )


def bucket(root: Path) -> None:
    for zone in ("inbox", "sources", "library", "activities", "output", "workbench"):
        (root / zone).mkdir(parents=True)
    (root / "BUCKET.md").write_text(BUCKET_CARD, encoding="utf-8")
    (root / "LEDGER.md").write_text("# Ledger\n", encoding="utf-8")
    (root / "sources" / "MANIFEST.md").write_text(
        "# Manifest\n\n| file | added | by | sha256 | library |\n|---|---|---|---|---|\n",
        encoding="utf-8",
    )
    fx.make_xlsx(root / "inbox" / "budget.xlsx")
    fx.make_text_pdf(root / "inbox" / "contract.pdf")
    fx.make_pptx(root / "inbox" / "deck.pptx")


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    shutil.rmtree(dest, ignore_errors=True)
    plain(dest / "plain")
    bucket(dest / "bucket")
    print(dest)
