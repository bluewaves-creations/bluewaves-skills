"""Bluewaves — Griffe Studio · a brand: where it is found, what every part of the suite asks of it, and its contract.

    uv run --frozen python core/brand.py                          # the contract of every brand found
    uv run --frozen python core/brand.py acme --brands my-brands   # of one brand, kept in a folder of your own
    uv run --frozen python core/brand.py --new acme --into my-brands   # start a brand: a copy of the neutral one, to edit

A brand is a folder: `brand.yaml` (what the build needs to know: the faces and their files, what the brand allows,
its logo), `brand.css` (its colours and tracking, as role tokens, in one flat block), `fonts/`, and its logo files
(docs/brands.md). Griffe ships one, `brands/neutral`. Any other lives where its owner keeps it and is found by name
on a search path: the folders named in GRIFFE_BRANDS (separated as PATH is) or by --brands, then Griffe's own.

Nothing else in the suite names a typeface, a colour or a brand folder: the build, the charts, the validator, the
audit and the measure tool all ask here.

The contract: every font file is the family the brand names, the logo files exist, and every colour pair the brand's
pages print meets its contrast (WCAG 2.2: 4.5:1 for text under 18 pt, 3:1 for large text and graphics; running text
is held to 7:1). Exit codes: 0 every brand keeps its contract, 1 one does not (each failure says what to change),
2 usage.
"""
import os, re, sys
import signs
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROLES = ("bg", "fg", "muted", "accent", "accent-text", "accent-fill", "on-accent", "accent-on-dark", "color-muted-on-graphite")
# roles a brand may set apart from its accent (a label in muted, a numeral in graphite, a rule that is not the accent,
# the one mark a drawing highlights, the one bar a chart fills): each falls back to the role beside it
OPTIONAL = {"label": "accent-text", "numeral": "accent-text", "rule-accent": "accent", "highlight": "accent", "highlight-fill": "highlight", "diagram-line": "fg"}
CAN = {"photography": True, "graphite_pages": True, "accent_fill": True}
GESTURES = ("headline_point", "caption_caps", "top_band", "section_accent")
VOICES = ("display", "heading", "text", "text_large", "reading")
KEYS = ("name", "type", "fonts_note", "logo", "letterhead", "photo_tone", "min_ppi", "capabilities", "gestures")
# (foreground role, background role, minimum, what is printed this way, the capability it needs)
PAIRS = [
    ("fg", "bg", 7.0, "running text", None),
    ("muted", "bg", 4.5, "captions, sources, meta", None),
    ("accent-text", "bg", 4.5, "small accent text", None),
    ("label", "bg", 4.5, "labels", None),
    ("numeral", "bg", 4.5, "numerals", None),
    ("accent", "bg", 3.0, "dots, bars and large numerals", None),
    ("rule-accent", "bg", 3.0, "the short heavy rule", None),
    ("highlight", "bg", 3.0, "the one mark a drawing highlights", None),
    ("diagram-line", "bg", 3.0, "the lines of a diagram", None),
    ("on-accent", "accent-fill", 4.5, "text on an accent page (statement), read across a room", "accent_fill"),
    ("bg", "fg", 7.0, "text on dark pages", "graphite_pages"),
    ("color-muted-on-graphite", "fg", 4.5, "meta on dark pages", "graphite_pages"),
    ("accent-on-dark", "fg", 4.5, "numerals on dark pages", "graphite_pages"),
]
_cache = {}


def search():
    """the folders brands are looked for in: GRIFFE_BRANDS first (several, separated as PATH is), then Griffe's own.
    Each may hold brands side by side, be one brand's skill folder, or hold several such skills (see _homes)"""
    return [p for p in os.environ.get("GRIFFE_BRANDS", "").split(os.pathsep) if p] + [os.path.join(ROOT, "brands")]


def also(folder):
    """look for brands in this folder too, first (the build's --brands)"""
    os.environ["GRIFFE_BRANDS"] = os.pathsep.join([os.path.abspath(folder)] + [p for p in os.environ.get("GRIFFE_BRANDS", "").split(os.pathsep) if p])


