# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""A sheet classified as knowledge or dataset from its own structure (twin
C90): the signals each come from the readings record, every reading on its
own, and the form follows from them. A file still waiting for its pick is
not classified: its cells are not known yet."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-intake"
    / "scripts"
    / "engine"
)
sys.path.insert(0, str(SCRIPTS_DIR))

import classify  # noqa: E402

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
CSV = {
    "reader": "own delimited",
    "engine": "delimited",
    "version": "1",
    "lineage": "delimited",
}
DUCK = {"reader": "duckdb", "engine": "duckdb", "version": "2", "lineage": "duckdb"}


def _cell(ref, kind, text, formula=None):
    return {"ref": ref, "type": kind, "text": text} | (
        {"formula": formula} if formula else {}
    )


def _write(tmp_path, units):
    path = tmp_path / "book.readings.jsonl"
    head = {
        "schema": "fusion.readings/1",
        "space": "page-unit-tl",
        "source": {"path": "book.xlsx", "sha256": hashlib.sha256(b"x").hexdigest()},
    }
    lines = [head, *units, {"units": len(units)}]
    path.write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
        encoding="utf-8",
    )
    return path


def _sheet(cells, uid="s1", name="S", readers=(OWN, OPX), rows=None):
    return {
        "id": uid,
        "kind": "sheet",
        "name": name,
        "readings": [r | {"regions": cells} for r in readers],
    } | ({"rows": rows} if rows else {})


def _classify(tmp_path, *units):
    return classify.classify(_write(tmp_path, list(units)))


def _orders(n=50):
    cells = [
        _cell("A1", "s", "Commande"),
        _cell("B1", "s", "Date"),
        _cell("C1", "s", "Fournisseur"),
        _cell("D1", "s", "Quantité"),
        _cell("E1", "s", "Montant"),
    ]
    for r in range(2, n + 2):
        cells += [
            _cell(f"A{r}", "s", f"CMD-2025-{r - 1:04d}"),
            _cell(f"B{r}", "d", "2025-03-01"),
            _cell(f"C{r}", "s", "Dupont"),
            _cell(f"D{r}", "n", str(r % 7 + 1)),
            _cell(f"E{r}", "n", f"{r * 12.5}"),
        ]
    return cells


RISK = "Le fournisseur {n} pourrait livrer le lot en retard d'au moins trois semaines"


class TestTheConcreteSheets:
    """C90's concrete examples, each with the signals that decided it."""

    def test_an_orders_sheet_with_an_order_id_column_is_a_dataset(self, tmp_path):
        got = _classify(tmp_path, _sheet(_orders()))
        assert got == {
            1: classify.Form(
                "dataset", ["one header row", "uniform columns", "unique IDs: A"]
            )
        }

    def test_a_free_text_register_is_knowledge_across_its_row_blocks(self, tmp_path):
        units = []
        for first in (1, 1001, 2001):
            cells = (
                []
                if first > 1
                else [_cell("A1", "s", "id"), _cell("B1", "s", "Risque")]
            )
            for r in range(max(first, 2), first + 1000):
                cells += [
                    _cell(f"A{r}", "s", f"R-{r - 1:04d}"),
                    _cell(f"B{r}", "s", RISK.format(n=r)),
                ]
            units.append(_sheet(cells, uid=f"s1r{first}", rows=[first, first + 999]))
        got = _classify(tmp_path, *units)
        # a key beside prose does not make the prose data
        assert got == {
            1: classify.Form(
                "knowledge",
                ["one header row", "uniform columns", "unique IDs: A", "free text: B"],
            )
        }

    def test_a_profit_and_loss_with_subtotals_is_knowledge(self, tmp_path):
        cells = [
            _cell("A1", "s", "Compte de résultat (k€)"),
            _cell("A2", "s", "Poste"),
            _cell("B2", "s", "2024"),
            _cell("C2", "s", "2025"),
        ]
        lines = [
            (3, "  Ventes produits", "1200", "1300", None),
            (4, "  Ventes services", "300", "350", None),
            (5, "Chiffre d'affaires", "1500", "1650", "=SUM({c}3:{c}4)"),
            (6, "  Achats", "500", "520", None),
            (7, "  Personnel", "400", "410", None),
            (8, "Charges", "900", "930", "=SUM({c}6:{c}7)"),
            (9, "Résultat", "600", "720", "={c}5-{c}8"),
        ]
        for r, label, b, c, f in lines:
            cells += [
                _cell(f"A{r}", "s", label),
                _cell(f"B{r}", "n", b, f and f.format(c="B")),
                _cell(f"C{r}", "n", c, f and f.format(c="C")),
            ]
        got = _classify(tmp_path, _sheet(cells, name="Compte de résultat"))
        assert got == {
            1: classify.Form(
                "knowledge",
                [
                    "header rows: 2",
                    "uniform columns",
                    "no unique IDs",
                    "subtotal rows: 5, 8",
                    "indented labels: A",
                ],
            )
        }


