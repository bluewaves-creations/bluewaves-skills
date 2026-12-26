"""Bluewaves — Griffe Studio · the build: document.md to data, data to PDF.

    uv run --frozen python core/build.py examples/proposition/document.md [--formats a4,pocket] [--strict]

One pass: the document is parsed and checked by the existing validator (core/document.py), turned into plain data
(one JSON file per format: the scale, the brand's tokens, the pages), and Typst compiles `templates/main.typ` on it once. Nothing
is read back from the layout: what a page needs to know about its content it measures itself, inside Typst.

What this file does, and nothing else:
  1. words: typographer's quotes, short words tied to the word after them, last two words tied (design rule 6);
  2. flow: markdown to a small tree (headings, paragraphs, lists, figures, notes);
  3. pictures: photographs toned, charts drawn for their slot (the existing modules);
  4. pages: one dict per page, in the document's order;
  5. gates: the finished PDF is audited (core/audit.py) and measured (core/measure.py), never judged by the engine
     that set it. The build stops on a page that cannot hold its content, a drawing whose labels collide or leave
     it, a photograph too small for its frame, and any audit error; each message names the page and what to change.
     A text that cannot set clean in its column is a copy note: the build finishes, and --strict stops on it too.
"""
import json, math, os, re, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "templates", "main.typ")
sys.path.insert(0, HERE)

import yaml
from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin
from PIL import Image

import balance, brand as brands, charts, diagrams, document, metrics, remarks, scale, words as W
import risk, signs

MD = MarkdownIt("commonmark", {"typographer": True}).enable(["replacements", "smartquotes", "table"]).use(footnote_plugin)

def _marks(state):
    """the dashes and the ellipsis, typed on a keyboard: `--`, `---`, `...`. It stands in for markdown-it's own rule,
    which also turned (c), (r), (tm) and +- into signs: "Article 7(2)(c)" printed as a copyright notice, without a word"""
    for tok in state.tokens:
        auto = False
        for t in tok.children or [] if tok.type == "inline" else []:
            if t.type in ("link_open", "link_close") and t.info == "auto": auto = t.type == "link_open"   # an address is printed as it is
            if t.type != "text" or auto: continue
            s = re.sub(r"(?<!\.)\.{3}(?!\.)", "…", t.content)
            s = re.sub(r"(?<!-)---(?!-)", "—", s)
            t.content = re.sub(r"(?<![-\s])--(?![-\s])|(?<!\S)--(?!\S)", "–", s)

MD.core.ruler.at("replacements", _marks)
NBSP = " "

# ---------------------------------------------------------------- 1. words

def plain(s):
    """a short text with typographer's quotes and dashes, as one string"""
    toks = MD.parseInline(str(s))[0].children or []
    return "".join(t.content if t.type in ("text", "code_inline") else " " if t.type == "softbreak" else "" for t in toks)


FIGURE = r"(?<![\w.,])[−+-]?\d[\d.,\u00a0]*(?<![.,])"
RANGE = re.compile(rf"({FIGURE}) (to|or|and|à|a|ou|et|e|–|-) (?=({FIGURE}))")
WITH_UNIT = re.compile(rf"({FIGURE}) (?=([^\W\d_][\w²³]*|(?:[kMG]?[€$£]|[%‰°])[\w²³]*)(?!\w))")


def units(s, most=24):
    """a figure stays with what it counts at a line's end, and a range of two with both: “2 to 6 months” is one thing to a
    reader. A year counts nothing, and a name with a capital is not a unit"""
    s = RANGE.sub(lambda m: f"{m[1]}{NBSP}{m[2]}{NBSP}" if len(m[0]) + len(m[3]) <= most else m[0], s)
    def held(m):
        year = re.fullmatch(r"(1[89]|20)\d\d", m[1]); word = m[2]; money = not word[0].isalpha() or word[-1] in "€$£"
        if year or not money and (not word[0].islower() or word in balance.STRONG or word in ("is", "are", "est", "sont", "é", "são")) or len(m[1]) + 1 + len(word) > most: return m[0]
        return m[1] + NBSP
    return WITH_UNIT.sub(held, s)


def tie(s, last=12, chain=3):
    """a short text whose lines never end on an article, a possessive or a short preposition, nor leave one word
    alone at the end: each such word is tied to the word after it (three words at most, so a narrow column can still
    break), a figure to what it counts, and the last two words together"""
    words = re.sub(r"(?<=\w)-(?=\w)", "-\u2060", units(plain(s), 14)).split(" ")   # a hyphenated word never breaks at its hyphen ("kick-off")
    out, run = [], 1
    for i, w in enumerate(words):
        out.append(w)
        if i == len(words) - 1: break
        bare = re.sub(r"\W+$", "", w).lower()
        closed = re.search(r"[.,;:!?]$", w)
        tied = not closed and (bare in balance.STRONG or re.fullmatch(r"[\d.,]+", bare) is not None) and run < chain
        if i == len(words) - 2 and len(words) > 2 and len(words[-1]) <= last and len(w) <= last: tied = True
        out.append(NBSP if tied else " ")
        run = run + 1 if tied else 1
    return "".join(out)


def runs(s):
    """inline markdown as runs: [{s, em, strong}] and {note: runs}"""
    out, em, strong = [], False, False
    for t in (MD.parseInline(str(s))[0].children or []):
        if t.type in ("text", "code_inline"): out.append({"s": units(t.content), "em": em, "strong": strong})
        elif t.type in ("softbreak", "hardbreak"): out.append({"s": " ", "em": em, "strong": strong})
        elif t.type == "em_open": em = True
        elif t.type == "em_close": em = False
        elif t.type == "strong_open": strong = True
        elif t.type == "strong_close": strong = False
    return out


def keep_last(rs, most=12):
    """runs whose last two words stay together: no line of running text, of a list item or of a note ends the text on
    one word alone (unless either word is long: a tie would then leave a hole above it)"""
    for r in reversed(rs):
        if "s" not in r or not r["s"].strip(): continue
        head, sep, last = r["s"].rstrip().rpartition(" ")
        if sep and len(last) <= most and len(head.rpartition(" ")[2]) <= most: r["s"] = head + NBSP + last + r["s"][len(r["s"].rstrip()):]
        break
    return rs


# ---------------------------------------------------------------- 2. flow

def table_at(toks, i):
    """the table that opens at token i, as the page sets it: its head, its rows, which columns are figures, and the
    token that closes it"""
    head, rows, j = [], [], i + 1
    while toks[j].type != "table_close":
        if toks[j].type == "tr_open": rows.append([])
        elif toks[j].type == "inline": (head if toks[j - 1].type == "th_open" else rows[-1]).append(plain(toks[j].content))
        j += 1
    rows = [r for r in rows if r]
    return head, rows, [figures([r[k] for r in rows if k < len(r)], r"[\d.,%€$£−+\- ×]+") for k in range(len(head))], j