def _is_brand(p): return os.path.isfile(os.path.join(p, "brand.yaml")) and os.path.isfile(os.path.join(p, "brand.css"))


def _homes(d):
    """where brands may stand under a folder named to Griffe: the folder itself (brands side by side), a brand
    skill (its assets/), or a folder of brand skills (each one's assets/). One path then finds every brand kept there"""
    out = [d, os.path.join(d, "assets")]
    if os.path.isdir(d): out += [os.path.join(d, s, "assets") for s in sorted(os.listdir(d)) if os.path.isdir(os.path.join(d, s, "assets"))]
    return out


def find(name):
    for d in search():
        if os.path.basename(os.path.normpath(d)) == str(name) and _is_brand(d): return os.path.normpath(d)   # the brand's own folder was named
        for h in _homes(d):
            if _is_brand(os.path.join(h, str(name))): return os.path.join(h, str(name))
    return None


def names():
    found = set()
    for d in search():
        if _is_brand(d): found.add(os.path.basename(os.path.normpath(d)))
        for h in _homes(d):
            if os.path.isdir(h): found |= {n for n in os.listdir(h) if _is_brand(os.path.join(h, n))}
    return sorted(found)


class Brand:
    def __init__(self, name):
        self.name = name; self.dir = find(name)
        if not self.dir: raise SystemExit(f"brand `{name}` not found in: " + ", ".join(search()) + "\n  name the folder that holds it (the folder brands are kept in, or the brand's own skill folder): --brands DIR on the command, or GRIFFE_BRANDS=DIR")
        self.cfg = yaml.safe_load(open(os.path.join(self.dir, "brand.yaml"), encoding="utf-8")) or {}
        # a key nobody reads is a typo that would pass in silence: every key is known, or the brand does not load
        def known(found, allowed, where):
            odd = [k for k in found if k not in allowed]
            if odd: raise SystemExit(f"brand `{name}`: {where} has no `{odd[0]}`; it has: {', '.join(allowed)}")
        known(self.cfg, KEYS, "brand.yaml"); known(self.cfg.get("capabilities") or {}, tuple(CAN), "capabilities"); known(self.cfg.get("gestures") or {}, GESTURES, "gestures")
        if not isinstance(self.cfg.get("type"), dict) or not all(isinstance((self.cfg["type"]).get(v), dict) for v in ("display", "text")):
            raise SystemExit(f"brand `{name}`: brand.yaml needs `type` with a `display` and a `text` voice, each {{family, regular}}")
        known(self.cfg["type"], VOICES, "type")
        for v, f in self.cfg["type"].items():
            known(f, ("family", "weight", "regular", "italic", "strong"), f"type.{v}")
            if not f.get("family") or not f.get("regular"): raise SystemExit(f"brand `{name}`: type.{v} needs `family` and `regular`")
        css = open(os.path.join(self.dir, "brand.css"), encoding="utf-8").read()
        raw = dict(re.findall(r"--([\w-]+)\s*:\s*([^;]+);", css))
        def res(v, d=0):
            m = re.fullmatch(r"\s*var\(--([\w-]+)(?:,\s*([^)]+))?\)\s*", v)
            return res(raw.get(m.group(1), m.group(2) or ""), d + 1) if m and d < 8 else v.strip()
        self.tokens = {k: res(v) for k, v in raw.items()}
        lost = [k for k in ROLES + ("tracking-label",) if k not in self.tokens]
        if lost: raise SystemExit(f"brand `{name}`: brand.css has no --{lost[0]} (docs/brands.md lists the roles)")
        self.fonts_dir = os.path.join(self.dir, "fonts")
        t = self.cfg["type"]; t.setdefault("heading", t["display"]); t.setdefault("text_large", t["text"])
        if not (self.cfg.get("photo_tone") or {}).get("shadow"): self.cfg["photo_tone"] = {"shadow": self.tokens["fg"], "highlight": self.tokens["bg"]}   # photographs are toned between the brand's two grounds
        self.faces = {k: dict(v, weight=int(v.get("weight", 400))) for k, v in t.items() if isinstance(v, dict) and "family" in v}
        # the same facts under the names the drawings read them by
        for role, key in (("display", "font-display"), ("heading", "font-heading"), ("text", "font-text")): self.tokens[key] = f'"{self.faces[role]["family"]}"'
        self.strong = 500   # the weight of a strong cut
        self.can = dict(CAN, **(self.cfg.get("capabilities") or {}))
        missing = [f for f in self.files() if not os.path.isfile(f)]
        if missing:
            raise SystemExit(f"brand `{name}`: font files missing in {self.fonts_dir}: " + ", ".join(os.path.basename(f) for f in missing)
                             + (f"\n  {self.cfg['fonts_note']}" if self.cfg.get("fonts_note") else ""))

    def file(self, role, cut="regular"):
        """the font file of a role's cut (regular, italic, strong); a face with no such cut gives its regular"""
        f = self.faces[role]
        return os.path.join(self.fonts_dir, f.get(cut) or f["regular"])

    def cuts(self):
        """every cut the brand sets: (family, weight, italic, file), each once"""
        out = {}
        for f in self.faces.values():
            out[(f["family"], f["weight"], False)] = f["regular"]
            if f.get("italic"): out[(f["family"], f["weight"], True)] = f["italic"]
            if f.get("strong"): out[(f["family"], self.strong, False)] = f["strong"]
        return [(fam, w, it, os.path.join(self.fonts_dir, file)) for (fam, w, it), file in out.items()]

    def named(self):
        """{PostScript name: file} of the brand's cuts: how a PDF names the fonts it embeds. Checks on the way that
        each file is the family brand.yaml says it is (the page asks for a family by name, and a name nobody answers to
        sets in a fallback without a word)"""
        if not hasattr(self, "_named"):
            from fontTools.ttLib import TTFont
            self._named = {}
            for fam, w, it, path in self.cuts():
                n = TTFont(path, lazy=True)["name"]
                got = {n.getDebugName(i) for i in (16, 1)} - {None}
                if not any(g == fam or g.startswith(fam + " ") for g in got):
                    raise SystemExit(f"brand `{self.name}`: {os.path.basename(path)} is the family {sorted(got)}, brand.yaml says `{fam}`")
                self._named[n.getDebugName(6)] = path
        return self._named

    def has(self, ch, role="text", cut="regular", drawn=True):
        """whether a page can set a character in a cut: the face holds it, or Griffe draws it (core/signs.py; `drawn=False` asks the
        face alone). Any other is set in a fallback font, and the audit stops on it"""
        if drawn and ch in signs.SIGNS: return True
        if not hasattr(self, "_cmaps"): self._cmaps = {}
        path = self.file(role, cut)
        if path not in self._cmaps:
            from fontTools.ttLib import TTFont
            self._cmaps[path] = set(TTFont(path, lazy=True).getBestCmap())
        return ord(ch) in self._cmaps[path]

    def files(self):
        return sorted({os.path.join(self.fonts_dir, f[c]) for f in self.faces.values() for c in ("regular", "italic", "strong") if f.get(c)})

    def face_file(self, family, weight=400):
        """the file a family is set from at a weight: for measuring a drawn label as the page will set it"""
        w = int(weight)
        mine = [f for f in self.faces.values() if f["family"] == family]
        for f in mine:
            if w >= 500 and f.get("strong"): return os.path.join(self.fonts_dir, f["strong"])
        for f in mine:
            if f["weight"] == w or not any(g["weight"] == w for g in mine): return os.path.join(self.fonts_dir, f["regular"])
        return self.file("text", "strong" if w >= 500 else "regular")

    def colors(self):
        out = {k: self.tokens[k] for k in ROLES}
        for k, fallback in OPTIONAL.items(): out[k] = self.tokens.get(k) or out[fallback]
        return out

    def tones(self):
        """the charcoal of a map (core/risk.py terrain), from the ground to the ink"""
        return [self.tokens["bg"], *(mix(self.tokens["fg"], self.tokens["bg"], k) for k in TONES), self.tokens["fg"]]

    def tracking(self, key="tracking-label"):
        return float(re.sub(r"[^\d.\-]", "", self.tokens.get(key, "0")) or 0)

    def logo(self, fmt="a4"):
        """the logo a format prints, or None: {file, width in mm}. `logo.pocket` names the smaller version a phone's page
        takes (a brand's rules give each version a least width: below it, the next smaller version); a slide sets the
        paper logo half as wide again. `cols`: the page sets it on that many columns where they are wider than `width`"""
        lg = self.cfg.get("logo")
        if not isinstance(lg, dict) or not lg.get("file"): return None
        if fmt == "pocket" and isinstance(lg.get("pocket"), dict): lg = lg["pocket"]
        return {"file": os.path.join(self.dir, lg["file"]), "width": float(lg["width"]) * (1.5 if fmt == "s169" else 1), "cols": lg.get("cols")}


    def record(self):
        """(examples, tests): where the brand's own documents and its test record are kept. A brand kept as a skill
        (<skill>/assets/<name>/) keeps both in the skill's evals folder, out of what the skill ships"""
        skill = os.path.dirname(os.path.dirname(self.dir))
        if os.path.basename(os.path.dirname(self.dir)) == "assets" and os.path.isfile(os.path.join(skill, "SKILL.md")):
            return os.path.join(skill, "evals", "examples"), os.path.join(skill, "evals", "print")
        return os.path.join(self.dir, "examples"), os.path.join(self.dir, "tests")


