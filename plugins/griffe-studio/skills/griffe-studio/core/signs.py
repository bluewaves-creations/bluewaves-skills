"""Bluewaves — Griffe Studio · the five signs Griffe draws when a brand's typeface lacks them: ✓ ✗ ● → ↔

They are drawn for the brand, never taken from a second typeface: the stroke is as thick as the face's own hyphen, the
height is its capitals'. A small font carries them, made at the build, so a sign stays a character of the PDF's text:
it is selected, searched and read aloud as itself. A sign the brand's own face holds is set from that face.
"""
import os

SIGNS = "✓✗●→↔"
FAMILY = "Griffe Signs"
FLOOR = 0.7   # of the text face's stroke: the hyphen of a display face of strong contrast is a hairline, and says nothing of its letters' weight
WIDE = {"✓": 0.78, "✗": 0.74, "●": 0.62, "→": 0.90, "↔": 0.98}   # each sign's advance, in ems


def _shape(path):
    """the stroke and the capitals of a face, in ems"""
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.ttLib import TTFont
    import metrics
    f = TTFont(path); glyphs = f.getGlyphSet(); pen = BoundsPen(glyphs); glyphs[f.getBestCmap()[ord("-")]].draw(pen)
    return (pen.bounds[3] - pen.bounds[1]) / f["head"].unitsPerEm, metrics.cap_height(f)


def _stroke(points, w):
    """a run of straight strokes as one outline: square ends, sharp joins"""
    side = []
    for sign in (1, -1):
        off = []
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5; nx, ny = -(y1 - y0) / d * w / 2 * sign, (x1 - x0) / d * w / 2 * sign
            off.append(((x0 + nx, y0 + ny), (x1 + nx, y1 + ny)))
        run = [off[0][0]]
        for (a, b), (c, d) in zip(off, off[1:]):   # where the two sides meet
            r = (b[0] - a[0], b[1] - a[1]); s = (d[0] - c[0], d[1] - c[1]); k = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / (r[0] * s[1] - r[1] * s[0]); run.append((a[0] + k * r[0], a[1] + k * r[1]))
        side.append(run + [off[-1][1]])
    return side[0] + side[1][::-1]


def _outlines(ch, w, cap):
    """the closed outlines of a sign, in ems on the baseline"""
    a = WIDE[ch]; m = cap / 2; h = 0.21
    if ch == "✓": return [_stroke([(0.09, 0.40 * cap), (0.29, 0.10 * cap), (a - 0.09, 0.92 * cap)], w)]
    if ch == "✗": r = 0.37 * cap; return [_stroke([(a / 2 - r, m - r), (a / 2 + r, m + r)], w), _stroke([(a / 2 - r, m + r), (a / 2 + r, m - r)], w)]
    x0, x1 = 0.09, a - 0.09; out = [_stroke([(x0 + (0.6 * w if ch == "↔" else 0), m), (x1 - 0.6 * w, m)], w), _stroke([(x1 - h, m + h), (x1 - 0.7 * w, m), (x1 - h, m - h)], w)]
    return out + ([_stroke([(x0 + h, m + h), (x0 + 0.7 * w, m), (x0 + h, m - h)], w)] if ch == "↔" else [])


def make(brand, folder):
    """writes the cuts of the brand's signs into `folder`; None when its text faces hold all five"""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    import math
    if all(brand.has(c, r, k, drawn=False) for c in SIGNS for r in brand.faces for k in ("regular", "strong", "italic")): return None
    os.makedirs(folder, exist_ok=True); U = 1000
    for role, cut, weight, style, family in (("text", "regular", 400, "Regular", FAMILY), ("text", "strong", 500, "Medium", FAMILY), ("display", "regular", 400, "Regular", FAMILY + " Display")):   # a title's signs have the title's stroke
        w, cap = _shape(brand.file(role, cut)); w = max(w, FLOOR * _shape(brand.file("text"))[0]); glyphs = {".notdef": TTGlyphPen(None).glyph(), "space": TTGlyphPen(None).glyph()}; wide = {".notdef": (500, 0), "space": (300, 0)}
        for ch in SIGNS:
            pen = TTGlyphPen(None)
            if ch == "●":
                r = 0.33 * cap * U; cx, cy, n = WIDE[ch] / 2 * U, cap / 2 * U, 8; k = r / math.cos(math.pi / n); on = lambda t, q: (round(cx + q * math.cos(t)), round(cy + q * math.sin(t)))
                pen.moveTo(on(0, r))
                for i in range(n): pen.qCurveTo(on(-(2 * i + 1) * math.pi / n, k), on(-(2 * i + 2) * math.pi / n, r))
                pen.closePath()
            else:
                for pts in _outlines(ch, w, cap):
                    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if area < 0 else pts[::-1]   # every outline turns one way: where two cross stays ink
                    pen.moveTo(tuple(round(v * U) for v in pts[0])); [pen.lineTo(tuple(round(v * U) for v in q)) for q in pts[1:]]; pen.closePath()
            name = f"uni{ord(ch):04X}"; glyphs[name] = pen.glyph(); wide[name] = (round(WIDE[ch] * U), 0)
        fb = FontBuilder(U, isTTF=True); fb.setupGlyphOrder(list(glyphs)); fb.setupCharacterMap({32: "space", **{ord(c): f"uni{ord(c):04X}" for c in SIGNS}}); fb.setupGlyf(glyphs)
        for g in fb.font["glyf"].glyphs.values(): g.recalcBounds(fb.font["glyf"])
        fb.setupHorizontalMetrics({g: (v[0], getattr(glyphs[g], "xMin", 0) or 0) for g, v in wide.items()}); fb.setupHorizontalHeader(ascent=900, descent=-250)
        fb.setupNameTable({"familyName": family, "styleName": style, "uniqueFontIdentifier": f"{family} {style}", "fullName": f"{family} {style}", "psName": f"{family.replace(' ', '')}-{style}", "version": "Version 1.000"})
        fb.setupOS2(sTypoAscender=900, sTypoDescender=-250, usWinAscent=900, usWinDescent=250, usWeightClass=weight, sCapHeight=round(cap * U)); fb.setupPost(); fb.save(os.path.join(folder, f"signs-{role}-{weight}.ttf"))
    return folder
