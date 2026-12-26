"""Bluewaves — Griffe Studio · the measured criteria of the design standard, read from a printed PDF.

    uv run --frozen python core/measure.py file.pdf [file.pdf …] [--list]

The audit (core/audit.py) answers pass or fail on what can never be allowed. This tool measures what a jury
judges by eye but a printed file can answer in points: where each page's first ink stands against the hang line,
where each display line's ink stands against its column line, how full each line of a short block is, how much of
its field a fixed page uses, and how far a page of running text ends above its foot. Each criterion has the
threshold the design standard pins (docs/design-standard.md, "Measured criteria"); every miss is listed with its
page and its measure, so a change that moves a page off the system is seen before anyone reviews it.

Criteria (ids as in the standard; Q for quantity, apart from the design criteria's letters):
  Q1 hang     the first ink under a fixed page's head (a rule, a photograph, a cap height) stands on the hang line, ±0.75 pt
  Q2 ink      every line of display type (heading size and up) stands its ink on a column line, ±0.75 pt
  Q3 hole     no line before the last of a short block fills under 70 % of the block's longest line, unless it ends a sentence
  Q4 short    the last line of a short block fills a third of its longest line or more, unless it is a sentence of its own
  Q5 fill     a fixed page on paper uses a quarter of its field or more
  Q6 foot     a page of running text that continues overleaf ends within three lines of its foot (notes excepted, and an entry of records, never cut;
              four when the page ends on a paragraph's last line, the gap under it counted; six when the next page
              opens on a heading, which takes its space and its first lines with it)
  Q7 strand   running text never leaves a page on a heading: a heading stands with the text it announces
  Q8 alone    a paragraph that runs over two pages leaves two lines or more on each

A short block is one element's lines (the build's HTML beside the PDF says which lines are one paragraph, so a date
over a signature is two blocks, never one with a hole): display text below heading size, key-figure labels and the
short blocks T5b names, four lines at most. Running text, a paragraph of the reading flow, rags by nature and is left
to its own rules.
"""
import os, re, sys, json
import pymupdf
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "core"))
import scale, brand as brands, metrics as _metrics

MMPT = 72 / 25.4
import words as _words
CONTINUED = {w["continued"] for w in _words.WORDS.values()}   # the running foot's continuation mark, in every language the build writes
TOL_HANG, TOL_INK, HOLE, SHORT, FILL, FOOT_LINES = 0.75, 0.75, 0.70, 1 / 3, 0.25, 3

_fonts = {}
_brand = ["neutral"]   # the brand of the PDF being measured (measure() sets it from the structure file)
def font(name):
    """(lsb table, cmap, unitsPerEm, cap height ratio) for a font named as the PDF names it ("ABCDEF+InterText-Medium"):
    the brand's cut with that PostScript name"""
    key = (_brand[0], re.sub(r"^[A-Z]{6}\+", "", name).replace("-", "").lower())
    if key in _fonts: return _fonts[key]
    files = {n.replace("-", "").lower(): f for n, f in brands.load(_brand[0]).named().items()}
    f = files.get(key[1]) or files.get(key[1] + "regular") or next((v for k, v in sorted(files.items()) if len(key[1]) >= 12 and k.startswith(key[1])), None)   # a PDF may cut a long name short ("NewsreaderDisplay-Regula")
    if not f: _fonts[key] = None; return None
    t = TTFont(f); upm = t["head"].unitsPerEm
    _fonts[key] = (t["hmtx"], t.getBestCmap(), upm, _metrics.cap_height(t))
    return _fonts[key]


def ink_left(span, ch):
    """the x where a character's ink starts: its origin plus its left side bearing at the span's size"""
    f = font(span["font"])
    if not f or ord(ch["c"]) not in f[1]: return ch["origin"][0]
    return ch["origin"][0] + f[0][f[1][ord(ch["c"])]][1] / f[2] * span["size"]


def cap_top(span):
    f = font(span["font"]); r = f[3] if f else 0.72
    return span["origin"][1] - r * span["size"]


BLOCKS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd", "figcaption", "blockquote", "td", "th", "caption"}
VOID = {"br", "img", "meta", "link", "hr", "input", "wbr", "col", "source", "area", "base"}
strip = lambda t: re.sub(r"[^0-9a-zà-ÿ\x00]", "", t.lower())   # \x00 marks a line the author broke by hand


