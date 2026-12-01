# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""The classification vector every consumer of classify.py is held to (one
that recomputes each sheet's form from the readings, R18-2): readings records
whose sheets raise every signal, and `expected.json`, what classify.py makes
of them. Rebuild after a change to the rules, on both sides at once:

    uv run tests/fixtures_classify/build.py

The records are written byte for byte by this script; `expected.json` is
classify.py's output, so a test of either side fails when they part."""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "scripts"))

OWN = {
    "reader": "own SpreadsheetML",
    "engine": "sheetml",
    "version": "1",
    "lineage": "sheetml",
}
OPX = {
    "reader": "openpyxl",
    "engine": "openpyxl",
    "version": "3.1.5",
    "lineage": "openpyxl",
}
XLRD = {
    "reader": "xlrd",
    "engine": "xlrd",
    "version": "2.0.2",
    "lineage": "xlrd",
    "abstains": ["formula"],
}
CSV = {
    "reader": "own delimited",
    "engine": "delimited",
    "version": "1",
    "lineage": "delimited",
}
DUCK = {"reader": "duckdb", "engine": "duckdb", "version": "2", "lineage": "duckdb"}


def cell(ref, kind, text, formula=None):
    return {"ref": ref, "type": kind, "text": text} | (
        {"formula": formula} if formula else {}
    )


def sheet(n, name, cells, readers=(OWN, OPX), rows=None, other=None, uid=None):
    readings = [
        r | {"regions": other if other is not None and i else cells}
        for i, r in enumerate(readers)
    ]
    return (
        {"id": uid or f"s{n}", "kind": "sheet", "name": name}
        | ({"rows": rows} if rows else {})
        | {"readings": readings}
    )


def orders(n=30, top=1, left="A"):
    a, b = left, chr(ord(left) + 1)
    out = [cell(f"{a}{top}", "s", "Commande"), cell(f"{b}{top}", "s", "Montant")]
    for r in range(top + 1, top + n + 1):
        out += [cell(f"{a}{r}", "s", f"CMD-{r:04d}"), cell(f"{b}{r}", "n", f"{r}.5")]
    return out


def record(name, units):
    head = {
        "schema": "fusion.readings/1",
        "space": "page-unit-tl",
        "source": {
            "path": f"{name}.xlsx",
            "sha256": hashlib.sha256(name.encode()).hexdigest(),
        },
    }
    lines = [head, *units, {"units": len(units)}]
    (HERE / f"{name}.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
        encoding="utf-8",
    )


