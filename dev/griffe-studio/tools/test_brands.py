"""Bluewaves — Griffe Studio · a brand of one's own: found outside Griffe, and obeyed.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_brands.py

Makes a brand in a temporary folder (the neutral faces, another accent, a logo, no photographs, no dark pages, no
accent pages, the headline's point in the accent) and a document beside it, both outside Griffe, and asks:

- is the brand found by name through GRIFFE_BRANDS, and does the document build clean, in every format;
- is it found as well when the folder named is the brand's own, a skill that holds it under assets/, or a folder of
  such skills; and when it is not found, does the validator say how to name its folder;
- does the validator refuse a photograph in a brand that sets none, and say so;
- does a section open on paper, and a thesis stand on paper;
- is the headline's final point, and nothing else of it, in the accent;
- is the logo on the cover and the back page;
- does a brand with a font file missing say which, before anything is built.
"""
import os, re, shutil, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))

LOGO = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 30"><rect width="30" height="30" fill="#1F5A4A"/><rect x="40" y="11" width="80" height="8" fill="#1F5A4A"/></svg>'
DOC = """---
griffe: 1
template: report
brand: own
formats: [a4, pocket]
lang: en
title: A brand of one's own.
date: 2026-11-20
---

```griffe cover
variant: type
```

```griffe summary
title: What this document checks
items:
  - The brand is found outside Griffe and obeyed on every page.
  - A section opens on paper, and so does a thesis.
```

```griffe divider
variant: solid
title: The first section
```

```griffe statement
variant: thesis
text: A brand changes the voice, not the structure.
```

```griffe back
closing: Thank you.
contact: [Own brand, own.example]
```
"""


def main():
    tmp = tempfile.mkdtemp(prefix="griffe-brand-"); fails = []
    try:
        b = os.path.join(tmp, "brands", "own"); shutil.copytree(os.path.join(SKILL, "brands", "neutral"), b)
        y = open(os.path.join(b, "brand.yaml"), encoding="utf-8").read()
        y = re.sub(r"(?m)^logo:.*$", "logo: {file: logos/own.svg, width: 40, pocket: {file: logos/own.svg, width: 24}}", y)
        y = re.sub(r"(?s)capabilities:.*", "capabilities: {photography: false, graphite_pages: false, accent_fill: false}\ngestures: {headline_point: true}\n", y)
        open(os.path.join(b, "brand.yaml"), "w", encoding="utf-8").write(y)
        c = open(os.path.join(b, "brand.css"), encoding="utf-8").read()
        c = c.replace("#F9423A", "#1F5A4A").replace("#C8322B", "#1F5A4A").replace("#FF5A4E", "#7FB5A6")
        open(os.path.join(b, "brand.css"), "w", encoding="utf-8").write(c)
        os.makedirs(os.path.join(b, "logos")); open(os.path.join(b, "logos", "own.svg"), "w").write(LOGO)
        d = os.path.join(tmp, "work", "doc"); os.makedirs(os.path.join(d, "assets"))
        open(os.path.join(d, "document.md"), "w", encoding="utf-8").write(DOC)
        os.environ["GRIFFE_BRANDS"] = os.path.join(tmp, "brands")
        import brand as brands, build, document, test_brand, pymupdf

        fails += test_brand.check("own")
        if any("brand" in i.msg for i in document.check(os.path.join(d, "document.md"))): fails.append("the validator does not find the brand")
        res = build.build(os.path.join(d, "document.md"), quiet=True, check=False)   # (a few pages side by side, against a report's order)
        for r in res:
            if r["stops"] or r["notes"]: fails.append(f"{r['fmt']}: the document does not build clean: {r['stops'] + r['notes']}")
            doc = pymupdf.open(r["pdf"]); paper = (0xF0 / 255, 0xEE / 255, 0xE9 / 255); accent = 0x1F5A4A
            for pno, page in enumerate(doc, 1):   # no page stands on another ground than paper
                for dr in page.get_drawings():
                    if dr["rect"].width > page.rect.width * 0.9 and dr["rect"].height > page.rect.height * 0.9 and dr.get("fill") and max(abs(a - b) for a, b in zip(dr["fill"], paper)) > 0.02:
                        fails.append(f"{r['fmt']} page {pno}: a page is not on paper, in a brand with no dark and no accent pages")
            spans = [s for b_ in doc[0].get_text("dict")["blocks"] for l in b_.get("lines", []) for s in l["spans"] if s["size"] > 20 and s["text"].strip()]
            if not spans or spans[-1]["text"].strip() != "." or spans[-1]["color"] != accent: fails.append(f"{r['fmt']}: the headline's final point is not set apart in the accent")
            if any(s["color"] == accent for s in spans[:-1]): fails.append(f"{r['fmt']}: more of the headline than its point is in the accent")
            for pno in (0, len(doc) - 1):   # the logo's two bars, in the accent
                if sum(1 for dr in doc[pno].get_drawings() if dr.get("fill") and max(abs(a - b) for a, b in zip(dr["fill"], (0x1F / 255, 0x5A / 255, 0x4A / 255))) < 0.02) < 2:
                    fails.append(f"{r['fmt']} page {pno + 1}: the logo is missing")
        # the same brand, kept as a skill: found by its own folder, by the skill's folder, by the folder of skills
        sk = os.path.join(tmp, "skills", "own-brand", "assets"); os.makedirs(sk); shutil.copytree(b, os.path.join(sk, "own"))
        for where in (os.path.join(sk, "own"), os.path.join(tmp, "skills", "own-brand"), os.path.join(tmp, "skills"), sk):
            os.environ["GRIFFE_BRANDS"] = where
            if brands.find("own") != os.path.join(sk, "own") or "own" not in brands.names(): fails.append(f"the brand is not found when {os.path.relpath(where, tmp)} is the folder named")
        os.environ["GRIFFE_BRANDS"] = os.path.join(tmp, "nowhere")
        said = [i.text("") for i in document.check(os.path.join(d, "document.md")) if "not found" in i.msg]
        if not said or "--brands" not in said[0]: fails.append(f"a brand that is not found does not say how to name its folder: {said}")
        os.environ["GRIFFE_BRANDS"] = os.path.join(tmp, "brands")
        # a photograph, in a brand that sets none
        shutil.copy(os.path.join(SKILL, "examples", "report", "assets", "harbour.jpg"), os.path.join(d, "assets", "harbour.jpg"))
        open(os.path.join(d, "photo.md"), "w", encoding="utf-8").write(DOC.replace("variant: type", "variant: image\nimage: assets/harbour.jpg\nalt: A quiet harbour at dawn, boats moored in still water"))
        said = [i.msg for i in document.check(os.path.join(d, "photo.md"))]
        if not any("sets no photographs" in m for m in said): fails.append(f"a photograph in a brand that sets none is not refused: {said}")
        # a font file missing
        os.remove(os.path.join(b, "fonts", "InterText-Medium.ttf")); brands._cache.clear()
        try: brands.load("own"); fails.append("a brand with a font file missing loads without a word")
        except SystemExit as e:
            if "InterText-Medium.ttf" not in str(e): fails.append(f"a missing font file is not named: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n".join(fails) if fails else "ok: a brand outside Griffe is found, checked, obeyed on every page, and refused what it does not set")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
