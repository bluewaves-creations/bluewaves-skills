"""Bluewaves — Griffe Studio · the three drawings of risk: the map, the moves, the ranking (core/risk.py).

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_risk.py [--sheets DIR]

- what the check refuses: a wrong file for each rule, named with its fix;
- the drawings at their least, an ordinary, their most and their longest content, in every format, place and language:
  each one is drawn without a finding of the white space rules (tools/drawings.py), or refused with what to change;
- the drawings on the pages of every template that takes a figure, built and audited; the charcoal a map alone may use.

`--sheets DIR` also writes the built pages as PNG, in colour and in grey, for the jury (docs/design-standard.md).
GRIFFE_BRANDS and GRIFFE_BRAND run it all in another brand.
"""
import copy, os, re, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drawings
import pymupdf, yaml
import brand as brands, build, diagrams, document, scale

BRAND = os.environ.get("GRIFFE_BRAND", "neutral")
AREAS = ["Decide", "Act", "Watch", "Accept"]
MAP = {"diagram": "terrain", "x": ["Rare", "Possible", "Likely", "Frequent"], "y": ["Minor", "Moderate", "Major", "Critical"], "areas": AREAS,
       "cells": [["4 Watch", "8 Act", "12 Decide", "16 Decide"], ["3 Watch", "6 Watch", "9 Act", "12 Decide"], ["2 Accept", "4 Watch", "6 Watch", "8 Act"], ["1 Accept", "2 Accept", "3 Watch", "4 Watch"]]}
def at(label, x, y, **k): return dict(label=label, x=MAP["x"][x], y=MAP["y"][y], **k)
def move(label, before, now, target=None, **k): return {q: v for q, v in dict(label=label, before=before, now=now, target=target, **k).items() if v is not None}
def rank(label, score, area, **k): return dict(label=label, score=score, area=area, **k)

TEN = [at("Sole source", 3, 3, highlight=True), at("Cyber", 2, 3), at("Late audits", 3, 2), at("Price drift", 2, 2), at("Port strike", 1, 3),
       at("Turnover", 3, 1), at("Safety", 1, 2), at("Flood", 0, 3), at("Data entry", 1, 1), at("Paperwork", 2, 0)]
# names as a board says them, five and six words, three to a cell
FULL = [at("Night works close our main routes", 3, 2, highlight=True), at("New carriages arrive late", 3, 2), at("Too few conductors at night", 3, 2), at("Carriages past forty years", 2, 3),
        at("The price of power doubles", 2, 3), at("Our night slots go to freight", 2, 2), at("The depot lease ends", 2, 2), at("The state ends its subsidy", 1, 3), at("Fire in a sleeping car", 1, 3), at("Assault in a shared cabin", 1, 3)]
MOVES = [move("Sole source", 9, 16, 6, highlight=True), move("Cyber", 12, 12, 6), move("Late audits", 16, 12, 6), move("Price drift", 12, 9, 4),
         move("Port strike", 8, 8, 6), move("Data entry", None, 4, 2), move("Contracts", 6, 3, 3)]
RANKS = [rank("Sole source", 16, "Decide", change=7, owner="Buying", control="weak", highlight=True), rank("Cyber", 12, "Decide", owner="Systems", control="partial"),
         rank("Late audits", 12, "Decide", change=-4, owner="Quality"), rank("Price drift", 9, "Act", change=0, owner="Finance"), rank("Port strike", 8, "Act", owner="Logistics"),
         rank("Turnover", 8, "Act", owner="People"), rank("Safety", 6, "Watch", owner="Sites"), rank("Permits", 6, "Watch", owner="Legal"),
         rank("Data entry", 4, "Watch", change="new", owner="Systems"), rank("Contracts", 3, "Watch", change=-3, owner="Legal")]
DRIFT, LEDGER = {"diagram": "drift", "scale": [1, 16], "act": 8}, {"diagram": "ledger", "areas": AREAS[:3]}

