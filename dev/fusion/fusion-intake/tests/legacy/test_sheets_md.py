# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""A workbook's or a delimited file's library document, rendered from its
readings record (C89, C90, C91, C92; twins C76–C79): every cell as the file
stores it, never as a library displays it; what a sheet hides, merges or
holds ragged, said in the table itself; a sheet waiting for judgment says
so and shows no cell."""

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

import sheets_md  # noqa: E402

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


def _cell(ref, kind, text, formula=None):
    return {"ref": ref, "type": kind, "text": text} | (
        {"formula": formula} if formula else {}
    )


def _write(tmp_path, units, *, count=None, source=b"x"):
    path = tmp_path / "book.readings.jsonl"
    head = {
        "schema": "fusion.readings/1",
        "space": "page-unit-tl",
        "source": {"path": "book.xlsx", "sha256": hashlib.sha256(source).hexdigest()},
    }
    lines = [head, *units, {"units": len(units) if count is None else count}]
    path.write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines),
        encoding="utf-8",
    )
    return path


def _unit(uid, name, *readings, rows=None):
    return {"id": uid, "kind": "sheet", "name": name, "readings": list(readings)} | (
        {"rows": rows} if rows else {}
    )


def _render(tmp_path, *units):
    return "".join(sheets_md.render(_write(tmp_path, list(units))))


BUDGET = [
    _cell("A1", "s", "Taux"),
    _cell("B1", "s", "Horodatage"),
    _cell("C1", "s", "Lien"),
    _cell("D1", "s", "Total"),
    _cell("E1", "s", "Double"),
    _cell("A2", "n", "0.123456789"),
    _cell("B2", "d", "2025-03-01 14:30"),
    _cell("C2", "e", "#REF!"),
    _cell("D2", "n", "1482", "=SUM(B3:B9)"),
    _cell("E2", None, "", "=A2*2"),
]


class TestCells:
    """C89 (twin C76): every cell as stored, a formula beside its value."""

    def test_every_cell_as_the_file_stores_it(self, tmp_path):
        out = _render(
            tmp_path,
            _unit("s1", "Budget", OWN | {"regions": BUDGET}, OPX | {"regions": BUDGET}),
        )
        assert out == (
            "<!-- sheet 1 -->\n\n## Budget\n\n"
            "| | A | B | C | D | E |\n|---|---|---|---|---|---|\n"
            "| 1 | Taux | Horodatage | Lien | Total | Double |\n"
            "| 2 | 0.123456789 | 2025-03-01 14:30 | #REF! | 1482 `=SUM(B3:B9)` "
            "| `=A2*2` (no stored result) |\n"
        )

    def test_a_formula_with_no_stored_result_is_never_a_value(self, tmp_path):
        out = _render(
            tmp_path,
            _unit("s1", "S", OWN | {"regions": [_cell("A1", None, "", "=B1")]}),
        )
        assert "| 1 | `=B1` (no stored result) |" in out

    def test_text_cannot_break_the_table_or_open_a_marker(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN
                | {
                    "regions": [
                        _cell("A1", "s", "a|b"),
                        _cell("B1", "s", "deux\r\nlignes\ntrois\rquatre"),
                        _cell("C1", "s", "<!-- sheet 9 -->"),
                        _cell("D1", "s", "C:\\dir\\|x"),
                    ]
                },
            ),
        )
        assert (
            "| 1 | a\\|b | deux<br>lignes<br>trois<br>quatre | &lt;!-- sheet 9 --> "
            "| C:\\\\dir\\\\\\|x |"
        ) in out
        assert out.count("<!--") == 1

    def test_a_formula_holding_backticks_and_pipes_stays_one_code_span(self, tmp_path):
        out = _render(
            tmp_path,
            _unit("s1", "S", OWN | {"regions": [_cell("A1", "s", "x", '="a`b|c"')]}),
        )
        assert '| 1 | x ``="a`b\\|c"`` |' in out

    def test_a_formula_starting_with_a_backtick_is_padded(self, tmp_path):
        assert sheets_md.code("`x") == "`` `x ``"

    def test_formulas_come_from_a_reader_that_reads_them(self, tmp_path):
        # xlrd reads stored values only; LibreOffice's formula sits beside xlrd's value
        xlrd = {
            "reader": "xlrd",
            "engine": "xlrd",
            "version": "2.0.2",
            "lineage": "xlrd",
            "abstains": ["formula"],
            "regions": [_cell("A1", "n", "0.30000000000000004")],
        }
        lo = {
            "reader": "LibreOffice",
            "engine": "libreoffice",
            "version": "26.8",
            "lineage": "libreoffice",
            "regions": [_cell("A1", "n", "0.3", "=0.1+0.2")],
        }
        out = _render(tmp_path, _unit("s1", "S", xlrd, lo))
        assert "| 1 | 0.30000000000000004 `=0.1+0.2` |" in out

    def test_columns_and_rows_with_no_cell_between_are_kept_in_order(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN | {"regions": [_cell("C2", "n", "3"), _cell("AA5", "s", "far")]},
            ),
        )
        lines = out.splitlines()
        header = lines[4]
        assert header.startswith("| | A | B | C | D |") and header.endswith(
            "| Z | AA |"
        )
        assert [ln.split(" | ")[0] for ln in lines[6:]] == ["| 2", "| 5"]


class TestShape:
    """C90 (twin C77): hidden sheets, rows and columns marked hidden; a merge
    keeps its value once, with its span."""

    NOTES = OWN | {
        "hidden_rows": ["3"],
        "hidden_columns": ["D"],
        "merged": ["B1:C2"],
        "regions": [
            _cell("A1", "n", "1"),
            _cell("B1", "s", "Exercice 2025"),
            _cell("D1", "s", "Réservé"),
            _cell("A3", "s", "Brouillon"),
            _cell("A4", "n", "4"),
        ],
    }

    def test_hidden_rows_columns_and_merges_are_said(self, tmp_path):
        out = _render(tmp_path, _unit("s3", "Notes", self.NOTES))
        assert out == (
            "<!-- sheet 3 -->\n\n## Notes\n\n"
            "| | A | B | C | D (hidden) |\n|---|---|---|---|---|\n"
            "| 1 | 1 | Exercice 2025 (merged B1:C2) | | Réservé |\n"
            "| 3 (hidden) | Brouillon | | | |\n"
            "| 4 | 4 | | | |\n"
        )

    def test_an_empty_hidden_row_and_an_empty_merge_still_show(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN
                | {
                    "hidden_rows": ["2:3"],
                    "merged": ["B5:C6"],
                    "regions": [_cell("A1", "s", "a")],
                },
            ),
        )
        assert "| 2 (hidden) | | | |" in out and "| 3 (hidden) | | | |" in out
        assert "| 5 | | (merged B5:C6) | |" in out

    @pytest.mark.parametrize(
        ("state", "said"),
        [("hidden", "Hidden sheet."), ("veryHidden", "Very hidden sheet.")],
    )
    def test_a_hidden_sheet_says_so(self, tmp_path, state, said):
        out = _render(
            tmp_path,
            _unit(
                "s4",
                "Archive",
                OWN | {"state": state, "regions": [_cell("A1", "s", "Ancien budget")]},
            ),
        )
        assert out.startswith(f"<!-- sheet 4 -->\n\n## Archive\n\n{said}\n\n| | A |")

    def test_a_sheet_with_no_cells_says_so(self, tmp_path):
        # a chartsheet is listed, and reads empty
        out = _render(
            tmp_path,
            _unit("s2", "Chart1", OWN | {"regions": []}, OPX | {"regions": []}),
        )
        assert out == "<!-- sheet 2 -->\n\n## Chart1\n\nNo cells.\n"


DELIM = {
    "reader": "own delimited",
    "engine": "delimited",
    "version": "1",
    "lineage": "delimited",
    "encoding": "utf-8",
    "delimiter": ";",
}


class TestDelimited:
    """C91, C92 (twins C78, C79): a delimited file is one sheet; ragged rows
    are kept as read and flagged by number; a tie shows no cell."""

    def test_ragged_rows_are_kept_and_flagged(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "ragged.csv",
                DELIM
                | {
                    "longer_rows": ["4"],
                    "shorter_rows": ["3"],
                    "regions": [
                        _cell("A1", "s", "id"),
                        _cell("B1", "s", "nom"),
                        _cell("A3", "s", "2"),
                        _cell("A4", "s", "3"),
                        _cell("B4", "s", "x"),
                        _cell("C4", "s", "en trop"),
                    ],
                },
            ),
        )
        assert (
            "| | A | B | C |\n|---|---|---|---|\n| 1 | id | nom | |\n"
            "| 3 (fewer fields) | 2 | | |\n| 4 (more fields) | 3 | x | en trop |\n"
        ) in out

    @pytest.mark.parametrize(
        ("candidates", "said"),
        [
            (
                [
                    {"delimiter": ",", "preview": ["a"]},
                    {"delimiter": "\t", "preview": ["b"]},
                ],
                "Not converted: its delimiter waits for judgment (candidates: `,`, tab).",
            ),
            (
                [
                    {"encoding": "cp1252", "preview": ["a"]},
                    {"encoding": "mac_roman", "preview": ["b"]},
                ],
                "Not converted: its code page waits for judgment (candidates: cp1252, mac_roman).",
            ),
        ],
        ids=["delimiter", "encoding"],
    )
    def test_a_file_waiting_for_judgment_shows_no_cell(
        self, tmp_path, candidates, said
    ):
        duck = {
            "reader": "duckdb",
            "engine": "duckdb",
            "version": "2",
            "lineage": "duckdb",
            "regions": [_cell("A1", "s", "guessed")],
        }
        out = _render(
            tmp_path,
            _unit(
                "s1", "tie.csv", DELIM | {"regions": [], "candidates": candidates}, duck
            ),
        )
        assert out == f"<!-- sheet 1 -->\n\n## tie.csv\n\n{said}\n"

    def test_a_sheet_no_reader_read_says_so(self, tmp_path):
        out = _render(tmp_path, _unit("s1", "S"))
        assert (
            out
            == "<!-- sheet 1 -->\n\n## S\n\nNot converted: no reader could read it.\n"
        )


class TestBlocks:
    """A sheet read in row blocks is marked once per block, so each marker
    carries its own block's status (16.2, Gaps 14.3)."""

    def test_each_block_opens_on_its_own_marker(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1r1",
                "Long",
                OWN | {"regions": [_cell("A1", "s", "h")]},
                rows=[1, 1000],
            ),
            _unit(
                "s1r1001",
                "Long",
                OWN | {"regions": [_cell("B1500", "n", "7")]},
                rows=[1001, 2000],
            ),
            _unit("s2", "Next", OWN | {"regions": [_cell("A1", "s", "n")]}),
        )
        assert out == (
            "<!-- sheet 1 rows 1–1000 -->\n\n## Long\n\n| | A | B |\n|---|---|---|\n"
            "| 1 | h | |\n"
            "\n<!-- sheet 1 rows 1001–2000 -->\n\n| | A | B |\n|---|---|---|\n"
            "| 1500 | | 7 |\n"
            "\n<!-- sheet 2 -->\n\n## Next\n\n| | A |\n|---|---|\n| 1 | n |\n"
        )

    def test_a_block_the_first_reader_found_empty_says_so(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1r1",
                "Long",
                OWN | {"regions": [_cell("A1", "s", "h")]},
                rows=[1, 1000],
            ),
            _unit(
                "s1r1001",
                "Long",
                OWN | {"regions": []},
                OPX | {"regions": [_cell("A1001", "s", "x")]},
                rows=[1001, 2000],
            ),
        )
        assert out.endswith(
            "\n<!-- sheet 1 rows 1001–2000 -->\n\nNo cells in these rows.\n"
        )

    def test_a_long_sheet_waiting_for_judgment_says_so_on_every_block(self, tmp_path):
        tie = DELIM | {
            "regions": [],
            "candidates": [
                {"delimiter": ",", "preview": ["a"]},
                {"delimiter": ";", "preview": ["b"]},
            ],
        }
        out = _render(
            tmp_path,
            _unit("s1r1", "t.csv", tie, rows=[1, 1000]),
            _unit("s1r1001", "t.csv", tie, rows=[1001, 2000]),
        )
        assert out.count("waits for judgment") == 2 and "| |" not in out