NONE = ("–", "—", "-", "−")   # a value that does not exist, as an author writes it: it leaves a column of figures one


def figures(cells, pattern):
    """whether a column holds figures: every cell that has a value has one, or a word in its place here and there (“new”)"""
    held = [c for c in cells if c.strip() not in NONE]
    odd = [c for c in held if not re.fullmatch(pattern, c)]
    return bool(held) and 5 * len(odd) <= len(held) and all(re.fullmatch(r"[^\W\d]+", c.strip()) for c in odd)


def layout_of(toks, j):
    """the layout asked for under the table that closes at token j, on a line of its own (`Layout: records`), or None"""
    if j + 2 < len(toks) and toks[j + 1].type == "paragraph_open":
        m = re.fullmatch(r"Layout:\s*(.*)", toks[j + 2].content.strip()); return m[1].strip().lower() if m else None
    return None


def flow(text, draw):
    """markdown that flows, as blocks: {t: h|p|list|figure, ...}. `draw` turns a figure's path into a picture"""
    env = {}
    toks = MD.parse(text, env)
    notes = {}
    # footnote definitions first: their text, by label
    i = 0
    while i < len(toks):
        if toks[i].type == "footnote_open":
            label = toks[i].meta.get("label"); j = i + 1; parts = []
            while toks[j].type != "footnote_close":
                if toks[j].type == "inline": parts.append(toks[j].content)
                j += 1
            notes[label] = keep_last(runs(" ".join(parts))); i = j
        i += 1

    def inline(tok):
        out, em, strong = [], False, False
        for t in tok.children or []:
            if t.type in ("text", "code_inline"): out.append({"s": units(t.content), "em": em, "strong": strong})
            elif t.type in ("softbreak", "hardbreak"): out.append({"s": " ", "em": em, "strong": strong})
            elif t.type == "em_open": em = True
            elif t.type == "em_close": em = False
            elif t.type == "strong_open": strong = True
            elif t.type == "strong_close": strong = False
            elif t.type == "footnote_ref": out.append({"note": notes.get(t.meta.get("label"), [])})
        return keep_last(out)

    blocks, i, depth = [], 0, 0
    while i < len(toks):
        t = toks[i]
        if t.type == "footnote_block_open":
            break
        if t.type == "heading_open":
            blocks.append({"t": "h", "level": int(t.tag[1]), "text": tie(toks[i + 1].content)}); i += 3; continue
        if t.type == "paragraph_open":
            body = toks[i + 1]; kids = [c for c in (body.children or []) if not (c.type == "text" and not c.content.strip())]
            if len(kids) == 1 and kids[0].type == "image":
                im = kids[0]
                blocks.append({"t": "figure", "pic": draw(im.attrs["src"], "column"), "alt": plain(im.content),
                               "caption": tie(im.content), "source": under(draw.__self__.shown(im.attrs["src"]), plain(im.attrs.get("title") or ""))})
            elif blocks and blocks[-1]["t"] in ("table", "records") and body.content.startswith("Source:"): blocks[-1]["source"] = plain(body.content)   # where a table's figures come from, under it
            else:
                blocks.append({"t": "p", "runs": inline(body)})
            i += 3; continue
        if t.type == "table_open":
            head, rows, numeric, j = table_at(toks, i); asked = layout_of(toks, j)
            blocks.append({"t": "records" if asked == "records" else "table", "head": head, "rows": rows, "numeric": numeric, "source": "", **({"form": balance.record_form(head, rows, draw.__self__.fmt, draw.__self__.name, inline=True)} if asked == "records" else {})}); i = j + (4 if asked else 1); continue
        if t.type in ("bullet_list_open", "ordered_list_open"):
            close = t.type.replace("open", "close"); items = []; j = i + 1; lvl = 1
            while lvl:
                if toks[j].type == t.type: lvl += 1
                elif toks[j].type == close: lvl -= 1
                elif toks[j].type == "inline": items.append(inline(toks[j]))
                j += 1
            blocks.append({"t": "list", "ordered": t.type.startswith("ordered"), "items": items}); i = j; continue
        i += 1
    return blocks


# ---------------------------------------------------------------- 3. pictures

def tone(src, dst, shadow, highlight, max_px=None):
    """duotone, graphite to paper, never pure black or white (design standard I2); as core/build.py tones it"""
    im = Image.open(src).convert("L")
    if max_px and im.width > max_px: im = im.resize((max_px, round(im.height * max_px / im.width)), Image.LANCZOS)
    s = [int(shadow[k:k + 2], 16) for k in (1, 3, 5)]; h = [int(highlight[k:k + 2], 16) for k in (1, 3, 5)]
    lut = [tuple(round(s[c] + (h[c] - s[c]) * (0.05 + 0.9 * v / 255)) for c in range(3)) for v in range(256)]
    Image.merge("RGB", [im.point([lut[v][c] for v in range(256)]) for c in range(3)]).save(dst, quality=90, subsampling=0)
    return im.size


def ink_top(svg, cap=0.72):
    """how far under its frame's top edge a drawing starts its ink (mm): its highest mark, or the cap line of its
    highest text (`cap`: the cap height of the brand's text face, in ems). A drawing that opens a page is hung by its
    ink, as text is"""
    import pymupdf
    page = pymupdf.open(svg)[0]; tops = [d["rect"].y0 for d in page.get_drawings() if d["rect"].height < page.rect.height * 0.98 or d["rect"].width < page.rect.width * 0.98]
    tops += [s["origin"][1] - cap * s["size"] for b in page.get_text("dict")["blocks"] for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
    return round(max(0, min(tops, default=0)) * 25.4 / 72, 2)


def label_overlap(svg, brand):
    """the first two labels of a drawing that stand in each other's ink, measured with the brand's own fonts (a
    drawing read back as a picture may be set in a stand-in face); None when there are none"""
    boxes = []
    for attrs, body in re.findall(r"<text ([^>]*)>([^<]*)</text>", svg):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs))
        if "transform" in a or not body.strip(): continue
        import html as _html
        txt = _html.unescape(body); size = float(a["font-size"])
        w = charts._metrics(brand, a.get("font-family", ""), a.get("font-weight", "400")).width(txt, size) + len(txt) * float(a.get("letter-spacing", 0))
        x, y = float(a["x"]), float(a["y"]); x0 = {"middle": x - w / 2, "end": x - w}.get(a.get("text-anchor", "start"), x)
        boxes.append((x0, x0 + w, y - 0.68 * size, y, txt))
    for i, p in enumerate(boxes):
        for q in boxes[i + 1:]:
            if min(p[1], q[1]) - max(p[0], q[0]) > 1.5 and min(p[3], q[3]) - max(p[2], q[2]) > 1.0: return p[4], q[4]
    return None