SPECS = {   # name: (spec, the formats that must draw it on a page of its own)
    "terrain, one risk": (dict(MAP, risks=TEN[:1]), "a4 letter pocket s169"),
    "terrain, ten": (dict(MAP, risks=TEN), "a4 letter pocket s169"),
    "terrain, twelve": (dict(MAP, risks=TEN + [at("Contracts", 0, 2), at("Permits", 2, 1)]), "a4 letter pocket"),
    "terrain, two in a cell": (dict(MAP, risks=TEN + [at("Recall", 3, 3), at("Fraud", 3, 3)]), "a4 letter pocket"),
    "terrain, no accent": (dict(MAP, risks=[{k: v for k, v in r.items() if k != "highlight"} for r in TEN]), "a4 letter pocket s169"),
    "terrain, long names": (dict(MAP, risks=[at("Dependence on one supplier", 3, 3, highlight=True), at("Loss of customer data", 2, 3), at("Price of raw materials", 2, 2)]), "a4 letter pocket s169"),
    "terrain, ten in full": (dict(MAP, risks=FULL), "a4 letter pocket s169"),
    "terrain, ten in one cell": (dict(MAP, risks=[dict(r, x="Frequent", y="Critical") for r in FULL]), "a4 letter pocket s169"),
    "terrain, axes renamed": (dict(MAP, axes={"x": "Frequency", "y": "Harm"}, risks=TEN), "a4 letter pocket s169"),
    "terrain, areas apart": (dict(MAP, cells=[["9 Act", "8 Act", "12 Decide", "16 Decide"], ["3 Watch", "8 Act", "9 Act", "12 Decide"], ["2 Accept", "4 Watch", "6 Watch", "8 Act"], ["1 Accept", "2 Accept", "8 Act", "4 Watch"]], risks=TEN), "a4 letter pocket s169"),
    "drift, two risks": (dict(DRIFT, risks=MOVES[:2]), "a4 letter pocket s169"),
    "drift, seven": (dict(DRIFT, risks=MOVES), "a4 letter pocket s169"),
    "drift, twelve": (dict(DRIFT, risks=MOVES + [move("Safety", 9, 6, 4), move("Permits", 4, 6, 3), move("Turnover", 6, 8, 4), move("Flood", 4, 4, 4), move("Fraud", None, 3)]), "a4 letter pocket"),
    "drift, no act, no target": ({"diagram": "drift", "scale": [1, 16], "risks": [{k: v for k, v in r.items() if k != "target"} for r in MOVES]}, "a4 letter pocket s169"),
    "drift, years": (dict(DRIFT, names={"before": 2025, "now": 2026}, label="Points", risks=MOVES), "a4 letter pocket s169"),
    "drift, short moves": (dict(DRIFT, risks=[move("Cyber", 11, 12, 10), move("Permits", 7, 8, 6), move("Flood", 5, 4, 3)]), "a4 letter s169"),
    "drift, long names": (dict(DRIFT, risks=[dict(r, label=f"{r['label']} at suppliers") for r in MOVES]), "a4 letter s169"),
    "ledger, two areas": (dict(LEDGER, areas=AREAS[:2], risks=RANKS[:4]), "a4 letter pocket s169"),
    "ledger, ten": (dict(LEDGER, risks=RANKS, total={"Watch": 6}), "a4 letter s169"),
    "ledger, six": (dict(LEDGER, risks=[r for a in AREAS[:3] for r in [q for q in RANKS if q["area"] == a][:2]], total={"Watch": 6}), "a4 letter pocket s169"),
    "ledger, twelve": (dict(LEDGER, areas=AREAS, risks=RANKS + [rank("Archive", 2, "Accept", owner="Systems"), rank("Fleet", 2, "Accept", owner="Sites")]), "a4 letter"),
    "ledger, one not assessed": (dict(LEDGER, risks=[dict(r, control=r.get("control", "good")) if r["label"] != "Port strike" else r for r in RANKS]), "a4 letter s169"),
    "ledger, bare": (dict(LEDGER, risks=[{k: v for k, v in r.items() if k in ("label", "score", "area")} for r in RANKS]), "a4 letter pocket s169"),
    "ledger, long names": (dict(LEDGER, risks=[dict(r, label=f"{r['label']} at suppliers") for r in RANKS]), "a4 letter"),
}