def _lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def ratio(a, b):
    """the contrast of two #RRGGBB colours (WCAG)"""
    x, y = sorted((_lum(a), _lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


TONES = (0.14, 0.28)   # how much of the ink stands in the two tones between paper and ink (core/risk.py, terrain)


def mix(ink, ground, k):
    a, b = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (ink, ground))
    return "#%02X%02X%02X" % tuple(round(y + (x - y) * k) for x, y in zip(a, b))


def contract(name):
    """what a brand fails of its contract, each line saying what to change; [] when it keeps it"""
    try: b = load(name); b.named()
    except SystemExit as e: return [str(e)]
    t = b.colors(); fails = []; hexa = re.compile(r"#[0-9A-Fa-f]{6}")
    for fg, bg, need, what, can in PAIRS:
        if can and not b.can[can]: continue   # a page the brand does not print
        x, y = t.get(fg), t.get(bg)
        if not (x and y and hexa.fullmatch(x) and hexa.fullmatch(y)):
            fails.append(f"{name}: --{fg} or --{bg} is missing or not a #RRGGBB colour"); continue
        r = ratio(x, y)
        if r < need: fails.append(f"{name}: {what}: --{fg} {x} on --{bg} {y} is {r:.2f}:1, needs {need}:1: darken or lighten --{fg}")
    ink = [t.get(k) or "" for k in ("fg", "bg")]
    if all(map(hexa.fullmatch, ink)):
        for k in TONES:
            tone = mix(*ink, k); r = ratio(ink[0], tone)
            if r < 4.5: fails.append(f"{name}: text on a map's charcoal: --fg {ink[0]} on {tone} ({k:.0%} of --fg in --bg {ink[1]}) is {r:.2f}:1, needs 4.5:1: darken --fg or lighten --bg")
    for fmt in ("a4", "pocket"):
        lg = b.logo(fmt)
        if lg and not os.path.isfile(lg["file"]): fails.append(f"{name}: logo file missing: {lg['file']}")
    # a brand that also carries its website's tokens (web/*.css) names each colour once: the two files agree
    web = os.path.join(b.dir, "web"); seen = {}
    for f in sorted(os.listdir(web)) if os.path.isdir(web) else []:
        if f.endswith(".css"):
            for k, v in re.findall(r"--(color-[\w-]+)\s*:\s*(#[0-9A-Fa-f]{6})\b", open(os.path.join(web, f), encoding="utf-8").read()): seen.setdefault(k, v.upper())
    for k, v in seen.items():
        mine = b.tokens.get(k)
        if mine and hexa.fullmatch(mine) and mine.upper() != v: fails.append(f"{name}: --{k} is {mine} in brand.css and {v} in web/: one colour, one value")
    for k in ("shadow", "highlight"):
        if b.can["photography"] and not hexa.fullmatch(str((b.cfg.get("photo_tone") or {}).get(k, ""))): fails.append(f"{name}: photo_tone.{k} is missing: photographs are toned between two colours")
    if b.cfg.get("gestures", {}).get("section_accent") and not b.faces["heading"].get("italic"): fails.append(f"{name}: gestures.section_accent needs an italic cut of the heading voice (type.heading.italic)")
    return fails


def new(name, into):
    """start a brand: a copy of the neutral one under `into`, ready to build with, to be edited (docs/brands.md)"""
    import shutil
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name): raise SystemExit(f"a brand's name is lowercase letters, digits and hyphens (got `{name}`)")
    dst = os.path.join(os.path.abspath(into), name)
    if os.path.exists(dst): raise SystemExit(f"{dst} exists already: nothing was changed")
    shutil.copytree(os.path.join(ROOT, "brands", "neutral"), dst)
    p = os.path.join(dst, "brand.yaml"); s = open(p, encoding="utf-8").read()
    s = re.sub(r"(?m)^name:.*$", f"name: {name.replace('-', ' ').title()}", s, count=1); s = re.sub(r"(?m)^letterhead:.*$", "letterhead: []                        # the sender lines of a letter: organisation, address, email, web", s, count=1)
    open(p, "w", encoding="utf-8").write(s)
    return dst