# The compiler reads files under one root only. A document, its brand and Griffe may live in three places: the root is
# the folder that holds all three, and every path the page is handed is written from it
_root = [ROOT]
def set_root(*paths):
    try: _root[0] = os.path.commonpath([ROOT] + [os.path.abspath(p) for p in paths])
    except ValueError: raise SystemExit("the document, its brand and Griffe Studio must be on the same drive")
def rooted(path): return "/" + os.path.relpath(os.path.abspath(path), _root[0]).replace(os.sep, "/")


class Pictures:
    """photographs toned and charts drawn into the build's assets; each returns {src, w, h} (mm), src from the root"""

    def __init__(self, src_dir, out_dir, brand, brand_name, fmt, lang="en"):
        self.lang = lang
        self.src, self.out, self.brand, self.name, self.fmt = src_dir, out_dir, brand, brand_name, fmt
        self.fails = []   # what stops the build: a drawing's label outside it or over another, a photograph too small for its frame
        os.makedirs(os.path.join(out_dir, "assets"), exist_ok=True)

    def drawn(self, rel, svg, dst):
        """a drawing's own gate: every label inside its frame, no two in each other's ink"""
        import pymupdf, audit
        for txt in charts.frame_issues(svg, self.name):
            self.fails.append(f"{rel}: " + (txt[1:] if txt.startswith("!") else f"“{txt}” runs outside the drawing: shorten the label"))
        hit = audit.overlap(audit.ink_boxes(pymupdf.open(dst)[0])) or label_overlap(svg, self.name)
        if hit: self.fails.append(f"{rel}: “{hit[0][:30]}” and “{hit[1][:30]}” stand in each other's ink in the drawing: shorten a label, or give the cell fewer items")

    def need(self, ph, w, h):
        """a photograph's gate: enough pixels for the frame it fills (w, h in mm), at the brand's least resolution"""
        ppi = 25.4 / max(w / ph["px"][0], h / ph["px"][1])   # the frame is filled: the tighter side sets the scale
        least = self.brand.get("min_ppi", 150)
        if ppi < least - 0.5 and f"{ph['rel']}:" not in " ".join(self.fails):
            # a frame is filled, so a photograph far from its shape loses most of its pixels to the crop: the ratio
            # nearest the frame keeps them, and is said when the photograph has another
            names = {16 / 9: "16:9", 3 / 2: "3:2", 1: "1:1", 4 / 5: "4:5", 3 / 4: "3:4"}; off = lambda r: abs(math.log(r / (w / h)))
            near = min(names, key=off); own = ph["px"][0] / ph["px"][1]
            crop = f", or crop it to {names[near]}, the ratio nearest its frame" if off(own) > off(near) + 0.02 else ""
            self.fails.append(f"{ph['rel']}: {ph['px'][0]}×{ph['px'][1]} px prints at {ppi:.0f} ppi in its {w:.0f}×{h:.0f} mm frame; the least is {least}: use a larger photograph{crop}")
        return ph

    def rel(self, path): return rooted(path)

    def logo(self):
        """the brand's logo for this format: {src, w (mm)}, or None for a brand that prints none"""
        lg = brands.load(self.name).logo(self.fmt)
        return {"src": rooted(lg["file"]), "w": lg["width"], "cols": lg["cols"]} if lg else None

    def draw(self, rel, slot="column", height=None, room=None):
        base = os.path.splitext(os.path.basename(rel))[0]
        if rel.lower().endswith((".yaml", ".yml")):
            spec = yaml.safe_load(open(os.path.join(self.src, rel), encoding="utf-8"))
            try: svg = (diagrams.render(spec, self.name, self.fmt, slot, height=height, room=room, lang=self.lang) if "diagram" in spec or diagrams.measured(spec)
                   else charts.chart(spec, self.name, self.fmt, slot, height=height, fit=room, lang=self.lang))
            except diagrams.Refused as e: raise SystemExit(f"{rel}: {e}")   # (the check says it first, in every format)
            dst = os.path.join(self.out, "assets", f"{base}-{self.fmt}-{slot}.svg")
            open(dst, "w", encoding="utf-8").write(svg); self.drawn(rel, svg, dst)
            w, h = (float(x) for x in re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', svg).groups())
            says = {"map": risk.says(svg)} if spec.get("diagram") == "terrain" else {}   # the audit lets charcoal stand on the page that says these
            return {**says, "src": self.rel(dst), "w": w, "h": h, "top": ink_top(dst, metrics.font(brands.load(self.name).file("text")).cap)}
        if rel.lower().endswith(".svg"): return self.ready(rel, base, slot, room or height)
        if slot == "column": return framed(self, self.photo(rel), self.fmt, charts.slot_width(self.fmt, slot), scale.field(self.fmt))   # in running text
        return self.photo(rel)

    def shown(self, rel):
        """“10 of 50 shown”, when the drawing's author says how many there are in all (`of:`); Griffe counts the ten"""
        if not rel.lower().endswith((".yaml", ".yml")): return ""
        spec = yaml.safe_load(open(os.path.join(self.src, rel), encoding="utf-8"))
        return W.words(self.lang)["shown"].format(diagrams.held(spec), spec["of"]) if spec.get("of") else ""

    def ready(self, rel, base, slot, room):
        """a ready-made drawing, placed as it was drawn: at the size it gives in mm when its place holds that, else as
        large as its place. Its colours and its type sizes are its author's; the audit holds them to the brand"""
        src = os.path.join(self.src, rel); w, h, printed = document.svg_size(src)
        room = room or scale.field(self.fmt) * (0.5 if slot == "exhibit" and self.fmt != "s169" else 1)   # on paper an exhibit stands under its text
        k = min(charts.slot_width(self.fmt, slot) / w, room / h)
        if printed: k = min(k, 1)
        if printed and slot == "full" and self.fmt == "pocket" and k < 1 and w <= charts.slot_width(self.fmt, slot) and h <= scale.room(self.fmt, True): k = 1   # a phone gives each of a pair its own page before it shrinks one: its type stays at its size
        dst = os.path.join(self.out, "assets", f"{base}-ready.svg"); shutil.copyfile(src, dst)
        import pymupdf
        own = pymupdf.open(dst)[0].rect.width * 25.4 / 72   # ink_top measures at the size the reader gives the file
        return {"src": self.rel(dst), "w": round(w * k, 2), "h": round(h * k, 2), "ready": True,
                "top": round(ink_top(dst, metrics.font(brands.load(self.name).file("text")).cap) * w * k / own, 2)}

    def photo(self, rel, width_mm=None):
        base = os.path.splitext(os.path.basename(rel))[0]
        dst = os.path.join(self.out, "assets", f"{base}-{self.fmt}.jpg")
        w, h = tone(os.path.join(self.src, rel), dst, self.brand["photo_tone"]["shadow"], self.brand["photo_tone"]["highlight"],
                    max_px=round((width_mm or scale.FORMATS[self.fmt]["size"][0]) / 25.4 * 300))
        with Image.open(os.path.join(self.src, rel)) as im: px = im.size
        return {"src": self.rel(dst), "ratio": w / h, "px": px, "rel": rel}


# ---------------------------------------------------------------- 4. pages

RATIOS = (16 / 9, 3 / 2, 1, 4 / 5, 3 / 4)   # the five ratios a photograph is framed at (design standard I1)

def frame(ph, fmt, width, room):
    """the frame of a photograph (mm): the nearest of the five ratios to its own, as wide as `width`; when that is
    taller than `room`, the widest whole number of columns that fits. The photograph is cropped from its centre to
    fill it: imagery is made for its frame, roughly, and the frame finishes the job"""
    r = min(RATIOS, key=lambda x: abs(math.log(x / ph["ratio"])))
    g = scale.geometry(fmt); w = width
    if w / r > room:
        fits = [k * g["col"] + (k - 1) * g["gutter"] for k in range(1, g["cols"] + 1) if (k * g["col"] + (k - 1) * g["gutter"]) / r <= room]
        w = fits[-1] if fits else room * r
    return dict(ph, w=round(w, 2), h=round(w / r, 2))


def framed(pics, ph, fmt, width, room):
    """a photograph in its frame, its resolution checked for it"""
    f = frame(ph, fmt, width, room); pics.need(f, f["w"], f["h"]); return f


NUMERIC = re.compile(r"[-+−€$£]?[\d.,\s]+(%|×|x|[kmb]n?)?")

def as_cards(rows, n):
    """a table of four columns or more becomes stacked cards on a phone, unless it is a short-figures table that fits
    the measure as a real table: a name column and figures of a few characters"""
    if n < 4: return False
    if n > 4: return True
    return not (all(NUMERIC.fullmatch(r[k] or "0") and len(r[k]) <= 7 for r in rows for k in range(1, min(n, len(r)))) and all(len(r[0]) <= 14 for r in rows if r))


# what the Typst build lays out so far: page types, and the variants of each (None: every variant). Anything else is
# refused by name, never dropped or half built; the fixtures read this to know what to test (tools/jigs.py)
KINDS = {k: None for k in ("cover title contents first divider feature back text summary statement appendix numbers steps timeline options investment "
                          "case profiles actions figure image matrix table list exercise").split()}

# the label over each page's head: its key in the words table (core/words.py)
NAMED = dict(appendix="appendix", actions="next")   # the two pages that say what they are; a brief, a letter, a memo and a handout say their kind


def under(*said):
    """the parts of a line under a drawing or a table, each a sentence: “10 of 50 shown. Source: risk register, 2026”"""
    return ". ".join(s.rstrip(".") if i < len(said) - 1 and said[-1] else s for i, s in enumerate(said) if s)


def pages(front, items, pics, fmt):
    slide, pocket = fmt == "s169", fmt == "pocket"
    lang = front.get("lang", "en"); t = W.words(lang); human_date = lambda iso: W.human_date(iso, lang)
    sd = scale_data(fmt); MM = 72 / 25.4; u = sd["unit"] / MM
    inner = sd["width"] - 2 * sd["margin"]; field = sd["height"] - sd["hang"] - sd["bottom"]   # the type area's width and the room under a head (mm)
    line = lambda role: sd["sizes"][role] * sd["lh"][role] / MM
    is_drawing = lambda rel: rel.lower().endswith((".yaml", ".yml", ".svg"))
    sourced = lambda d: f"{t['source']}: {tie(d['source'])}" if d.get("source") else ""
    sections = [{"n": f"{i + 1:02d}", "title": tie(x.data["title"]), "lead": tie(x.data.get("lead", ""))}
                for i, x in enumerate(x for x in items if not isinstance(x, document.Flow) and x.type == "divider")]
    out, dividers, thin, section = [], 0, False, ""
    for it in items:
        if isinstance(it, document.Flow):
            blocks = flow(it.text, pics.draw)
            if blocks and out and out[-1]["kind"] in ("appendix", "first", "feature"): out[-1]["blocks"] += blocks   # the text of an appendix, a first page or a feature flows under its head
            elif blocks: out.append({"kind": "flow", "blocks": blocks, "thin": thin})
            continue
        d, k = it.data or {}, it.type; thin = bool(d.get("thin"))
        if k not in KINDS or (KINDS[k] is not None and d.get("variant") and d["variant"] not in KINDS[k]):
            raise SystemExit(f"the Typst build has no page for `{k}`" + (f" ({d['variant']})" if d.get("variant") else "") + " yet")
        p = {"kind": k, "thin": thin, "label": "", "title": tie(d["title"]) if d.get("title") else ""}
        if k == "divider": section = plain(d["title"])
        # the small line over a title: its author's words, else what the page must say of itself, else its section's name, once
        elif k in document.LABELLED: p["label"] = plain(d["label"]) if d.get("label") else t[NAMED[k]] if k in NAMED else section if k in document.HEADED and section != plain(d.get("title", "")) else ""
        if k == "contents":
            p.update(title=t["in_this"].get(front.get("template"), t["in_this_any"]), sections=sections)
        elif k == "first":
            v = d["variant"]; date = human_date(front["date"]); client, secret = (plain(front.get(k, "")) for k in ("client", "confidentiality"))
            facts = ([(t["to"], ", ".join(plain(x) for x in d.get("to", []))), (t["from_"], plain(d.get("from", ""))), (t["cc"], ", ".join(plain(x) for x in d.get("cc", []))), (t["client"], client),
                      (t["date"], date), (t["subject"], plain(d.get("subject", "")))] if v == "memo"
                     else [(t["for_"], plain(d.get("for", ""))), (t["client"], client), (t["from_"], plain(d.get("from", ""))), (t["date"], date)])
            p.update(variant=v, label=t[v] + (" · " + plain(d["session"]) if v == "handout" else "") + (" · " + secret if secret else ""), title=tie(front["title"]), date=" · ".join(x for x in (date, secret) if x),
                     facts=[[a, b] for a, b in facts if b], lead=tie(d.get("lead", "")), to=[plain(x) for x in d.get("to", [])],
                     subject=tie(d.get("subject", "")), name=plain((d.get("signature") or {}).get("name", "")), role=plain((d.get("signature") or {}).get("role", "")),
                     sender=[plain(x) for x in d.get("sender") or pics.brand.get("letterhead") or []], logo=pics.logo(), blocks=[])
        elif k == "feature":
            ph = pics.photo(d["image"])
            p.update(client=plain(front.get("client", "")), lead=tie(d["lead"]), photo=framed(pics, ph, fmt, inner, sd["height"] * (0.3 if pocket else 0.38)),
                     alt=plain(d.get("alt", "")), blocks=[])
        elif k == "figure":
            def one(rel, slot, room, width=inner):
                if not is_drawing(rel): return framed(pics, pics.photo(rel), fmt, width, room)
                return pics.draw(rel, slot, height=room) if slide else pics.draw(rel, slot, height=room if slot == "full" and d.get("variant") == "pair" else None, room=room)
            shown = ""
            if d.get("variant") == "pair":
                room = scale.room(fmt, bool(d.get("source")), pair=True); told = lambda f: under(tie(f.get("caption", "")), pics.shown(f["image"]))
                half = (inner - sd["gutter"]) / 2
                figs = [{"pic": one(f["image"], "half" if slide else "full", room, half if slide else inner), "alt": plain(f.get("alt", "")), "caption": told(f)} for f in d["figures"]]
            else:
                shown = pics.shown(d["image"]); figs = [{"pic": one(d["image"], "full", scale.room(fmt, bool(d.get("source") or shown))), "alt": plain(d.get("alt", "")), "caption": ""}]
            p.update(figures=figs, source=under(shown, sourced(d)), variant=d.get("variant", "single"))
        elif k == "image":
            ph = pics.photo(d["image"]); wide = ph["ratio"] > 1.01
            if slide: ph = pics.need(dict(ph, w=sd["width"], h=sd["height"]) if wide else dict(ph, w=sd["height"] * 4 / 5, h=sd["height"]), sd["width"] if wide else sd["height"] * 4 / 5, sd["height"])
            else: ph = framed(pics, ph, fmt, inner, sd["height"] - sd["top"] - sd["bottom"] - 16)
            p.update(photo=ph, alt=plain(d.get("alt", "")), caption=tie(d.get("caption", "")), wide=wide)
        elif k == "matrix":
            size = int(d["variant"][0]); cells = {}
            for x in d["items"]: cells.setdefault((int(x["x"]), int(x["y"])), []).append({"label": plain(x["label"]), "hl": str(x.get("highlight", "")).lower() in ("true", "yes")})
            grid = [[cells.get((x, y), []) for x in range(1, size + 1)] for y in range(size, 0, -1)]
            g = scale.geometry(fmt); cols = {"pocket": 4, "s169": 9}.get(fmt, 10)
            wmm = cols * g["col"] + (cols - 1) * g["gutter"] - 0.2
            axes = 0 if slide else line("caption") + 4                              # the y axis's name over the drawing (a slide's runs up its edge)
            note = 0 if slide or not d.get("note") else 3 * line("small") + 4
            hmm = field - axes - note if not pocket else min(field - axes, wmm * 1.1)   # a phone's matrix page flows: the drawing first, its key and its note under it
            svg, key = diagrams.matrix(grid, pics.name, fmt, wmm, hmm, (plain(d["x"]["low"]), plain(d["x"]["high"]), plain(d["y"]["low"]), plain(d["y"]["high"])),
                                       xname=plain(d["x"]["label"]), yname=plain(d["y"]["label"]) if slide else "")
            if key and fmt in ("a4", "letter"):   # the key stands under the drawing in two columns: the drawing is made again for the room that leaves
                hmm -= (len(key) + 1) // 2 * (line("small") + 0.4 * u + 1) + u
                svg, key = diagrams.matrix(grid, pics.name, fmt, wmm, hmm, (plain(d["x"]["low"]), plain(d["x"]["high"]), plain(d["y"]["low"]), plain(d["y"]["high"])), xname=plain(d["x"]["label"]))
            dst = os.path.join(pics.out, "assets", f"matrix-{len(out)}-{fmt}.svg"); open(dst, "w", encoding="utf-8").write(svg); pics.drawn(f"matrix “{plain(d['title'])[:30]}”", svg, dst)
            w, h = (float(x) for x in re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', svg).groups())
            p.update(pic={"src": pics.rel(dst), "w": w, "h": h}, key=[[str(a), plain(b), bool(c)] for a, b, c in (key or [])], ylabel=plain(d["y"]["label"]), note=tie(d.get("note", "")),
                     alt="; ".join(i["label"] + (" (highlighted)" if i["hl"] else "") for row in grid for cell in row for i in cell))
        elif k == "table":
            cols = [plain(c) for c in d["columns"]]; rows = [[plain(c) for c in r] for r in d["rows"]]
            p.update(columns=cols, rows=rows, numeric=[figures([r[c].strip() or "0" for r in rows if c < len(r)], NUMERIC) for c in range(len(cols))], records=d.get("records") == "true", form=balance.record_form(cols, rows, fmt, pics.name) if d.get("records") == "true" else None,
                     cards=pocket and as_cards(rows, len(cols)), source=under(t["shown"].format(len(rows), d["of"]) if d.get("of") else "", sourced(d)))
        elif k == "list":
            p["items"] = [{"meta": plain(x.get("meta", "")), "title": tie(x["title"]), "text": tie(x.get("text", ""))} for x in d["items"]]
        elif k == "exercise":
            p.update(prompt=tie(d["prompt"]), instructions=[tie(x) for x in d.get("instructions", [])], lines=int(d.get("lines", 8)))
        elif k == "cover":
            # the version and the confidentiality stand by the date where no title page follows to say them
            more = [] if any(getattr(x, "type", None) == "title" for x in items) else [f"{t['version']} {plain(front['version'])}" if front.get("version") else "", plain(front.get("confidentiality", ""))]
            p.update(title=tie(front["title"]), subtitle=tie(front.get("subtitle", "")), client=plain(front.get("client", "")),
                     date=" · ".join(x for x in [human_date(front["date"]), *more] if x), authors=[plain(a) for a in front.get("authors", [])],
                     photo=pics.need(pics.photo(d["image"]), *((sd["width"] * 0.53, sd["height"]) if slide else (sd["width"], sd["width"] * 2 / 3))) if d.get("image") else None,
                     alt=plain(d.get("alt", "")), logo=pics.logo())
        elif k == "summary":
            p["items"] = [tie(x) for x in d["items"]]
        elif k == "statement":
            quote = d.get("variant") == "quote"; who = d.get("attribution") or {}
            p.update(text=tie("“" + plain(d["text"]) + "”" if quote else d["text"]), variant=d.get("variant", "thesis"),
                     name=plain(who.get("name", "")), role=plain(who.get("role", "")))
        elif k == "title":
            rows = [(t["client"], front.get("client")), (t["date"], human_date(front["date"])), (t["version"], front.get("version")),
                    (t["confidentiality"], front.get("confidentiality")), (t["authors"], ", ".join(front.get("authors", []))), (t["distribution"], d.get("distribution"))]
            p.update(title=tie(front["title"]), rows=[[a, plain(b)] for a, b in rows if b])
        elif k == "divider":
            dividers += 1
            ph = pics.photo(d["image"]) if d.get("variant") == "image" else None
            if ph: ph = dict(ph, w=sd["height"] * 4 / 5, h=sd["height"]) if slide else dict(ph, w=sd["width"], h=round(sd["width"] * 2 / 3, 2))   # a slide: a 4:5 panel off the right edge; a page: 3:2 across its top
            if ph: pics.need(ph, ph["w"], ph["h"])
            p.update(numeral=f"{dividers:02d}", lead=tie(d.get("lead", "")), photo=ph, alt=plain(d.get("alt", "")))
        elif k == "appendix":
            if out and out[-1]["kind"] == "appendix":   # an appendix block after another runs on under the same head, its title a subhead
                out[-1]["blocks"].append({"t": "h", "level": 2, "text": p["title"]})
                if d.get("variant") == "glossary": out[-1]["blocks"].append({"t": "terms", "items": [{"term": plain(x["term"]), "definition": tie(x["definition"])} for x in d["terms"]]})
                continue
            p["blocks"] = []
            if d.get("variant") == "glossary": p["blocks"].append({"t": "terms", "items": [{"term": plain(x["term"]), "definition": tie(x["definition"])} for x in d["terms"]]})
        elif k == "text":
            p.update(text=runs(d["text"]), pic=pics.draw(d["exhibit"]["image"], "exhibit") if d.get("exhibit") else None,
                     alt=plain((d.get("exhibit") or {}).get("alt", "")), caption=under(tie((d.get("exhibit") or {}).get("caption", "")), pics.shown((d.get("exhibit") or {}).get("image", ""))))
        elif k == "numbers":
            p["items"] = [{"value": plain(x["value"]), "label": tie(x["label"]), "source": plain(x.get("source", ""))} for x in d["items"]]
        elif k == "steps":
            p["items"] = [{"title": tie(x["title"]), "text": tie(x.get("text", ""))} for x in d["items"]]
        elif k == "timeline":
            p["items"] = [{"date": plain(x["date"]).replace(" ", NBSP), "title": tie(x["title"]), "text": tie(x.get("text", ""))} for x in d["items"]]
        elif k == "options":
            p.update(criteria=[plain(c) for c in d["criteria"]],
                     items=[{"name": plain(x["name"]), "summary": tie(x.get("summary", "")), "values": [plain(v) for v in x["values"]],
                             "recommended": bool(x.get("recommended"))} for x in d["items"]])
        elif k == "investment":
            p.update(phases=[{"name": plain(x["name"]), "fee": plain(x["fee"]), "text": tie(x.get("text", ""))} for x in d["phases"]],
                     total=plain(d.get("total", "")), terms=tie(d.get("terms", "")), valid_until=human_date(d["valid_until"]) if d.get("valid_until") else "")
        elif k == "case":
            ex = d.get("exhibit")
            p.update(client=plain(d.get("client", "")), parts=[(t["context"], tie(d["context"])), (t["action_taken"], tie(d["action"])), (t["result"], tie(d["result"]))],
                     pic=pics.draw(ex["image"], "exhibit") if ex else None, alt=plain((ex or {}).get("alt", "")),
                     caption=tie((ex or {}).get("caption", "")), source=under(pics.shown((ex or {}).get("image", "")), plain((ex or {}).get("source", ""))))
        elif k == "profiles":
            p["people"] = [{"name": plain(x["name"]), "role": plain(x.get("role", "")), "bio": tie(x.get("bio", "")),
                            "photo": pics.need(pics.photo(x["image"], 60), *((18, 22.5) if pocket else (43.5, 54.4) if slide else (41.6, 52))) if x.get("image") else None,
                            "alt": plain(x.get("alt", ""))} for x in d["people"]]
        elif k == "actions":
            p["items"] = [{"action": tie(x["action"]), "owner": plain(x["owner"]), "date": plain(x["date"]).replace(" ", NBSP)} for x in d["items"]]
        elif k == "back":
            p.update(closing=tie(d.get("closing", "")), contact=[plain(c) for c in d.get("contact", [])], legal=tie(d.get("legal", "")), logo=pics.logo())
        out.append(p)
    return out


def structure(pgs, fmt=None):
    """what the measure tool needs to tell one element's lines from the next: every text the pages hold, each as one
    block, with the page it belongs to and whether it is running text; and the headings that stand over a hang line.
    Read from the data, not from the layout: an element is whatever was handed to the page as one string"""
    blocks, heads, subs, notes, names = [], [], [], [0], []
    opened = {p.get("title") for p in pgs if p["kind"] == "first"}   # (a title page and a first page in one document, as the page library has: the title is hung on neither)
    def letter(n):   # a note's mark, as the page numbers it: a … z, aa, ab …
        out = ""
        while n: n, r = divmod(n - 1, 26); out = chr(97 + r) + out
        return out
    def walk(v, sec, running=False):
        if isinstance(v, str):
            if v.strip() and not v.startswith("/"): blocks.append([v, running, sec])
        elif isinstance(v, list):
            if v and all(isinstance(x, dict) and ("s" in x or "note" in x) for x in v):   # runs: one paragraph, its note marks in it, and each note a text of its own that opens on its mark
                text, after = "", []
                for x in v:
                    if "note" in x:
                        notes[0] += 1; text += letter(notes[0]); after.append(letter(notes[0]) + " " + "".join(y.get("s", "") for y in x["note"]))
                    else: text += x["s"]
                blocks.append([text, running, sec])
                for t in after: blocks.append([t, True, sec])   # a note is reading text: it rags as running text does
            else:
                for x in v: walk(x, sec, running)
        elif isinstance(v, dict):
            if v.get("t") == "h": subs.append(v["text"])
            if v.get("t") in ("records", "table") or v.get("kind") == "table": names.extend(r[0] for r in v["rows"] if v.get("t") == "records" or v.get("records") is True or len(r[0].split()) <= 3)   # what a row is about: two or three words have one place to break, or two; an entry of records has its name set as even as it can be
            for k, x in v.items():   # paragraphs and the items of a list are running text
                if k not in ("kind", "t", "pic", "photo", "alt", "variant"): walk(x, sec, running or (v.get("t") == "p" and k == "runs") or (v.get("t") == "list" and k == "items") or (v.get("kind") == "text" and k == "text"))   # and a slide's point
    for i, p in enumerate(pgs, 1):
        walk(p, i)
        if p["kind"] == "flow" and p["blocks"] and p["blocks"][0]["t"] == "h": heads.append(p["blocks"][0]["text"])
        elif p.get("title") and p["kind"] not in ("cover", "divider", "first", "feature", "image") and not (p["kind"] == "title" and (fmt == "pocket" or p["title"] in opened)): heads.append(p["title"])   # a page that composes itself hangs nothing
    maps = []
    def charted(v):
        if isinstance(v, dict) and "map" in v: maps.append(v["map"])
        for x in v.values() if isinstance(v, dict) else v if isinstance(v, list) else (): charted(x)
    charted(pgs)
    flowing = {p["blocks"][0]["text"] for p in pgs if p["kind"] == "flow" and p["blocks"] and p["blocks"][0]["t"] == "h"}
    return {"blocks": blocks, "heads": heads, "fixed": [h for h in heads if h not in flowing], "subs": subs, "maps": maps, "names": names}


def brand_data(name):
    """what the page needs of a brand: its colours by role, its four faces (family, weight, cap height, whether it has an
    italic), the side bearings of each cut, its tracking, what it allows"""
    b = brands.load(name); b.named()
    faces = {role: {"family": f["family"], "weight": f["weight"], "italic": bool(f.get("italic")), "strong": bool(f.get("strong")), "cap": round(metrics.font(b.file(role)).cap, 4)} for role, f in b.faces.items()}
    return {"name": b.cfg.get("name", name), "colors": b.colors(), "faces": faces, "lsb": bearings(b), "strong": b.strong, "tracking": b.tracking(),
            "tracking_display": b.tracking("tracking-display"), "can": b.can, "gestures": b.cfg.get("gestures") or {}}, b.fonts_dir


def bearings(b):
    """{"family/weight": {character: left side bearing in ems}} for the upright cuts: how far a line's first letter
    starts its ink right of its origin, so the page can stand the ink of a display line on its column line"""
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import ControlBoundsPen
    out = {}
    for fam, w, italic, path in b.cuts():
        if italic: continue
        font = TTFont(path); cmap = font.getBestCmap(); upm = font["head"].unitsPerEm; gs = font.getGlyphSet()
        def left(g):   # the glyph's leftmost ink, None for a glyph that draws nothing
            if "glyf" in font: return font["glyf"][g].xMin if getattr(font["glyf"][g], "numberOfContours", 0) != 0 else None
            pen = ControlBoundsPen(gs); gs[g].draw(pen)
            return pen.bounds[0] if pen.bounds else None
        out[f"{fam.lower()}/{w}"] = {chr(c): round(left(g) / upm, 4) for c, g in cmap.items()
                                     if (33 <= c < 127 or c in (0x2212, 0x20AC, 0xC9, 0xC0, 0xC7)) and left(g) is not None}
    return out


def scale_data(fmt):
    g = scale.geometry(fmt); s = dict(scale.FORMATS[fmt]["scale"]); s.update(scale.ROLES[fmt])
    lh = dict(scale.LINE_HEIGHT); lh.update(scale.LINE_HEIGHT_SLIDE if fmt == "s169" else {})
    head = scale.HEAD[fmt] + (scale.SLIDE_HEAD if fmt == "s169" else 0)
    return {"fmt": fmt, "width": g["width"], "height": g["height"], "margin": g["margin"], "gutter": g["gutter"], "col": g["col"],
            "cols": g["cols"], "sizes": s, "lh": lh, "unit": scale.SLIDE_LINE if fmt == "s169" else scale.unit(fmt),
            "top": scale.MARGIN_TOP[fmt], "bottom": scale.MARGIN_BOTTOM[fmt], "hang": scale.MARGIN_TOP[fmt] + head, "head": head,
            "head_lines": 2 if fmt == "s169" else scale.head_lines(fmt)}


def adrift(v, sc):
    """is a margin note anywhere but whole on its call's page, in the margin's first column?"""
    return v["at"] != v["page"] or abs(v["x"] - sc["margin"]) > 0.5 or v["x"] + v["w"] > sc["width"] or v["y"] < 0 or v["y"] + v["h"] > sc["height"]


def read_back(main, inputs, sc):
    """what the pages said about themselves, from one query of the same compile: content taller than its place and margin
    notes drawn off their page (`over`), texts that cannot set clean in their column (`copy`), every place a short text is set in (`slots`), and the first
    PDF page of each page of the data (`starts`)"""
    import typst
    marks = json.loads(typst.query(main, "metadata", **inputs))
    over, copy, slots, starts, dp = [], [], [], {}, None
    for m in marks:
        lab, v = m.get("label"), m.get("value")
        if lab == "<overflow>": over.append(f"page {v['page']}: content is {v['over']} mm taller than its place")
        elif lab == "<copy>": copy.append(f"page {v['page']}: “{v['text']}”: {v['why']}")
        elif lab == "<note>" and adrift(v, sc): over.append(f"page {v['page']}: note {v['mark']} is not whole in the margin → shorten the notes on this page, or move the note's call to another sentence")
        elif lab == "<slot>": slots.append(v)
        elif lab == "<dp>": dp = v
        elif lab == "<at>" and dp is not None and dp not in starts: starts[dp] = v
    return dict(over=over, copy=list(dict.fromkeys(copy)), slots=slots, starts=starts)


def carried(pdf, sc):
    """how many lines of text a document sets after its first page: the notes, the running name and the folio are none"""
    import pymupdf
    small, foot = sc["sizes"]["body"] - 0.3, (sc["height"] - sc["bottom"]) * 72 / 25.4
    return sum(len({round(l["bbox"][3]) for b in page.get_text("dict")["blocks"] for l in b.get("lines", ()) if l["bbox"][3] < foot + 2 and max(s["size"] for s in l["spans"]) >= small})
               for page in list(pymupdf.open(pdf))[1:])


def lay_out(data, base, fonts_dir, t0=None):
    """data to PDF, one compile: writes <base>.json, <base>.structure.json and <base>.pdf, and returns what was built:
    what the pages said about themselves, and what the audit and the measure tool read from the PDF. The seam every
    fixture uses: pages handed over as data"""
    import typst, audit, measure
    t0 = t0 or time.time(); fmt = data["scale"]["fmt"]
    json.dump(data, open(base + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(dict(structure(data["pages"], fmt), brand=data.get("brand_name", "neutral")), open(base + ".structure.json", "w", encoding="utf-8"), ensure_ascii=False)
    t1 = time.time()
    drawn = signs.make(brands.load(data.get("brand_name", "neutral")), os.path.join(os.path.dirname(base), "assets", "signs"))
    inputs = dict(root=_root[0], font_paths=[fonts_dir] + ([drawn] if drawn else []), ignore_system_fonts=True, sys_inputs={"data": rooted(base + ".json")})
    typst.compile(MAIN, output=base + ".pdf", pdf_standards=["ua-1"], **inputs)   # tagged for assistive technology: Typst refuses the compile when a rule of PDF/UA-1 is not met
    t2 = time.time()
    r = dict(fmt=fmt, pdf=base + ".pdf", data_s=t1 - t0, typst_s=t2 - t1, kinds=[p["kind"] for p in data["pages"]], **read_back(MAIN, inputs, data["scale"]))
    r["audit"] = audit.audit(base + ".pdf")[0]; r["measured"] = list(measure.measure(base + ".pdf"))
    return r


def build(path, formats=None, out=None, quiet=False, check=True, strict=False):
    """every format of a document. Returns one result a format; `stops` is what the build fails on (a page that cannot
    hold its content, a drawing or a photograph that fails its gate, an audit error), `notes` what it finishes with
    (copy notes; --strict fails on those too). check=False builds a document the validator would refuse for its order
    (a page library sets every page kind side by side)"""
    path = os.path.abspath(path)
    issues = [i for i in document.check(path)] if check else []
    if issues:
        for i in issues: print("  ✗", i.text(os.path.basename(path)))
        raise SystemExit(1)
    front, items, _ = document.parse(path)
    front.pop("_keys", None); front.pop("_src", None)
    out = out or os.path.join(os.path.dirname(path), "build")
    os.makedirs(out, exist_ok=True)
    brand = brands.load(front["brand"]).cfg; set_root(out, brands.load(front["brand"]).dir)
    bdata, fonts_dir = brand_data(front["brand"])
    said_ = remarks.of(front, items, os.path.dirname(path))
    if said_ and not quiet: print("\n".join(f"   · remark: {w}" for w in said_))
    results = []
    for fmt in formats or front["formats"]:
        t0 = time.time()
        pics = Pictures(os.path.dirname(path), out, brand, front["brand"], fmt, front.get("lang", "en"))
        data = {"scale": scale_data(fmt), "brand": bdata, "brand_name": front["brand"],
                # an editorial and a letter read as prose (design standard T10); an editorial's paragraphs run on, indented
                "reading": front.get("template") in ("editorial", "letter"), "indent": front.get("template") == "editorial", "lang": front.get("lang", "en"), "words": {k: v for k, v in W.words(front.get("lang", "en")).items() if isinstance(v, str)},
                "title": plain(front["title"]),
                "authors": [plain(a) for a in front.get("authors", [])], "date": str(front["date"]),
                "pages": pages(front, items, pics, fmt)}
        r = lay_out(data, os.path.join(out, f"document-{fmt}"), fonts_dir, t0)
        said = {int(re.search(r"page (\d+)", m).group(1)) for m in r["copy"] + r["over"]}
        r["stops"] = r["over"] + list(dict.fromkeys(pics.fails)) + [f"{cid} {msg}" for cid, msg in r["audit"] if not (cid in ("L1", "L2") and re.search(r"page (\d+)", msg) and int(re.search(r"page (\d+)", msg).group(1)) in said)]
        r["notes"] = list(r["copy"])
        # a thin page its author has accepted, with a reason (`thin:` on its block, or on the block its text follows), is not said again
        holds = lambda pg: max((dp for dp, at in r["starts"].items() if at <= pg), key=r["starts"].get, default=None)   # the page of the data a page of the PDF was laid out from
        said = [(pg, msg, (dp := holds(pg)) is not None and data["pages"][dp].get("thin")) for cid, pg, msg in r["measured"] if cid == "Q5"]
        r["thin"] = [f"page {pg}: {msg}" for pg, msg, ok in said if not ok]; r["accepted"] = [pg for pg, _, ok in said if ok]
        # a brief says how far it runs on, and on paper, past the pages it may take, what to do
        most = document.TEMPLATES[front["template"]].get("flow", {}).get("max_pages"); r["carried"] = carried(r["pdf"], data["scale"]) if most else 0
        r["remarks"] = said_; results.append(r)
        if not quiet:
            import pymupdf
            ok = not r["stops"] and not (strict and r["notes"])
            n = len(pymupdf.open(r["pdf"]))
            print(f"{os.path.relpath(r['pdf'], ROOT)} [{fmt}]: {n} page{'' if n == 1 else 's'}" + (" ok" if ok and not r["notes"] else "")
                  + (f", {r['carried']} line{'' if r['carried'] == 1 else 's'} past page 1" if r["carried"] else "")
                  + (f"\n   · length: {n} pages, at most {most} in a {front['template']} → {document.TEMPLATES[front['template']]['flow']['instead_pages']}" if most and n > most and fmt != "pocket" else "")
                  + "".join(f"\n   ✗ {w}" for w in r["stops"]) + "".join(f"\n   · copy: {w}" for w in r["notes"]) + "".join(f"\n   · thin: {w}" for w in r["thin"]))
    return results


USAGE = """Build a Griffe document: check it, lay it out, read the result back.

    uv run --frozen python core/build.py report/document.md                     every format the document names
    uv run --frozen python core/build.py report/document.md --formats a4,pocket only these
    uv run --frozen python core/build.py report/document.md --brands ~/brands   a brand kept in a folder of your own
    uv run --frozen python core/build.py report/document.md --strict            a copy note stops the build too

The PDFs are written to build/ beside the document. Each format prints one line, then what to change:
  ✗  the build stops here: the page cannot hold its content, a drawing or a photograph failed its gate, or the
     audit found a fault. Each line names the page and what to change (the copy, the template, the picture).
  ·  copy: a short text that sets with a short line. The PDF is written; reword the text to make it clean.
  ·  remark: a label that says what the title says, or only what kind of page it is; a title that names another row
     than the red one, or counts more cells than are red. By its line in the document. Allowed; read it once more.
  ·  thin: a page that uses little of its field, or carries only the end of the text before it. Allowed; accept one for
     good with `thin: <why>` on its block, or on the block the text follows.
A document the validator refuses is not built: each issue is printed with its line and its fix.

Exit codes: 0 built clean (copy notes allowed unless --strict), 1 something to change (validator issues, stops,
or copy notes with --strict), 2 usage or a file that cannot be read."""


def main(argv):
    if not argv or "--help" in argv or "-h" in argv: print(USAGE); return 0 if argv else 2
    argv = list(argv); fm = None
    for i, a in enumerate(argv):   # --formats a4,pocket or --formats=a4,pocket; --brands DIR or --brands=DIR
        if a in ("--formats", "--brands") and i + 1 >= len(argv): print(f"{a} needs a value\n\n{USAGE}", file=sys.stderr); return 2
        if a == "--formats": fm = argv[i + 1].split(","); argv[i + 1] = "--"
        elif a.startswith("--formats="): fm = a.split("=", 1)[1].split(",")
        elif a == "--brands": brands.also(argv[i + 1]); argv[i + 1] = "--"   # a folder that holds brands (each a folder of its own)
        elif a.startswith("--brands="): brands.also(a.split("=", 1)[1])
    odd = [a for a in argv if a.startswith("--") and a.split("=")[0] not in ("--", "--formats", "--brands", "--strict", "--library")]
    files = [a for a in argv if not a.startswith("--")]
    if odd or len(files) != 1: print((f"unknown option {odd[0]}" if odd else "name one document.md") + f"\n\n{USAGE}", file=sys.stderr); return 2
    if not os.path.isfile(files[0]): print(f"{files[0]}: no such file", file=sys.stderr); return 2
    bad = [f for f in fm or [] if f not in scale.FORMATS]
    if bad: print(f"--formats: `{bad[0]}` is not a format; the formats are {', '.join(scale.FORMATS)}", file=sys.stderr); return 2
    strict = "--strict" in argv
    res = build(files[0], fm, check="--library" not in argv, strict=strict)   # (--library: a page library sets every kind side by side, against its template's order)
    # the build stops on what a page cannot do, and names it: the copy, the template or the picture is changed to fit.
    # A copy note (a text that sets with a short line) lets it finish; --strict stops on those too
    return 1 if any(r["stops"] or (strict and r["notes"]) for r in res) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