def wrong():
    """(what is wrong, the spec, what the check must say)"""
    def of(spec, **k): return dict(copy.deepcopy(spec), **k)
    t, d, l = dict(MAP, risks=TEN), dict(DRIFT, risks=MOVES), dict(LEDGER, risks=RANKS)
    yield "thirteen on a map", of(t, risks=TEN + [at(f"Risk {n}", 0, 0) for n in "ABC"]), "a map holds twelve risks: keep those the reader must decide on"
    yield "no risks", of(t, risks=[]), "no risks"
    yield "no label", of(t, risks=[{"x": "Rare", "y": "Minor"}]), "needs a label"
    yield "axes of a third kind", of(t, axes={"z": "Speed"}), "`axes` names the map's two axes"
    yield "two accents", of(t, risks=[at("A", 0, 0, highlight=True), at("B", 1, 1, highlight=True)]), "more than one highlighted"
    yield "three levels", of(t, x=["Rare", "Possible", "Likely"]), "`x` needs 4 different names"
    yield "a level twice", of(t, y=["Minor", "Minor", "Major", "Critical"]), "`y` needs 4 different names"
    yield "three rows", of(t, cells=MAP["cells"][:3]), "4 rows of 4"
    yield "a cell without its area", of(t, cells=[["4", "8 Act", "12 Decide", "16 Decide"]] + MAP["cells"][1:]), "row 1, cell 1"
    yield "a high score in a calm area", of(t, cells=[["4 Watch", "8 Act", "12 Watch", "16 Decide"]] + MAP["cells"][1:]), "the higher score the more urgent area"
    yield "a place off the map", of(t, risks=[dict(TEN[0], x="Often")]), "not a level of the map"
    yield "a score its cell denies", of(t, risks=[dict(TEN[0], score=12)]), "its cell says 16"
    yield "an area its cell denies", of(t, risks=[dict(TEN[0], area="Watch")]), "its cell says Decide"
    yield "one move", of(d, risks=MOVES[:1]), "say its move in a sentence"
    yield "a mark that does not exist", of(d, names={"then": "2025"}), "`names` renames"
    yield "no scale", of(d, scale=None), "`scale` needs"
    yield "a score off the scale", of(d, risks=[move("A", 1, 20), MOVES[1]]), "`now` needs a score from 1 to 16"
    yield "a target off the scale", of(d, risks=[move("A", 1, 2, 0), MOVES[1]]), "off the scale"
    yield "an action off the scale", of(d, act=20), "off the scale"
    yield "nothing moved", of(d, risks=[move("A", 3, 3), MOVES[1]]), "no risk moved"
    yield "no score", of(l, risks=[{"label": "A", "area": "Act"}]), "no score"
    yield "an unknown area", of(l, risks=[rank("A", 3, "Later")]), "not one of the areas"
    yield "an empty area", of(l, risks=RANKS[:4]), "holds no risk"
    yield "a rank that contradicts its area", of(l, risks=RANKS[:-1] + [rank("Contracts", 14, "Watch")]), "the higher score the more urgent area"
    yield "a change in words", of(l, risks=[dict(RANKS[0], change="more")] + RANKS[1:]), "not a number of points"
    yield "an unknown control", of(l, risks=[dict(RANKS[0], control="none")] + RANKS[1:]), "use weak, partial, good or proven"
    yield "fewer in all than shown", of(l, total={"Watch": 2}), "how many risks it holds in all"


def contract(fails):
    """a brand whose ink cannot be read on the map's charcoal is refused by the brand contract, the pair named"""
    b = brands.load(BRAND); kept = dict(b.tokens)
    try:
        b.tokens["fg"] = "#6A6A6E"; said = [x for x in brands.contract(BRAND) if "map's charcoal" in x]
    finally: b.tokens.clear(); b.tokens.update(kept)
    if len(said) != 2 or "#6A6A6E on" not in said[0]: fails.append(f"an ink too pale for a map: the brand contract says {said or 'nothing'}")
    if any("map's charcoal" in x for x in brands.contract(BRAND)): fails.append(f"{BRAND} cannot print a map")


def check(fails):
    n = 0
    for name, spec, want in wrong():
        n += 1; said = diagrams.validate(spec)
        if not any(want in s for s in said): fails.append(f"{name}: the check says {said or 'nothing'}, wanted “{want}”")
        if any(" → " not in s for s in said): fails.append(f"{name}: a message without its fix: {said}")
    for name, (spec, _) in SPECS.items():
        said = diagrams.validate(spec)
        if said: fails.append(f"{name}: the check refuses it: {said[0]}")
    return n


