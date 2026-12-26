"""Bluewaves — Griffe Studio · design audit: the measurable half of docs/design-standard.md.

    uv run --frozen python core/audit.py build/document-a4.pdf [more.pdf ...] [--survey]

The format is read from the page size; the brand from the PDF's metadata, or neutral.
Every finding carries the id of its criterion in docs/design-standard.md. Exit status 1 on any error.
--survey prints the raw measurements (sizes, measures) used to calibrate the thresholds.
"""
import json, os, re, sys, statistics, colorsys
from collections import Counter
import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import scale, brand as brands

RATIOS = {"3:2": 1.5, "4:5": 0.8, "1:1": 1.0, "16:9": 16 / 9, "3:4": 0.75}

# measure (characters per full line of running text), by format: Bringhurst's 45–75 for a single column,
# widened slightly for the margin-note column of A4/Letter and narrowed for a phone
MEASURE = {"a4": (45, 85), "letter": (45, 85), "pocket": (30, 52), "s169": (30, 80)}


def palette(brand="neutral"):
    """every colour the brand may print: its colour tokens and its roles ("color-paper" and "color-graphite" are the
    two grounds, whatever the brand calls them)"""
    b = brand if isinstance(brand, brands.Brand) else brands.load(brand)
    cols = {k: v.upper() for k, v in b.tokens.items() if re.fullmatch(r"#[0-9A-Fa-f]{6}", v)}
    cols.update({"color-paper": b.tokens["bg"].upper(), "color-graphite": b.tokens["fg"].upper()})
    return cols


def rgb(c):
    """pymupdf colour (int sRGB or float tuple) to 0-255 tuple"""
    if c is None: return None
    if isinstance(c, int): return ((c >> 16) & 255, (c >> 8) & 255, c & 255)
    if len(c) == 1: c = (c[0],) * 3
    return tuple(round(v * 255) for v in c[:3])


def hex2rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(v) for v in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def rgb_int(c): return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


def near(a, b, tol=4): return all(abs(x - y) <= tol for x, y in zip(a, b))


def ink_boxes(page):
    """[(box, text, size)] for every run of text on one baseline at one size: the ink it can make, from its cap height
    down to its baseline (the reader may put two texts that stand side by side, or a figure and its label, into one
    "line"; a space at a line's end has a width and no ink; turned text is its drawing's business)"""
    boxes = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            if abs(l["dir"][0] - 1) > .01: continue
            runs = []
            for s in l["spans"]:
                ch = [c for c in s["chars"] if c["c"].strip()]
                if not ch: continue
                if runs and abs(runs[-1][0] - s["origin"][1]) < 1 and abs(runs[-1][1] - s["size"]) < .1 and ch[0]["bbox"][0] - runs[-1][2][-1]["bbox"][2] < s["size"]:
                    runs[-1][2].extend(ch); runs[-1][3] += "".join(c["c"] for c in s["chars"])
                else: runs.append([s["origin"][1], s["size"], ch, "".join(c["c"] for c in s["chars"])])
            for base, size, ch, text in runs:
                boxes.append((pymupdf.Rect(ch[0]["bbox"][0], base - 0.68 * size, ch[-1]["bbox"][2], base), text.strip(), size))
    return boxes


def overlap(boxes):
    """the first two texts that stand in each other's ink, or None"""
    for i, (a, ta, _) in enumerate(boxes):
        for bb, tb, _ in boxes[i + 1:]:
            if min(a.x1, bb.x1) - max(a.x0, bb.x0) > 1.5 and min(a.y1, bb.y1) - max(a.y0, bb.y0) > 1.0: return ta, tb
    return None


