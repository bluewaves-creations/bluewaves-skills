# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0", "openpyxl>=3.1.0"]
# ///
"""openpyxl as the second sheet reader: it parses the workbook its own way,
so where it agrees with our SpreadsheetML reader, two independent parses
agree (C88, twin C61).

openpyxl gives a cell its cached value or its formula, never both: the
workbook is loaded twice, once for each. It reads an empty cached value
(`<v></v>`) as none at all, so a formula's empty result and a formula never
calculated look alike to it. There it gives no type — it abstains on what
it cannot tell, and never claims "no stored result" on its own."""

from pathlib import Path

import openpyxl
from openpyxl.worksheet.formula import ArrayFormula, DataTableFormula

from readers import Unreadable
from readers.cells import region, shown

READER = {"reader": "openpyxl", "engine": "openpyxl", "version": openpyxl.__version__,
          "lineage": "openpyxl"}


def _formula(value: object) -> str | None:
    if isinstance(value, ArrayFormula):
        return value.text
    if isinstance(value, DataTableFormula):
        # a what-if table: its formula is the input cells it runs on
        return f"=TABLE({value.r1 or ''},{value.r2 or ''})"
    if isinstance(value, str) and value.startswith("="):
        return value
    return None


def _load(path: Path, data_only: bool) -> dict[str, dict[str, tuple[str, object, str]]]:
    """Per sheet, in workbook order: ref -> (openpyxl's data type, value,
    ref) for every cell openpyxl holds a value for. All of openpyxl's own
    parsing happens here, inside the guard."""
    try:
        wb = openpyxl.load_workbook(path, data_only=data_only, read_only=False)
        try:
            if not wb.sheetnames:
                # a workbook holds at least one sheet: openpyxl read past them
                # (a Strict-flavour file), and an empty answer is no reading
                raise Unreadable("unreadable (openpyxl found no sheet)")
            out: dict[str, dict[str, tuple[str, object, str]]] = {}
            for name in wb.sheetnames:
                ws = wb[name]
                cells: dict[str, tuple[str, object, str]] = {}
                # a chartsheet has no cells
                for row in getattr(ws, "iter_rows", lambda: ())():
                    for c in row:
                        if c.value is not None:
                            cells[c.coordinate] = (c.data_type, c.value, c.coordinate)
                out[name] = cells
            return out
        finally:
            wb.close()
    except Unreadable:
        raise
    except Exception as exc:  # noqa: BLE001 — any failure inside openpyxl is the file's
        raise Unreadable(f"unreadable ({exc.__class__.__name__}: {exc})") from exc


def _order(ref: str) -> tuple[int, int]:
    from openpyxl.utils.cell import coordinate_to_tuple
    return coordinate_to_tuple(ref)


def read(path: Path) -> dict[str, dict]:
    """Every sheet's reading, by name, in openpyxl's order."""
    values, formulas = _load(path, data_only=True), _load(path, data_only=False)
    out = {}
    for name, cached in values.items():
        written = formulas.get(name, {})
        regions = []
        for ref in sorted(cached.keys() | written.keys(), key=_order):
            formula = _formula(written[ref][1]) if ref in written else None
            if ref in cached:
                data_type, value, _ = cached[ref]
                kind, text = ("e", str(value)) if data_type == "e" else shown(value)
            else:
                kind, text = None, ""
            regions.append(region(ref, kind, text, formula))
        out[name] = READER | {"regions": regions}
    return out
