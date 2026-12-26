"""Bluewaves — Griffe Studio · the pen of the measured drawings (core/risk.py, core/plots.py, core/levels.py).

A drawing measures its words in the brand's own typeface and picks its layout for its place; what its place cannot hold
to the design standard is refused, with what to change.
"""
import html, math, os, sys, unicodedata
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
import scale, charts, brand as brands, words

MM = 72 / 25.4
FULL = 0.16   # the most of a drawing its text may ink (design standard W9)
WORDS = 0.28   # the same for words alone, which are read as a page's text is
CAP, FOOT = 0.72, 0.25   # ems: a capital's height, as the design standard's white space is read, and what hangs under a last line


class Refused(Exception):
    """a drawing its place cannot hold to the standard: what is wrong → what to change"""


def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
def decimals(values):
    """the most decimals any of these figures is given with"""
    return max((len(f"{v:.8f}".rstrip("0").split(".")[1]) for v in values), default=0)
def show(v): return f"{v:g}".replace("-", "−")


CANNOT = ("–", "-", "—")   # what an author writes where a thing cannot happen


def blanks(spec, cells):
    """the two kinds of blank, in every table: nothing written (nobody has looked) and “–” (it cannot happen there), which says why once"""
    e = []; dashed = any(c in CANNOT for c in cells if isinstance(c, str))
    if spec.get("unseen") is not None and not 1 <= words.count(spec["unseen"]) <= 3: e.append("`unseen` names what nobody has looked at, in 1 to 3 words → write `unseen: to inspect`")
    if dashed and not str(spec.get("never") or "").strip(): e.append("“–” says it cannot happen there, and the page must say why → add `never: no evening boat, so no night landing`, or write `null` where nobody has looked")
    if not dashed and spec.get("never") is not None: e.append("`never` says why a “–” stands in the table, and there is none → write “–” in the cells it explains, or leave it out")
    if dashed and words.count(spec.get("never") or "") > 12: e.append("`never` has more than 12 words → shorten it; the detail belongs in the text")
    return e