def _pnl(indent_by_style: bool, years_as_numbers: bool) -> list[dict]:
    """The P&L as Excel keeps it when its labels are indented by their style
    (`<alignment indent="1"/>`, the text itself flush) and its header's
    years are numbers."""
    year = ("n", "2024", "2025") if years_as_numbers else ("s", "2024", "2025")
    cells = [
        _cell("A1", "s", "Compte de résultat (k€)"),
        _cell("A2", "s", "Poste"),
        _cell("B2", year[0], year[1]),
        _cell("C2", year[0], year[2]),
    ]
    lines = [
        (3, "Ventes produits", 1, "1200", "1300", None),
        (4, "Ventes services", 1, "300", "350", None),
        (5, "Chiffre d'affaires", 0, "1500", "1650", "=SUM({c}3:{c}4)"),
        (6, "Achats", 1, "500", "520", None),
        (7, "Personnel", 1, "400", "410", None),
        (8, "Charges", 0, "900", "930", "=SUM({c}6:{c}7)"),
        (9, "Résultat", 0, "600", "720", "={c}5-{c}8"),
    ]
    for r, label, indent, b, c, f in lines:
        styled = {"indent": indent} if indent and indent_by_style else {}
        cells += [
            _cell(f"A{r}", "s", label) | styled,
            _cell(f"B{r}", "n", b, f and f.format(c="B")),
            _cell(f"C{r}", "n", c, f and f.format(c="C")),
        ]
    return cells