def paragraphs(pdf_path):
    """[(text, running, section)] for the build the PDF was printed from, read from the structure file beside it
    ({"blocks": [[text, running, section]], "heads": [text], "subs": [text]}); None when there is none"""
    j = pdf_path[:-4] + ".structure.json"
    if not os.path.isfile(j): return None
    d = json.load(open(j, encoding="utf-8"))
    out_names[pdf_path] = {strip(t) for t in d.get("names", [])}
    out_heads[pdf_path] = {strip(t) for t in d.get("heads", [])}
    out_fixed[pdf_path] = {strip(t) for t in d.get("fixed", [])}
    out_subs[pdf_path] = {strip(t) for t in d.get("heads", []) + d.get("subs", [])}
    return [(strip(t), bool(r), int(sec)) for t, r, sec in d["blocks"] if strip(t)]


out_names = {}   # {pdf: the names of tables' rows}, read with the paragraphs
out_heads = {}   # {pdf: headings the build stood on the hang line}, read with the paragraphs
out_fixed = {}   # {pdf: the titles of its fixed pages, with a label over them or without}, read with the paragraphs
out_subs = {}    # {pdf: every heading of the document}, read with the paragraphs


def reblock(lines):
    """the page's lines numbered by the column of text they stand in, not by the block the PDF reader put them in: the
    reader starts a new block wherever the line pitch is generous (1.6 of the size, as small and body text are set),
    so a short block of three such lines came as three blocks of one line and was never measured. Lines share a block
    when they share a left edge, a size and a face, and follow each other within 2.2 of their size. The structure then
    tells one element's lines from the next (groups)"""
    order = sorted(lines, key=lambda x: (round(x[1]["bbox"][0]), x[1]["bbox"][1]))
    out, n, prev = [], 0, None
    for _, l, sp in order:
        s = sp[0]
        same = prev is not None and abs(l["bbox"][0] - prev[0]["bbox"][0]) < 1.5 and abs(s["size"] - prev[1]["size"]) < .1 \
            and s["font"] == prev[1]["font"] and 0 < s["origin"][1] - prev[1]["origin"][1] <= 2.2 * s["size"]
        if not same: n += 1
        out.append((n, l, sp)); prev = (l, s)
    return out


def groups(lines, paras):
    """the lines of one PDF block split into the elements they come from: [(lines, running)]; without the HTML, the
    block is one group"""
    if paras is None: return [(lines, False)]
    out, cur, acc, cands = [], [], "", []
    for item in lines:
        t = strip("".join(c["c"] for s in item[1] for c in s["chars"]))
        keep = [b for b in cands if acc + t in paras[b][0]] if cur and t else []
        if keep: cur.append(item); acc += t; cands = keep; continue
        if cur: out.append((cur, bool(cands) and all(paras[b][1] for b in cands)))
        cur, acc = [item], t; cands = [b for b, x in enumerate(paras) if t and t in x[0]]
    if cur: out.append((cur, bool(cands) and all(paras[b][1] for b in cands)))
    return out


def section_of(text, paras):
    """the block (its section, in document order) a line of text comes from, or None when the HTML cannot tell"""
    t = strip(text)
    if paras is None or len(t) < 20: return None   # a short label may recur in another block
    secs = {x[2] for x in paras if t in x[0]}
    return secs.pop() if len(secs) == 1 else None


def flow_lines(page, sc, foot):
    """a page's lines of text above its foot, top to bottom, notes and labels aside: [(line, spans)]"""
    out = []
    for b in page.get_text("rawdict")["blocks"]:
        for l in b.get("lines", []):
            sp = [s for s in l["spans"] if "".join(c["c"] for c in s["chars"]).strip()]
            if sp and sp[0]["size"] > sc["caption"] + .1 and sp[0]["origin"][1] < foot + 1 and abs(l["dir"][0] - 1) < .01: out.append((l, sp))
    return sorted(out, key=lambda x: (round(x[1][0]["origin"][1]), x[0]["bbox"][0]))


def fmt_of(path):
    """the format, from the first page's size (the file's name is not evidence)"""
    r = pymupdf.open(path)[0].rect
    f = scale.format_of(r.width, r.height)
    if not f: raise SystemExit(f"{path}: {r.width:.0f} × {r.height:.0f} pt is not a Griffe format")
    return f