def draw(name, spec, must):
    fails = []; n = refused = 0
    for fmt in scale.FORMATS:
        places = [("full", scale.room(fmt)), ("full", scale.room(fmt, True)), ("half" if fmt == "s169" else "full", scale.room(fmt, True, True)), ("column", None), ("exhibit", None)]
        for i, (slot, room) in enumerate(places):
            for lang in ("en", "fr", "pt"):
                n += 1; where = f"{name}, {fmt} {slot} {('', 'over a source', 'in a pair', '', '')[i]} {lang}"
                try: svg = diagrams.render(spec, BRAND, fmt, slot, room=room, lang=lang)
                except diagrams.Refused as e:
                    refused += 1
                    if " → " not in str(e): fails.append(f"{where}: refused without a fix: {e}")
                    if i == 0 and fmt in must.split(): fails.append(f"{where}: refused, and it must be drawn: {e}")
                    continue
                for cid, what in drawings.findings(svg, BRAND, fmt == "s169"): fails.append(f"{where}: {cid} {what}")
                for t in build.charts.frame_issues(svg, BRAND): fails.append(f"{where}: outside the drawing: {t}")
    return n, refused, fails


FRONT = "---\ngriffe: 1\ntemplate: {t}\nbrand: {b}\nformats: [{f}]\nlang: en\ntitle: One supplier is our heaviest risk\nclient: Northwind\ndate: 2026-11-20\n---\n\n"
TITLES = {"terrain": "One supplier is our heaviest risk", "drift": "Three risks fell this year and one rose", "ledger": "Three risks need a decision"}
ALT = {"terrain": "Map of ten risks by likelihood and impact", "drift": "Seven risks, last year, today and target", "ledger": "Ten risks ranked in three areas"}
PARA = "We looked at every risk with the people who own it, and kept the ten that call for a decision this year. One supplier stands alone at the top of the map.\n\n"
OPEN = {"report": "", "proposition": "", "editorial": "", "deck": "", "brief": "```griffe first\nvariant: brief\nlead: Decide on a second supplier.\n```\n\n", "handout": "```griffe first\nvariant: handout\nsession: Workshop 1\n```\n\n"}


def figure(kind, source=False):
    return f"```griffe figure\nvariant: single\ntitle: {TITLES[kind]}\nimage: assets/{kind}.yaml\nalt: {ALT[kind]}\n" + ("source: Risk register, 2026\n" if source else "") + "```\n\n"


def pages(fails, sheets=None):
    n = 0
    with tempfile.TemporaryDirectory() as tmp:
        def doc(name, template, formats, body):
            nonlocal n
            n += 1; d = os.path.join(tmp, re.sub(r"\W+", "-", name)); os.makedirs(os.path.join(d, "assets"))
            for kind, spec in (("terrain", "terrain, ten"), ("drift", "drift, seven"), ("ledger", "ledger, ten")):
                yaml.safe_dump(SPECS[spec][0], open(os.path.join(d, "assets", f"{kind}.yaml"), "w", encoding="utf-8"), sort_keys=False)
            path = os.path.join(d, "document.md"); open(path, "w", encoding="utf-8").write(FRONT.format(t=template, f=formats, b=BRAND) + body)
            for i in document.check(path):   # (a page or two, against the template's order: only what is said of the drawings counts)
                if "image" in i.msg or ".yaml" in i.msg: fails.append(f"{name}: the check refuses it: {i.msg}")
            try: built = build.build(path, quiet=True, check=False)
            except SystemExit as e: fails.append(f"{name}: the build refuses it: {e}"); return d
            for r in built:
                for s in r["stops"]: fails.append(f"{name}, {r['fmt']}: {s}")
                if sheets:
                    pdf = pymupdf.open(r["pdf"])
                    for k, p in enumerate(pdf, 1):
                        for grey, cs in (("", pymupdf.csRGB), ("-grey", pymupdf.csGRAY)):
                            p.get_pixmap(dpi=144, colorspace=cs).save(os.path.join(sheets, f"{re.sub(r'[^a-z0-9]+', '-', name)}-{r['fmt']}-{k}{grey}.png"))
            return d
        for t, head in OPEN.items():
            slide = t == "deck"; f = "s169" if slide else "a4, letter, pocket"
            if t == "brief": body = head + PARA + f'![{TITLES["terrain"]}](assets/terrain.yaml "Source: risk register, 2026")\n\n' + PARA   # a brief has no figure page
            else: body = head + "".join(figure(k, source=not slide and i % 2 == 0) for i, k in enumerate(TITLES)) + ("" if slide else PARA + "".join(f"![{TITLES[k]}](assets/{k}.yaml)\n\n{PARA}" for k in TITLES))
            doc(f"a {t}", t, f, body)
        doc("a proposition on slides", "proposition", "s169", "".join(figure(k) for k in TITLES))
        # what a slide cannot hold is said by the check, on the drawing's own line, before any build
        d = os.path.join(tmp, "a-deck"); path = os.path.join(d, "document.md"); n += 1
        open(path, "w", encoding="utf-8").write(FRONT.format(t="deck", f="s169", b=BRAND) + figure("terrain", source=True))
        said = [i for i in document.check(path) if "terrain.yaml" in i.msg]
        if len(said) != 1 or "its place holds 8" not in said[0].msg or "the line under it" not in (said[0].fix or "") or said[0].line != 15: fails.append(f"a map over a source line on a slide: {[i.dict() for i in said] or 'nothing said'}")
        # the charcoal is the map's alone: the same tone in a ready-made drawing is refused, on a page without a map
        d = doc("tones", "report", "a4", figure("terrain")); tone = brands.load(BRAND).tones()[1]; n += 1
        open(os.path.join(d, "assets", "own.svg"), "w", encoding="utf-8").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><rect width="200" height="100" fill="{tone}"/></svg>')
        path = os.path.join(d, "document.md"); open(path, "a", encoding="utf-8").write(figure("ledger").replace("ledger.yaml", "own.svg"))
        stops = [s for r in build.build(path, quiet=True, check=False) for s in r["stops"]]
        if not stops or not all(s.startswith("C2 page 2") and tone in s for s in stops): fails.append(f"a map's tone in a ready-made drawing: {stops or 'nothing said'}")
    return n