def workbook():
    pnl = [
        cell("A1", "s", "Compte de résultat"),
        cell("A2", "s", "Poste"),
        cell("B2", "s", "2025"),
    ]
    for r, label, v, f in [
        (3, "  Ventes", "10", None),
        (4, "  Services", "5", None),
        (5, "Total", "15", "=SUM(B3:B4)"),
        (6, "  Achats", "4", None),
        (7, "  Personnel", "3", None),
        (8, "Charges", "7", "=SUM(B6:B7)"),
    ]:
        pnl += [cell(f"A{r}", "s", label), cell(f"B{r}", "n", v, f)]
    model = orders() + [
        cell("D1", "s", "Taux"),
        cell("D2", "n", "0.2"),
        cell("C1", "s", "TVA"),
    ]
    model += [
        cell(f"C{r}", "n", "1", f"=B{r}*$D$2+Feuil2!$B$1+TauxTVA") for r in range(2, 32)
    ]
    total = orders() + [
        cell("A32", "s", "Total"),
        cell("B32", "n", "1", "=SUM(B2:B31)"),
    ]
    mixed = (
        orders()
        + [cell("C1", "s", "Note")]
        + [
            cell(f"C{r}", "s" if r % 2 else "n", "n/a" if r % 2 else str(r))
            for r in range(2, 32)
        ]
    )
    stacked = orders(12) + orders(12, top=16)
    side = orders(12) + orders(12, left="D")
    titled = [cell("A1", "s", "Commandes 2025")] + orders(top=3)
    phrases = [cell("A1", "s", "id"), cell("B1", "s", "Risque")] + [
        x
        for r in range(2, 40)
        for x in (
            cell(f"A{r}", "n", str(r)),
            cell(f"B{r}", "s", f"Retard fournisseur n°{r}, lot à revoir"),
        )
    ]
    prose = [cell("A1", "s", "Code"), cell("B1", "s", "Risque")] + [
        x
        for r in range(2, 40)
        for x in (
            cell(f"A{r}", "s", f"R-{r:03d}"),
            cell(
                f"B{r}",
                "s",
                f"Le fournisseur {r} pourrait livrer le lot en retard d'au moins trois semaines",
            ),
        )
    ]
    zeros = [cell("A1", "s", "Code")] + [
        cell(f"A{r}", "s", f"{(40 - r) * 7:05d}") for r in range(2, 22)
    ]
    counts = [cell("A1", "s", "Catégorie"), cell("B1", "s", "Nombre")] + [
        x
        for r, c in enumerate([40, 12, 33, 7, 18, 25, 3, 11, 29, 14, 2, 9], start=2)
        for x in (
            cell(f"A{r}", "s", f"Catégorie {chr(63 + r)}"),
            cell(f"B{r}", "n", str(c)),
        )
    ]
    noheader = [cell(f"A{r}", "n", str(r)) for r in range(1, 30)]
    # ordinary formula syntax names no assumption (R18b-4); a defined name does
    syntax = [
        "=_xlfn.XLOOKUP(A{r},A:A,B:B)",
        "=STDEV.S(B2:B31)",
        "=Table1[[#This Row],[Qty]]*B{r}",
        "=Table1[@Qty]*Table1[@Price]",
        "=_xlfn.LET(_xlpm.q,B{r},q*2)",
        "=_xlfn.LAMBDA(_xlpm.x,x+1)(B{r})",
        "=IFERROR(B{r},#N/A)",
    ]
    functions = (
        orders()
        + [cell("C1", "s", "Calcul")]
        + [
            cell(f"C{r}", "n", "1", syntax[r % len(syntax)].format(r=r))
            for r in range(2, 32)
        ]
    )
    named = (
        orders()
        + [cell("C1", "s", "TVA")]
        + [cell(f"C{r}", "n", "1", f"=ROUND(B{r}*TauxTVA,2)") for r in range(2, 32)]
    )
    # names read by the tokenizer (R18c-4): bound by LET, behind a sheet, a
    # quoted sheet, an external book
    scoped = [
        "=LET(x,B{r},x*TauxTVA)",
        "=B{r}*Hyp!Marge",
        "=B{r}*'Mes hyp'!Remise",
        "=B{r}*[1]!Change",
    ]
    tokenized = (
        orders()
        + [cell("C1", "s", "Calcul")]
        + [
            cell(f"C{r}", "n", "1", scoped[r % len(scoped)].format(r=r))
            for r in range(2, 32)
        ]
    )
    # an array constant inside LET, a bare `.5`, R1C1, a LET's scope (R18d-2, R18d-3)
    scopes = [
        "=LET(a,{{1,2}},b,3,a*b*B{r})",
        "=B{r}*.5",
        "=R1C1*2+B{r}",
        "=x*LET(x,1,x)+B{r}",
    ]
    scoped_calls = (
        orders()
        + [cell("C1", "s", "Calcul")]
        + [
            cell(f"C{r}", "n", "1", scopes[r % len(scopes)].format(r=r))
            for r in range(2, 32)
        ]
    )
    # Gaps 18.1: labels indented by their style alone, a header's years stored
    # as numbers; years over records; two numbers that are no run of years
    styled = [
        cell("A1", "s", "Compte de résultat"),
        cell("A2", "s", "Poste"),
        cell("B2", "n", "2024"),
        cell("C2", "n", "2025"),
    ]
    for r, label, indent, f in [
        (3, "Ventes", 1, None),
        (4, "Services", 1, None),
        (5, "Total", 0, "=SUM({c}3:{c}4)"),
        (6, "Achats", 1, None),
        (7, "Personnel", 1, None),
        (8, "Charges", 0, "=SUM({c}6:{c}7)"),
    ]:
        styled += [
            cell(f"A{r}", "s", label) | ({"indent": indent} if indent else {}),
            cell(f"B{r}", "n", str(r), f and f.format(c="B")),
            cell(f"C{r}", "n", str(r + 1), f and f.format(c="C")),
        ]
    yearly = [
        cell("A1", "s", "Code"),
        cell("B1", "n", "2024"),
        cell("C1", "n", "2025"),
    ] + [
        x
        for r in range(2, 32)
        for x in (
            cell(f"A{r}", "s", f"P-{r:03d}"),
            cell(f"B{r}", "n", str(r * 10)),
            cell(f"C{r}", "n", str(r)),
        )
    ]
    gapped = [
        cell("A1", "s", "Poste"),
        cell("B1", "n", "2024"),
        cell("C1", "n", "2026"),
        cell("A2", "s", "Ventes"),
        cell("B2", "n", "12"),
        cell("C2", "n", "13"),
    ]
    # R20-2: a first record spanning one year, under a text header: no header
    spans = [
        cell("A1", "s", "Contrat"),
        cell("B1", "s", "Début"),
        cell("C1", "s", "Fin"),
    ] + [
        x
        for r in range(2, 32)
        for x in (
            cell(f"A{r}", "s", f"C-{r:03d}"),
            cell(f"B{r}", "n", "2019" if r == 2 else "2016"),
            cell(f"C{r}", "n", "2020"),
        )
    ]
    # R20b-1: a group label over one year column of a two-level header
    grouped = [
        cell("A1", "s", "Code"),
        cell("B1", "s", "Ventes"),
        cell("B2", "n", "2024"),
        cell("C2", "n", "2025"),
    ] + [
        x
        for r in range(3, 33)
        for x in (
            cell(f"A{r}", "s", f"P-{r:03d}"),
            cell(f"B{r}", "n", str(r * 10)),
            cell(f"C{r}", "n", str(r)),
        )
    ]
    apart = orders()
    theirs = [cell("A2", "s", "CMD-0003") if c["ref"] == "A2" else c for c in apart]
    record(
        "workbook",
        [
            sheet(1, "Commandes", orders()),
            sheet(2, "Compte de résultat", pnl),
            sheet(3, "Modèle", model),
            sheet(4, "Commandes et total", total),
            sheet(5, "Mélange", mixed),
            sheet(6, "Empilées", stacked),
            sheet(7, "Côte à côte", side),
            sheet(8, "Titre", titled),
            sheet(9, "Phrases", phrases),
            sheet(10, "Prose", prose),
            sheet(11, "Codes", zeros),
            sheet(12, "Comptes", counts),
            sheet(13, "Sans en-tête", noheader),
            sheet(14, "Lecteurs", apart, other=theirs),
            sheet(15, "Vide", []),
            sheet(16, "Seul", orders(), readers=(OWN,)),
            sheet(17, "Fonctions", functions),
            sheet(18, "Nom défini", named),
            sheet(19, "Noms portés", tokenized),
            sheet(20, "Portées", scoped_calls),
            sheet(21, "Styles", styled),
            sheet(22, "Années", yearly),
            sheet(23, "Pas des années", gapped),
            sheet(24, "Contrats", spans),
            sheet(25, "En-tête groupé", grouped),
        ],
    )
    # an xls: xlrd reads no formula, LibreOffice's are taken (as the document shows them)
    bare = [{k: v for k, v in c.items() if k != "formula"} for c in total]
    record(
        "legacy",
        [
            sheet(1, "Total", total, readers=(XLRD, OWN), other=total)
            | {"readings": [XLRD | {"regions": bare}, OWN | {"regions": total}]}
        ],
    )