def columns(fmt):
    g = scale.FORMATS[fmt]; W = g["size"][0]; mg, gut, n = g["margin"], g["gutter"], g["cols"]
    col = (W - 2 * mg - (n - 1) * gut) / n
    return [(mg + k * (col + gut)) * MMPT for k in range(n)]


def hang(fmt):
    # the line a page's content starts on under its head: one definition for the build, the stylesheet and this tool
    return scale.HANG[fmt] * MMPT if fmt in scale.HANG and fmt != "s169" else None


def measure(path):
    fmt = fmt_of(path); doc = pymupdf.open(path); sc = scale.FORMATS[fmt]["scale"]; _brand[0] = brands.of_pdf(path).name
    cols = columns(fmt); H = hang(fmt); out = []; paras = paragraphs(path)
    g = scale.FORMATS[fmt]; area = (g["size"][0] - 2 * g["margin"]) * MMPT   # the type area's width
    page_h = doc[0].rect.height; foot = page_h - scale.MARGIN_BOTTOM[fmt] * MMPT   # the type area's foot
    pitch = sc["body"] * scale.LINE_HEIGHT["body"]
    for pno, page in enumerate(doc, 1):
        d = page.get_text("rawdict")
        lines = []
        for b in d["blocks"]:
            for l in b.get("lines", []):
                sp = [s for s in l["spans"] if "".join(c["c"] for c in s["chars"]).strip()]
                if sp: lines.append((b["number"], l, sp))
        if not lines: continue
        if paras is not None: lines = reblock(lines)
        spans = [s for _, _, sp in lines for s in sp]
        label = next((s for s in spans if abs(s["size"] - sc["caption"]) < .1 and "".join(c["c"] for c in s["chars"]).strip().isupper() and s["origin"][1] < page_h / 3), None)
        head = next((s for s in spans if abs(s["size"] - sc["heading"]) < .1 and label and 0 < s["origin"][1] - label["origin"][1] < sc["heading"] * 2.5), None)
        if not head:   # a title without a label over it: the build says which texts are titles
            said = lambda sp: strip("".join(c["c"] for s in sp for c in s["chars"]))
            top = next((sp for _, _, sp in lines if abs(sp[0]["size"] - sc["heading"]) < .1), None)
            if top and top[0]["origin"][1] < page_h / 3 and said(top) and any(h.startswith(said(top)) for h in out_fixed.get(path, ())): head = top[0]
        imgs = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
        full_bleed = any(r.get_area() > page.rect.get_area() / 3 for r in imgs)
        # Q1 — hang: on a fixed page (a label, then a heading) the first ink below the heading's last line
        heads = [s for s in spans if abs(s["size"] - sc["heading"]) < .1]
        quote = any("“" in "".join(c["c"] for c in s["chars"]) for s in heads)   # a voice page: the quote is the page, composed on its own
        masthead = any(dr.get("fill") and dr["rect"].height > 3 and dr["rect"].width > 40 and dr["rect"].y1 < page_h * 0.3 and dr["rect"].height < 12 and dr["rect"].y0 > 1 for dr in page.get_drawings())   # a cover or a letter's masthead: its own composition
        hung = paras is None or strip("".join(c["c"] for s in heads for c in s["chars"])) in out_heads.get(path, set())   # a page the template hangs (a title page or a feature composes its own)
        if H and head and hung and not full_bleed and not quote and not masthead and fmt != "s169":
            hb = head["origin"][1]   # the heading's last line: heading-size lines that follow on its pitch
            for s in sorted(heads, key=lambda s: s["origin"][1]):
                if 0 < s["origin"][1] - hb < sc["heading"] * 1.6: hb = s["origin"][1]
            head_bottom = hb
            tops = [cap_top(s) for s in spans if s["origin"][1] > head_bottom + 4 and s["size"] < sc["heading"] + 30]
            tops += [r.y0 for r in imgs if r.y0 > head_bottom + 4]
            tops += [dr["rect"].y0 for dr in page.get_drawings() if dr["rect"].y0 > head_bottom + 4 and (dr["rect"].height < 3 or dr.get("fill")) and dr["rect"].width > 20]
            if tops:
                y = min(tops)
                if abs(y - H) > TOL_HANG and y < H + 60: out.append(("Q1", pno, f"first ink at {y:.1f} pt, {y - H:+.1f} from the hang line"))
        # Q2 — ink on the column line, every display line
        disp = [l for _, l, sp in lines if sp[0]["size"] >= sc["heading"] - .1]
        for _, l, sp in lines:
            s0 = sp[0]
            if s0["size"] < sc["heading"] - .1: continue
            if any(o is not l and abs(o["bbox"][2] - l["bbox"][0]) < 3 and o["bbox"][1] < l["bbox"][3] and l["bbox"][1] < o["bbox"][3] for o in disp): continue   # the rest of a line after a raised sign ("−" then "31%"): not a line start
            ch = next((c for c in s0["chars"] if c["c"].strip()), None)
            if not ch or ch["c"] in "“\"‘'(×%": continue   # a hung quote mark, or a sign raised beside its figure
            x = ink_left(s0, ch); near = min(cols, key=lambda c: abs(c - x))
            if abs(x - near) > TOL_INK and abs(x - near) < 12: out.append(("Q2", pno, f"'{''.join(c['c'] for c in s0['chars'])[:24]}' inks {x - near:+.1f} pt off its column"))
        # Q3, Q4 — the lines of each short block: one element's lines, as the HTML tells them apart
        prose = {sc["body"], scale.roles(fmt).get("serif", 0)}   # the sizes running text is set at
        text_ = lambda sp: "".join(c["c"] for s in sp for c in s["chars"])
        by = {}
        for bn, l, sp in lines: by.setdefault(bn, []).append((l, sp))
        for bn, block in by.items():
            for ls, running in groups(block, paras):
                if len(ls) < 2 or running: continue
                size = round(ls[0][1][0]["size"], 1)
                if any(abs(round(sp[0]["size"], 1) - size) > .1 or sp[0]["font"] != ls[0][1][0]["font"] for _, sp in ls): continue   # one paragraph: one size, one face (a title and its note are two)
                whole = " ".join(text_(sp) for _, sp in ls)
                if strip(whole) in out_names.get(path, ()): continue
                if len(ls) > 4: continue   # a short block: four lines at most
                if size < sc["caption"] + .1 and fmt != "s169" and all(text_(sp) == text_(sp).upper() for _, sp in ls): continue   # labels and folios (captions are short blocks: T5b)
                ws = [l["bbox"][2] - l["bbox"][0] for l, _ in ls]; W = max(ws)
                if W < 60 or size >= sc["heading"] - .1 or (paras is None and (W > 0.75 * area or size in prose)): continue   # display text breaks by T5b; without the HTML, a wide block or one at a running-text size is taken for running text
                if max(abs(l["bbox"][0] - ls[0][0]["bbox"][0]) for l, _ in ls) > 2: continue   # one paragraph shares a left edge
                text = lambda k: "".join(c["c"] for s in ls[k][1] for c in s["chars"]).strip()
                for k, w in enumerate(ws[:-1]):
                    lead_short = abs(size - sc["lead"]) < .1 and w < 0.6 * W   # in a lead, a line ends on its full stop only at three fifths (T5b)
                    if w < HOLE * W and (lead_short or not text(k).endswith((".", ":", "?", "!"))):   # a sentence may end a line short
                        out.append(("Q3", pno, f"line {k + 1} of {len(ws)} fills {w / W:.0%}: '{text(k)[:30]}'")); break
                if ws[-1] < SHORT * W and not text(len(ls) - 2).endswith((".", "?", "!")):   # a sentence of its own may stand short
                    out.append(("Q4", pno, f"last line fills {ws[-1] / W:.0%}: '{text(len(ls) - 1)[:30]}'"))
        # Q5 — fill: a fixed paper page uses a quarter of its field
        if head and fmt in ("a4", "letter") and not full_bleed:
            ink = [s["origin"][1] for s in spans if s["origin"][1] > H - 2 and s["origin"][1] < foot]
            ink += [r.y1 for r in imgs if r.y1 > H] + [dr["rect"].y1 for dr in page.get_drawings() if dr["rect"].y0 > H - 2 and dr["rect"].y1 < foot]
            if ink:
                used = (max(ink) - H) / (foot - H)
                if used < FILL: out.append(("Q5", pno, f"the page uses {used:.0%} of its field"))
        # a page that only carries the end of the running text before it: three lines or fewer, and nothing else
        if not head and fmt != "s169" and not full_bleed and not imgs:
            inked = [s for s in spans if s["origin"][1] < foot and "".join(c["c"] for c in s["chars"]).strip()]
            rows = {round(s["origin"][1]) for s in inked}
            marks = [dr for dr in page.get_drawings() if dr["rect"].y1 < foot and dr["rect"].width > 20 and dr["rect"].height < page_h * 0.9]
            if 0 < len(rows) <= 3 and not marks and all(abs(s["size"] - sc["body"]) < .1 or s["size"] < sc["body"] * 0.7 for s in inked):   # (running text and its note marks: a page that composes itself is not one)
                out.append(("Q5", pno, f"the page carries {len(rows)} line{'s' if len(rows) > 1 else ''}, the end of the text before it: cut as many above, or add to them"))
        # Q6 — foot: running text that continues overleaf ends within three lines of its foot
        body = [s for s in spans if abs(s["size"] - sc["body"]) < .1 or abs(s["size"] - scale.roles(fmt).get("serif", 0)) < .1]
        if fmt != "s169" and body and not masthead and 1 < pno < len(doc):   # a page under a head too: the first page of a part can stop short like any other
            # the flow's last ink (its text, a figure and its caption) against the floor: the foot, or the first footnote
            # (a caption-size line that opens on its note mark, "a 312 decisions …")
            notes = [sp[0]["origin"][1] for _, l, sp in lines if abs(sp[0]["size"] - sc["caption"]) < .1 and len("".join(c["c"] for c in sp[0]["chars"]).strip()) <= 2 and len(sp) > 1 and sp[0]["origin"][1] > page_h * 0.6 and sp[0]["origin"][1] < foot + 1]
            floor = min(notes) - sc["caption"] if notes else foot
            ink = [s["origin"][1] for s in spans if s["origin"][1] < floor - 1]
            ink += [r.y1 for r in imgs if r.y1 < floor] + [dr["rect"].y1 for dr in page.get_drawings() if dr["rect"].y1 < floor and dr["rect"].y0 > 0 and dr["rect"].height < page_h / 2]
            last = max(ink) if ink else max(s["origin"][1] for s in body)
            nxt = doc[pno].get_text("dict")["blocks"]
            nxt_spans = [s for b in nxt for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
            # the text continues when the next page goes on with the same block (the HTML says which block each line comes
            # from); without the HTML, when its running foot says so ("…, cont."). A page that ends its block before a quote
            # page, a divider or a fixed page is never counted
            if paras is not None:
                mine = sorted(((s["origin"][1], "".join(c["c"] for x in sp for c in x["chars"])) for _, l, sp in lines for s in sp[:1] if s in body), reverse=True)
                last_line = next((t for _, t in mine if section_of(t, paras) is not None), "")   # the lowest line long enough to name its block
                nb = [("".join(x["text"] for x in l["spans"]), l["spans"][0]["origin"][1]) for b in nxt for l in b.get("lines", []) if l["spans"] and l["spans"][0]["origin"][1] < foot]
                first_next = next((t for t, _ in sorted(nb, key=lambda z: z[1]) if section_of(t, paras) is not None), "")
                a, b = section_of(last_line, paras), section_of(first_next, paras)
                flows = any(x[1] for x in paras if strip(last_line) in x[0])   # running text only: a list whose items share two pages is a choice of its page, not text that stopped short
                continues = a is not None and a == b and flows
            else:
                continues = any(s["origin"][1] > foot and any(w in s["text"] for w in CONTINUED) for s in nxt_spans)
            # a heading that opens the next page took its text with it: the space above a heading and the heading itself
            # (three lines more) may stay open under the text before it
            opener = next((sp for _, sp in flow_lines(doc[pno], sc, foot)), None) if paras is not None else None
            headed = opener is not None and opener[0]["size"] >= sc["lead"] - .1 and any(h.startswith(strip("".join(c["c"] for x in opener for c in x["chars"]))) for h in out_subs.get(path, ()))
            # a page that ends on a paragraph's last line keeps the gap under it: the next paragraph needed that line too
            mine_y = [sp[0]["origin"][1] for _, sp in flow_lines(page, sc, foot) if abs(sp[0]["size"] - sc["body"]) < .1] if paras is not None else []
            nxt_first = next((sp for _, sp in flow_lines(doc[pno], sc, foot)), None) if paras is not None else None
            ended = False
            if mine_y and nxt_first is not None and not headed:
                l_last = max(((sp[0]["origin"][1], sp) for _, sp in flow_lines(page, sc, foot) if abs(sp[0]["size"] - sc["body"]) < .1), key=lambda z: z[0])[1]
                both = strip("".join(c["c"] for x in l_last for c in x["chars"])) + strip("".join(c["c"] for x in nxt_first for c in x["chars"]))
                ended = not any(x[1] and both in x[0] for x in paras)
            tops = [strip("".join(c["c"] for x in sp for c in x["chars"])) for _, sp in flow_lines(doc[pno], sc, foot)[:3]] if paras is not None else []
            if any(t and n.startswith(t) for t in tops for n in out_names.get(path, ())): continues = False   # an entry of records is never cut: the page before it ends where it must
            if continues and floor - last > (FOOT_LINES + (3 if headed else 1 if ended else 0)) * pitch + 2: out.append(("Q6", pno, f"running text ends {(floor - last) / pitch:.1f} lines above its foot"))
        # Q7, Q8 — how running text leaves a page: never on a heading, never with one line of a paragraph alone
        if fmt != "s169" and paras is not None and pno < len(doc):
            text_of = lambda sp: "".join(c["c"] for x in sp for c in x["chars"])
            running = lambda t: len(strip(t)) >= 12 and any(x[1] and strip(t) in x[0] for x in paras)
            here = flow_lines(page, sc, foot)
            if here and any(running(text_of(sp)) for _, sp in here):
                l, sp = here[-1]
                last = strip(text_of(sp))
                if len(last) >= 3 and sp[0]["size"] >= sc["lead"] - .1 and any(h.endswith(last) for h in out_subs.get(path, ())) and not running(text_of(sp)):   # a heading's last line, at a heading's size (a figure or a quote set large is no heading, nor is a diagram's label)
                    out.append(("Q7", pno, f"the page ends on a heading: '{text_of(sp).strip()[:30]}'"))
                there = flow_lines(doc[pno], sc, foot)
                # the page's last paragraph and the next page's first, as the eye parts them: lines one pitch apart
                # (the structure alone cannot tell where a paragraph starts when two share a sentence)
                step = lambda x, y: abs(y[1][0]["origin"][1] - x[1][0]["origin"][1])
                a = [here[-1]]
                for x in reversed(here[:-1]):
                    if step(x, a[0]) > pitch + 2 or abs(x[1][0]["size"] - a[0][1][0]["size"]) > .1: break
                    a.insert(0, x)
                b = there[:1]
                for x in there[1:]:
                    if step(b[-1], x) > pitch + 2 or abs(x[1][0]["size"] - b[-1][1][0]["size"]) > .1: break
                    b.append(x)
                if b and abs(a[0][1][0]["size"] - sc["body"]) < .1:
                    t1 = strip("".join(text_of(sp) for _, sp in a)); t2 = strip("".join(text_of(sp) for _, sp in b))
                    if any(x[1] and t1 + t2 in x[0] for x in paras):   # one paragraph, on both pages
                        if len(a) == 1: out.append(("Q8", pno, f"one line of a paragraph stands alone at the foot: '{text_of(a[0][1]).strip()[:30]}'"))
                        if len(b) == 1: out.append(("Q8", pno + 1, f"one line of a paragraph stands alone at the head: '{text_of(b[0][1]).strip()[:30]}'"))
    return out


if __name__ == "__main__":
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    report = {}
    for p in args:
        found = measure(p); report[p] = {}
        for cid, _, _ in found: report[p][cid] = report[p].get(cid, 0) + 1
        if paragraphs(p) is None: print(f"{os.path.relpath(p)}: no structure file beside it: running text is told from short blocks by size only")
        print(f"{os.path.relpath(p)}: " + (", ".join(f"{k} {v}" for k, v in sorted(report[p].items())) or "all measured criteria met"))
        if "--list" in sys.argv:
            for cid, pno, msg in found: print(f"   {cid} page {pno}: {msg}")
    if "--json" in sys.argv: print(json.dumps(report, indent=1))