def collisions(path):
    """L1, L2 — what no page may show whatever its content: two lines of text standing in each other's ink, and text
    that leaves the type area. Read from the ink each line can make, so two lines set close on purpose never count.
    [(id, message)]"""
    doc = pymupdf.open(path); r0 = doc[0].rect; fmt = scale.format_of(r0.width, r0.height)
    g = scale.geometry(fmt); MM = 72 / 25.4; x0, x1 = g["margin"] * MM, (g["width"] - g["margin"]) * MM
    out = []
    for pno, page in enumerate(doc, 1):
        boxes = ink_boxes(page); hit = overlap(boxes)
        if hit: out.append(("L1", f"page {pno}: two texts stand in each other's ink: '{hit[0][:28]}' and '{hit[1][:28]}'"))
        for a, t, size in boxes:
            hung = t[:1] in "“‘\"'" and a.x0 > x0 - size   # an opening quote mark hangs outside its column
            left = x0 - 2 - 0.12 * size   # a display line's origin stands left of its ink by its first letter's side bearing
            if a.x1 > x1 + 2 or (a.x0 < left and not hung) or a.y1 > page.rect.height - 2 or a.y0 < 2:
                side = "right" if a.x1 > x1 + 2 else "left" if a.x0 < left else "foot" if a.y1 > page.rect.height - 2 else "top"
                d = a.x1 - x1 if side == "right" else x0 - a.x0 if side == "left" else 0
                out.append(("L2", f"page {pno}: text leaves the type area on the {side}" + (f" by {d:.1f} pt" if d else "") + f": '{t[:36]}'")); break
    return out


def squeeze(t): return re.sub(r"[^0-9a-z]", "", t.lower())


def running_texts(path):
    """the document's running paragraphs, squeezed to their letters, from the structure file the build leaves beside
    its PDF; None when there is none (running text is then told by its size alone)"""
    j = path[:-4] + ".structure.json"
    if not os.path.isfile(j): return None
    return [squeeze(t) for t, run, _ in json.load(open(j, encoding="utf-8"))["blocks"] if run]


def maps_of(path):
    """the words of each charcoal map the build drew (core/risk.py terrain), from the structure file beside the PDF:
    charcoal may stand on a page that says them, and nowhere else (design standard M4, C2)"""
    j = path[:-4] + ".structure.json"
    return [[squeeze(w) for w in m] for m in json.load(open(j, encoding="utf-8")).get("maps", [])] if os.path.isfile(j) else []


def polygon(d):
    """the corners of a filled shape drawn with level and upright lines alone, a list a side; None for any other"""
    sides = []
    for it in d.get("items", []):
        if it[0] == "re": r = it[1]; sides += [(r.tl, r.tr), (r.tr, r.br), (r.br, r.bl), (r.bl, r.tl)]
        elif it[0] == "l": sides.append((it[1], it[2]))
        else: return None
    return sides if sides and all(abs(a.x - b.x) < 0.05 or abs(a.y - b.y) < 0.05 for a, b in sides) else None


def within(sides, x, y):
    return sum(abs(a.x - b.x) < 0.05 and a.x > x and min(a.y, b.y) <= y < max(a.y, b.y) for a, b in sides) % 2 == 1


def allowed_sizes(fmt):
    """the type scale of the format, plus the derived roles it declares (numerals, statements, section numbers)"""
    s = scale.FORMATS[fmt]["scale"]
    roles = scale.roles(fmt) if hasattr(scale, "roles") else {}
    return sorted(set(s.values()) | set(roles.values()))


