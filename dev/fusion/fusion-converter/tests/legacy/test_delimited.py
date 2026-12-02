# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest"]
# ///
"""Delimited text as a source (C91, twin C78): a csv or tsv is a workbook of
one sheet, read cell by cell by two independent readers — our own decoder
and sniffer, and DuckDB `read_csv`, which finds the dialect on its own and
reads the bytes charset-normalizer decoded. Every cell is its text exactly.

The files here are written byte by byte: no csv writer shapes them, so
neither reader reads back what its own library wrote."""

import json
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = (
    Path(__file__).resolve().parents[5]
    / "plugins"
    / "fusion"
    / "skills"
    / "fusion-converter"
    / "scripts"
    / "engine"
)
sys.path.insert(0, str(SCRIPTS_DIR))

import read
import readers
from readers import Unreadable, delimited, duckdb_csv
from readers.cells import written

READERS = (delimited, duckdb_csv)
MARKET = (
    "Région;Ville;Montant\r\nÎle-de-France;Métropole;1 234,5 €\r\nSud;L’Isle;12 €\r\n"
)


def cells(reader, path: Path) -> dict[str, str]:
    """ref → text, every cell the reader read, each a text cell."""
    with reader.open_book(path) as book:
        (name,) = book.names
        found = [c for _, row in book.rows(name) for c in row]
    assert all(c["type"] == "s" and "formula" not in c for c in found)
    return {c["ref"]: c["text"] for c in found}


def both(path: Path) -> dict[str, str]:
    """The cells, once the two readers are seen to read them alike."""
    ours, theirs = (cells(r, path) for r in READERS)
    assert ours == theirs
    return ours