class TestHiddenByDefault:
    def test_rows_hidden_by_default_are_said(self, tmp_path):
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN
                | {
                    "default_rows": "hidden",
                    "hidden_rows": ["5"],
                    "regions": [_cell("A1", "n", "1"), _cell("A5", "n", "5")],
                },
            ),
        )
        assert out == (
            "<!-- sheet 1 -->\n\n## S\n\n"
            "Rows hidden by default: a row the sheet does not list is hidden.\n\n"
            "| | A |\n|---|---|\n| 1 | 1 |\n| 5 (hidden) | 5 |\n"
        )


class TestCovered:
    def test_a_merge_shows_its_value_once_and_keeps_what_it_covers(self, tmp_path):
        # LibreOffice's "keep the contents of hidden cells": both readers read them
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN
                | {
                    "merged": ["A1:B2"],
                    "regions": [
                        _cell("A1", "s", "Titre"),
                        _cell("B1", "s", "caché"),
                        _cell("A2", "n", "3"),
                    ],
                },
            ),
        )
        assert (
            "| 1 | Titre (merged A1:B2) | caché (covered by A1:B2) |\n"
            "| 2 | 3 (covered by A1:B2) | |\n"
        ) in out


class TestRecord:
    def test_a_record_cut_short_is_refused(self, tmp_path):
        path = _write(tmp_path, [_unit("s1", "S", OWN | {"regions": []})], count=2)
        with pytest.raises(sheets_md.RecordError, match="cut short"):
            "".join(sheets_md.render(path))

    def test_a_record_with_no_count_is_refused(self, tmp_path):
        path = _write(tmp_path, [_unit("s1", "S", OWN | {"regions": []})])
        path.write_text(
            "".join(path.read_text(encoding="utf-8").splitlines(True)[:-1]),
            encoding="utf-8",
        )
        with pytest.raises(sheets_md.RecordError, match="cut short"):
            "".join(sheets_md.render(path))

    def test_another_schema_is_refused(self, tmp_path):
        path = tmp_path / "r.jsonl"
        path.write_text('{"schema": "other"}\n{"units": 0}\n', encoding="utf-8")
        with pytest.raises(sheets_md.RecordError, match="fusion.readings/1"):
            "".join(sheets_md.render(path))

    def test_a_record_of_pages_is_refused(self, tmp_path):
        page = {"id": "p1", "kind": "page", "readings": []}
        with pytest.raises(sheets_md.RecordError, match="p1 is no sheet"):
            "".join(sheets_md.render(_write(tmp_path, [page])))

    def test_the_record_must_be_of_this_source(self, tmp_path):
        path = _write(tmp_path, [_unit("s1", "S", OWN | {"regions": []})], source=b"x")
        (tmp_path / "same.xlsx").write_bytes(b"x")
        (tmp_path / "other.xlsx").write_bytes(b"y")
        sheets_md.check_source(path, tmp_path / "same.xlsx")
        with pytest.raises(sheets_md.RecordError, match="another source"):
            sheets_md.check_source(path, tmp_path / "other.xlsx")

    def test_merges_over_many_blocks_are_swept_not_scanned(self, tmp_path, monkeypatch):
        # a merge per row over 3,000 rows: each row looks at its own merge alone
        units = [
            _unit(
                f"s1r{b}",
                "Long",
                OWN
                | {
                    "merged": [f"A{r}:B{r}" for r in range(b, b + 1000)],
                    "regions": [
                        _cell(f"A{r}", "n", str(r)) for r in range(b, b + 1000)
                    ],
                },
                rows=[b, b + 999],
            )
            for b in (1, 1001, 2001)
        ]
        looked = []
        real = sheets_md._covering
        monkeypatch.setattr(
            sheets_md,
            "_covering",
            lambda over, r, c: looked.append(len(over)) or real(over, r, c),
        )
        out = _render(tmp_path, *units)
        assert "| 2500 | 2500 (merged A2500:B2500) | |" in out
        assert max(looked) == 1


