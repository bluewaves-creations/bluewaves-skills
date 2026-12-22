"""Bluewaves — Griffe Studio · what the validator accepts, the build sets.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_documents.py

Small documents, each around one thing an author may write that no example shows: a table of text columns in running
text, a photograph there, and a ready-made SVG in every place a drawing may stand. The validator must pass each, and the build must set
it without a stop; an SVG that breaks the design standard must stop the build by name, never crash it.
"""
import os, re, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import pymupdf
from PIL import Image
import build, document

FRONT = "---\ngriffe: 1\ntemplate: {t}\nbrand: neutral\nformats: [{f}]\nlang: en\ntitle: One owner for each decision\nclient: Northwind\ndate: 2026-11-20\n---\n\n"
PARA = ("A decision with two owners waits for both of them. Across eighteen months of the log, a shared decision took nine days "
        "to close, and a decision with a single owner took four.\n\n")
TABLES = {
    "three text columns": "| Control | Rule | Evidence |\n|---|---|---|\n"
        "| Review of supplier changes | Buyer and quality lead both agree first | Dated record kept with the contract |\n"
        "| Monthly check of open actions | Actions late by ten days are listed | The list and the replies |\n\n",
    "text and figures": "| Site | What changed in the meeting | Median days to close |\n|---|---|---|\n"
        "| Harbour | The owner is named in the invitation | 4 |\n| Field | The note is read before anyone speaks | 9 |\n\n",
    "a long name over figures": "| Decisions logged | Decisions closed with one owner |\n|---|---|\n| 120 | 1,204 |\n| 98 | 37 |\n\n"}

# two areas and a label in the neutral brand's own colours and face. `size`: the drawing's own size, or none
def svg(size, pt, fill="#28282D", ink="#F0EEE9"):
    return (f'<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg" {size} viewBox="0 0 200 100"><rect width="96" height="100" fill="{fill}"/>'
            f'<rect x="104" width="96" height="100" fill="{fill}"/>'
            + (f'<text x="48" y="54" font-family="Inter" font-size="{pt * 25.4 / 72:.4f}" text-anchor="middle" fill="{ink}">Accept</text>' if pt else "") + "</svg>")

FIG = "```griffe figure\nvariant: single\ntitle: One owner closes a decision sooner\nimage: assets/own.svg\nalt: Two areas side by side, the first named Accept\nsource: Decision log\n```\n\n"
PAIR = ("```griffe figure\nvariant: pair\ntitle: One owner closes a decision sooner\nfigures:\n"
        + "".join(f"  - {{ image: assets/own.svg, alt: Two areas side by side, caption: {c} }}\n" for c in ("Before the rule", "After the rule")) + "```\n\n").replace("alt: Two areas side by side,", 'alt: "Two areas side by side",')
TEXT = "```griffe text\ntitle: Written reasoning changes the meeting\ntext: The meeting discusses the note, and the owner decides before it ends.\nexhibit:\n  image: assets/own.svg\n  alt: Two areas side by side, the first named Accept\n```\n\n"
CASE = ("```griffe case\ntitle: One owner closed it sooner\nclient: Northwind\ncontext: Two managers shared each decision.\naction: One owner was named.\nresult: Decisions closed in four days.\n"
        "exhibit:\n  image: assets/own.svg\n  alt: Two areas side by side, the first named Accept\n```\n\n")
INLINE = PARA + '![The first area is the one to accept](assets/own.svg "Source: decision log")\n\n' + PARA
MM = 'width="{}mm" height="{}mm"'.format


