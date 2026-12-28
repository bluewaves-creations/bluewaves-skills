"""Bluewaves — Griffe Studio · what the build says and never stops for (core/remarks.py), and the line over a title.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_remarks.py

A label that repeats its title or names a kind of page is remarked on, in the three languages; one that says something is
not. A page takes its author's label, else its section's name once, else none; its title stands at one height.
"""
import contextlib, io, os, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import build, diagrams, document, pymupdf, remarks, yaml

SILENT = [("Before the August rush", "Three sites close late"), ("What the bank will see in March", "Cash breaks its floor in March"), ("Tonight, before departure", "Two checks are open"),
          ("Every risk, and who holds it", "What could stop us"), ("The people we lose", "Turnover doubles at Harbour"), ("The case for one owner", "Decisions wait nine days"),
          ("Ce que la banque verra en mars", "La trésorerie passe sous le plancher"), ("Antes da época alta", "Três locais fecham tarde")]
SPOKEN = [("Risk overview", "What could stop us"), ("Key insights", "Costs fall"), ("Exhibit", "Costs fall"), ("Cash breaks its floor", "Cash breaks its floor in March"), ("Table 3", "Costs fall"),
          ("People", "Who decides"), ("Synthèse des risques", "Ce qui peut nous arrêter"), ("Chiffres clés", "Les coûts baissent"), ("Números-chave", "Os custos descem")]
row = lambda label, *levels, **k: dict(label=label, levels=list(levels), **k)
bar = {"type": "bar", "items": [dict(label="Harbour", value=14, highlight=True), dict(label="Depot", value=9), dict(label="Broker fees", value=4)]}
grid = {"diagram": "levels", "rows": [row("Northgate", "weak", "weak", highlight="Locks"), row("Eastgate", "good", "fair")]}
AGREE = [("Harbour closes late", bar), ("Two sites close late", bar), ("Harbour costs more than Depot", bar), ("Repair Northgate first: it is weak on two points", {**grid, "rows": [row("Northgate", "weak", "weak", highlight=["Lights", "Locks"])]}),
         ("Northgate comes first", grid), ("Depot is calm", {**bar, "items": [dict(label="Harbour", value=1), dict(label="Depot", value=2)]})]
APART = [("Depot closes late", bar, "speaks of “Depot”"), ("Repair Northgate first: it is weak on two points", grid, "counts 2 and 1 is red"), ("Eastgate comes first", grid, "speaks of “Eastgate”"), ("Northgate a deux points faibles", grid, "counts 2")]
DOC = """---
griffe: "1"
template: report
brand: neutral
lang: {lang}
title: Decisions in the open
client: Northwind
date: 2026-11-07
version: "1.0"
confidentiality: Confidential
authors: [Ana Silva]
formats: [a4, letter, pocket]
---
""" + "".join(f"\n```griffe {b}\n```\n" for b in (
    "list\ntitle: Before any section\nitems:\n  - {{ title: One, text: Yes. }}\n  - {{ title: Two, text: Yes. }}", "divider\nvariant: solid\ntitle: Where the answer sits",
    "list\ntitle: Inside a section\nitems:\n  - {{ title: One, text: Yes. }}\n  - {{ title: Two, text: Yes. }}", "list\nlabel: Before the August rush\ntitle: Under its own label\nitems:\n  - {{ title: One, text: Yes. }}\n  - {{ title: Two, text: Yes. }}",
    "list\ntitle: Where the answer sits\nitems:\n  - {{ title: One, text: Yes. }}\n  - {{ title: Two, text: Yes. }}", "actions\ntitle: What starts now\nitems:\n  - {{ action: Name one owner, owner: Ana, date: Monday }}\n  - {{ action: Write the note, owner: Leo, date: Friday }}"))
WANT = {"Before any section": "", "Inside a section": "WHERE THE ANSWER SITS", "Under its own label": "BEFORE THE AUGUST RUSH", "Where the answer sits": "", "What starts now": {"en": "NEXT STEPS", "fr": "PROCHAINES ÉTAPES", "pt-PT": "PRÓXIMOS PASSOS"}}


def pages(lang, d):
    fails = []; src = os.path.join(d, f"{lang}.md"); open(src, "w", encoding="utf-8").write(DOC.format(lang=lang))
    with contextlib.redirect_stdout(io.StringIO()): res = build.build(src, out=os.path.join(d, lang), check=False)
    for r in res:
        heights = set(); fails += [f"{lang} {r['fmt']}: {s}" for s in r["stops"]]
        for page in pymupdf.open(r["pdf"]):
            lines = [(l["bbox"][1], l["spans"][0]["origin"][1], "".join(s["text"] for s in l["spans"]).replace("\u00a0", " ").strip()) for b in page.get_text("dict")["blocks"] for l in b.get("lines", ())]
            hit = next(((y, base, t) for y, base, t in lines if t in WANT and page.get_drawings() and base < page.rect.height * 0.3), None)
            if not hit: continue
            want = WANT[hit[2]]; want = want[lang] if isinstance(want, dict) else want; over = " ".join(t for y, base, t in lines if base < hit[1] - 1); heights.add(round(hit[1]))
            if over != want: fails.append(f"{lang} {r['fmt']}, “{hit[2]}”: “{over}” stands over it, not “{want}”")
        if len(heights) != 1: fails.append(f"{lang} {r['fmt']}: the titles stand at {sorted(heights)} pt")
    return fails


