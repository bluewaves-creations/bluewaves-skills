"""Bluewaves — Griffe Studio · brand-styled charts as SVG.

    uv run --frozen python core/charts.py chart.yaml assets/chart.svg [--brand neutral] [--format a4] [--width column|full]

A chart is a small YAML file: data only, no styling. Colours come from the brand (neutral bars, one accent
highlight, no gridlines), sizes from the type scale of the format, widths from the grid.

    type: bar                  # bar (horizontal), column, or line
    unit: days                 # optional, printed after each value
    items:                     # bar and column: 2 to 12 items
      - { label: Shared ownership, value: 9 }
      - { label: Single owner, value: 4, highlight: true }
                               # emphasis: true sets an item in medium without the accent (the item a heading
                               # names, where the page's one accent sits in the other chart of a pair)

    type: line
    unit: "%"
    series: { label: Meetings ending with a decision }
    items:                     # 3 to 24 points, in order
      - { label: Jan, value: 41 }
      - { label: Feb, value: 44 }
"""
import math, os, re, sys, html
import yaml

CORE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(CORE)
sys.path.insert(0, CORE)
from words import count
import scale, metrics, words, brand as brands

MM = 72 / 25.4      # points per mm; the SVG is drawn in points


def Metrics(path):
    """text widths from the real font files, kerned (core/metrics.py), so labels never collide"""
    return metrics.font(path)


def brand_tokens(brand):
    """the brand's tokens and its text family, for a drawing (core/brand.py)"""
    b = brands.load(brand)
    return dict(b.tokens, **{"color-graphite": b.tokens["fg"], "color-muted-on-paper": b.tokens["muted"], "accent": b.colors()["highlight"], "bar": b.colors()["highlight-fill"], "line": b.colors()["diagram-line"]}), b.faces["text"]["family"]


def fmt_value(v, unit, lang="en"):
    """a value and its unit, held together, as the language prints them"""
    s = words.figure(round(v, 1) if isinstance(v, float) else v, lang)
    if not unit: return s
    close = unit in ("%", "×", "x") and not (unit == "%" and str(lang).split("-")[0] == "fr")
    return s + unit if close else f"{s}\u00a0{unit}"


SLOTS = {"column": 8, "full": 12, "half": 6}
FIELD = {f: scale.field(f) for f in ("a4", "letter", "pocket")}   # tallest drawing (mm) a figure page holds under its head, its caption block excluded (core/scale.py)
MAX_PLOT = {"a4": 120, "letter": 110, "pocket": 76, "s169": 36}   # tallest plot area (mm) the page can hold     # columns of the 12-column grid; Pocket always uses its full width

def slot_width(fmt, slot):
    """width in mm of a chart's place: `exhibit` is the side exhibit of a case or text page (5 columns on slides)"""
    g = scale.geometry(fmt)
    if fmt == "pocket": return g["width"] - 2 * g["margin"]
    n = {"exhibit": 5 if fmt == "s169" else 12}.get(slot) or SLOTS[slot]
    return n * g["col"] + (n - 1) * g["gutter"]

def label_sizes(fmt, slot):
    """(label, note) sizes for a drawing in its slot. A drawing that has a paper page to itself (a figure page, slot
    `full`) steps up one size so it fills its page; in running text, pairs and exhibits it keeps the small sizes"""
    s = scale.FORMATS[fmt]["scale"]
    return (s["body"], s["small"]) if fmt in ("a4", "letter", "pocket") and slot == "full" else (s["small"], s["small" if fmt == "pocket" else "caption"])


