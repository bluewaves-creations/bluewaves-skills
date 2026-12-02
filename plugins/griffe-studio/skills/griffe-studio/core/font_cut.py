"""Bluewaves — Griffe Studio · one static cut of a variable font, for a brand's fonts/ folder.

    uv run --frozen python core/font_cut.py Source[opsz,wght].ttf out/Family-Style.ttf --family "Family Name" [--style Light] opsz=16 wght=450
    uv run --frozen python core/font_cut.py … --kern-like W=V:0.75,w=v:0.8      # fill a letter's missing kerning from a letter of its shape

The build sets a page from static font files: one file a cut, each named in brand.yaml. A typeface published as one
variable file is cut here at the axis values the brand uses (every axis is pinned: name each, or it takes its
default). The cut is given its own names, so two optical sizes of one typeface are two families the page can ask for
by name ("Bodoni Moda Display", "Bodoni Moda Subhead").

--kern-like mends a gap some typefaces ship with: a letter kerned against almost nothing (Bodoni Moda's W, against A
alone) while the letter of its shape (V) is kerned in full. Where the first has no value against a class of
letters and the second has one, the first takes the second's, scaled; values the typeface gives are never changed.

Only for fonts whose licence allows a modified version under another name (the SIL Open Font License does, unless the
name is reserved: read the font's OFL.txt). A font that may not be modified is used as its foundry's own static files.
"""
import os, sys
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

PLAIN = ("Regular", "Italic", "Bold", "Bold Italic")


def kern_like(f, pairs):
    """pairs: [(letter, model, scale)]. In every class-based pair table that holds both, the letter's empty cells take
    the model's values, scaled: as the first glyph of a pair, and as the second. Returns how many cells were filled"""
    from fontTools.ttLib.tables.otBase import ValueRecord
    cmap = f.getBestCmap(); filled = 0
    for lk in f["GPOS"].table.LookupList.Lookup if "GPOS" in f else []:
        for st in lk.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if type(st).__name__ != "PairPos" or st.Format != 2: continue
            c1, c2 = st.ClassDef1.classDefs, st.ClassDef2.classDefs
            for letter, model, k in pairs:
                a, b = cmap.get(ord(letter)), cmap.get(ord(model))
                def adv(rec): return (getattr(rec.Value1, "XAdvance", 0) or 0) if rec.Value1 else 0
                def put(rec, v):
                    if rec.Value1 is None: rec.Value1 = ValueRecord()
                    rec.Value1.XAdvance = v
                if c1.get(a) and c1.get(b):   # as the first glyph: its row
                    for mine, theirs in zip(st.Class1Record[c1[a]].Class2Record, st.Class1Record[c1[b]].Class2Record):
                        if not adv(mine) and adv(theirs): put(mine, round(k * adv(theirs))); filled += 1
                if c2.get(a) and c2.get(b):   # as the second glyph: its column
                    for row in st.Class1Record:
                        mine, theirs = row.Class2Record[c2[a]], row.Class2Record[c2[b]]
                        if not adv(mine) and adv(theirs): put(mine, round(k * adv(theirs))); filled += 1
    return filled


def cut(src, dst, family, style="Regular", kern=(), **axes):
    vf = TTFont(src)
    pins = {a.axisTag: float(axes.get(a.axisTag, a.defaultValue)) for a in vf["fvar"].axes}
    unknown = set(axes) - set(pins)
    if unknown: raise SystemExit(f"{os.path.basename(src)} has no axis {sorted(unknown)}: it has {sorted(pins)}")
    f = instancer.instantiateVariableFont(vf, pins)
    if "STAT" in f: del f["STAT"]   # (it described the axes the cut no longer has)
    italic = "Italic" in style
    weight = int(round(pins.get("wght", f["OS/2"].usWeightClass)))
    name = f["name"]
    legacy_family = family if style in PLAIN else f"{family} {style.replace(' Italic', '').replace('Italic', '').strip()}".strip()
    legacy_style = style if style in PLAIN else ("Italic" if italic else "Regular")
    ps = f"{family.replace(' ', '')}-{style.replace(' ', '')}"
    for rec in list(name.names):
        if rec.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25): name.removeNames(nameID=rec.nameID)
    for nid, text in ((1, legacy_family), (2, legacy_style), (3, f"{ps};griffe-cut"), (4, f"{family} {style}".replace(" Regular", "") if style != "Regular" else family), (6, ps), (16, family), (17, style)):
        name.setName(text, nid, 3, 1, 0x409); name.setName(text, nid, 1, 0, 0)
    os2 = f["OS/2"]; os2.usWeightClass = weight
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | (0b1 if italic else 0) | (0b1000000 if style == "Regular" else 0) | (0b100000 if style.startswith("Bold") else 0)
    f["head"].macStyle = (0b10 if italic else 0) | (0b1 if style.startswith("Bold") else 0)
    filled = kern_like(f, kern) if kern else 0
    if kern and not filled: raise SystemExit(f"--kern-like filled nothing: {os.path.basename(src)} holds no class-based pair table with these letters")
    os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True); f.save(dst)
    return dict(pins, **({"kerning cells filled": filled} if kern else {}))


if __name__ == "__main__":
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)
    a = sys.argv[1:]
    if len(a) < 2 or "--family" not in a: raise SystemExit(__doc__)
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    like = [(p.split("=")[0], p.split("=")[1].split(":")[0], float(p.split(":")[1]) if ":" in p else 1.0) for p in opt("--kern-like", "").split(",") if p]
    axes = {x.split("=")[0]: float(x.split("=")[1]) for x in a[2:] if "=" in x and not x.startswith("--") and x != opt("--kern-like", "")}
    pins = cut(a[0], a[1], opt("--family", None), opt("--style", "Regular"), kern=like, **axes)
    print(f"{a[1]}: {opt('--family', None)} {opt('--style', 'Regular')}  " + " ".join(f"{k}={v:g}" for k, v in pins.items()))