SHOWN = {"en": ("2 of 12 shown. Source: Site reviews", "2 of 12 shown"), "fr": ("Ici, 2 sur 12. Source: Site reviews", "Ici, 2 sur 12"), "pt": ("Aqui, 2 de 12. Fonte: Site reviews", "Aqui, 2 de 12")}
LEFT = """
```griffe figure
variant: single
title: Harbour closes late
image: assets/bars.yaml
alt: Days to close, by site
{source}```

```griffe table
title: The sites we keep
columns: [Site, Days]
rows:
  - [Harbour, 14]
  - [Depot, 9]
of: {of}
{source}```
"""


def left_out(lang, d):
    """the line under a drawing and under a table opens with what is shown of the whole, in each language and format"""
    fails = []; os.makedirs(os.path.join(d, "assets"), exist_ok=True); bars = {"type": "bar", "unit": "days", "of": 12, "items": bar["items"][:2]}
    yaml.safe_dump(bars, open(os.path.join(d, "assets", "bars.yaml"), "w"), sort_keys=False)
    for k, source in enumerate(("source: Site reviews\n", "")):
        src = os.path.join(d, f"left-{lang}-{k}.md"); open(src, "w", encoding="utf-8").write(DOC.format(lang=lang).split("\n```griffe")[0] + LEFT.format(source=source, of=12))
        with contextlib.redirect_stdout(io.StringIO()): res = build.build(src, out=os.path.join(d, f"left-{lang}-{k}"), check=False)
        for r in res:
            said = " ".join(" ".join(p.get_text() for p in pymupdf.open(r["pdf"])).replace("\u00a0", " ").replace("\u202f", " ").split()); fails += [f"left out, {lang} {r['fmt']}: {s}" for s in r["stops"]]
            if said.count(SHOWN[lang][k]) != 2: fails.append(f"left out, {lang} {r['fmt']}: “{SHOWN[lang][k]}” stands {said.count(SHOWN[lang][k])} times, wanted under the drawing and under the table: {said[:300]}")
    ring = {"diagram": "calls", "role": "Night porter", "calls": [{"role": "Fire desk"}, {"role": "Duty manager", "calls": [{"role": "Plumber"}, {"role": "Owner", "calls": [{"role": "Insurer"}]}]}]}
    if diagrams.held(ring) != 6: fails.append(f"calls that lead to calls: {diagrams.held(ring)} counted, and 6 roles are drawn")
    if not diagrams.of(dict(ring, of=5)): fails.append("a total of 5 over 6 roles drawn: nothing said")
    low = os.path.join(d, "low.md"); open(low, "w", encoding="utf-8").write(DOC.format(lang=lang).split("\n```griffe")[0] + LEFT.format(source="", of=1))
    if not any("the table shows 2 rows" in i.msg for i in document.check(low)): fails.append("a table of 2 rows with `of: 1` passes the check")
    for wrong, spec in (("a total under what is drawn", dict(bars, of=1)), ("a total in words", dict(bars, of="many")), ("a total on a flow", {"diagram": "flow", "of": 9, "steps": [{"label": "A"}, {"label": "B"}]})):
        if not diagrams.of(spec): fails.append(f"{wrong}: nothing said")
    return fails


def run():
    fails = [f"“{a}” over “{b}”: {remarks.label(a, b)}" for a, b in SILENT if remarks.label(a, b)] + [f"“{a}” over “{b}”: nothing said" for a, b in SPOKEN if not remarks.label(a, b)]
    fails += [f"“{t}”: {remarks.red(t, s)}" for t, s in AGREE if remarks.red(t, s)] + [f"“{t}”: it says {remarks.red(t, s)}, wanted “{w}”" for t, s, w in APART if w not in str(remarks.red(t, s))]
    with tempfile.TemporaryDirectory() as d:
        for lang in ("en", "fr", "pt-PT"): fails += pages(lang, d) + left_out(lang[:2], d)
    print("\n".join(fails) if fails else f"ok: {len(SILENT) + len(SPOKEN)} labels, remarked on when they say nothing; {len(AGREE) + len(APART)} titles against their red; 9 documents, a label or none, titles at one height; 18 more say what was left out")
    return 1 if fails else 0


if __name__ == "__main__": sys.exit(run())
