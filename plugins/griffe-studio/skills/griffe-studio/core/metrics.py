"""Bluewaves — Griffe Studio · text widths from the brand's font files, kerned as the page sets them.

One measure for every place that has to know how wide a run of text will print before it prints: the line breaker
(core/balance.py), the drawn charts and diagrams (core/charts.py, core/diagrams.py) and the build's fit tests. Each
width is the sum of the glyph advances plus the font's own pair kerning (the GPOS "kern" feature, read with
fontTools), which is what the layout engine applies; an unkerned sum runs a point or two long on a display line, so a
break chosen on it can disagree with the page.
"""
from fontTools.ttLib import TTFont
import signs


def cap_height(f):
    """a font's cap height in ems, measured: the top of its H. A font's own table (OS/2 sCapHeight) is not evidence:
    two of the first five families set with Griffe declare a height their capitals do not have, by up to 7% of the
    size, and a line placed by the declared height starts its ink that far off its line"""
    upm = f["head"].unitsPerEm; g = (f.getBestCmap() or {}).get(ord("H"))
    if g:
        from fontTools.pens.boundsPen import BoundsPen
        pen = BoundsPen(f.getGlyphSet()); f.getGlyphSet()[g].draw(pen)
        if pen.bounds: return pen.bounds[3] / upm
    return (getattr(f["OS/2"], "sCapHeight", 0) if "OS/2" in f else 0 or 0.7 * upm) / upm


class Font:
    """one font file: advances, cmap and pair kerning, measured in points at a given size"""

    def __init__(self, path):
        f = TTFont(path)
        self.path, self.upm = path, f["head"].unitsPerEm
        self.cmap, self.hmtx = f.getBestCmap(), f["hmtx"]
        os2 = f["OS/2"] if "OS/2" in f else None
        self.cap = cap_height(f)   # cap height, in ems: where the ink of a line of text starts
        self._pairs, self._kern = self._pair_tables(f), {}

    @staticmethod
    def _pair_tables(f):
        """the pair-positioning subtables the kern feature points to, in lookup order"""
        if "GPOS" not in f: return []
        g = f["GPOS"].table
        if not g.FeatureList or not g.LookupList: return []
        idx = sorted({i for fr in g.FeatureList.FeatureRecord if fr.FeatureTag == "kern" for i in fr.Feature.LookupListIndex})
        out = []
        for i in idx:
            lk = g.LookupList.Lookup[i]
            subs = [st.ExtSubTable if lk.LookupType == 9 else st for st in lk.SubTable]
            subs = [st for st in subs if lk.LookupType == 2 or getattr(st, "ExtensionLookupType", None) == 2 or type(st).__name__ == "PairPos"]
            if subs: out.append([(st, {gl: k for k, gl in enumerate(st.Coverage.glyphs)}) for st in subs])
        return out

    def _pair(self, a, b):
        """the kerning between two glyph names, in font units: every kern lookup adds; in each, the first subtable
        that covers the pair decides"""
        key = (a, b)
        if key in self._kern: return self._kern[key]
        total = 0
        for subs in self._pairs:
            for st, cov in subs:
                if a not in cov: continue
                if st.Format == 1:
                    rec = next((r for r in st.PairSet[cov[a]].PairValueRecord if r.SecondGlyph == b), None)
                    if rec is None: continue
                    total += (getattr(rec.Value1, "XAdvance", 0) or 0) if rec.Value1 else 0
                    break
                if st.Format == 2:
                    c1 = st.ClassDef1.classDefs.get(a, 0); c2 = st.ClassDef2.classDefs.get(b, 0)
                    v = st.Class1Record[c1].Class2Record[c2].Value1
                    total += (getattr(v, "XAdvance", 0) or 0) if v else 0
                    break
        self._kern[key] = total
        return total

    def glyph(self, ch):
        return self.cmap.get(ord(ch), self.cmap.get(32))

    def width(self, s, size, tracking=0.0):
        """the advance of a run at `size` points, kerned, plus `tracking` points after every character"""
        if not s: return 0.0
        names = [self.glyph(c) for c in s]
        units = sum(signs.WIDE[c] * self.upm if ord(c) not in self.cmap and c in signs.WIDE else self.hmtx[g][0] for c, g in zip(s, names))   # (a sign Griffe draws has its own width)
        if self._pairs: units += sum(self._pair(a, b) for a, b in zip(names, names[1:]))
        return units * size / self.upm + tracking * len(s)


_open = {}
def font(path):
    """the Font for a file, opened once"""
    if path not in _open: _open[path] = Font(path)
    return _open[path]