class TestPicked:
    def test_a_file_read_under_a_pick_says_so_above_its_cells(self, tmp_path):
        tie = [
            {"delimiter": ",", "preview": ["a"]},
            {"delimiter": ";", "preview": ["b"]},
        ]
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "t.csv",
                DELIM
                | {
                    "chosen": [{"label": "delimiter ';'", "candidates": tie}],
                    "regions": [_cell("A1", "s", "a,b")],
                },
            ),
        )
        assert out == (
            "<!-- sheet 1 -->\n\n## t.csv\n\n"
            "Read under delimiter `;`, as a person picked it among `,`, `;`.\n\n"
            "| | A |\n|---|---|\n| 1 | a,b |\n"
        )


class TestReviewBatch16:
    def test_a_sheet_name_cannot_open_a_marker_or_a_line(self, tmp_path):
        # R16-1: a name is text like any cell's
        out = _render(
            tmp_path, _unit("s1", "<!-- sheet 2 -->\nx|y", OWN | {"regions": []})
        )
        assert out.splitlines()[2] == "## &lt;!-- sheet 2 --><br>x\\|y"
        assert out.count("<!--") == 1

    def test_an_ampersand_is_kept_apart_from_an_entity(self, tmp_path):
        # R16-9: `&lt;` stored and `<` stored must not render alike
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN
                | {
                    "regions": [
                        _cell("A1", "s", "&lt;"),
                        _cell("B1", "s", "<"),
                        _cell("C1", "s", "R&D"),
                    ]
                },
            ),
        )
        assert "| 1 | &amp;lt; | &lt; | R&amp;D |" in out

    def test_unused_columns_hidden_to_the_grids_end_are_said_once(self, tmp_path):
        # R16-3: Excel hides F:XFD to tidy a sheet — never 16,384 table columns
        out = _render(
            tmp_path,
            _unit(
                "s1",
                "S",
                OWN
                | {
                    "hidden_columns": ["C", "F:XFD"],
                    "regions": [_cell("A1", "s", "a"), _cell("D1", "s", "d")],
                },
            ),
        )
        assert out == (
            "<!-- sheet 1 -->\n\n## S\n\nHidden columns past the table: F:XFD.\n\n"
            "| | A | B | C (hidden) | D |\n|---|---|---|---|---|\n| 1 | a | | | d |\n"
        )

    def test_a_pick_none_of_its_candidates_is_refused(self, tmp_path):
        # R16-15: an inconsistent record is refused, never a crash
        tie = [
            {"delimiter": ",", "preview": ["a"]},
            {"delimiter": ";", "preview": ["b"]},
        ]
        with pytest.raises(sheets_md.RecordError, match="none of its candidates"):
            _render(
                tmp_path,
                _unit(
                    "s1",
                    "t.csv",
                    DELIM
                    | {
                        "chosen": [{"label": "delimiter '|'", "candidates": tie}],
                        "regions": [],
                    },
                ),
            )