def chart(spec, brand="neutral", fmt="a4", width="column", height=None, fit=None, lang="en"):
    """a chart for its slot. `height` (a slide) grows the plot to the field; `fit` (a portrait page that stacks a pair)
    is the most the drawing may take: the plot grows or shrinks to it"""
    t, family = brand_tokens(brand)
    s = scale.FORMATS[fmt]["scale"]; g = scale.geometry(fmt)
    W = (width if isinstance(width, (int, float)) else slot_width(fmt, width)) * MM
    plot_cap = MAX_PLOT[fmt] * (0.7 if fmt == "s169" and width in ("half", "exhibit") else 1)   # paired and side charts share the slide
    m = Metrics(brands.load(brand).file("text")); mb = Metrics(brands.load(brand).file("text", "strong"))
    small, cap = label_sizes(fmt, width); lead = s["lead"]
    page = (fmt in ("a4", "letter") and width in ("full", "half")) or (fmt == "pocket" and width == "full")   # a chart with a page (or half a figure page) to itself is drawn for the page: taller
    room = fmt == "s169" and width != "half"             # read across a room: thicker bars, a heavier line, larger points (a pair shares the slide)
    unit_pt = s["body"] * 1.6
    fg, muted, rule, accent = t["color-graphite"], t["color-muted-on-paper"], "rgba({},{},{},0.16)".format(*(int(t["color-graphite"][i:i + 2], 16) for i in (1, 3, 5))), t["accent"]
    bar_grey = t.get("color-muted-on-paper", "#66656B")   # the palette's grey that holds 3:1 on paper (WCAG 1.4.11): bars are graphical objects, and a projector washes a lighter grey out
    items = spec["items"]; unit = spec.get("unit", "")
    out = []

    def text(x, y, s_, size, fill, anchor="start", weight=400, extra=""):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill}" text-anchor="{anchor}"{extra}>{html.escape(str(s_))}</text>')

    vmax = max(float(i["value"]) for i in items) or 1
    kind = spec["type"]
    if kind == "column":
        # columns only when every label and value fits its column; otherwise the same data reads better as bars
        n = len(items); cw = (W - g["gutter"] * MM * (n - 1)) / n
        too_wide = any(m.width(w_, small) > cw for i in items for w_ in str(i["label"]).split())
        too_tall = any(len(wrap(str(i["label"]), cw, small, m)) > 2 for i in items)
        no_value = any(m.width(fmt_value(i["value"], unit, lang), cap) > cw for i in items)
        if too_wide or too_tall or no_value: kind = "bar"
    compact = len(items) > 6 or (width == "exhibit" and fmt == "s169" and len(items) > 3) or (fmt == "s169" and len(items) > 4)   # paper keeps one bar form: the label above its bar   # a slide's short exhibit: labels above full-width bars
    if kind == "bar" and compact:
        # many bars: labels in a column on the left, each bar on its label's line, so the chart stays compact
        vs = lead if fmt in ("a4", "letter") else s["body"] if fmt == "s169" and width == "exhibit" else small; bar_h = small * 0.9   # the value on its mark keeps one size per role: lead on paper, as in every bar chart; beside a slide's text the size of every chart there (24 pt), however many bars (a pair of five bars or more keeps its rows at reading size, to fit the field)
        vw = max((mb if i.get("highlight") else m).width(fmt_value(i["value"], unit, lang), vs) for i in items) + 6
        lab_w = min(max(mb.width(str(i["label"]), small) for i in items) + small, W * (0.6 if fmt == "s169" else 0.5))   # one line per label when it can
        x0 = lab_w + small * 0.6; y0 = max(0.0, vs - small)   # room above the first row for a value larger than its label
        for it in items:
            hi = it.get("highlight")
            ls = wrap(str(it["label"]), lab_w - small * 0.5, small, mb if hi else m)
            pitch = max(len(ls) * small * 1.3, small * 1.3)
            for j, ln in enumerate(ls): text(0, y0 + small + j * small * 1.3, ln, small, fg if hi else muted, weight=500 if hi else 400)   # the highlight in medium graphite, the rest muted: one rule for every bar chart
            bw = (W - x0 - vw) * float(it["value"]) / vmax
            by = y0 + small * 0.25
            out.append(f'<rect x="{x0:.2f}" y="{by:.2f}" width="{bw:.2f}" height="{bar_h:.2f}" fill="{t["bar"] if hi else bar_grey}"/>')
            text(x0 + bw + 5, y0 + small, fmt_value(it["value"], unit, lang), vs, fg, weight=500 if hi else 400, extra=' font-variant-numeric="tabular-nums"')
            y0 += pitch + small * (0.44 if fmt == "s169" else 0.95 if fmt == "pocket" else 0.6)   # slides: one row per line of the running text beside it (20 pt labels on its 34.8 pt pitch)
        H = y0 + 2 - (small * 0.165 if fmt == "s169" and width == "exhibit" else 0)   # a slide exhibit: its caption on the next line of the text pitch
    elif kind == "bar":
        # value size chosen so its box clears the label row above the bar; long labels wrap above their bar
        vs = s["body"] if fmt == "s169" else lead; bar_h = unit_pt * (0.9 if page or room else 0.45 if fmt == "s169" else 0.55)
        vw = max((mb if i.get("highlight") else m).width(fmt_value(i["value"], unit, lang), vs) for i in items) + 6
        rows = [wrap(str(it["label"]), W - vw, small, m) for it in items]
        gap_ = small * ((2.4 if page else 2.3) if fmt == "pocket" else 2.0 if page else 1.2)
        if page and width == "full":   # a figure page: the bars share the field, as the vertical flow does
            natural = sum(small * 1.7 + (len(ls) - 1) * small * 1.3 + bar_h + gap_ for ls in rows)
            target = min((FIELD[fmt] - 20) * MM, len(items) * (30 if fmt == "pocket" else 32) * MM)
            gap_ += max(0.0, (target - natural) / len(items))
        if fmt == "s169" and width == "exhibit":   # a slide's exhibit beside text: every label and every bar on a line of the text's pitch, the bars the full width
            P = small * 1.74; row = 0; bh = small * 0.9
            for it, ls in zip(items, rows):
                hi = it.get("highlight")
                for ln in ls: text(0, small + row * P, ln, small, fg if hi else muted, weight=500 if hi else 400); row += 1
                base_ = small + row * P; bw = (W - vw) * float(it["value"]) / vmax
                out.append(f'<rect x="0" y="{base_ - small * 0.78:.2f}" width="{bw:.2f}" height="{bh:.2f}" fill="{t["bar"] if hi else bar_grey}"/>')
                text(bw + 6, base_, fmt_value(it["value"], unit, lang), vs, fg, weight=500 if hi else 400, extra=' font-variant-numeric="tabular-nums"')
                row += 1
            H = small + (row - 1) * P + small * 0.675   # the caption below lands on the next line of the pitch
            items = []   # drawn
        y0 = 0
        for it, ls in zip(items, rows):
            hi = it.get("highlight")
            for j, ln in enumerate(ls): text(0, y0 + small + j * small * 1.3, ln, small, fg if hi else muted, weight=500 if hi else 400)
            bar_y = y0 + small * 1.7 + (len(ls) - 1) * small * 1.3
            bw = (W - vw) * float(it["value"]) / vmax
            out.append(f'<rect x="0" y="{bar_y:.2f}" width="{bw:.2f}" height="{bar_h:.2f}" fill="{t["bar"] if hi else bar_grey}"/>')
            text(bw + 6, bar_y + bar_h * 0.5 + vs * 0.36, fmt_value(it["value"], unit, lang), vs, fg, weight=500 if hi else 400,
                 extra=' font-variant-numeric="tabular-nums"')
            y0 = bar_y + bar_h + gap_
        if items: H = y0 - gap_ + small * (2.0 if page else 1.2) + 4
    elif kind == "column":
        n = len(items); gap = g["gutter"] * MM; cw = (W - gap * (n - 1)) / n; ph = min(W * ((0.85 if width == "half" else 0.9 if fmt == "pocket" else 0.7) if page else 0.22 if fmt == "pocket" and width == "half" else 0.32), plot_cap * MM)   # half a figure page: a pair stands tall; a figure page: the field
        lines = max(len(wrap(i["label"], cw, small, m)) for i in items)
        # values at lead size, stepping down until the widest one fits its column (narrow exhibits)
        vs = next((z for z in ((s["body"],) if fmt == "s169" and width == "half" else (lead,)) + (s["body"], small, cap) if max(m.width(fmt_value(i["value"], unit, lang), z) for i in items) <= cw), cap)   # a slide's side chart: values one step down, as its partner's
        if height and width in ("full", "half"): ph = max(ph, min(height * MM - vs * 1.6 - small * (1.75 + 1.4 * (lines - 1)) - 6, W * 0.4))   # a slide that gives the columns its field
        if fit: ph = fit * MM - vs * 1.6 - small * (1.75 + 1.4 * (lines - 1)) - 6   # a stacked pair: the field's share, exactly
        H = vs * 1.6 + ph + small * (1.75 + 1.4 * (lines - 1)) + 3   # the last label line's baseline, its descent, a hair
        base = vs * 1.6 + ph
        for k, it in enumerate(items):
            x0 = k * (cw + gap); hi = it.get("highlight"); em = hi or it.get("emphasis"); bh = ph * float(it["value"]) / vmax   # emphasis: the item the heading names, in medium, where the page's one accent is elsewhere
            out.append(f'<rect x="{x0:.2f}" y="{base - bh:.2f}" width="{cw:.2f}" height="{bh:.2f}" fill="{t["bar"] if hi else bar_grey}"/>')
            text(x0, base - bh - vs * 0.45, fmt_value(it["value"], unit, lang), vs, fg, weight=500 if em else 400)
            for j, ln in enumerate(wrap(it["label"], cw, small, m)):
                text(x0, base + small * 1.5 + j * small * 1.4, ln, small, fg if em else muted, weight=500 if em else 400)
        out.append(f'<line x1="0" y1="{base:.2f}" x2="{W:.2f}" y2="{base:.2f}" stroke="{fg}" stroke-width="{1 if fmt == "s169" else 0.5}"/>')
    elif kind == "line":
        # on slides the series label and the axis need the rest of the slide; a line with a slide to itself takes the field
        n = len(items); ph = min(W * ((0.85 if width == "half" else 0.9 if fmt == "pocket" else 0.7) if page else 0.3 if fmt == "pocket" and width == "half" else 0.44 if fmt == "pocket" else 0.36), (44 if fmt == "s169" and width == "full" else plot_cap * (0.8 if fmt == "s169" else 1)) * MM); top = lead * 1.8 + (len(wrap(str(spec["series"]["label"]), W, small, m)) - 1) * small * 1.3 if spec.get("series") else lead * 1.8; lw = m.width(fmt_value(items[-1]["value"], unit, lang), lead) + 14
        if width == "half" or fit:   # one of a pair: no title of its own (its caption names it, as its partner's does), and the same head room as a column chart, so the line's peak stands level with the tallest column
            spec = dict(spec); spec.pop("series", None); top = (s["body"] if fmt == "s169" else lead) * 1.6
        if height: ph = max(ph, min(height * MM - top - small * 1.75 - 6, W * 0.4))   # a slide that gives the line its field: the rise must read
        if fit: ph = fit * MM - top - small * 1.75 - 6   # a stacked pair: the field's share, exactly
        # the same foot as a column chart (labels at small size, same depth under the axis): side by side, two charts
        # share their baseline. Every tick label centres on its point; the plot is inset so the first one fits.
        lo_v, hi_v = min(float(i["value"]) for i in items), max(float(i["value"]) for i in items)
        # a line need not start at zero (bars must): when every point sits high, the axis starts at a round value below
        # the lowest, labelled on the axis, so the rise reads at its true slope
        step_v = 10 ** max(0, len(str(int(max(abs(hi_v - lo_v), 1)))) - 1)
        vmin = 0 if lo_v <= 0 or lo_v < (hi_v - lo_v) * 0.8 else lo_v - (hi_v - lo_v) * 0.15   # no floor value is printed: the line fills its plot, a hair above the axis
        H = top + ph + small * 1.75 + 3
        step = max(1, n // 6)
        # the first value stands left of its point and the last right of its own, so neither label meets the line;
        # they are the only values printed: a line labelled at both ends needs no scale
        r0, r1 = (3.5, 5) if fmt == "s169" else (2, 2.5)   # one line specification on every slide, paired or not
        ev = s["body"] if fmt == "s169" and width == "half" else lead   # the end value: a side chart's values one step down, as a paired column chart's
        fs = ev   # both printed values share one size, the size of every value on a chart (the first never reads as an axis tick)
        first = fmt_value(items[0]["value"], unit, lang); fw = m.width(first, fs)
        floor = ""; flw = 0   # no lone axis-floor tick: beside the start value it reads as a scale, and the two values say it all (D3)
        lpad = max(fw + r0 + 4, flw + r0 + 4, m.width(str(items[0]["label"]), small) / 2) + (g["gutter"] * MM if width == "half" else 0)   # one of a pair: a gutter clear of its partner
        pw = W - lw - lpad
        pts = [(lpad + pw * k / (n - 1), top + ph - ph * (float(i["value"]) - vmin) / (vmax - vmin)) for k, i in enumerate(items)]
        tick_w = max(m.width(str(i["label"]), small) for i in items) + small   # tick labels a space apart at least
        while step < n - 1 and pw * step / (n - 1) < tick_w: step += 1
        base = top + ph
        if not vmin: out.append(f'<line x1="{lpad:.2f}" y1="{base:.2f}" x2="{lpad + pw:.2f}" y2="{base:.2f}" stroke="{fg}" stroke-width="{1 if fmt == "s169" else 0.5}"/>')   # a rule stands for zero: a scale that starts above zero draws none
        if floor: text(lpad - r0 - 4, base - small * 0.15, floor, small, muted, anchor="end")   # the y labels share one right edge; the floor sits on its axis, clear of the month row below
        # the line in graphite, the accent on its last point only: one highlight per figure (design standard D2)
        out.append('<polyline fill="none" stroke="{}" stroke-width="{}" stroke-linejoin="round" points="{}"/>'.format(
            fg, 2 if fmt == "s169" else 1.25, " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)))
        x0_, y0_ = pts[0]   # the start point in graphite, the end point in the accent: where it began, where it is
        out.append(f'<circle cx="{x0_:.2f}" cy="{y0_:.2f}" r="{r0:.2f}" fill="{fg}"/>')
        x, y = pts[-1]
        out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r1:.2f}" fill="{accent}"/>')
        text(x + r1 + 6, y + ev * 0.36, fmt_value(items[-1]["value"], unit, lang), ev, fg, weight=500)
        # the first label beside its point; when that would sit on the floor label, it rises above the point
        fy = y0_ + fs * 0.35
        if floor and abs(fy - (base - small * 0.15)) < small * 1.3: fy = min(fy, base - small * 0.15 - small * 1.3)
        text(x0_ - r0 - 4, fy, first, fs, muted, anchor="end")
        for k in range(0, n, step):   # every month centred on its point
            text(pts[k][0], top + ph + small * 1.5, items[k]["label"], small, muted, anchor="middle")
        if spec.get("series"):
            sl = wrap(str(spec["series"]["label"]), W, small, m)
            for j, ln in enumerate(sl): text(0, small + j * small * 1.3, ln, small, fg, weight=500)
    else:
        raise SystemExit(f"unknown chart type {spec['type']}: use bar, column or line")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W / MM:.2f}mm" height="{H / MM:.2f}mm" '
            f'viewBox="0 0 {W:.2f} {H:.2f}" role="img">' + "".join(out) + "</svg>")