def of_pdf(path):
    """the brand a PDF was built with: the build names it in the structure file beside the PDF (neutral when there is
    no such file). A brand named there and not found stops the tool: a page is never judged against another brand"""
    import json
    j = path[:-4] + ".structure.json"
    return load((json.load(open(j, encoding="utf-8")).get("brand") if os.path.isfile(j) else None) or "neutral")


def load(name="neutral"):
    key = (name, os.environ.get("GRIFFE_BRANDS", ""))
    if key not in _cache: _cache[key] = Brand(name)
    return _cache[key]


def main(argv):
    if "--help" in argv or "-h" in argv: print(__doc__.strip()); return 0
    opt = lambda k: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else None
    if "--brands" in argv and not opt("--brands") or "--new" in argv and not (opt("--new") and opt("--into")):
        print("usage: brand.py [NAME ...] [--brands DIR] | --new NAME --into DIR", file=sys.stderr); return 2
    if opt("--brands"): also(opt("--brands"))
    if "--new" in argv:
        dst = new(opt("--new"), opt("--into"))
        print(f"{dst}: a copy of the neutral brand.\nEdit brand.yaml (name, type, logo) and brand.css (colours), put your font files in fonts/, then check it:\n  uv run --frozen python core/brand.py {opt('--new')} --brands {os.path.abspath(opt('--into'))}")
        return 0
    taken = {i + 1 for i, a in enumerate(argv) if a in ("--brands", "--new", "--into")}
    wanted = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in taken] or names()
    fails = [f for n in wanted for f in contract(n)]
    if not fails:
        for n in wanted:
            lack = [r for r in ("text", "display") if not load(n).has("§", r)]
            if lack: print(f"{n}: its {' and '.join(lack)} typeface has no § sign: write “Section” or “Article” in a legal text, or give the brand a face that has it")
    print("\n".join(fails) if fails else f"ok: {len(wanted)} brand(s): {', '.join(wanted)}; faces, logo and colour pairs")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