def delimited():
    rows = [["id", "montant", "note"]] + [
        [str(i), f"1 2{i % 10},5", "n/a" if i == 4 else "ok"] for i in range(1, 21)
    ]
    cells = [
        cell(f"{chr(65 + c)}{r}", "s", v)
        for r, values in enumerate(rows, start=1)
        for c, v in enumerate(values)
    ]
    record("delimited", [sheet(1, "export.csv", cells, readers=(CSV, DUCK))])
    record(
        "waiting",
        [
            {
                "id": "s1",
                "kind": "sheet",
                "name": "tie.csv",
                "readings": [
                    CSV
                    | {
                        "candidates": [{"delimiter": ","}, {"delimiter": ";"}],
                        "regions": [],
                    }
                ],
            }
        ],
    )


def blocks():
    units = []
    for first in (1, 1001):
        cells = [] if first > 1 else [cell("A1", "s", "id"), cell("B1", "s", "Montant")]
        for r in range(max(first, 2), first + 1000 if first == 1 else 1200):
            cells += [cell(f"A{r}", "n", str(r)), cell(f"B{r}", "n", f"{r}.25")]
        units.append(
            sheet(1, "Blocs", cells, rows=[first, first + 999], uid=f"s1r{first}")
        )
    units.append(sheet(2, "Tables", orders(12) + orders(12, top=1100)))
    record("blocks", units)


if __name__ == "__main__":
    import classify

    workbook()
    delimited()
    blocks()
    expected = {}
    for path in sorted(HERE.glob("*.jsonl")):
        expected[path.name] = {
            str(n): {"form": f.form, "signals": f.signals}
            for n, f in sorted(classify.classify(path).items())
        }
    (HERE / "expected.json").write_text(
        json.dumps(expected, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