def run():
    fails, n = [], 0
    def doc(d, name, template, formats, body, drawing=None):
        os.makedirs(os.path.join(d, "assets"), exist_ok=True)
        if drawing: open(os.path.join(d, "assets", "own.svg"), "w", encoding="utf-8").write(drawing)
        path = os.path.join(d, "document.md"); open(path, "w", encoding="utf-8").write(FRONT.format(t=template, f=formats) + body)
        for i in document.check(path):   # (a page or two, against the template's order: only what is said of the pictures and the tables counts)
            if re.search(r"image|svg|table", i.msg): fails.append(f"{name}: the validator refuses it: {i.msg}")
        try: return build.build(path, quiet=True, check=False)
        except Exception as e: fails.append(f"{name}: the build crashes: {type(e).__name__}: {str(e)[:120]}"); return []

    with tempfile.TemporaryDirectory() as tmp:
        for name, table in TABLES.items():
            n += 1
            for r in doc(os.path.join(tmp, "t"), name, "report", "a4, letter, pocket", PARA + table + PARA):
                if r["stops"]: fails.append(f"{name}, {r['fmt']}: {r['stops'][0]}")
        # a photograph in running text, wide and tall: framed at its ratio, toned, its caption under it
        for shape, size in (("wide", (1800, 1200)), ("tall", (1200, 1500))):
            n += 1; d = os.path.join(tmp, "p"); os.makedirs(os.path.join(d, "assets"), exist_ok=True)
            Image.linear_gradient("L").resize(size).convert("RGB").save(os.path.join(d, "assets", "own.jpg"))
            for r in doc(d, f"photograph inline, {shape}", "report", "a4, letter, pocket", INLINE.replace("own.svg", "own.jpg")):
                if r["stops"]: fails.append(f"photograph inline, {shape}, {r['fmt']}: {r['stops'][0]}")
                if not any(p.get_image_info() for p in pymupdf.open(r["pdf"])): fails.append(f"photograph inline, {shape}, {r['fmt']}: it is not on the page")
        # places: where a drawing stands, the formats that have it, and the size its label is set in there
        for place, body, fmt, pt in [("inline", INLINE, f, p) for f, p in (("a4", 8), ("letter", 8), ("pocket", 9))] \
                + [("figure", FIG, f, p) for f, p in (("a4", 8), ("pocket", 9), ("s169", 24))] \
                + [("pair", PAIR, f, p) for f, p in (("a4", 8), ("pocket", 9), ("s169", 20))] \
                + [("exhibit", TEXT, "s169", 20), ("case", CASE, "a4", 8), ("case", CASE, "s169", 20)]:
            # drawn at the size it prints, with a label; without a size of its own, and very tall, without one
            for kind, drawing in (("its own size", svg(MM(80, 40), pt).replace('viewBox="0 0 200 100"', 'viewBox="0 0 80 40"').replace('width="96" height="100"', 'width="38" height="40"').replace('x="104"', 'x="42"').replace('x="48" y="54"', 'x="19" y="22"')),
                                  ("no size", svg("", None)), ("tall", svg("", None).replace("0 0 200 100", "0 0 200 900").replace('height="100"', 'height="900"'))):
                n += 1; name = f"svg {place} {fmt}, {kind}"
                for r in doc(os.path.join(tmp, "s"), name, "deck" if fmt == "s169" else "report", fmt, body, drawing):
                    if r["stops"]: fails.append(f"{name}: {r['stops'][0]}")
                    d = pymupdf.open(r["pdf"]); want = 0x28 / 255
                    areas = [x["rect"] for p in d for x in p.get_drawings() if x.get("fill") and abs(x["fill"][0] - want) < .01 and min(x["rect"].width, x["rect"].height) > 8]
                    if len(areas) < 2: fails.append(f"{name}: the drawing is not on the page"); continue
                    if kind == "its own size":
                        if abs(areas[0].height - 40 * 72 / 25.4) > 1: fails.append(f"{name}: drawn 40 mm tall, printed {areas[0].height * 25.4 / 72:.1f} mm")
                        if not any("Accept" in p.get_text() for p in d): fails.append(f"{name}: its label is lost")
        # what the standard refuses is named, in a drawing as anywhere else
        n += 1
        for r in doc(os.path.join(tmp, "s"), "svg off the palette", "report", "a4", FIG, svg("", None, fill="#2E7D32")):
            if not any(s.startswith("C2") and "#2E7D32" in s for s in r["stops"]): fails.append(f"svg off the palette: not named: {r['stops']}")
    print("\n".join(fails) if fails else f"ok: {n} documents, each set as the validator promised")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