def write(tmp_path: Path, name: str, data: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


class TestEncodings:
    """C91's table, both readers."""

    def test_semicolon_cp1252_is_never_guessed(self, tmp_path):
        """Ruled at review (R15-1): no byte tells Windows-1252 from the Mac's
        code page — each code page reading it apart is offered to judgment,
        `Métropole` among them, and no cell is read meanwhile."""
        path = write(tmp_path, "ventes.csv", MARKET.encode("cp1252"))
        with delimited.open_book(path) as book:
            assert list(book.rows(book.names[0])) == []
            pages = {c["encoding"]: c["preview"] for c in book.found["candidates"]}
        assert "Île-de-France;Métropole;1 234,5 €" in pages["cp1252"]
        assert "Œle-de-France;MÈtropole;1 234,5 Ä" in pages["mac_roman"]
        assert not any("MÃ©tropole" in line for p in pages.values() for line in p)

    def test_the_semicolon_utf8_twin_reads_its_accents_euro_and_apostrophe(
        self, tmp_path
    ):
        got = both(write(tmp_path, "ventes.csv", MARKET.encode()))
        assert (got["B2"], got["C2"], got["B3"]) == ("Métropole", "1 234,5 €", "L’Isle")

    def test_utf16_tab_reads_as_its_utf8_twin(self, tmp_path):
        tabbed = MARKET.replace(";", "\t")
        # Excel's "Unicode text": UTF-16 little-endian with its BOM, tab, CRLF
        twin16 = write(
            tmp_path,
            "unicode.txt.tsv",
            "﻿".encode("utf-16-le") + tabbed.encode("utf-16-le"),
        )
        twin8 = write(tmp_path, "plain.tsv", tabbed.encode())
        assert both(twin16) == both(twin8)
        assert both(twin8)["A1"] == "Région"

    def test_utf16_big_endian_without_bom(self, tmp_path):
        path = write(tmp_path, "be.tsv", MARKET.replace(";", "\t").encode("utf-16-be"))
        assert both(path)["B2"] == "Métropole"

    def test_a_utf8_bom_leaves_no_stray_character_on_the_first_header(self, tmp_path):
        path = write(tmp_path, "bom.csv", b"\xef\xbb\xbfh1,h2\r\n1,2\r\n")
        got = both(path)
        assert got["A1"] == "h1" and not got["A1"].startswith("﻿")

    def test_a_pipe_file_has_its_columns(self, tmp_path):
        path = write(tmp_path, "export.csv", b"id|name|city\n1|Ada|Paris\n2|Bo|Lyon\n")
        assert both(path) == {
            "A1": "id",
            "B1": "name",
            "C1": "city",
            "A2": "1",
            "B2": "Ada",
            "C2": "Paris",
            "A3": "2",
            "B3": "Bo",
            "C3": "Lyon",
        }

    def test_each_reader_says_what_it_found(self, tmp_path):
        path = write(tmp_path, "ventes.csv", MARKET.encode())
        with delimited.open_book(path) as book:
            assert book.found == {"encoding": "utf-8", "delimiter": ";"}
        with duckdb_csv.open_book(path) as book:
            assert book.found == {"encoding": "utf_8", "delimiter": ";"}

    def test_duckdb_abstains_on_a_file_that_is_no_utf(self, tmp_path):
        path = write(tmp_path, "ventes.csv", MARKET.encode("cp1252"))
        with pytest.raises(Unreadable, match="waits for judgment"):
            duckdb_csv.open_book(path).__enter__()

    def test_an_ascii_head_with_a_late_accent_is_utf8_to_both(self, tmp_path):
        """R15-5: a first MiB of ASCII made charset-normalizer say `ascii`,
        and the later `é` failed it: the file lost its second reader."""
        head = b"n;ville\n" + b"".join(f"{i};Paris\n".encode() for i in range(120_000))
        path = write(tmp_path, "t.csv", head + "120000;Orléans\n".encode())
        assert both(path)["B120002"] == "Orléans"

    def test_an_ascii_head_with_a_late_cp1252_accent_waits_for_judgment(self, tmp_path):
        head = b"n;ville\n" + b"".join(f"{i};Paris\n".encode() for i in range(120_000))
        path = write(tmp_path, "t.csv", head + "120000;Orléans\n".encode("cp1252"))
        with delimited.open_book(path) as book:
            assert "candidates" in book.found
        with pytest.raises(Unreadable, match="waits for judgment"):
            duckdb_csv.open_book(path).__enter__()


class TestText:
    """Every cell as the file stores it: nothing trimmed, nothing typed."""

    def test_text_is_kept_exactly(self, tmp_path):
        path = write(tmp_path, "t.csv", b'a,b,c\n"  lead",0012,"q""x"\n1e3,=SUM(A1),\n')
        assert both(path) == {
            "A1": "a",
            "B1": "b",
            "C1": "c",
            "A2": "  lead",
            "B2": "0012",
            "C2": 'q"x',
            "A3": "1e3",
            "B3": "=SUM(A1)",
        }

    def test_an_empty_field_is_no_cell(self, tmp_path):
        path = write(tmp_path, "t.csv", b'a,b,c\n1,,3\n,"",\n')
        assert both(path) == {"A1": "a", "B1": "b", "C1": "c", "A2": "1", "C2": "3"}

    def test_a_blank_line_is_no_row_between_columns(self, tmp_path):
        # DuckDB drops a blank line in a file of several columns: both read
        # it as no row, so the rows after it keep their numbers alike
        path = write(tmp_path, "t.csv", b"a;b\n\n1;2\n\n\n3;4\n")
        assert both(path) == {
            "A1": "a",
            "B1": "b",
            "A2": "1",
            "B2": "2",
            "A3": "3",
            "B3": "4",
        }

    def test_a_blank_line_in_one_column_is_an_empty_row(self, tmp_path):
        path = write(tmp_path, "t.csv", b"h\n\nx\n\ny\n")
        assert both(path) == {"A1": "h", "A3": "x", "A5": "y"}

    def test_a_longer_row_moves_no_row_after_it(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a;b\n1;2;3;4;5\n6;7\n")
        assert both(path) == {
            "A1": "a",
            "B1": "b",
            "A2": "1",
            "B2": "2",
            "C2": "3",
            "D2": "4",
            "E2": "5",
            "A3": "6",
            "B3": "7",
        }


class TestRefusals:
    @pytest.mark.parametrize("reader", READERS, ids=lambda r: r.__name__)
    def test_a_nul_byte_is_no_text(self, tmp_path, reader):
        # a NUL inside csv text: eight bytes alone would read as UTF-16
        path = write(tmp_path, "t.csv", b"a,b\n" + b"1,2\n" * 30 + b"3,\x00\n")
        with pytest.raises(Unreadable, match="NUL"), reader.open_book(path) as book:
            list(book.rows(book.names[0]))

    def test_two_delimiters_fitting_equally_are_not_guessed(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a,b;c\n1,2;3\n4,5;6\n")
        with delimited.open_book(path) as book:
            assert list(book.rows(book.names[0])) == []
            assert book.found == {
                "encoding": "utf-8",
                "candidates": [
                    {"delimiter": ",", "preview": ["a ┆ b;c", "1 ┆ 2;3", "4 ┆ 5;6"]},
                    {"delimiter": ";", "preview": ["a,b ┆ c", "1,2 ┆ 3", "4,5 ┆ 6"]},
                ],
            }


class TestJudgment:
    """C93 (twin C80): two delimiters or two encodings that fit equally go
    to judgment with a preview under each; nothing is guessed."""

    def test_the_code_pages_reading_a_file_apart_are_its_candidates(self, tmp_path):
        """R15-1, R15-11: the Mac's `Köln` and Poland's `Łódź` are offered,
        where two guessing readers both read `Kšln`."""
        mac = write(tmp_path, "mac.csv", "Name;Stadt\nMeier;Köln\n".encode("mac_roman"))
        pl = write(tmp_path, "pl.csv", "Imię;Miasto\nAnna;Łódź\n".encode("cp1250"))
        for path, page, line in (
            (mac, "mac_roman", "Meier;Köln"),
            (pl, "cp1250", "Anna;Łódź"),
        ):
            with delimited.open_book(path) as book:
                pages = {c["encoding"]: c["preview"] for c in book.found["candidates"]}
            assert line in pages[page]

    def test_code_pages_reading_a_file_alike_are_offered_once(self, tmp_path):
        # `é` is 0xE9 in cp1252, ISO-8859-15 and cp1250 alike
        path = write(tmp_path, "t.csv", "a;b\nété;1\n".encode("cp1252"))
        with delimited.open_book(path) as book:
            pages = [c["encoding"] for c in book.found["candidates"]]
        assert pages == ["cp1252", "mac_roman", "cp850"]

    def test_a_byte_iso_8859_15_reads_as_a_control_leaves_it_out(self, tmp_path):
        # `’` (0x92) is a control character in ISO-8859-15, `¤`/`€` at 0xA4 apart
        path = write(tmp_path, "t.csv", "a;b\nl’été;12 ¤\n".encode("cp1252"))
        with delimited.open_book(path) as book:
            pages = [c["encoding"] for c in book.found["candidates"]]
        assert "iso8859-15" not in pages and "cp1252" in pages

    def test_an_encoding_preview_shows_the_first_lines_that_differ(self, tmp_path):
        lines = (
            [b"n;v"]
            + [f"{i};x".encode() for i in range(50)]
            + [b"a;\xbd", b"b;\xbc", b"c;\xa4", b"d;\xbe"]
        )
        path = write(tmp_path, "t.csv", b"\n".join(lines) + b"\n")
        with delimited.open_book(path) as book:
            pages = {c["encoding"]: c["preview"] for c in book.found["candidates"]}
        assert pages["cp1252"] == ["a;½", "b;¼", "c;¤"]
        assert pages["iso8859-15"] == ["a;œ", "b;Œ", "c;€"]

    def test_a_preview_line_is_cut_short(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a,b;c\n" + b"x" * 500 + b",1;2\n")
        with delimited.open_book(path) as book:
            previews = [c["preview"] for c in book.found["candidates"]]
        assert all(len(line) <= delimited.PREVIEW_WIDTH for p in previews for line in p)

    def test_the_record_carries_the_candidates_and_duckdbs_reading(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a,b;c\n1,2;3\n4,5;6\n")
        out = tmp_path / "t.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        (unit,) = read.load_record(out)["units"]
        ours, duck = unit["readings"]
        assert ours["regions"] == [] and len(ours["candidates"]) == 2
        assert "candidates" not in duck and duck["regions"]


class TestRecord:
    def test_a_csv_is_one_sheet_in_the_sheet_family(self, tmp_path):
        for name in ("a.csv", "B.TSV"):
            assert readers.family(Path(name)) is readers.SHEETS

    def test_read_py_writes_one_unit_read_twice(self, tmp_path):
        path = write(tmp_path, "ventes.csv", MARKET.encode())
        out = tmp_path / "ventes.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        record = read.load_record(out)
        (unit,) = record["units"]
        assert (unit["id"], unit["kind"], unit["name"]) == ("s1", "sheet", "ventes.csv")
        assert [r["reader"] for r in unit["readings"]] == ["own delimited", "duckdb"]
        assert unit["readings"][0]["encoding"] == "utf-8"
        assert {r["delimiter"] for r in unit["readings"]} == {";"}
        texts = [{c["ref"]: c["text"] for c in r["regions"]} for r in unit["readings"]]
        assert texts[0] == texts[1] and texts[0]["B2"] == "Métropole"

    def test_a_cp1252_file_is_recorded_waiting_for_judgment(self, tmp_path, capsys):
        path = write(tmp_path, "ventes.csv", MARKET.encode("cp1252"))
        out = tmp_path / "ventes.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        (unit,) = read.load_record(out)["units"]
        (ours,) = unit["readings"]
        assert ours["regions"] == [] and len(ours["candidates"]) >= 2
        assert "duckdb abstains" in capsys.readouterr().err

    def test_a_long_file_is_read_in_row_blocks(self, tmp_path):
        path = write(
            tmp_path,
            "long.csv",
            b"n,sq\n" + b"".join(f"{i},{i * i}\n".encode() for i in range(1, 2500)),
        )
        out = tmp_path / "long.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        units = read.load_record(out)["units"]
        assert [u["id"] for u in units] == ["s1r1", "s1r1001", "s1r2001"]
        last = {c["ref"]: c["text"] for c in units[-1]["readings"][1]["regions"]}
        assert last["B2500"] == str(2499 * 2499)

    def test_a_reader_failing_on_the_file_abstains(self, tmp_path, capsys):
        # a quote never closed: our reader refuses to read the rest of the
        # file as one field, while DuckDB's sniffer finds no quoting at all
        path = write(tmp_path, "t.csv", b'a,b\n1,"open\n2,3\n')
        out = tmp_path / "t.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        (unit,) = read.load_record(out)["units"]
        assert [r["reader"] for r in unit["readings"]] == ["duckdb"]
        assert "own delimited abstains" in capsys.readouterr().err

    def test_json_is_the_record(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a\n")
        out = tmp_path / "t.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        head = json.loads(out.read_text(encoding="utf-8").splitlines()[0])
        assert head["schema"] == "fusion.readings/1"


def shape(reader, path: Path) -> dict:
    """What the reader wrote of its file's one sheet's structure."""
    with reader.open_book(path) as book:
        return written(book.shape(book.names[0]))


class TestQuotedNewlines:
    """C92 (twin C79): a quoted newline stays in its field, in its row."""

    @pytest.mark.parametrize(
        "newline", [b"\n", b"\r\n", b"\r"], ids=["LF", "CRLF", "CR"]
    )
    def test_a_quoted_newline_is_one_field_in_one_row(self, tmp_path, newline):
        path = write(tmp_path, "t.csv", b'a,b\n1,"x' + newline + b'y"\n2,z\n')
        assert both(path) == {
            "A1": "a",
            "B1": "b",
            "A2": "1",
            "B2": "x" + newline.decode() + "y",
            "A3": "2",
            "B3": "z",
        }

    def test_a_blank_line_inside_quotes_is_text(self, tmp_path):
        path = write(tmp_path, "t.csv", b'a;b\n1;"x\n\ny"\n2;3\n')
        assert both(path)["B2"] == "x\n\ny"
        assert both(path)["A3"] == "2"


class TestRaggedRows:
    """C92 (twin C79): a row with more or fewer fields than the header is
    kept and flagged with its row number — never dropped, never padded."""

    def test_longer_and_shorter_rows_are_kept_and_flagged(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a;b;c\n1;2\n3;4;5;6\n7;8;9\n10\n")
        assert both(path) == {
            "A1": "a",
            "B1": "b",
            "C1": "c",
            "A2": "1",
            "B2": "2",
            "A3": "3",
            "B3": "4",
            "C3": "5",
            "D3": "6",
            "A4": "7",
            "B4": "8",
            "C4": "9",
            "A5": "10",
        }
        for reader in READERS:
            assert shape(reader, path) == {
                "longer_rows": ["3"],
                "shorter_rows": ["2", "5"],
            }

    def test_a_trailing_delimiter_is_an_empty_field_not_a_short_row(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a;b;c\n1;2;\n;;\n")
        for reader in READERS:
            assert shape(reader, path) == {}

    def test_a_header_ending_in_empty_fields_sets_the_width(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a;b;;\n1;2;3;4\n5;6\n")
        for reader in READERS:
            assert shape(reader, path) == {"shorter_rows": ["3"]}

    def test_rows_after_blank_lines_are_flagged_where_their_cells_are(self, tmp_path):
        path = write(tmp_path, "t.csv", b"\na;b\n\n1\n\n\n2;3;4\n5;6\n")
        assert both(path) == {
            "A1": "a",
            "B1": "b",
            "A2": "1",
            "A3": "2",
            "B3": "3",
            "C3": "4",
            "A4": "5",
            "B4": "6",
        }
        for reader in READERS:
            assert shape(reader, path) == {"longer_rows": ["3"], "shorter_rows": ["2"]}

    def test_a_row_of_empty_fields_is_a_row_beside_a_blank_line(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a;b\n\n;\n1\n")
        assert both(path) == {"A1": "a", "B1": "b", "A3": "1"}
        for reader in READERS:
            assert shape(reader, path) == {"shorter_rows": ["3"]}

    def test_extra_empty_fields_are_no_longer_row(self, tmp_path):
        path = write(
            tmp_path, "t.csv", b"a;b;;\n1;2;3;4\n5;6\n7;8;\n9;10;;\n11;12;;;\n13;;\n;\n"
        )
        for reader in READERS:
            assert shape(reader, path) == {"shorter_rows": ["3:4", "7:8"]}

    def test_a_field_holding_duckdbs_null_string_leaves_its_rows_unplaced(
        self, tmp_path
    ):
        # DuckDB is told no field reads as this string: one that does would
        # read as padding, so its ragged rows are never guessed
        # (French beside it: these bytes alone read as Greek cp737)
        path = write(
            tmp_path, "t.csv", "Région;Ville\n\ue000\ue001;Métropole\n1\n".encode()
        )
        assert shape(delimited, path) == {"shorter_rows": ["3"]}
        assert shape(duckdb_csv, path) == {"unplaced": ["longer_rows", "shorter_rows"]}

    def test_a_blank_line_in_one_column_is_no_short_row(self, tmp_path):
        path = write(tmp_path, "t.tsv", b"h\nx\n\ny\n")
        for reader in READERS:
            assert shape(reader, path) == {}

    def test_a_flag_rides_in_its_own_block(self, tmp_path):
        rows = [b"n,sq"] + [f"{i},{i * i}".encode() for i in range(1, 2500)]
        rows[1499] = b"1499"
        path = write(tmp_path, "long.csv", b"\n".join(rows) + b"\n")
        out = tmp_path / "long.readings.jsonl"
        assert read.main(["--input", str(path), "--out", str(out)]) == 0
        units = {u["id"]: u for u in read.load_record(out)["units"]}
        for unit_id, unit in units.items():
            for reading in unit["readings"]:
                assert reading.get("shorter_rows") == (
                    ["1500"] if unit_id == "s1r1001" else None
                )


class TestReviewBatch15:
    def test_quotes_first_seen_past_duckdbs_sample_are_still_quotes(self, tmp_path):
        """R15-4: sniffing its first 20,480 rows, DuckDB found no quote and
        split `"Smith, John"` and a quoted line break into invented rows."""
        body = "".join(f"{i},x{i}\n" for i in range(30_000))
        path = write(
            tmp_path,
            "late.csv",
            ("n,name\n" + body + '30000,"Smith, John"\n30001,"two\nlines"\n').encode(),
        )
        got = both(path)
        assert (got["B30002"], got["B30003"]) == ("Smith, John", "two\nlines")
        for reader in READERS:
            assert shape(reader, path) == {}

    def test_a_one_column_file_with_one_split_row_numbers_its_rows_alike(
        self, tmp_path
    ):
        """R15-6: a single row holding a delimiter made DuckDB read two
        columns (dropping the blank line) while ours read one (keeping it):
        every row after the blank line moved apart."""
        path = write(tmp_path, "t.csv", b"x\ny\n\nz\nq,r\n")
        assert both(path) == {"A1": "x", "A2": "y", "A3": "z", "A4": "q", "B4": "r"}
        for reader in READERS:
            assert shape(reader, path) == {"longer_rows": ["4"]}

    def test_a_trailing_delimiter_keeps_a_file_one_column(self, tmp_path):
        # an empty field past the first holds no value: DuckDB lets it by
        path = write(tmp_path, "t.csv", b"x\n\ny,\n")
        assert both(path) == {"A1": "x", "A3": "y"}

    def test_the_null_string_straddling_two_chunks_is_still_seen(
        self, tmp_path, monkeypatch
    ):
        """R15-15 (U3): read a byte at a time, the marker spans chunks."""
        monkeypatch.setattr(duckdb_csv, "_CHUNK", 1)
        path = write(tmp_path, "t.csv", "Région;Ville\n;Métropole\n1\n".encode())
        assert shape(duckdb_csv, path) == {"unplaced": ["longer_rows", "shorter_rows"]}

    def test_rows_the_cells_scan_counted_apart_are_unplaced(self, tmp_path):
        """R15-15 (U9): the ragged scan's rows must be the cells' rows."""
        path = write(tmp_path, "t.csv", b"a;b\n1\n")
        with duckdb_csv.open_book(path) as book:
            book._count += 1
            assert written(book.shape(book.names[0])) == {
                "unplaced": ["longer_rows", "shorter_rows"]
            }

    def test_any_record_duckdb_rejects_but_a_long_one_makes_it_abstain(
        self, tmp_path, monkeypatch
    ):
        """R15-15 (U10): a rejected record is a row missing from its cells."""
        monkeypatch.setattr(
            duckdb_csv._File,
            "_rejected",
            lambda self, width: (2, {2: "UNQUOTED VALUE"}),
        )
        path = write(tmp_path, "t.csv", b"a;b\n1;2\n")
        with pytest.raises(Unreadable, match="DuckDB rejects record 2: unquoted value"):
            duckdb_csv.open_book(path).__enter__()

    def test_a_preview_leaves_blank_records_out(self, tmp_path):
        """R15-16: a leading blank line gave an empty preview line."""
        path = write(tmp_path, "t.csv", b"\na,b;c\n1,2;3\n")
        with delimited.open_book(path) as book:
            assert [c["preview"][0] for c in book.found["candidates"]] == [
                "a ┆ b;c",
                "a,b ┆ c",
            ]

    @pytest.mark.parametrize(
        ("codec", "next_line"),
        [
            ("utf-16-be", "1,22"),
            ("utf-16-le", "一,22"),
            ("utf-16-le", "1,22"),
            ("utf-32-le", "1,22"),
            ("utf-32-be", "1,22"),
        ],
    )
    def test_the_sample_ends_on_a_whole_character(
        self, tmp_path, monkeypatch, codec, next_line
    ):
        """RR15-1: kept zero bytes past a newline ate the next character's
        high byte (UTF-16 BE `00 0A`, or LE before U+4E00)."""
        text = "a,b\n" + f"{next_line}\n" * 40
        width = len("x".encode(codec))
        # every size past the first line, its newline whole or cut
        for size in range(4 * width, 40 * width):
            monkeypatch.setattr(duckdb_csv, "_SAMPLE", size)
            path = write(tmp_path, "t.csv", text.encode(codec))
            sample = duckdb_csv._sample(path)
            assert len(sample) % width == 0
            shown = sample.decode(codec)
            # ended after a line wherever one fits in it
            assert shown.endswith("\n") or "\n" not in shown

    def test_a_one_column_file_refused_says_which_row(self, tmp_path):
        """RR15-6: the one-column check lost the refusal's row number."""
        path = write(tmp_path, "t.csv", b'say\n"Hello" she said\n\nend\n')
        with pytest.raises(Unreadable, match="row 2"):
            delimited.open_book(path).__enter__()


class TestReviewBatch15Round2:
    def _pages(self, tmp_path, data: bytes) -> dict[str, list[str]]:
        path = write(tmp_path, "t.csv", data)
        with delimited.open_book(path) as book:
            return {c["encoding"]: c["preview"] for c in book.found["candidates"]}

    def test_a_difference_past_the_preview_width_is_still_shown(self, tmp_path):
        """RR15b-1: lines cut to 120 characters read alike, previews empty."""
        pages = self._pages(tmp_path, ("a;" + "x" * 130 + "é\nb;c\n").encode("cp1252"))
        assert all(p for p in pages.values())
        assert len({p[0] for p in pages.values()}) == len(pages)
        assert all(
            len(line) <= delimited.PREVIEW_WIDTH for p in pages.values() for line in p
        )

    def test_classic_mac_line_endings_are_lines(self, tmp_path):
        """RR15b-1: a CR-only file was one line, its preview empty."""
        pages = self._pages(
            tmp_path,
            ("Name;Stadt\r" + "Meier;Berlin\r" * 20 + "Meier;Köln\r").encode(
                "mac_roman"
            ),
        )
        assert pages["mac_roman"] == ["Meier;Köln"]

    def test_every_two_candidates_differ_in_some_preview_line(self, tmp_path):
        """RR15b-2: cp1252 and cp1250 agree on `ö`: three `Köln` lines showed
        them alike, and `Bèze`, where they part, was never shown."""
        pages = self._pages(
            tmp_path, "ville;prix\nKöln0;1\nKöln1;1\nKöln2;1\nBèze;2\n".encode("cp1252")
        )
        shown = list(pages.values())
        assert all(a != b for i, a in enumerate(shown) for b in shown[i + 1 :])
        assert "Bèze;2" in pages["cp1252"] and "Bčze;2" in pages["cp1250"]

    @pytest.mark.parametrize("pad", range(5))
    def test_a_utf16_character_holding_a_0a_byte_is_no_newline(self, tmp_path, pad):
        """RR15b-3: `上` (U+4E0A) is 0A 4E in UTF-16 LE: cut there, the
        sample read as no UTF and DuckDB abstained."""
        text = "城市;价格\n" + "x" * pad + "\n" + "上海;1\n" * 200_000
        path = write(tmp_path, "t.csv", b"\xff\xfe" + text.encode("utf-16-le"))
        with duckdb_csv.open_book(path) as book:
            assert book.found["encoding"] == "utf_16"

    def test_a_short_cp1252_file_is_no_utf16_to_duckdb(self, tmp_path):
        """RR15b-6: charset-normalizer named UTF-16 BE for it, without a
        mark or zero bytes."""
        path = write(tmp_path, "t.csv", "a;b\ngénérale;‘’\n".encode("cp1252"))
        with pytest.raises(Unreadable, match="waits for judgment"):
            duckdb_csv.open_book(path).__enter__()

    def test_two_pages_parting_past_the_window_get_a_window_of_their_own(
        self, tmp_path
    ):
        """RR15c-1: a window on where the Mac page parts early cut off where
        cp1252 and ISO-8859-15 part, 490 characters on, and showed them alike."""
        pages = self._pages(
            tmp_path, b"h;v\na;" + b"x" * 8 + b"\xe8" + b"y" * 489 + b"\xa4z\n"
        )
        shown = list(pages.values())
        assert all(a != b for i, a in enumerate(shown) for b in shown[i + 1 :])
        assert any("¤" in line for line in pages["cp1252"])
        assert any("€" in line for line in pages["iso8859-15"])

    def test_a_line_with_no_end_is_read_in_linear_time(self, tmp_path, monkeypatch):
        """RR15c-5: each chunk re-split all the line held so far; each byte
        is now searched once (RR15d-2: counted, never timed)."""
        scanned = []

        class Counting:
            def finditer(self, chunk):
                scanned.append(len(chunk))
                return delimited.re.finditer(rb"\r\n|\r|\n", chunk)

        monkeypatch.setattr(delimited, "_LINE", Counting())
        monkeypatch.setattr(delimited, "_CHUNK", 1 << 10)
        path = write(tmp_path, "t.csv", b"a;b" + b"x" * 100_000 + b"\xe9")
        lines = list(delimited._lines_of(path))
        assert len(lines) == 1 and len(lines[0]) == 100_004
        assert sum(scanned) == 100_004

    def test_a_utf16_newline_before_a_tab_is_a_newline(self):
        """RR15d-1: `\n\t` is `0A 00 09 00`, as UTF-32's U+9000A would be:
        only a sample that is UTF-32 reads it so."""
        data = ("ab\tc\n" * 3 + "\tx").encode("utf-16-le")
        assert duckdb_csv._line_end(data, data) == len(
            ("ab\tc\n" * 3).encode("utf-16-le")
        )

    def test_a_utf32_character_holding_0a_00_is_no_utf16_newline(
        self, tmp_path, monkeypatch
    ):
        """RR15c-2: U+2000A is `0A 00 02 00` in UTF-32 LE."""
        text = "a;b\n" + "𠀊;1\n" * 40
        width = 4
        for size in range(4 * width, 40 * width):
            monkeypatch.setattr(duckdb_csv, "_SAMPLE", size)
            path = write(tmp_path, "t.csv", text.encode("utf-32-le"))
            sample = duckdb_csv._sample(path)
            assert len(sample) % width == 0

    def test_a_utf16_newline_before_a_letter_is_a_newline(self):
        """RR15c-2's skip must not take UTF-16 LE's `\\nA` (`0A 00 41 00`)
        for UTF-32's U+X000A: X is a plane, 1 to 16."""
        data = "ab\nA".encode("utf-16-le")
        # the newline sits at offset 4, a 4-byte boundary
        assert duckdb_csv._line_end(data, data) == 6


class TestPicked:
    """16.4 (C93, twin C80): a person's pick, handed to read.py as `--dialect`,
    is what both readers parse the file under, each its own way; the pick is
    recorded beside the candidates it was made among."""

    TIE = b"a,b;c\n1,2;3\n4,5;6\n"

    def test_both_readers_read_a_tie_under_the_pick(self, tmp_path):
        path = write(tmp_path, "t.csv", self.TIE)
        for reader in READERS:
            with reader.open_book(path, ("delimiter ';'",)) as book:
                got = {
                    c["ref"]: c["text"] for _, row in book.rows("t.csv") for c in row
                }
                assert got == {
                    "A1": "a,b",
                    "B1": "c",
                    "A2": "1,2",
                    "B2": "3",
                    "A3": "4,5",
                    "B3": "6",
                }, reader

    def test_both_readers_read_a_code_page_under_the_pick(self, tmp_path):
        path = write(tmp_path, "ventes.csv", MARKET.encode("cp1252"))
        for reader in READERS:
            with reader.open_book(path, ("encoding cp1252",)) as book:
                got = {
                    c["ref"]: c["text"]
                    for _, row in book.rows("ventes.csv")
                    for c in row
                }
                assert (got["B2"], got["C2"], got["B3"]) == (
                    "Métropole",
                    "1 234,5 €",
                    "L’Isle",
                )

    def test_the_record_names_the_pick_beside_its_candidates(self, tmp_path):
        path = write(tmp_path, "t.csv", self.TIE)
        out = tmp_path / "t.readings.jsonl"
        assert (
            read.main(
                ["--input", str(path), "--out", str(out), "--dialect", "delimiter ';'"]
            )
            == 0
        )
        (unit,) = read.load_record(out)["units"]
        ours, duck = unit["readings"]
        (pick,) = ours["chosen"]
        assert pick["label"] == "delimiter ';'"
        assert [c["delimiter"] for c in pick["candidates"]] == [",", ";"]
        assert "candidates" not in ours and ours["regions"]
        assert duck["told"] == ["delimiter ';'"] and duck["regions"]

    @pytest.mark.parametrize(
        ("data", "pick", "why"),
        [
            (TIE, "delimiter '|'", "none of its candidates"),
            (MARKET.encode(), "encoding cp1252", "waits for no pick of its encoding"),
            (b"a;b\n1;2\n", "delimiter ';'", "waits for no pick of its delimiter"),
            (TIE, "colour blue", "not a pick"),
        ],
        ids=["not a candidate", "a UTF file", "no tie", "no such pick"],
    )
    def test_a_pick_the_file_does_not_wait_for_is_refused(
        self, tmp_path, data, pick, why
    ):
        path = write(tmp_path, "t.csv", data)
        with pytest.raises(Unreadable, match=why), delimited.open_book(path, (pick,)):
            pass

    def test_a_workbook_takes_no_dialect(self, tmp_path, capsys):
        from test_sheets import C76, workbook

        out = tmp_path / "b.readings.jsonl"
        assert (
            read.main(
                [
                    "--input",
                    str(workbook(tmp_path / "b.xlsx", {"S": C76})),
                    "--out",
                    str(out),
                    "--dialect",
                    "delimiter ';'",
                ]
            )
            == 2
        )
        assert "--dialect is for delimited text" in capsys.readouterr().err


class TestReviewBatch16:
    def test_a_pick_is_recorded_as_one_label_however_it_is_spelt(self, tmp_path):
        # R16-4: `delimiter ";"` is `delimiter ';'` to both readers
        path = write(tmp_path, "t.csv", TestPicked.TIE)
        out = tmp_path / "t.readings.jsonl"
        assert (
            read.main(
                ["--input", str(path), "--out", str(out), "--dialect", 'delimiter ";"']
            )
            == 0
        )
        (unit,) = read.load_record(out)["units"]
        ours, duck = unit["readings"]
        assert ours["chosen"][0]["label"] == duck["told"][0] == "delimiter ';'"

    def test_a_delimiter_pick_before_the_code_page_is_refused(self, tmp_path, capsys):
        # R16-10: the file waits for its code page first; the pick was ignored
        path = write(tmp_path, "ventes.csv", MARKET.encode("cp1252"))
        out = tmp_path / "v.readings.jsonl"
        assert (
            read.main(
                ["--input", str(path), "--out", str(out), "--dialect", "delimiter '|'"]
            )
            == 2
        )
        assert "its code page waits for judgment first" in capsys.readouterr().err


class TestRejectsOnStableDuckDB:
    """9.1: DuckDB 2.0.x stores no rejects under auto_detect=false; the reader
    reads them from strict mode's error, through real DuckDB (no stub)."""

    def test_a_long_row_is_widened_past_not_dropped(self, tmp_path):
        # past the first scan's 32 columns: one doubling, to 64, keeps every row
        wide = b",".join(str(n).encode() for n in range(1, 41)) + b"\n"
        path = write(tmp_path, "t.csv", b"a,b\n" + b"1,2\n" * 300 + wide)
        with duckdb_csv.open_book(path) as book:
            assert book._count == 302
            assert book._width == 64

    @pytest.mark.parametrize(
        ("data", "rejected"),
        [
            (b'a,b\n1,"x"y\n', (2, "UNQUOTED VALUE")),
            (b"a,b\n1,2,3\n", (2, "TOO MANY COLUMNS")),
            # the record quoted in the error must never be read as its reason
            (
                b'a,b\n1,"x"y Expected Number of Columns: 1 Found: 9\n',
                (2, "UNQUOTED VALUE"),
            ),
        ],
    )
    def test_strict_modes_error_names_the_record_and_why(
        self, tmp_path, data, rejected
    ):
        """the sniffer drops a quote a value breaks, so the reader meets an
        unquoted value only by stub: the mapping is held on DuckDB's own error"""
        import duckdb

        path = write(tmp_path, "t.csv", data)
        scan = (
            f"SELECT count(*) FROM read_csv('{path}', auto_detect=false, "
            "columns={'c1': 'VARCHAR', 'c2': 'VARCHAR'}, delim=',', quote='\"', "
            "escape='\"', header=false, strict_mode=true)"
        )
        with pytest.raises(duckdb.Error) as raised:
            duckdb.connect().execute(scan).fetchone()
        assert duckdb_csv._reject(raised.value) == rejected

    def test_an_error_not_about_a_record_is_none(self):
        import duckdb

        with pytest.raises(duckdb.Error) as raised:
            duckdb.connect().execute("SELECT * FROM no_such_table")
        assert duckdb_csv._reject(raised.value) is None

    def test_a_clean_file_reads_whole(self, tmp_path):
        path = write(tmp_path, "t.csv", b"a,b\n1,2\n3,4\n")
        with duckdb_csv.open_book(path) as book:
            assert book._count == 3
