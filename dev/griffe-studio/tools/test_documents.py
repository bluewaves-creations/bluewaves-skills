"""Bluewaves — Griffe Studio · what the validator accepts, the build sets.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_documents.py

Small documents, each around one thing an author may write that no example shows: a table of text columns in running
text, a photograph there, and a ready-made SVG in every place a drawing may stand. The validator must pass each, and the build must set
it without a stop; an SVG that breaks the design standard must stop the build by name, never crash it.
"""
import os, re, shutil, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import pymupdf, yaml
from PIL import Image
import build, document

FRONT = "---\ngriffe: 1\ntemplate: {t}\nbrand: neutral\nformats: [{f}]\nlang: en\ntitle: One owner for each decision\nclient: Northwind\ndate: 2026-11-20\n---\n\n"
# more long words than a phone's page holds side by side: the validator refuses it there, and names it
WIDE = ("| Contractual responsibilities and subcontracting arrangements | Owner | Level | Due |\n|---|---|---|---|\n"
        "| Telecommunications-infrastructure-dependencies across all subsidiaries | Procurement leadership | High | June |\n\n")
# a character the neutral brand's display voice lacks and its text voice holds, and one no voice of it holds; and the five Griffe draws
SIGN, NONE = "↗", "\u2603"
DRAWN = "✓ ✗ ● → ↔"
WIDE_RECORDS = WIDE + "Layout: records\n\nSource: contract register, 2026\n\n"
PARA = ("A decision with two owners waits for both of them. Across eighteen months of the log, a shared decision took nine days "
        "to close, and a decision with a single owner took four.\n\n")