class Pen:
    close = False   # a phone's second try: the small size, where the body size found no room (core/diagrams.py)
    def __init__(self, brand, fmt, slot, room, lang):
        b = brands.load(brand); t = b.tokens; self.family = charts.brand_tokens(brand)[1]
        self.m, self.mb = charts.Metrics(b.file("text")), charts.Metrics(b.file("text", "strong"))
        self.fg, self.bg, self.muted = t["fg"], t["bg"], t["muted"]; self.tones = b.tones(); self.soft = brands.mix(t["fg"], t["bg"], 0.86)
        self.accent, self.accent_text = b.colors()["highlight"], t["accent-text"]
        self.quiet_dark, self.accent_dark = t.get("color-muted-on-graphite"), t.get("accent-on-dark")
        self.brand, self.given = brand, room; self.fmt, self.slot, self.slide = fmt, slot, fmt == "s169"; self.w = words.drawn(lang); self.lang = lang
        g = scale.geometry(fmt); self.gutter = g["gutter"] * MM; self.pitch = (g["col"] + g["gutter"]) * MM
        self.W = charts.slot_width(fmt, slot) * MM; self.room = (room or scale.field(fmt)) * MM; self.out = []; self.inked = 0; self.digits = 0
        self.sizes = scale.FORMATS[fmt]["scale"]
        # a drawing with a page to itself is set larger than one in running text; a slide has one size
        page = slot == "full"; s = self.sizes
        self.z = s["body"] if page and not self.slide and not (Pen.close and fmt == "pocket") else s["small"]
        self.zs = s["small"] if page or fmt == "pocket" else s["caption"]   # a phone reads nothing in a drawing under the small size

    def show(self, v): return words.figure(v, self.lang, group=False)
    def value(self, v, unit=""): return charts.fmt_value(v, unit, self.lang)
    def exact(self, v): return words.figure(v, self.lang, digits=self.digits)   # figures that are added up on the page keep the decimals they were given, the same down a drawing
    def width(self, txt, size=None, strong=False): return (self.mb if strong else self.m).width(str(txt), size or self.z)
    def text(self, x, y, txt, fill=None, anchor="start", strong=False, size=None):
        self.inked += self.width(txt, size, strong) * CAP * (size or self.z)
        self.out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{self.family}" font-size="{size or self.z}" font-weight="{500 if strong else 400}" fill="{fill or self.fg}" text-anchor="{anchor}">{html.escape(str(txt))}</text>')
    def head(self, *texts):
        """the baseline of a first line: a capital's accent keeps its ink (the page hangs a drawing by its capitals)"""
        return CAP * self.z + 0.3 + 0.28 * self.z * any(c.isupper() and unicodedata.decomposition(c) for t in texts for c in str(t))
    def line(self, x1, y1, x2, y2, w=1.0, c=None): self.out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c or self.fg}" stroke-width="{w}"/>')
    def broken(self, points, w=1.0, c=None):
        """what has not happened, or happens on a condition: the one sign for it, a broken line that starts and ends on a dash"""
        long = sum(math.dist(a, b) for a, b in zip(points, points[1:])); dash = max(0.3 * self.z, 1.6 * w); n = max(2, round((long / dash + 0.8) / 1.8)); dash = long / (1.8 * n - 0.8)
        self.out.append(f'<polyline points="{" ".join(f"{x:.2f},{y:.2f}" for x, y in points)}" fill="none" stroke="{c or self.fg}" stroke-width="{w}" stroke-linejoin="round" stroke-dasharray="{dash:.2f} {0.8 * dash:.2f}"/>')
    def rect(self, x, y, w, h, c): self.out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{c}"/>')
    def dot(self, x, y, r, c=None): self.out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{c or self.fg}"/>')
    def ring(self, x, y, r, c=None, w=1.0): self.out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r - w / 2:.2f}" fill="{self.bg}" stroke="{c or self.fg}" stroke-width="{w}"/>')
    def unseen(self, x, base, lines, lead=0):
        """nobody has looked: an open dot and its words, unlike any level or figure"""
        r = 0.22 * self.z; self.ring(x + r, base - 0.36 * self.z, r, w=1.6 if self.slide else 0.9)
        for k, l in enumerate(lines): self.text(x + self.dotted, base + k * lead, l)
    def under(self, y, notes):
        """what the blanks of a table mean, a line each under it: (“○” or “–”, its words)"""
        for k, (sign, t) in enumerate(notes):
            if sign == "○": r = 0.22 * self.z; self.ring(r, y + 1.35 * k * self.z - 0.36 * self.z, r, self.muted, 1.6 if self.slide else 0.9); self.text(self.dotted, y + 1.35 * k * self.z, t, self.muted)
            else: self.text(0, y + 1.35 * k * self.z, f"– {t}", self.muted)
    @property
    def dotted(self): return 0.72 * self.z   # from an open dot to its words
    def column(self, width, least=1):
        """the first column line a text of this width stands clear of; on a phone, whose columns are wide, the width itself"""
        if self.fmt == "pocket": return width + 0.9 * self.z
        return max(least, math.ceil((width + 0.9 * self.z) / self.pitch)) * self.pitch
    def longest(self, names, room, size=None, lines=1):
        """the refusal of names too long for their place: which is the longest, and about how many letters it may have.
        `names`: (name, strong) pairs"""
        name, strong = max(names, key=lambda q: self.width(q[0], size, q[1]))
        return f"“{name}” is too long for its place on {self.fmt} → shorten it to about {self.letters(name, room * lines, size)} letters"
    def letters(self, txt, room, size=None):
        """about how many letters of a name its place holds, for a refusal that says so"""
        return max(1, int(room / (self.width(txt, size) / max(1, len(str(txt))))))
    def svg(self, H, row=0, text=False, words=None, said=0):
        """the drawing, H points tall. `row`: how far apart its rows stand, when a caption under it could pass for one more.
        `text`: words alone, without a mark, which are read as a page's text is. `words`: the part of it (x, y,
        width, height) that is a list beside a drawing, read as words, and `said`, the ink of its text"""
        if H > self.room + 0.5: raise Refused(f"the drawing is {H / MM:.0f} mm tall on {self.fmt}, and its place holds {self.room / MM:.0f} mm → keep fewer rows, or leave out the line under it if there is one")
        full = WORDS if text else FULL
        if words:
            of = words[2] * words[3]
            if said > WORDS * of: raise Refused(f"the list beside the drawing is too full on {self.fmt}: text fills {said / of:.1%} of it, {WORDS:.0%} at most → keep fewer rows, or shorten the names")
            self.inked, area = self.inked - said, self.W * H - of
        else: area = self.W * H
        if self.inked > full * area: raise Refused(f"text fills the drawing on {self.fmt}: {self.inked / area:.1%} of it, {full:.0%} at most → keep fewer rows, shorten the words, round the figures, or give it a page of its own")
        H = min(H + 0.2 * row, max(H, self.room)) if not self.slide else H
        kind = ' class="words"' if text else f' data-words="{" ".join(f"{v:.2f}" for v in words)}"' if words else ""
        return f'<svg xmlns="http://www.w3.org/2000/svg"{kind} width="{self.W / MM:.2f}mm" height="{H / MM:.2f}mm" viewBox="0 0 {self.W:.2f} {H:.2f}">' + "".join(self.out) + "</svg>"