def wrap(s, width, size, m):
    """a drawn label in the fewest lines that fit, broken by the page's own strict order (core/balance.py wrap): the
    house rule for every label, a chart's and a diagram's alike"""
    import balance
    return balance.wrap(s, width, size, m)


def _metrics(brand, family, weight):
    """the font file for a family and weight, for measuring drawn text"""
    return Metrics(brands.load(brand).face_file(family, weight))


def frame_issues(svg, brand="neutral"):
    """every text run measured against the drawing's frame: a clipped label is a failure, never a shrug"""
    vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg); W, H = float(vb.group(1)), float(vb.group(2))
    out = []; boxes = []
    for attrs, body in re.findall(r"<text ([^>]*)>([^<]*)</text>", svg):
        a = dict(re.findall(r'([\w-]+)="([^"]*)"', attrs)); txt = html.unescape(body)
        size = float(a["font-size"])
        w = _metrics(brand, a.get("font-family", ""), a.get("font-weight", "400")).width(txt, size) + len(txt) * float(a.get("letter-spacing", 0))
        if "transform" in a:   # a rotated run (a slide matrix's y axis name): its length must fit the drawing's height
            m_ = re.search(r"translate\(([-\d.]+),([-\d.]+)\) rotate\(-90\)", a["transform"])
            if m_ and (float(m_.group(2)) - w / 2 < -0.5 or float(m_.group(2)) + w / 2 > H + 0.5): out.append(txt)
            continue
        x, y = float(a["x"]), float(a["y"])
        x0 = {"middle": x - w / 2, "end": x - w}.get(a.get("text-anchor", "start"), x)
        if x0 < -0.5 or x0 + w > W + 0.5 or y - size * 0.75 < -0.5 or y + size * 0.25 > H + 0.5:
            room = {"middle": 2 * min(x, W - x), "end": x}.get(a.get("text-anchor", "start"), W - x); keep = int(len(txt) * room / w) if 0 < room < w else 0
            out.append(f"!“{txt}” has {len(txt)} characters, and about {keep} fit in the drawing" if keep else txt)
        boxes.append((x0, x0 + w, y - size * 0.72, y + size * 0.2, txt))
    marks = []                          # arrowheads, dots and rules: none may enter a label
    for d in re.findall(r'<path d="([^"]+)"[^>]*stroke-width="([\d.]+)"', svg):
        pts = [tuple(map(float, q)) for q in re.findall(r"([-\d.]+),([-\d.]+)", d[0])]
        if 2 <= len(pts) <= 3: marks += [(pts[k], pts[k + 1], float(d[1]) / 2) for k in range(len(pts) - 1)]
    for c in re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([\d.]+)" fill="([^"]+)"(?: stroke="[^"]*" stroke-width="([\d.]+)")?', svg):
        cx, cy, r = map(float, c[:3])
        if c[3] != "none": marks.append(((cx, cy), (cx, cy), r))   # a dot
        else:                                                        # a ring: its line, not its disc
            pts = [(cx + r * math.cos(k * math.pi / 48), cy + r * math.sin(k * math.pi / 48)) for k in range(97)]
            marks += [(pts[k], pts[k + 1], float(c[4] or 1) / 2) for k in range(96)]
    for b in boxes:
        for (x1, y1), (x2, y2), hw in marks:
            hit = any(b[0] - hw < x1 + (x2 - x1) * t / 16 < b[1] + hw and b[2] - hw < y1 + (y2 - y1) * t / 16 < b[3] + hw for t in range(17))
            if hit: out.append(f"!'{b[4]}' is touched by an arrowhead, a dot or a rule; move the label or the mark"); break
    for i, a_ in enumerate(boxes):      # two runs of text on top of each other
        for b_ in boxes[i + 1:]:
            if a_[0] < b_[1] - 0.3 and b_[0] < a_[1] - 0.3 and a_[2] < b_[3] - 0.3 and b_[2] < a_[3] - 0.3:
                out.append(f"!'{a_[4]}' overlaps '{b_[4]}'; shorten a label")
    return out


def validate(spec):
    errs = []
    if spec.get("type") not in ("bar", "column", "line"): errs.append("type must be bar, column or line → write `type: bar`, `type: column` or `type: line`")
    items = spec.get("items") or []
    lo, hi = (3, 24) if spec.get("type") == "line" else (2, 12)
    if not lo <= len(items) <= hi: errs.append(f"{len(items)} items, expected {lo} to {hi} → " + ("keep the ones that matter, or use a table" if len(items) > hi else "add items, or state the figures in the text"))
    for i, it in enumerate(items, 1):
        if "label" not in it or "value" not in it: errs.append(f"items[{i}] needs label and value → write `- {{ label: Harbour, value: 4 }}`; when the value does not exist, leave the item out and say so in the source line")
        else:
            try: float(it["value"])
            except (TypeError, ValueError): errs.append(f"items[{i}].value must be a number, without unit or % → put the unit in `unit`")
    for i, it in enumerate(items, 1):
        if isinstance(it, dict) and count(it.get("label", "")) > 8:
            errs.append(f"items[{i}].label has more than 8 words → shorten it; the detail belongs in the caption")
    if sum(1 for it in items if it.get("highlight")) > 1: errs.append("more than one highlighted item → keep `highlight: true` on the one that matters")
    return errs


if __name__ == "__main__":
    if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)
    a = sys.argv[1:]
    opt = lambda k, d: a[a.index(k) + 1] if k in a else d
    spec = yaml.safe_load(open(a[0], encoding="utf-8"))
    errs = validate(spec)
    if errs: print("\n".join(f"{a[0]}: {e}" for e in errs)); sys.exit(1)
    open(a[1], "w", encoding="utf-8").write(chart(spec, opt("--brand", "neutral"), opt("--format", "a4"), opt("--width", "column")))
    print(a[1])