def audit(path, survey=False):
    doc = pymupdf.open(path); running = running_texts(path)
    fmt = scale.format_of(doc[0].rect.width, doc[0].rect.height)   # from the page size: the file's name is not evidence
    if not fmt: raise SystemExit(f"{path}: {doc[0].rect.width:.0f} × {doc[0].rect.height:.0f} pt is not a Griffe format")
    B = brands.of_pdf(path); pal = palette(B); P = {k: hex2rgb(v) for k, v in pal.items()}
    paper = P["color-paper"]
    text_files = {B.file(r, c) for r in ("text", "text_large") for c in ("regular", "italic", "strong")}
    text_names = [n for n, f in B.named().items() if f in text_files]   # the text voice, as the PDF names its fonts
    class _Text:   # (a PDF may cut a long font name short)
        def __contains__(self, name): return any(n.startswith(name) for n in text_names)
    text_fonts = _Text()
    read_files = {B.file("reading", c) for c in ("regular", "italic", "strong")} if "reading" in B.faces else set()
    read_names = [n for n, f in B.named().items() if f in read_files]
    class _Read:
        def __contains__(self, name): return any(n.startswith(name) for n in read_names)
    read_fonts = _Read()
    errs, warns, sizes, measures = [], [], Counter(), []
    ok_sizes = allowed_sizes(fmt)
    known = list(P.values()); maps = maps_of(path); tones = [hex2rgb(t) for t in B.tones()]

    # A — production and access (catalog level)
    cat = doc.pdf_catalog(); xr = doc.xref_object(cat)
    if "/Lang" not in xr: errs.append(("A1", "document language is not set"))
    if "/StructTreeRoot" not in xr: errs.append(("A1", "the PDF is not tagged"))
    if not re.search(r"/MarkInfo\s*<<[^>]*/Marked\s+true", xr): errs.append(("A1", "MarkInfo /Marked is not true"))
    if "/DisplayDocTitle true" not in xr.replace("\n", " ") and "DisplayDocTitle true" not in xr:
        vp = re.search(r"/ViewerPreferences\s+(\d+) 0 R", xr)
        if not (vp and "DisplayDocTitle true" in doc.xref_object(int(vp.group(1)))):
            warns.append(("A1", "viewers will show the file name, not the title (DisplayDocTitle)"))
    if not (doc.metadata or {}).get("title"): errs.append(("A1", "no document title in the metadata"))
    figures = alt = 0
    for x in range(1, doc.xref_length()):
        try: o = doc.xref_object(x)
        except Exception: continue
        if re.search(r"/S\s*/Figure\b", o):
            figures += 1; alt += "/Alt" in o
        if "/FontDescriptor" in o or "/Type /FontDescriptor" in o:
            pass
    if figures and alt < figures: errs.append(("A2", f"{figures - alt} of {figures} figures have no alternative text"))
    for f in {f[3]: f for p in doc for f in p.get_fonts()}.values():
        if f[1] == "Type3": errs.append(("A3", f"Type 3 font {f[3]}"))
        if "GriffeSigns" in f[3]: continue   # the five signs Griffe draws at the brand's own stroke (core/signs.py)
        if not any(n.startswith(re.sub(r"^[A-Z]{6}\+", "", f[3]).replace("-Identity-H", "")) for n in B.named()):
            # a character none of the brand's faces holds was set in a fallback font: say which, and where
            alien = re.sub(r"^[A-Z]{6}\+", "", f[3]).replace("-Identity-H", ""); found = []
            for pno, page in enumerate(doc, 1):
                for s in (s for b in page.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"]):
                    if s["font"] and alien.startswith(s["font"]):
                        chars = "".join(sorted({ch for ch in s["text"] if not ch.isspace() and not (B.has(ch, "text") and B.has(ch, "display"))}))
                        found.append(f"page {pno}: “{chars or s['text'].strip()[:20]}” is set in a fallback font ({alien}): the brand's typefaces have no such character. Reword it")
            errs += [("T4", m) for m in dict.fromkeys(found)] or [("T4", f"a font the brand does not name is embedded: {f[3]}")]
    size_mb = os.path.getsize(path) / 1e6
    if size_mb / max(1, len(doc)) > 1.2: warns.append(("A4", f"{size_mb:.1f} MB for {len(doc)} pages: heavy for mail and phones"))

    for pno, page in enumerate(doc, 1):
        drawings = page.get_drawings()
        # filled areas behind text: each rectangle of a path on its own (a border path's bounding box is not a fill)
        # a border drawn as one path of two rectangles filled even-odd (outer minus inner) is a ring, not an area
        def ring(d):
            rs = [pymupdf.Rect(it[1]) for it in d.get("items", []) if it[0] == "re"]
            return len(rs) == 2 and len(d["items"]) == 2, rs
        fills = []
        for d in drawings:
            is_ring, rs = ring(d)
            if is_ring or d.get("fill") is None or (d.get("fill_opacity") or 1) <= 0.5: continue
            fills += [(r, rgb(d.get("fill"))) for r in rs if r.width > 4 and r.height > 4]
        # a map's areas: charcoal in one shape each, the ground of the text that stands on them
        words = squeeze(page.get_text()) if maps else ""
        charted = any(all(w in words for w in m) for m in maps)
        areas = [(polygon(d), rgb(d["fill"])) for d in drawings if charted and d.get("fill") is not None and d.get("color") is None and min(d["rect"].width, d["rect"].height) > 12]
        areas = [(s, c) for s, c in areas if s and any(near(c, t) for t in tones)]
        images = [im["bbox"] for im in page.get_image_info()]

        # G — boxes and shadows: the brand draws rules, dots and type, never outlined boxes or translucent shapes
        for d in drawings:
            items = d.get("items", [])
            is_ring, rs = ring(d)
            if is_ring:
                o, i = sorted(rs, key=lambda r: -r.get_area())
                if o.width > 6 and o.height > 6 and all(gap > 0.05 for gap in (i.x0 - o.x0, i.y0 - o.y0, o.x1 - i.x1, o.y1 - i.y1)):
                    errs.append(("G1", f"page {pno}: an outlined box ({o.width:.0f}×{o.height:.0f} pt)"))
                continue
            stroked = d.get("color") is not None and d.get("width", 0) and d.get("type") in ("s", "fs")
            if stroked and any(it[0] in ("re", "qu") for it in items):
                r = d["rect"]
                if r.width > 3 and r.height > 3:
                    errs.append(("G1", f"page {pno}: an outlined box ({r.width:.0f}×{r.height:.0f} pt)"))
            r = d["rect"]
            if d.get("fill") is not None and 0.05 < (d.get("fill_opacity") or 1) < 0.95 and min(r.width, r.height) > 2:
                errs.append(("G2", f"page {pno}: a translucent fill (shadow or tint), {r.width:.0f}×{r.height:.0f} pt"))   # hairline rules are fills too
            for key in ("fill", "color"):
                c = rgb(d.get(key))
                if key == "fill" and c and any(near(c, t) for t in tones) and any(c == k and s == polygon(d) for s, k in areas): continue
                if c and not any(near(c, k) for k in known) and not near(c, (0, 0, 0), 0):
                    errs.append(("C2", f"page {pno}: colour #{'%02X%02X%02X' % c} is not in the brand palette"))

        # I — photographs: brand ratios, toned to the duotone
        for info in page.get_image_info(xrefs=True):
            x0, y0, x1, y1 = info["bbox"]; w, h = x1 - x0, y1 - y0
            if w < 20 or h < 20: continue
            r = w / h
            if not any(abs(r - v) / v <= 0.012 for v in RATIOS.values()):
                errs.append(("I1", f"page {pno}: a photograph framed at {r:.3f}, outside the five ratios"))
            if info.get("xref"):
                try:
                    pix = pymupdf.Pixmap(doc, info["xref"])
                    if pix.n - pix.alpha >= 3:
                        small = pymupdf.Pixmap(pix, 0) if pix.alpha else pix
                        step = max(1, (small.width * small.height) // 4000)
                        sat, lo, hi = [], 255, 0
                        samples = small.samples; n = small.n
                        for i in range(0, small.width * small.height, step):
                            px = samples[i * n:i * n + 3]
                            if len(px) < 3: break
                            hh, ss, vv = colorsys.rgb_to_hsv(*(v / 255 for v in px))
                            sat.append(ss); L = sum(px) / 3; lo = min(lo, L); hi = max(hi, L)
                        ms = statistics.mean(sat) if sat else 0
                        if ms > 0.2: errs.append(("I2", f"page {pno}: a photograph is not toned (saturation {ms:.2f})"))
                        if lo < 20 or hi > 250: warns.append(("I2", f"page {pno}: a photograph reaches pure black or white"))
                except Exception:
                    pass

        # T and C — every run of text
        blocks = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_WHITESPACE)["blocks"]
        for b in blocks:
            if b.get("type") != 0: continue
            lines = b["lines"]
            # T2 measure and T3 hyphen ladders, on running text: body size in the text face, or the serif voice
            body = scale.FORMATS[fmt]["scale"]["body"]
            texts = ["".join(s["text"] for s in l["spans"]).rstrip() for l in lines]
            wide = (b["bbox"][2] - b["bbox"][0]) > page.rect.width * 0.3
            serif = scale.roles(fmt).get("serif", 0)   # the reading voice, one step above body
            is_body = wide and all((abs(s["size"] - body) < 0.1 and s["font"] in text_fonts) or (abs(s["size"] - serif) < 0.1 and s["font"] in read_fonts)
                                   for l in lines for s in l["spans"] if s["text"].strip())
            if is_body and len(lines) >= 3 and (running is None or any(squeeze(texts[0]) in t for t in running)):   # running text as the build names it: a subtitle or a lead of three lines is a short block
                full = [len(t) for t in texts[:-1] if t]
                if full and statistics.mean(full) >= 20:   # prose, not a column of figures
                    m = statistics.median(full); measures.append(m)
                    lo, hi = MEASURE[fmt]
                    if not lo <= m <= hi:
                        errs.append(("T2", f"page {pno}: running text at {m:.0f} characters a line (aim {lo}–{hi}): '{texts[0][:40]}…'"))
            run = 0
            for t in texts:
                run = run + 1 if t.endswith("-") and not t.endswith(" -") and len(t) > 12 else 0
                if run >= 3: errs.append(("T3", f"page {pno}: three hyphenated lines in a row: '{t[-30:]}'")); break
            for l in lines:
                for s in l["spans"]:
                    if not s["text"].strip(): continue
                    sz = round(s["size"], 2); sizes[sz] += 1
                    # (a note's mark in a face with no superior letters is the text's own letter at six tenths of its size)
                    mark = re.fullmatch(r"[a-z]{1,2}", s["text"].strip()) and any(abs(sz - 0.6 * a) < 0.08 for a in ok_sizes)
                    if not any(abs(sz - a) < 0.08 for a in ok_sizes) and not mark:
                        errs.append(("T1", f"page {pno}: {sz} pt is off the {fmt} type scale: '{s['text'].strip()[:30]}'"))
                    c = rgb(s["color"])
                    if not re.search(r"[A-Za-z0-9]", s["text"]): continue   # a marker glyph is a graphic: 3:1, checked as colour
                    bx = pymupdf.Rect(s["bbox"]); mid = (bx.x0 + bx.x1) / 2, (bx.y0 + bx.y1) / 2
                    if any(pymupdf.Rect(i).contains(pymupdf.Point(*mid)) for i in images): continue   # gate 12 owns type on photographs
                    bg = paper
                    for r, f in fills:
                        if r.contains(pymupdf.Point(*mid)) and r.width > bx.width and f: bg = f
                    for sides, f in areas:
                        if within(sides, *mid): bg = f
                    large = sz >= 18 or (sz >= 14 and "Bold" in s["font"])
                    need = 3 if large else 4.5
                    cr = contrast(c, bg)
                    if cr < need - 0.05:
                        errs.append(("C1", f"page {pno}: contrast {cr:.2f}:1 for {sz} pt text, needs {need}:1: '{s['text'].strip()[:30]}'"))
    # S1 — edges on the margins: an image or a rule that stops a few points short of a margin (or starts a few points
    # inside it) was sized off the grid; a column line is never closer to the margin than one gutter
    g = scale.geometry(fmt); MM = 72 / 25.4; mx0, mx1, gut = g["margin"] * MM, (g["width"] - g["margin"]) * MM, g["gutter"] * MM
    for pno, page in enumerate(doc, 1):
        W = page.rect.width
        edges = [pymupdf.Rect(im["bbox"]) for im in page.get_image_info()]
        # rules drawn by the stylesheet (filled rectangles); a drawing's own strokes (arrows, brackets) are its business
        edges += [d["rect"] for d in page.get_drawings() if d["rect"].height < 2.5 and d["rect"].width > 40
                  and d.get("fill") is not None and all(it[0] == "re" for it in d.get("items", []))]
        for r in edges:
            if r.x1 < W - 0.5 and 1.5 < mx1 - r.x1 < gut - 0.5:
                errs.append(("S1", f"page {pno}: an edge stops {mx1 - r.x1:.1f} pt short of the right margin")); break
            if r.x0 > 0.5 and 1.5 < r.x0 - mx0 < gut - 0.5:
                errs.append(("S1", f"page {pno}: an edge starts {r.x0 - mx0:.1f} pt inside the left margin")); break

    # P3 — the hang line: every page head sets its heading's first line on the same baseline through the document
    s_ = scale.FORMATS[fmt]["scale"]; heads = {}; j = path[:-4] + ".structure.json"
    bare = lambda t: re.sub(r"\W", "", t.lower()); titles = [bare(t) for t in json.load(open(j, encoding="utf-8")).get("heads", [])] if os.path.isfile(j) else []
    accents = [P[r] for r in ("accent", "accent-text", "accent-on-dark") if r in P]
    bars = [P[r] for r in ("accent", "accent-fill", "rule-accent") if r in P]   # the bar over a cover or masthead label
    for pno, page in enumerate(doc, 1):
        # a cover or a masthead (the accent bar above its label) opens the document on its own composition
        if any(d.get("fill") and any(near(rgb(d["fill"]), a) for a in bars) and d["rect"].height > 3 and d["rect"].width > 40 and d["rect"].y1 < page.rect.height * 0.3 and d["rect"].y0 > 1   # (a band on the page's top edge is the brand's, on every page)
               for d in page.get_drawings()): continue
        # the same opener drawn with a stroked rule on the page's first column (the Typst build's cover)
        if any(d.get("color") and not d.get("fill") and any(near(rgb(d["color"]), a) for a in bars) and d["rect"].width > 40 and abs(d["rect"].x0 - mx0) < 2
               and d["rect"].y1 < page.rect.height * 0.3 and d["rect"].y1 < page.rect.height * 0.12 for d in page.get_drawings()): continue
        # an opener beside a large photograph (feature, divider) is composed on its own, like a cover
        if any(pymupdf.Rect(im["bbox"]).get_area() > page.rect.get_area() / 3 for im in page.get_image_info()): continue
        spans = [sp for b in page.get_text("dict")["blocks"] for l in b.get("lines", []) for sp in l["spans"] if sp["text"].strip()]
        is_label = lambda sp: abs(sp["size"] - s_["caption"]) < .1 and sp["text"] == sp["text"].upper() and any(a and near(rgb_int(sp["color"]), a) for a in accents)
        for k, sp in enumerate(spans[:-1]):
            nxt = spans[k + 1]
            # a page head: a one-line label, then the heading, in the top third of the page (a wrapped label is copy,
            # reported by the build's copy notes; a long cover title set at heading size is not a page head)
            if is_label(sp) and not (k and is_label(spans[k - 1])) and abs(nxt["size"] - s_["heading"]) < .1 \
               and 0 < nxt["origin"][1] - sp["origin"][1] < s_["heading"] * 2.5 and nxt["origin"][1] < page.rect.height / 3:
                heads[pno] = round(nxt["origin"][1], 1); break
        if pno not in heads:   # a title without a label over it: the build says which texts are titles
            top = next((sp for sp in spans if abs(sp["size"] - s_["heading"]) < .1), None)
            if top and top["origin"][1] < page.rect.height / 3 and any(t.startswith(bare(top["text"])) for t in titles): heads[pno] = round(top["origin"][1], 1)
    if len(heads) >= 3:
        mode = Counter(heads.values()).most_common(1)[0][0]
        for pno, y in heads.items():
            if abs(y - mode) > 1.5: errs.append(("P3", f"page {pno}: the heading sits {y - mode:+.1f} pt off the hang line the other pages share"))

    errs += collisions(path)   # L1, L2: texts in each other's ink, text off the type area
    # de-duplicate repeated findings (one per criterion and message)
    errs = list(dict.fromkeys(errs)); warns = list(dict.fromkeys(warns))
    if survey:
        print(f"{os.path.relpath(path, ROOT)} [{fmt}] sizes: " + ", ".join(f"{k}×{v}" for k, v in sorted(sizes.items())))
        if measures: print(f"   measure: median {statistics.median(measures):.0f}, range {min(measures):.0f}–{max(measures):.0f}")
    return errs, warns


if __name__ == "__main__":
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    survey = "--survey" in sys.argv
    total_e = 0
    for p in args:
        e, w = audit(p, survey)
        total_e += len(e)
        status = "ok" if not e else f"{len(e)} errors"
        print(f"{os.path.relpath(p, ROOT)}: {status}" + (f", {len(w)} warnings" if w else ""))
        for cid, msg in e: print(f"   ✗ {cid} {msg}")
        for cid, msg in w[:40]: print(f"   · {cid} {msg}")
        if len(w) > 40: print(f"   · … {len(w) - 40} more warnings")
    sys.exit(1 if total_e else 0)