def map_reads(fails):
    """on a slide the names stand on the map, or each cell that holds a risk prints the score the list ranks it by"""
    texts = lambda spec, fmt: re.findall(r"<text[^>]*>([^<]+)</text>", diagrams.render(spec, BRAND, fmt, "full", room=scale.room(fmt)))
    said = texts(SPECS["terrain, ten"][0], "s169")
    for w in [r["label"] for r in TEN] + MAP["x"] + MAP["y"] + AREAS:
        if said.count(w) != 1: fails.append(f"ten names on a slide's map: “{w}” is said {said.count(w)} times")
    if any(t.isdigit() for t in said): fails.append(f"ten names on a slide's map: a score with no list to lead to: {said}")
    grid = {(x, y): MAP["cells"][3 - j][i].split()[0] for i, x in enumerate(MAP["x"]) for j, y in enumerate(MAP["y"])}
    for fmt in ("s169", "pocket"):
        said = texts(SPECS["terrain, ten in full"][0], fmt); want = sorted(grid[c] for c in {(r["x"], r["y"]) for r in FULL})
        if sorted(t for t in said if t.isdigit()) != sorted(want * 2): fails.append(f"ten long names, {fmt}: the scores say {sorted(t for t in said if t.isdigit())}, wanted each of {want} on the map and in the list")
        if not {"likely", "frequent"} <= {w for t in said for w in re.findall(r"[a-z]+", t)}: fails.append(f"ten long names, {fmt}: two cells of 12, and the list does not tell them apart")
    renamed = texts(SPECS["terrain, axes renamed"][0], "s169")
    if not {"Frequency", "Harm"} <= set(renamed): fails.append("axes renamed by the author, and a slide's map does not say so")


def silence(fails):
    """what a ledger says of its controls: nothing when no risk names one, nor of a good one among the assessed"""
    said = lambda name: re.findall(r">([^<]*(?:control|assessed)[^<]*)<", diagrams.render(SPECS[name][0], BRAND, "a4", "full", room=scale.room("a4")))
    for name, want in (("ledger, bare", []), ("ledger, one not assessed", ["not assessed", "weak control"]), ("ledger, ten", ["Other controls not assessed", "partial control", "weak control"])):
        if sorted(said(name)) != want: fails.append(f"{name}: of its controls the page says {sorted(said(name))}, wanted {want}")


def main():
    fails = []; a = sys.argv[1:]; sheets = a[a.index("--sheets") + 1] if "--sheets" in a else None
    if sheets: os.makedirs(sheets, exist_ok=True)
    wrongs = check(fails); contract(fails); silence(fails); map_reads(fails)
    with ProcessPoolExecutor(4) as pool:   # the drawings beside the pages, so the whole takes seconds
        parts = pool.map(draw, SPECS, *zip(*SPECS.values())); docs = pages(fails, sheets); parts = list(parts)
    drawn, refused = (sum(p[k] for p in parts) for k in (0, 1)); fails += [f for p in parts for f in p[2]]
    print("\n".join(fails) if fails else f"ok: {wrongs} wrong files named, {drawn} places ({refused} refused with what to change, the others drawn without a finding), {docs} documents built")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
