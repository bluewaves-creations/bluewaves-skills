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
import build, pymupdf, remarks

SILENT = [("Before the August rush", "Three sites close late"), ("What the bank will see in March", "Cash breaks its floor in March"), ("Tonight, before departure", "Two checks are open"),
          ("Every risk, and who holds it", "What could stop us"), ("The people we lose", "Turnover doubles at Harbour"), ("The case for one owner", "Decisions wait nine days"),
          ("Ce que la banque verra en mars", "La trésorerie passe sous le plancher"), ("Antes da época alta", "Três locais fecham tarde")]
SPOKEN = [("Risk overview", "What could stop us"), ("Key insights", "Costs fall"), ("Exhibit", "Costs fall"), ("Cash breaks its floor", "Cash breaks its floor in March"), ("Table 3", "Costs fall"),
          ("People", "Who decides"), ("Synthèse des risques", "Ce qui peut nous arrêter"), ("Chiffres clés", "Les coûts baissent"), ("Números-chave", "Os custos descem")]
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


def run():
    fails = [f"“{a}” over “{b}”: {remarks.label(a, b)}" for a, b in SILENT if remarks.label(a, b)] + [f"“{a}” over “{b}”: nothing said" for a, b in SPOKEN if not remarks.label(a, b)]
    with tempfile.TemporaryDirectory() as d:
        for lang in ("en", "fr", "pt-PT"): fails += pages(lang, d)
    print("\n".join(fails) if fails else f"ok: {len(SILENT) + len(SPOKEN)} labels, remarked on when they say nothing; 9 documents, a label or none, titles at one height")
    return 1 if fails else 0


if __name__ == "__main__": sys.exit(run())
