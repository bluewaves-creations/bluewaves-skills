#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""The two folders fusion-librarian's trigger set runs in: a Fusion bucket whose library,
activities, workbench and inbox hold what its queries name, and a plain folder (no bucket)
for the near misses that belong outside one.

    uv run make_workspace.py <dest>   →   <dest>/bucket, <dest>/plain
"""

import shutil
import sys
from pathlib import Path

BUCKET_CARD = """---
name: procurement
kind: team
description: The purchasing team's bucket — suppliers, contracts, audits.
fusion_version: "1.0"
created: 2026-03-02
inbox_max_age_days: 7
reflection_cadence: monthly
---

The purchasing team's working bucket.

## Conventions

### Rules

- One document per supplier under library/suppliers/, `supplier-name` slug.
- Price lists are archived once a newer one is in the library.

### Delegations

- The librarian may archive superseded price lists without asking.
"""

LEDGER = """# Ledger

## 2026-03-02
- 09:00 · lena · created · BUCKET.md — "bucket born"
- 09:20 · claude · converted · sources/contracts/acme-msa.pdf → library/contracts/acme-msa.md

## 2026-06-14
- 10:02 · claude · converted · sources/audits/site-visit-verdi.pdf → library/audits/verdi-site-visit.md
- 10:04 · claude · classified · library/audits/verdi-site-visit.md — "type: audit, aurora: library"
- 11:30 · lena · noted · workbench/pricing-model-draft.md — "for review"

## 2026-11-20
- 16:40 · claude · created · activities/q4-supplier-review/plan.md
- 16:45 · claude · indexed · library/ (7 documents)
"""


def doc(
    title: str, kind: str, aurora: str, summary: str, body: str, **extra: str
) -> str:
    fields = "".join(f"{k}: {v}\n" for k, v in extra.items())
    return (
        f"---\ntitle: {title}\ntype: {kind}\naurora: {aurora}\ncreated: 2026-06-14\n"
        f"updated: 2026-06-14\n{fields}---\n\n## Summary\n\n{summary}\n\n---\n\n{body}\n"
    )


LIBRARY = {
    "suppliers/verdi-packaging.md": doc(
        "Verdi Packaging",
        "supplier",
        "library",
        "Cardboard and moulded-pulp packaging, Porto. Preferred from January.",
        "Contact: Rui Matos. Lead time 3 weeks. Prices: see price-list-2026.",
        status="active",
    ),
    "suppliers/northwind-logistics.md": doc(
        "Northwind Logistics",
        "supplier",
        "library",
        "Road freight across Iberia; delivery delays flagged twice in 2026.",
        "Delays: March (5 days), September (8 days). Penalty clause in the MSA.",
        status="active",
    ),
    "suppliers/acme-components.md": doc(
        "Acme Components",
        "supplier",
        "library",
        "Fasteners and brackets; master services agreement renews in March 2027.",
        "Renewal notice due 90 days before term.",
        status="draft",
    ),
    "audits/verdi-site-visit.md": doc(
        "Verdi site visit — June 2026",
        "audit",
        "library",
        "Two-day visit to the Porto plant: quality controls sound, one finding on "
        "traceability of recycled board.",
        "Findings: 1 minor (lot traceability). Follow-up due December 2026.",
        status="draft",
    ),
    "contracts/acme-msa.md": doc(
        "Acme master services agreement",
        "contract",
        "library",
        "Three-year MSA, renewal in March 2027, 2% annual indexation.",
        "Term: 2024-03-01 to 2027-02-28.",
    ),
    "contracts/northwind-msa.md": doc(
        "Northwind master services agreement",
        "contract",
        "library",
        "Freight MSA with a delay penalty of 1% per day after two days.",
        "Term: 2025-01-01 to 2027-12-31.",
    ),
    "price-lists/verdi-price-list-2024.md": doc(
        "Verdi price list 2024",
        "price-list",
        "library",
        "Superseded.",
        "| item | EUR |",
    ),
    "price-lists/verdi-price-list-2026.md": doc(
        "Verdi price list 2026", "price-list", "library", "Current.", "| item | EUR |"
    ),
}


def bucket(root: Path) -> None:
    for zone in ("inbox", "sources/contracts", "sources/audits", "output", "workbench"):
        (root / zone).mkdir(parents=True)
    (root / "BUCKET.md").write_text(BUCKET_CARD, encoding="utf-8")
    (root / "LEDGER.md").write_text(LEDGER, encoding="utf-8")
    (root / "sources" / "MANIFEST.md").write_text(
        "# Manifest\n\n| file | added | by | sha256 | library |\n|---|---|---|---|---|\n",
        encoding="utf-8",
    )
    for rel, text in LIBRARY.items():
        path = root / "library" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    plan = root / "activities" / "q4-supplier-review" / "plan.md"
    plan.parent.mkdir(parents=True)
    plan.write_text(
        doc(
            "Q4 supplier review",
            "plan",
            "focus",
            "Score the three suppliers before the January switch.",
            "- [ ] Verdi audit follow-up\n- [ ] Northwind penalties",
            status="active",
        ),
        encoding="utf-8",
    )
    (root / "workbench" / "pricing-model-draft.md").write_text(
        doc(
            "Pricing model",
            "model",
            "explore",
            "Landed cost per unit for packaging, validated by finance in November.",
            "Cost = unit + freight + duty.",
        ),
        encoding="utf-8",
    )
    (root / "inbox" / "supplier-survey-2026.csv").write_text(
        "supplier,score\nVerdi,8\nNorthwind,6\nAcme,7\n", encoding="utf-8"
    )


def plain(root: Path) -> None:
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "supplier-audit.html").write_text(
        "<html><body><h1>Supplier audit</h1><p>Two findings.</p></body></html>\n",
        encoding="utf-8",
    )
    (root / "docs" / "meeting-notes.html").write_text(
        "<html><body><h1>Meeting</h1><p>Decisions.</p></body></html>\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    shutil.rmtree(dest, ignore_errors=True)
    bucket(dest / "bucket")
    plain(dest / "plain")
    print(dest)