class TestStyle:
    """Gaps 18.1: what a cell's style says of its sheet's form."""

    def test_labels_indented_by_their_style_alone_are_indented(self, tmp_path):
        got = _classify(tmp_path, _sheet(_pnl(True, False)))[1]
        assert "indented labels: A" in got.signals and got.form == "knowledge"

    def test_a_header_of_years_stored_as_numbers_is_a_header_row(self, tmp_path):
        got = _classify(tmp_path, _sheet(_pnl(True, True)))[1]
        assert got.signals[0] == "header rows: 2" and got.form == "knowledge"

    @pytest.mark.parametrize(
        "years",
        [
            ("2024", "2026"),
            ("2025", "2024"),
            ("2024.5", "2025.5"),
            ("1899", "1900"),
            ("2024", "2024"),
        ],
    )
    def test_numbers_that_are_no_run_of_years_are_values(self, tmp_path, years):
        # a first row of values stays the first record: only whole years rising
        # one by one, 1900 to 2100, label columns as a header does
        cells = [
            _cell("A1", "s", "Poste"),
            _cell("B1", "n", years[0]),
            _cell("C1", "n", years[1]),
            _cell("A2", "s", "Ventes"),
            _cell("B2", "n", "12"),
            _cell("C2", "n", "13"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1].signals[0] == "no header row"

    def test_a_year_header_over_records_keeps_them_records(self, tmp_path):
        cells = [
            _cell("A1", "s", "Code"),
            _cell("B1", "n", "2024"),
            _cell("C1", "n", "2025"),
        ]
        cells += [
            c
            for r in range(2, 14)
            for c in (
                _cell(f"A{r}", "s", f"P-{r:03d}"),
                _cell(f"B{r}", "n", str(r * 10)),
                _cell(f"C{r}", "n", str(r * 11)),
            )
        ]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert got.form == "dataset" and got.signals[0] == "one header row"

    def test_a_first_record_spanning_a_year_stays_a_record(self, tmp_path):
        # R20-2: a text header already labels these columns; `2019 | 2020`
        # under `Début | Fin` is a contract's span, never a second header
        cells = [
            _cell("A1", "s", "Contrat"),
            _cell("B1", "s", "Début"),
            _cell("C1", "s", "Fin"),
        ]
        cells += [
            c
            for r in range(2, 32)
            for c in (
                _cell(f"A{r}", "s", f"C-{r:03d}"),
                _cell(f"B{r}", "n", "2019" if r == 2 else str(2000 + r % 9)),
                _cell(f"C{r}", "n", "2020" if r == 2 else "2030"),
            )
        ]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert got.form == "dataset" and got.signals[0] == "one header row"

    @pytest.mark.parametrize(
        "above",
        [{"B1": "Compte de résultat"}, {"B1": "Réel"}],
        ids=["a title over one year", "a group label"],
    )
    def test_a_label_over_some_year_columns_keeps_them_a_header(self, tmp_path, above):
        # R20b-1: only text labelling every year column makes the years a record
        cells = [_cell(ref, "s", text) for ref, text in above.items()]
        cells += [
            _cell("A2", "s", "Poste"),
            _cell("B2", "n", "2024"),
            _cell("C2", "n", "2025"),
            _cell("A3", "s", "Ventes"),
            _cell("B3", "n", "12"),
            _cell("C3", "n", "13"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1].signals[0] == "header rows: 2"

    @pytest.mark.parametrize(
        "row",
        [
            [("B2", "n", "2024", "=2023+1"), ("C2", "n", "2025", None)],
            [("B2", "n", "2024", None)],
        ],
        ids=["a year computed", "one year alone"],
    )
    def test_a_row_of_computed_or_lone_years_is_no_header(self, tmp_path, row):
        # R20-4: years label a header only two or more, none computed
        cells = [_cell("A1", "s", "Compte de résultat"), _cell("A2", "s", "Poste")]
        cells += [_cell(ref, kind, text, formula) for ref, kind, text, formula in row]
        cells += [
            _cell("A3", "s", "Ventes"),
            _cell("B3", "n", "12"),
            _cell("C3", "n", "13"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1].signals[0] == "one header row"

    @pytest.mark.parametrize(
        "indent", [True, 1.0, "2"], ids=["a boolean", "a float", "a string"]
    )
    def test_an_indent_that_is_no_whole_number_is_flush(self, tmp_path, indent):
        # R20-4: a reader writes levels as an int; anything else indents nothing
        cells = [
            _cell("A1", "s", "Poste"),
            _cell("A2", "s", "Ventes") | {"indent": indent},
            _cell("A3", "s", "Achats") | {"indent": indent},
            _cell("A4", "s", "Total"),
        ]
        assert not any(
            s.startswith("indented")
            for s in _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_an_indent_of_zero_is_flush(self, tmp_path):
        cells = [_cell("A1", "s", "Poste")] + [
            _cell(f"A{r}", "s", f"Poste {r}") | {"indent": 0} for r in (2, 3, 4)
        ]
        assert not any(
            s.startswith("indented")
            for s in _classify(tmp_path, _sheet(cells))[1].signals
        )


class TestBothWays:
    """C90 edge: signals that point both ways go to judgment (C92)."""

    def test_a_total_row_under_a_dataset_points_both_ways(self, tmp_path):
        cells = _orders() + [
            _cell("A52", "s", "Total"),
            _cell("E52", "n", "33000", "=SUM(E2:E51)"),
        ]
        got = _classify(tmp_path, _sheet(cells))
        # the total row holds no order ID, and is no record to hold one
        assert got[1] == classify.Form(
            "ambiguous",
            ["one header row", "uniform columns", "unique IDs: A", "subtotal rows: 52"],
        )

    def test_an_assumption_feeding_formulas_points_both_ways(self, tmp_path):
        cells = _orders()
        cells += [_cell("G1", "s", "TVA"), _cell("G2", "n", "0.2")]
        cells += [_cell(f"F{r}", "n", "1", f"=E{r}*$G$2") for r in range(2, 52)]
        cells = [c for c in cells if c["ref"] != "F1"] + [_cell("F1", "s", "Taxe")]
        got = _classify(tmp_path, _sheet(cells))
        assert got[1].form == "ambiguous"
        assert "assumption cells: G2" in got[1].signals

    def test_an_assumption_on_another_sheet_is_named_by_it(self, tmp_path):
        cells = _orders() + [_cell("F1", "s", "Taxe")]
        cells += [
            _cell(f"F{r}", "n", "1", f"=E{r}*Hypothèses!$B$2") for r in range(2, 52)
        ]
        got = _classify(tmp_path, _sheet(cells))
        assert "assumption cells: Hypothèses!B2" in got[1].signals

    def test_readers_classifying_apart_point_both_ways(self, tmp_path):
        mine, theirs = _orders(), _orders()
        theirs[5] = _cell(
            "A2", "s", "CMD-2025-0002"
        )  # a duplicate key in one reading only
        got = _classify(
            tmp_path,
            {
                "id": "s1",
                "kind": "sheet",
                "name": "S",
                "readings": [OWN | {"regions": mine}, OPX | {"regions": theirs}],
            },
        )
        assert got[1] == classify.Form(
            "ambiguous",
            [
                "one header row",
                "uniform columns",
                "unique IDs: A",
                "readers classify apart",
            ],
        )


class TestSignals:
    """Each signal, and what must not raise it."""

    def test_uniqueness_among_few_rows_is_no_key(self, tmp_path):
        got = _classify(tmp_path, _sheet(_orders(9)))
        assert got[1] == classify.Form(
            "knowledge", ["one header row", "uniform columns", "no unique IDs"]
        )

    def test_distinct_numbers_are_a_key_only_as_a_sequence(self, tmp_path):
        cells = [_cell("A1", "s", "Catégorie"), _cell("B1", "s", "Nombre")]
        counts = [40, 12, 33, 7, 18, 25, 3, 11, 29, 14, 2, 9]
        for r, count in enumerate(counts, start=2):
            cells += [
                _cell(f"A{r}", "s", f"Catégorie {chr(63 + r)}"),
                _cell(f"B{r}", "n", str(count)),
            ]
        assert "no unique IDs" in _classify(tmp_path, _sheet(cells))[1].signals
        sequence = [
            c
            if c["ref"][0] != "B" or c["ref"] == "B1"
            else _cell(c["ref"], "n", str(int(c["ref"][1:]) * 10))
            for c in cells
        ]
        assert "unique IDs: B" in _classify(tmp_path, _sheet(sequence))[1].signals

    def test_a_key_with_a_gap_or_a_duplicate_is_none(self, tmp_path):
        gap = [c for c in _orders() if c["ref"] != "A20"]
        assert "no unique IDs" in _classify(tmp_path, _sheet(gap))[1].signals
        twice = [
            _cell("A20", "s", "CMD-2025-0001") if c["ref"] == "A20" else c
            for c in _orders()
        ]
        assert "no unique IDs" in _classify(tmp_path, _sheet(twice))[1].signals

    def test_codes_with_leading_zeros_are_a_key_in_any_order(self, tmp_path):
        cells = [_cell("A1", "s", "Code")] + [
            _cell(f"A{r}", "s", f"{(31 - r) * 7:05d}") for r in range(2, 22)
        ]
        assert "unique IDs: A" in _classify(tmp_path, _sheet(cells))[1].signals

    def test_computed_values_are_no_key(self, tmp_path):
        cells = [_cell("A1", "s", "n")] + [
            _cell(f"A{r}", "n", str(r), "=ROW()") for r in range(2, 22)
        ]
        assert "no unique IDs" in _classify(tmp_path, _sheet(cells))[1].signals

    def test_a_column_storing_two_kinds_is_mixed(self, tmp_path):
        cells = [_c for _c in _orders() if _c["ref"] != "D7"] + [
            _cell("D7", "s", "n/a")
        ]
        got = _classify(tmp_path, _sheet(cells))
        # records, keyed, with one column storing two kinds: both ways
        assert got[1] == classify.Form(
            "ambiguous", ["one header row", "mixed columns: D", "unique IDs: A"]
        )

    def test_without_a_key_mixed_columns_are_knowledge(self, tmp_path):
        cells = [
            _cell("A1", "s", "Poste"),
            _cell("B1", "s", "Montant"),
            _cell("A2", "s", "Ventes"),
            _cell("B2", "n", "12"),
            _cell("A3", "s", "Achats"),
            _cell("B3", "s", "n/a"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1] == classify.Form(
            "knowledge", ["one header row", "mixed columns: B", "no unique IDs"]
        )

    def test_a_title_over_a_keyed_table_points_both_ways(self, tmp_path):
        cells = [_cell("A1", "s", "Commandes 2025")] + [
            _cell(c["ref"][0] + str(int(c["ref"][1:]) + 1), c["type"], c["text"])
            for c in _orders()
        ]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert got == classify.Form(
            "ambiguous", ["header rows: 2", "uniform columns", "unique IDs: A"]
        )

    def test_an_error_is_no_kind(self, tmp_path):
        cells = [_c for _c in _orders() if _c["ref"] != "E7"] + [
            _cell("E7", "e", "#DIV/0!")
        ]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_a_first_row_of_values_is_no_header(self, tmp_path):
        cells = [_cell(f"A{r}", "n", str(r)) for r in range(1, 30)]
        assert _classify(tmp_path, _sheet(cells))[1].signals[0] == "no header row"

    def test_text_alone_reads_its_first_row_as_the_header(self, tmp_path):
        cells = [_cell("A1", "s", "Code"), _cell("B1", "s", "Ville")]
        cells += [
            x
            for r in range(2, 22)
            for x in (_cell(f"A{r}", "s", f"V{r:03d}"), _cell(f"B{r}", "s", "Lyon"))
        ]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_labels_all_indented_alike_are_no_hierarchy(self, tmp_path):
        cells = [_cell("A1", "s", "Poste")] + [
            _cell(f"A{r}", "s", f"  Poste {r}") for r in (2, 3, 4)
        ]
        assert not any(
            s.startswith("indented")
            for s in _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_a_total_above_its_rows_is_a_subtotal_too(self, tmp_path):
        cells = [c for c in _orders() if c["ref"] != "E2"] + [
            _cell("E2", "n", "1", "=SUM(E3:E51)")
        ]
        assert "subtotal rows: 2" in _classify(tmp_path, _sheet(cells))[1].signals

    def test_a_sum_of_another_column_or_its_own_row_is_no_subtotal(self, tmp_path):
        cells = _orders() + [
            _cell("F1", "s", "Somme"),
            _cell("F2", "n", "1", "=SUM(E3:E9)"),
            _cell("G1", "s", "Boucle"),
            _cell("G3", "n", "1", "=SUM(G2:G4)"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_a_cell_named_by_its_own_row_and_one_other_is_no_assumption(self, tmp_path):
        cells = _orders() + [
            _cell("G1", "s", "Taux"),
            _cell("G2", "n", "0.2"),
            _cell("F1", "s", "Taxe"),
            _cell("F2", "n", "1", "=E2*G2"),
            _cell("F3", "n", "1", "=E3*G2"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_two_formulas_of_one_row_are_one_row(self, tmp_path):
        cells = _orders() + [
            _cell("G1", "s", "Taux"),
            _cell("G2", "n", "0.2"),
            _cell("F1", "s", "Taxe"),
            _cell("F3", "n", "1", "=E3*G2"),
            _cell("H1", "s", "Taxe bis"),
            _cell("H3", "n", "1", "=E3+G2"),
        ]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_a_running_total_feeds_no_assumption(self, tmp_path):
        cells = _orders() + [_cell("F1", "s", "Cumul"), _cell("F2", "n", "1", "=E2")]
        cells += [_cell(f"F{r}", "n", "1", f"=F{r - 1}+E{r}") for r in range(3, 52)]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_a_cell_named_twice_in_one_row_is_no_assumption(self, tmp_path):
        cells = _orders() + [_cell("F1", "s", "Double")]
        cells += [_cell(f"F{r}", "n", "1", f"=E{r}+E{r}*E{r}") for r in range(2, 52)]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_a_formula_feeding_formulas_is_no_assumption(self, tmp_path):
        cells = _orders() + [
            _cell("G1", "s", "Somme"),
            _cell("G2", "n", "33000", "=SUM(E2:E51)"),
            _cell("F1", "s", "Part"),
        ]
        cells += [_cell(f"F{r}", "n", "0.1", f"=E{r}/$G$2") for r in range(2, 52)]
        assert "assumption" not in " ".join(
            _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_a_reference_inside_a_string_or_a_function_name_is_none(self, tmp_path):
        # a function's name is no cell, even where the sheet holds that cell
        cells = _orders() + [
            _cell("G2", "n", "3"),
            _cell("LOG10", "n", "3"),
            _cell("F1", "s", "Log"),
        ]
        cells += [_cell(f"F{r}", "n", "1", f'=LOG10(E{r})&"G2"') for r in range(2, 52)]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_long_signal_lists_are_cut(self, tmp_path):
        cells = [_cell("A1", "s", "Poste"), _cell("B1", "s", "Montant")]
        for r in range(2, 30):
            cells += [
                _cell(f"A{r}", "s", f"P{r}"),
                _cell(f"B{r}", "n", "1", f"=SUM(B2:B{r - 1})" if r % 3 == 0 else None),
            ]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert "subtotal rows: 3, 6, 9, 12, 15 and 4 more" in got.signals

    def test_a_sheet_without_cells_is_knowledge(self, tmp_path):
        assert _classify(tmp_path, _sheet([]))[1] == classify.Form(
            "knowledge", ["no cells"]
        )

    def test_every_sheet_is_classified_on_its_own(self, tmp_path):
        got = _classify(tmp_path, _sheet(_orders(), uid="s1"), _sheet([], uid="s2"))
        assert [got[1].form, got[2].form] == ["dataset", "knowledge"]


class TestReaders:
    """Each reading classified on its own; a reader that abstains on formulas
    takes them from the one that reads them, as the document shows them."""

    def test_a_reader_abstaining_on_formulas_takes_the_others(self, tmp_path):
        cells = _orders() + [
            _cell("A52", "s", "Total"),
            _cell("E52", "n", "33000", "=SUM(E2:E51)"),
        ]
        bare = [{k: v for k, v in c.items() if k != "formula"} for c in cells]
        got = _classify(
            tmp_path,
            {
                "id": "s1",
                "kind": "sheet",
                "name": "S",
                "readings": [
                    {
                        "reader": "xlrd",
                        "engine": "xlrd",
                        "version": "2",
                        "lineage": "xlrd",
                        "abstains": ["formula"],
                        "regions": bare,
                    },
                    OWN | {"regions": cells},
                ],
            },
        )
        assert "readers classify apart" not in got[1].signals
        assert "subtotal rows: 52" in got[1].signals

    def test_one_reader_alone_is_classified(self, tmp_path):
        assert (
            _classify(tmp_path, _sheet(_orders(), readers=(OWN,)))[1].form == "dataset"
        )

    def test_a_sheet_no_reader_read_is_not_classified(self, tmp_path):
        assert (
            _classify(
                tmp_path, {"id": "s1", "kind": "sheet", "name": "S", "readings": []}
            )
            == {}
        )


class TestDelimited:
    """C90 edge: a delimited file is classified after it is decoded, from
    the text its fields hold; its form never changes how it was read."""

    @staticmethod
    def _csv(rows):
        cells = []
        for r, values in enumerate(rows, start=1):
            cells += [
                _cell(f"{chr(65 + c)}{r}", "s", v)
                for c, v in enumerate(values)
                if v != ""
            ]
        return cells

    def test_figures_are_one_kind_whatever_their_mark(self, tmp_path):
        rows = [["id", "montant"]] + [[str(i), f"1 2{i % 10},5"] for i in range(1, 21)]
        got = _classify(tmp_path, _sheet(self._csv(rows), readers=(CSV, DUCK)))
        assert got[1] == classify.Form(
            "dataset", ["one header row", "uniform columns", "unique IDs: A"]
        )

    def test_figures_beside_words_are_mixed(self, tmp_path):
        rows = [["id", "montant"]] + [
            [str(i), "n/a" if i == 4 else "12"] for i in range(1, 21)
        ]
        got = _classify(tmp_path, _sheet(self._csv(rows), readers=(CSV, DUCK)))
        assert "mixed columns: B" in got[1].signals

    def test_a_file_waiting_for_its_pick_is_not_classified(self, tmp_path):
        waiting = {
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
        assert _classify(tmp_path, waiting) == {}

    def test_classifying_reads_the_record_and_changes_nothing(self, tmp_path):
        path = _write(tmp_path, [_sheet(_orders())])
        before = path.read_bytes()
        classify.classify(path)
        assert path.read_bytes() == before


class TestTables:
    """C90 edge: a sheet holding two tables or more goes to judgment."""

    @staticmethod
    def _table(top, left, rows=12):
        a, b = chr(64 + left), chr(65 + left)
        cells = [_cell(f"{a}{top}", "s", "Code"), _cell(f"{b}{top}", "s", "Montant")]
        for r in range(top + 1, top + rows + 1):
            cells += [
                _cell(f"{a}{r}", "s", f"K-{r:04d}"),
                _cell(f"{b}{r}", "n", f"{r}.5"),
            ]
        return cells

    def test_two_tables_one_under_the_other_point_both_ways(self, tmp_path):
        got = _classify(tmp_path, _sheet(self._table(1, 1) + self._table(16, 1)))[1]
        assert got.form == "ambiguous" and "tables: 2" in got.signals

    def test_two_tables_side_by_side_point_both_ways(self, tmp_path):
        got = _classify(tmp_path, _sheet(self._table(1, 1) + self._table(1, 4)))[1]
        assert got.form == "ambiguous" and "tables: 2" in got.signals

    def test_a_line_beside_a_table_is_no_second_table(self, tmp_path):
        cells = self._table(1, 1) + [
            _cell("D1", "s", "Source"),
            _cell("E1", "s", "interne"),
        ]
        assert not any(
            s.startswith("tables")
            for s in _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_three_tables_are_counted(self, tmp_path):
        cells = self._table(1, 1) + self._table(16, 1) + self._table(31, 1)
        assert "tables: 3" in _classify(tmp_path, _sheet(cells))[1].signals

    def test_a_title_over_a_table_is_one_table(self, tmp_path):
        cells = [_cell("A1", "s", "Commandes 2025")] + self._table(3, 1)
        assert not any(
            s.startswith("tables")
            for s in _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_a_blank_row_inside_a_table_is_one_table(self, tmp_path):
        cells = [c for c in self._table(1, 1) if not c["ref"][1:] == "6"]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_a_note_under_a_table_is_no_second_table(self, tmp_path):
        cells = self._table(1, 1) + [_cell("A16", "s", "Source : direction financière")]
        assert not any(
            s.startswith("tables")
            for s in _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_tables_across_row_blocks_are_counted(self, tmp_path):
        first = [c for c in self._table(1, 1, rows=999)]
        second = [c for c in self._table(1003, 1)]
        got = _classify(
            tmp_path,
            _sheet(first, uid="s1r1", rows=[1, 1000]),
            _sheet(second, uid="s1r1001", rows=[1001, 2000]),
        )[1]
        assert "tables: 2" in got.signals

    def test_two_tables_of_prose_are_knowledge(self, tmp_path):
        prose = [_cell("A1", "s", "Note")] + [
            _cell(f"A{r}", "s", RISK.format(n=r)) for r in range(2, 14)
        ]
        later = [_cell("A20", "s", "Note"), _cell("B20", "s", "Code")] + [
            x
            for r in range(21, 33)
            for x in (
                _cell(f"A{r}", "s", RISK.format(n=r)),
                _cell(f"B{r}", "n", str(r)),
            )
        ]
        assert _classify(tmp_path, _sheet(prose + later))[1].form == "knowledge"


class TestReviewBatch18:
    """Batch-18 review: an assumption by its defined name (R18-6); phrases
    beside a key point both ways (R18-7)."""

    def test_an_assumption_by_its_defined_name_points_both_ways(self, tmp_path):
        cells = _orders() + [_cell("F1", "s", "TVA")]
        cells += [_cell(f"F{r}", "n", "1", f"=E{r}*TauxTVA") for r in range(2, 52)]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert got.form == "ambiguous" and "assumption cells: TauxTVA" in got.signals

    def test_a_name_used_by_one_row_a_function_or_a_boolean_is_none(self, tmp_path):
        cells = _orders() + [
            _cell("F1", "s", "x"),
            _cell("F2", "n", "1", "=E2*Taux"),
            _cell("G1", "s", "y"),
        ]
        cells += [
            _cell(f"G{r}", "b", "TRUE", f"=IF(TRUE,ROUND(E{r},2),FALSE)")
            for r in range(2, 52)
        ]
        cells += [
            _cell(f"H{r}", "n", "1", "=SUM(A:A)+COUNT(2:2)+Tableau1[Montant]")
            for r in range(2, 4)
        ]
        cells += [_cell("H1", "s", "z")]
        assert _classify(tmp_path, _sheet(cells))[1].form == "dataset"

    def test_an_error_in_a_formula_names_nothing(self, tmp_path):
        cells = _orders() + [_cell("F1", "s", "x")]
        cells += [_cell(f"F{r}", "e", "#REF!", "=#REF!*2") for r in range(2, 52)]
        assert "assumption" not in " ".join(
            _classify(tmp_path, _sheet(cells))[1].signals
        )

    def test_phrases_beside_a_key_point_both_ways(self, tmp_path):
        cells = [_cell("A1", "s", "id"), _cell("B1", "s", "Risque")]
        cells += [
            x
            for r in range(2, 300)
            for x in (
                _cell(f"A{r}", "n", str(r)),
                _cell(f"B{r}", "s", f"Retard fournisseur n°{r}, lot à revoir"),
            )
        ]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert got == classify.Form(
            "ambiguous",
            ["one header row", "uniform columns", "unique IDs: A", "phrases: B"],
        )

    def test_short_labels_are_no_phrases(self, tmp_path):
        assert _classify(tmp_path, _sheet(_orders()))[1].form == "dataset"


VECTOR = Path(__file__).parent / "fixtures_classify"


def test_the_shared_vector():
    """The vector shaping-rooms' notary is held to as well (vendored): each
    record's sheets as classify.py classifies them."""
    want = json.loads((VECTOR / "expected.json").read_text(encoding="utf-8"))
    assert want.keys() == {p.name for p in VECTOR.glob("*.jsonl")}
    for name, sheets in want.items():
        got = {
            str(n): {"form": f.form, "signals": f.signals}
            for n, f in classify.classify(VECTOR / name).items()
        }
        assert got == sheets, name


class TestReviewBatch18Again:
    """Batch-18 re-review (R18b-4): ordinary formula syntax names no
    assumption — a modern function's prefix, a dotted function, a table's
    structured reference, a LET or LAMBDA parameter, an error literal."""

    import pytest

    @pytest.mark.parametrize(
        "formula",
        [
            "=_xlfn.XLOOKUP(A{r},A:A,B:B)",
            "=_xlfn.CONCAT(A{r},B{r})",
            "=_xlfn.IFS(E{r}>1,1,TRUE,0)",
            "=STDEV.S(E2:E51)",
            "=Table1[[#This Row],[Qty]]*E{r}",
            "=Table1[@Qty]*Table1[@Price]",
            "=_xlfn.LET(_xlpm.q,E{r},q*2)",
            "=LET(q,E{r},q*2)",
            "=_xlfn.LAMBDA(_xlpm.x,x+1)(E{r})",
            "=IFERROR(E{r},#N/A)",
            "=IF(ISNA(E{r}),#DIV/0!,E{r})",
        ],
    )
    def test_ordinary_syntax_names_no_assumption(self, tmp_path, formula):
        cells = _orders() + [_cell("F1", "s", "Calcul")]
        cells += [_cell(f"F{r}", "n", "1", formula.format(r=r)) for r in range(2, 52)]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert got.form == "dataset", got.signals

    def test_a_defined_name_beside_a_function_is_still_one(self, tmp_path):
        cells = _orders() + [_cell("F1", "s", "TVA")]
        cells += [
            _cell(f"F{r}", "n", "1", f"=ROUND(E{r}*TauxTVA,2)") for r in range(2, 52)
        ]
        assert (
            "assumption cells: TauxTVA" in _classify(tmp_path, _sheet(cells))[1].signals
        )


class TestTokenizedNames:
    """Batch-18 third pass (R18c-4): defined names read by a tokenizer of the
    formula grammar — a name bound by LET or LAMBDA is the formula's own, a
    name behind a sheet, a quoted sheet or an external book is still one."""

    import pytest

    @pytest.mark.parametrize(
        ("formula", "named"),
        [
            ("=LET(x,E{r},x*TauxTVA)", "TauxTVA"),
            ("=_xlfn.LET(_xlpm.x,E{r},_xlpm.x*TauxTVA)", "TauxTVA"),
            ("=E{r}*Hyp!TauxTVA", "Hyp!TauxTVA"),
            ("=E{r}*'Mes hyp'!TauxTVA", "'Mes hyp'!TauxTVA"),
            ("=E{r}*[1]!TauxTVA", "[1]!TauxTVA"),
            ("=E{r}*Taux.TVA", "Taux.TVA"),
            ("=Table1[@Qty]*TauxTVA", "TauxTVA"),
            ("=_xlfn.LAMBDA(_xlpm.p,_xlpm.p*Marge)(E{r})", "Marge"),
        ],
    )
    def test_a_defined_name_is_found_wherever_it_stands(self, tmp_path, formula, named):
        cells = _orders() + [_cell("F1", "s", "Calcul")]
        cells += [_cell(f"F{r}", "n", "1", formula.format(r=r)) for r in range(2, 52)]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert f"assumption cells: {named}" in got.signals, got.signals

    @pytest.mark.parametrize(
        "formula",
        [
            '=E{r}&"TauxTVA"',
            "=LETTERS(E{r})",
            "=[1]Feuil1!A1*E{r}",
            "=SUM('Mes hyp'!B2:B9)*E{r}",
        ],
    )
    def test_a_sheet_a_string_or_a_function_is_no_name(self, tmp_path, formula):
        cells = _orders() + [_cell("F1", "s", "Calcul")]
        cells += [_cell(f"F{r}", "n", "1", formula.format(r=r)) for r in range(2, 52)]
        got = _classify(tmp_path, _sheet(cells))[1]
        assert not any(
            "hyp" in s or "TauxTVA" in s or "LETTERS" in s for s in got.signals
        ), got.signals


class TestTokenizerFourthPass:
    """Batch-18 fourth pass (R18d-2, R18d-3): an array constant's commas
    part no arguments, a bare `.5` is a number, R1C1 is a cell, and a name
    LET binds is bound inside that LET alone."""

    import pytest

    @pytest.mark.parametrize(
        ("formula", "names"),
        [
            ("=LET(a,{1,2},b,3,a*b*Rate)", {"Rate"}),
            ("=E2*.5+Rate", {"Rate"}),
            ("=R1C1*2+Rate", {"Rate"}),
            ("=R[-1]C*Rate", {"Rate"}),
            ("=x*LET(x,1,x)", {"x"}),
            ("=LET(x,1,x)+LET(y,2,y*x)", {"x"}),
        ],
    )
    def test_the_names_a_formula_names(self, formula, names):
        assert classify._labels(formula) == names