TABLES = {
    "three text columns": "| Control | Rule | Evidence |\n|---|---|---|\n"
        "| Review of supplier changes | Buyer and quality lead both agree first | Dated record kept with the contract |\n"
        "| Monthly check of open actions | Actions late by ten days are listed | The list and the replies |\n\n",
    "text and figures": "| Site | What changed in the meeting | Median days to close |\n|---|---|---|\n"
        "| Harbour | The owner is named in the invitation | 4 |\n| Field | The note is read before anyone speaks | 9 |\n\n",
    # (R-2026-12-23-1) a word longer than an equal share of the page: its column takes the width, the others share the rest
    "a long word in the first column": "| Kind of supplier | Owner | Level |\n|---|---|---|\n"
        "| Subcontractors across all sites | Buyer | High |\n| Tax and duty | Finance | Low |\n\n",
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


def examples():
    """(page, block, format) for every worked example, on paper and on a slide where the page has both"""
    shown = yaml.safe_load(open(os.path.join(SKILL, "core", "examples.yaml"), encoding="utf-8"))
    for page, bodies in shown.items():
        for body in bodies:
            for letter, fmt in (("P", "a4"), ("L", "s169")):
                if letter in document.PAGES[page]["formats"]: yield page, body, fmt


def signs(tmp, fails):
    """a character the brand lacks, planted in every printed field of every worked example: the validator names it
    where, and only where, the build would stop on it (T4)"""
    skip = document.UNPRINTED | {"date", "valid_until", "text_role"}
    def plant(v, key, sign):
        """each copy of a value with the sign added to one string"""
        if isinstance(v, dict):
            for k, x in v.items():
                if k in skip and not isinstance(x, dict): continue
                for y in plant(x, k, sign): yield dict(v, **{k: y})
        elif isinstance(v, list):
            for i, x in enumerate(v[:1]):
                for y in plant(x, key, sign): yield [y] + v[1:]
        elif isinstance(v, str): yield f"{v} {sign}"
    shutil.copytree(os.path.join(WORKSHOP, "tests", "library", "assets"), os.path.join(tmp, "n", "assets"), dirs_exist_ok=True)
    here = os.path.join(tmp, "n", "assets")   # the names the worked examples use
    for name, stands in {"portrait.jpg": "lea.jpg", "chart.yaml": "closing-time.yaml", "diagram.yaml": "flow.yaml"}.items(): shutil.copy(os.path.join(here, stands), os.path.join(here, name))
    open(os.path.join(here, "chart.svg"), "w", encoding="utf-8").write(svg("", None))
    seen = 0
    for page, body, fmt in examples():
        data = yaml.load(body, Loader=yaml.BaseLoader) or {}
        for sign in (SIGN, NONE):
            variants = list(plant(data, "", sign))
            if not variants: continue
            for v in variants:
                path = os.path.join(tmp, "n", "document.md")
                open(path, "w", encoding="utf-8").write(FRONT.format(t="deck" if fmt == "s169" else "report", f=fmt) + f"```griffe {page}\n" + yaml.safe_dump(v, sort_keys=False, allow_unicode=True) + "```\n")
                said = any(sign in i.msg and "no such character" in i.msg for i in document.check(path)); seen += 1
                try: stops = any("T4" in s for r in build.build(path, quiet=True, check=False) for s in r["stops"])
                except Exception as e: fails.append(f"signs, {page}: {type(e).__name__}: {str(e)[:100]}"); continue
                if said != stops: fails.append(f"{sign} on {page} ({fmt}): the validator {'names' if said else 'passes'} it, the build {'stops' if stops else 'prints'} it: {v}")
    return seen


def run():
    fails, n = [], 0
    def doc(d, name, template, formats, body, drawing=None):
        os.makedirs(os.path.join(d, "assets"), exist_ok=True)
        if drawing: open(os.path.join(d, "assets", "own.svg"), "w", encoding="utf-8").write(drawing)
        path = os.path.join(d, "document.md"); open(path, "w", encoding="utf-8").write(FRONT.format(t=template, f=formats) + body)
        for i in document.check(path):   # (a page or two, against the template's order: only what is said of the pictures and the tables counts)
            if re.search(r"image|svg|table", i.msg) and "cannot come" not in i.msg: fails.append(f"{name}: the validator refuses it: {i.msg}")
        try: return build.build(path, quiet=True, check=False)
        except Exception as e: fails.append(f"{name}: the build crashes: {type(e).__name__}: {str(e)[:120]}"); return []

    with tempfile.TemporaryDirectory() as tmp:
        for name, table in TABLES.items():
            n += 1
            for r in doc(os.path.join(tmp, "t"), name, "report", "a4, letter, pocket", PARA + table + PARA):
                if r["stops"]: fails.append(f"{name}, {r['fmt']}: {r['stops'][0]}")
        n += 1
        for r in doc(os.path.join(tmp, "t"), "four columns of long words", "report", "a4, letter", PARA + WIDE):
            if r["stops"]: fails.append(f"four columns of long words, {r['fmt']}: {r['stops'][0]}")
        # a table too wide is sent to a `table` page only by a template that has one
        for family, has in (("report", True), ("brief", False)):
            n += 1; d = os.path.join(tmp, "w"); os.makedirs(d, exist_ok=True); path = os.path.join(d, "document.md")
            open(path, "w", encoding="utf-8").write(FRONT.format(t=family, f="pocket") + ("" if has else "```griffe first\nvariant: brief\nlead: Name one owner.\n```\n\n") + PARA + WIDE)
            said = [i.fix for i in document.check(path) if "run into each other" in i.msg]
            if len(said) != 1 or ("`table` page" in said[0]) != has: fails.append(f"a table too wide in a {family}: the validator says {said or 'nothing'}")
        # every template that takes running text, in the voice it reads in: the same table, and the same sign refused or printed
        OPEN = {"report": "", "proposition": "", "brief": "```griffe first\nvariant: brief\nlead: Name one owner.\n```\n\n", "editorial": "",
                "letter": "```griffe first\nvariant: letter\nto: [Maria Santos]\nsignature: { name: Tomás Reis }\n```\n\n", "handout": "```griffe first\nvariant: handout\nsession: Workshop 1\n```\n\n"}
        for family, head in OPEN.items():
            n += 1; d = os.path.join(tmp, "f")
            for r in doc(d, f"a table in a {family}", family, "a4, pocket", head + PARA + TABLES["a long word in the first column"] + PARA):
                if r["stops"]: fails.append(f"a table in a {family}, {r['fmt']}: {r['stops'][0]}")
            for r in doc(d, f"records and the drawn signs in a {family}", family, "a4, letter, pocket", head + PARA + f"The five signs {DRAWN} are text.\n\n" + WIDE_RECORDS + PARA):
                text = " ".join(" ".join(p.get_text() for p in pymupdf.open(r["pdf"])).split())
                if r["stops"]: fails.append(f"records in a {family}, {r['fmt']}: {r['stops'][0]}")
                if DRAWN not in text or "Layout:" in text or "Source: contract register" not in text or "Subcontracting" in text: fails.append(f"records in a {family}, {r['fmt']}: the page does not say what the document says")
            if any("typefaces" in i.msg or "run into" in i.msg for i in document.check(os.path.join(d, "document.md"))): fails.append(f"records in a {family}: the validator refuses them")
            for r in doc(d, f"a sign in a {family}", family, "a4", head + PARA.replace("both of them", f"both {SIGN} them")):
                said = any(SIGN in i.msg for i in document.check(os.path.join(d, "document.md")))
                if said != any("T4" in s for s in r["stops"]): fails.append(f"{SIGN} in a {family}: the validator {'names' if said else 'passes'} it, the build disagrees")
        # what is typed is what is printed: only the dashes and the ellipsis are set for the author (R-2026-12-23-1)
        n += 1
        for typed, printed in {"Article 7(2)(c)": "Article 7(2)(c)", "(r) (tm) (C) +-5": "(r) (tm) (C) +-5", "what????": "what????", "a,,b": "a,,b", "1..5": "1..5",
                               "one -- two": "one – two", "2025--2026": "2025–2026", "one---two": "one—two", "and so on...": "and so on…"}.items():
            if build.plain(typed) != printed: fails.append(f"typed {typed!r}, printed {build.plain(typed)!r}")
        signs(tmp, fails); n += 1
        # records on a page of their own, the least and the most, on paper, a phone and a slide; a thin page accepted with its reason
        cells = ["Port services", "Purchasing", "2024–2027", "Two findings", "–", "six months", "May tender", "Lisbon", "yearly", "none"]; names = ["Supplier", "Owner", "Contract", "Audit", "Second source", "Notice", "Next step", "Site", "Review", "Remark"]
        table = lambda c, r, more="": "```griffe table\ntitle: Every supplier on one page\nrecords: true\n" + more + f"columns: [{', '.join(names[:c])}]\nrows:\n" + f"  - [{', '.join(cells[:c])}]\n" * r + "source: Supplier register, 2026\n```\n\n"
        for t, f, c, r in (("report", "a4, letter, pocket", 2, 1), ("report", "a4, letter, pocket", 5, 30), ("report", "a4, letter, pocket", 5, 29), ("report", "a4, letter, pocket", 5, 31), ("report", "a4, letter, pocket", 10, 30), ("deck", "s169", 7, 2), ("deck", "s169", 4, 3), ("deck", "s169", 2, 1)):
            n += 1; d = os.path.join(tmp, "r")
            for x in doc(d, f"records, {r} of {c}", t, f, table(c, r)):
                if x["stops"]: fails.append(f"records, {r} of {c}, {x['fmt']}: {x['stops'][0]}")
                if any("Source:" in p.get_text() and "Port services" not in p.get_text() for p in pymupdf.open(x["pdf"])): fails.append(f"records, {r} of {c}, {x['fmt']}: the source stands alone on a page")
            said = [i.msg for i in document.check(os.path.join(d, "document.md")) if i.page == "table" and "cannot come" not in i.msg]
            if said: fails.append(f"records, {r} of {c}: the validator refuses them: {said[0]}")
        n += 1; long = "The owner writes the reasoning first and sends it before the meeting"   # one entry longer than a phone's page
        body = "```griffe table\ntitle: Every supplier\nrecords: true\ncolumns: [" + ", ".join(names) + "]\nrows:\n  - [Port services, " + ", ".join([long] * 9) + "]\n  - [Cold storage, " + ", ".join(["yearly"] * 9) + "]\nsource: Supplier register, 2026\n```\n\n"
        for x in doc(os.path.join(tmp, "r"), "a long entry", "report", "a4, letter, pocket", body):
            low = max(s["bbox"][3] for p in pymupdf.open(x["pdf"]) for b in p.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"] if "writes" in s["text"] or "meeting" in s["text"]); tall = pymupdf.open(x["pdf"])[0].rect.height
            if x["stops"] or low > tall - 14 / 25.4 * 72 + 3: fails.append(f"a long entry, {x['fmt']}: {x['stops'][:1]}, text down to {low:.0f} of {tall:.0f} pt")
        for most in range(3, 11):   # a deck's contents: one column to five sections, two from six
            n += 1; x = doc(os.path.join(tmp, "r"), f"a deck of {most} sections", "deck", "s169", "```griffe contents\n```\n\n" + "".join(f"```griffe divider\nvariant: solid\ntitle: Part {k}, the sites\n```\n\n" for k in range(1, most + 1)))[0]
            if x["stops"]: fails.append(f"contents of {most} sections on a slide: {x['stops'][0]}")
        import brand as brands, signs as drawn   # a drawn sign is never a hairline beside its brand's text
        n += 1; thin = drawn.FLOOR * drawn._shape(brands.load("neutral").file("text"))[0]
        if drawn.make(brands.load("neutral"), os.path.join(tmp, "signs")):
            from fontTools.ttLib import TTFont
            for name in os.listdir(os.path.join(tmp, "signs")):
                g = TTFont(os.path.join(tmp, "signs", name))["glyf"]["uni2192"]; ys = [y for _, y in g.coordinates[: g.endPtsOfContours[0] + 1]]   # the arrow's shaft
                if max(ys) - min(ys) < 1000 * thin - 2: fails.append(f"{name}: a stroke of {max(ys) - min(ys)}, under {1000 * thin:.0f}")
        for most in (16, 17, 18, 20, 34):   # contents longer than a page: never fewer than five sections on the last
            n += 1; d = os.path.join(tmp, "r"); body = "```griffe title\n```\n\n```griffe contents\n```\n\n" + "".join(f"```griffe divider\nvariant: solid\ntitle: Part {k}, the sites\n```\n\n" for k in range(1, most + 1))
            for x in doc(d, f"{most} sections", "report", "a4, letter", body):
                pdf = pymupdf.open(x["pdf"]); said = [len(re.findall(r"Part\s\d+,\sthe\ssites", p.get_text())) for p in pdf]; at = next(k for k, m in enumerate(said) if m > 1); said = said[at:len(pdf) - most]
                if x["stops"] or sum(said) != most or 0 < [k for k in said if k][-1] < 5: fails.append(f"contents of {most} sections, {x['fmt']}: {said} a page, {x['stops'][:1]}")
        for rows in range(24, 44):   # a table that ends at the foot of its page keeps its last row with its source
            n += 1; d = os.path.join(tmp, "r"); body = "```griffe table\ntitle: Every supplier on one page\ncolumns: [Supplier, Weeks]\nrows:\n" + "  - [Port services, Twenty-six weeks]\n" * rows + "source: Supplier register, 2026\n```\n\n"
            for x in doc(d, f"a table of {rows} rows", "report", "a4, pocket", body if rows % 2 else PARA + "| Supplier | Weeks |\n|---|---|\n" + "| Port services | Twenty-six weeks |\n" * rows + "\nSource: Supplier register, 2026\n\n"):
                if x["stops"]: fails.append(f"a table of {rows} rows, {x['fmt']}: {x['stops'][0]}")
                if any("Source:" in p.get_text() and "Port services" not in p.get_text() for p in pymupdf.open(x["pdf"])): fails.append(f"a table of {rows} rows, {x['fmt']}: the source stands alone on a page")
        for more, told in (("", True), ("thin: The register holds one supplier this year\n", False)):
            n += 1; x = doc(os.path.join(tmp, "r"), "a thin page", "report", "a4", table(2, 1, more))[0]
            if bool(x["thin"]) != told or bool(x["accepted"]) == told: fails.append(f"a thin page {'said' if told else 'accepted'}: thin {x['thin']}, accepted {x['accepted']}")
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
