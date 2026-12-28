"""Bluewaves — Griffe Studio · brand-styled diagrams as SVG.

A diagram is a small YAML file placed like an image (inline figure, figure page, case or text exhibit).
Rules, dots and type only: no boxes, no shadows, one accent for the step that matters.

    diagram: flow              # a process, left to right; 2 to 7 steps
    steps:
      - { label: Listen, note: Read every record }
      - { label: Pilot, note: Two sites, highlight: true }

    diagram: cycle             # a loop; 3 to 6 stages
    centre: The decision habit
    steps:
      - { label: Name an owner }
      - { label: Write the note }

    diagram: tree              # a structure, two levels; 2 to 6 branches of up to 5 leaves
    root: Decision practice
    branches:
      - { label: Rule, leaves: [One owner, Named in the invitation] }

The three drawings of risk, terrain, drift and ledger, are drawn by core/risk.py; a table of levels, parts side by side and work in
time by core/levels.py, core/parts.py and core/span.py; decisions, alerts, ownership and causes by core/paths.py;
a stair by core/stair.py, strata by core/strata.py, a range and a profile by core/ranges.py, signs between two rules by core/limits.py.
"""
import html, math, os, re, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import scale, charts, levels, limits, parts, paths, plots, ranges, risk, span, stair, strata
from pen import Pen, Refused

MM = 72 / 25.4


def measured(spec):
    """the module of a drawing that measures its place and refuses what it cannot hold, or None: a chart or a diagram
    drawn at its own height"""
    if "diagram" not in spec: return plots if plots.takes(spec) else None
    return next((m for m in (risk, levels, parts, span, paths, stair, strata, ranges, limits) if spec["diagram"] in m.KINDS), None)


COUNTED = ("risks", "rows", "lanes", "themes", "calls", "names", "branches", "items")   # what a drawing shows some of


def held(spec):
    """how many a drawing shows of what it counts, or None when it counts nothing"""
    if spec.get("diagram") == "calls": return sum(1 for _ in paths._walk(spec, "calls"))   # every role drawn, the one who starts included
    if spec.get("diagram") == "stair": return len(spec["levels"]) if isinstance(spec.get("levels"), list) else None
    return next((len(spec[k]) for k in COUNTED if isinstance(spec.get(k), list)), None)


def of(spec):
    """what is wrong with `of:`, how many there are in all"""
    if "of" not in spec: return []
    n, of = held(spec), spec["of"]
    if n is None: return ["`of` says how many there are in all, and this drawing counts nothing → remove it"]
    return [] if isinstance(of, int) and not isinstance(of, bool) and of >= n else [f"`of: {of}`, and the drawing shows {n} → give how many there are in all, {n} or more, or leave it out"]


def validate(spec):
    e = []; kind = spec.get("diagram")
    if measured(spec): return measured(spec).validate(spec)
    if kind not in ("flow", "cycle", "tree"):
        return ["diagram must be flow, cycle, tree, terrain, drift, ledger, levels, measure, span, path, calls, owners, causes, stair, strata, range, profile or signs → write `diagram: flow`, or one of the others"]
    if kind in ("flow", "cycle"):
        steps = spec.get("steps") or []; lo, hi = (2, 7) if kind == "flow" else (3, 6)
        if not lo <= len(steps) <= hi: e.append(f"{len(steps)} steps, expected {lo} to {hi} → " + ("merge steps, or split the diagram in two" if len(steps) > hi else "add steps, or say it in a sentence"))
        for i, s in enumerate(steps, 1):
            if not isinstance(s, dict) or not s.get("label"): e.append(f"steps[{i}] needs a label → write `- {{ label: Listen }}`")
            elif s.get("note") and count(s["note"]) > 8: e.append(f"steps[{i}].note has more than 8 words → shorten it")
        if sum(1 for s in steps if isinstance(s, dict) and s.get("highlight")) > 1: e.append("more than one highlighted step → keep `highlight: true` on the one that matters")
        if kind == "cycle" and spec.get("centre") and count(spec["centre"]) > 4: e.append("centre has more than 4 words → shorten it")
    else:
        if not spec.get("root"): e.append("a tree needs a root → add `root: <the whole>`")
        br = spec.get("branches") or []
        if not 2 <= len(br) <= 6: e.append(f"{len(br)} branches, expected 2 to 6 → group branches, or use a list page")
        for i, b in enumerate(br, 1):
            if not isinstance(b, dict) or not b.get("label"): e.append(f"branches[{i}] needs a label → write `- {{ label: The rule }}`"); continue
            if len(b.get("leaves") or []) > 5: e.append(f"branches[{i}] has more than 5 leaves → keep five")
        total = sum(len(b.get("leaves") or []) for b in br if isinstance(b, dict))
        if total > 12:   # the tallest tree that fits a Pocket figure page (measured: six branches of two)
            e.append(f"{total} leaves in all, at most 12 → keep the leaves that matter, or split the tree across two figures")
    return e


LENGTH = re.compile(r"^“(.+?)” .*?to about (\d+) letters")

def proven(spec, why, draw):
    """a refusal that says how long a name may be is tried before it is said: the name is cut to that length and drawn
    again, and a shorter length is given while the drawing still refuses it"""
    many = re.search(r"its place holds (\d+) → keep \1", why)
    if many and isinstance(spec.get("risks"), list):   # as many as it holds, tried too: that many long names may still be too much text
        for k in range(int(many[1]), 1, -1):
            try: draw(dict(spec, risks=spec["risks"][:k]))
            except Refused: continue
            return why.replace(many[0], f"its place holds {k} → keep {k}")
        return why
    said = LENGTH.search(why)
    if not said: return why
    def cut(v, name, to): return to if isinstance(v, str) and v == name else {k: cut(x, name, to) for k, x in v.items()} if isinstance(v, dict) else [cut(x, name, to) for x in v] if isinstance(v, list) else v
    name, most = said[1], min(int(said[2]), len(said[1]) - 1)
    for _ in range(20):
        short = name[: int(most * 0.95)].rstrip()
        try: draw(cut(spec, name, short))
        except Refused as x:
            again = LENGTH.search(str(x))
            most = min(int(most * 0.92), int(again[2]) if again and again[1] == short else most)
            if most < 4: return why
        else: break
    return why[: said.start(2)] + str(most) + why[said.end(2):]


def render(spec, brand="neutral", fmt="a4", width="full", height=None, room=None, lang="en"):
    """the drawing for its slot; on a figure page, a drawing taller than the field under the head (core/scale.py field)
    is drawn again one size step down, then two (labels at body size, notes at small), so it never runs into the foot
    margin or pushes the page's content overleaf"""
    if measured(spec):
        def draw(q):
            """on a phone at the body size, then at the small one, under which nothing is read there"""
            why = None
            for Pen.close in (False, True) if fmt == "pocket" and width == "full" else (False,):
                try: return measured(q).render(q, brand, fmt, width, room or height, lang)
                except Refused as x: why = x
                finally: Pen.close = False
            raise why
        try: return draw(spec)
        except Refused as x: raise Refused(proven(spec, str(x), draw)) from None
    for step in (0, 1, 2):   # a name too long at one size may hold at the next
        try: svg = _render(spec, brand, fmt, width, height, _step=step, room=room); break
        except Refused:
            if step == 2 or not (fmt in charts.FIELD and width == "full"): raise
    if fmt in charts.FIELD and width == "full":   # the drawing fits the field under the page's head (core/scale.py field; `room` when the page knows it has no source line)
        tall = lambda x: float(re.search(r'height="([\d.]+)mm"', x).group(1)) > (room or charts.FIELD[fmt])
        if tall(svg) and step < 1: svg = _render(spec, brand, fmt, width, height, _step=1, room=room)
        if tall(svg) and step < 2: svg = _render(spec, brand, fmt, width, height, _step=2, room=room)
    return svg


def _render(spec, brand="neutral", fmt="a4", width="full", height=None, _step=0, room=None):
    t, family = charts.brand_tokens(brand)
    s = scale.FORMATS[fmt]["scale"]; m = charts.Metrics(charts.brands.load(brand).file("text"))
    mb = charts.Metrics(charts.brands.load(brand).file("text", "strong"))
    W = (width if isinstance(width, (int, float)) else charts.slot_width(fmt, width)) * MM
    small, cap = charts.label_sizes(fmt, width)
    # a drawing with an A4 or Letter page to itself (a figure page) is drawn for the page: labels at lead size, notes at
    # body size, a flow stacked down the field, a larger ring, a taller tree. In running text it keeps the small sizes.
    page = fmt in ("a4", "letter", "pocket") and width == "full"
    if page: small, cap = s["lead"], s["body"]   # a figure page, a phone's too: labels at lead size, notes at body size
    if _step == 2: small, cap = s["small"], s["small" if fmt == "pocket" else "caption"]   # the last step: the size of a running-text drawing
    elif page and fmt == "pocket" and _step: small, cap = s["body"], s["small"]   # a tree of six branches stacks down a phone page: one step smaller (so does any drawing taller than the page)
    lead = 1.35 if cap == small else 1.45   # a note at its label's size steps as the label does
    field = (room or charts.FIELD.get(fmt, 0)) * MM   # the room the page gives the drawing (core/scale.py field)
    fg, muted, accent, rule = t["color-graphite"], t["color-muted-on-paper"], t["accent"], t["line"]   # (the lines: the ink, unless the brand draws them in a colour of its own)
    if fmt == "s169": muted = fg   # a projector halves the grey's contrast in a lit room: what the audience reads is set in graphite
    out = []

    def text(x, y, txt, size, fill, anchor="start", weight=400):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill}" text-anchor="{anchor}">{html.escape(str(txt))}</text>')

    def lines(txt, width_pt, size, metrics=m):
        return charts.wrap(str(txt), width_pt, size, metrics)

    def named(txt, width_pt):
        """a step's or a branch's name: as long as its place takes in three lines"""
        ls = lines(txt, width_pt, small, mb); wide = max(mb.width(l, small) for l in ls)
        if len(ls) > 3 or wide > width_pt + 0.1:
            raise Refused(f"“{txt}” is too long for its place on {fmt} → shorten it to about {max(1, int(2.6 * width_pt / (mb.width(str(txt), small) / len(str(txt)))))} letters" + (f", no word longer than {max(1, int(width_pt / (wide / max(map(len, ls)))))}" if wide > width_pt + 0.1 else "") + "; detail goes in `note`" * (kind in ("flow", "cycle")))
        return ls

    def fits(texts, width_pt):
        """side by side only when every word fits its column and labels stay short: a label on two lines at most,
        a note or leaf on three (labels are set in the medium weight, so it is the measure)"""
        for txt, size, mt in texts:
            if not txt: continue
            if any(mt.width(w, size) > width_pt for w in str(txt).split()): return False
            if len(charts.wrap(str(txt), width_pt, size, mt)) > (2 if mt is mb else 3): return False
        return True

    kind = spec["diagram"]
    if kind == "flow":
        steps = spec["steps"]; n = len(steps)
        gut_ = scale.geometry(fmt)["gutter"] * MM if fmt == "s169" else 0   # a slide's flow stands on its columns; on paper the steps share the width, a label's width apart
        cw = min((W + gut_) / n, (100 if fmt == "s169" else 62) * MM)   # a natural pitch on the grid's columns (column plus gutter), never stretched
        if fmt == "s169" and cw < (W + gut_) / n: cw = (W + gut_) / round((W + gut_) / cw)   # a slide: whole column spans
        vertical = fmt == "pocket" or page or not fits([(st["label"], small, mb) for st in steps] + [(st.get("note", ""), cap, m) for st in steps], cw - max(small, gut_))
        if not vertical:
            y_rule = small * 1.0; r = small * 0.32; L = (n - 1) * cw + min(cw, W - (n - 1) * cw)
            H = y_rule + r + small * 1.6
            lw_ = cw - max(small, gut_)   # a column's measure: its pitch less the gutter after it (on paper, less a label's size)
            label_lines = [named(st["label"], lw_) for st in steps]
            note_lines = [lines(st.get("note", ""), lw_, cap) if st.get("note") else [] for st in steps]
            H += max(len(l) for l in label_lines) * small * 1.35 + max((len(l) for l in note_lines), default=0) * cap * lead + 4
            out.append(f'<line x1="{r:.2f}" y1="{y_rule:.2f}" x2="{(n - 1) * cw + r:.2f}" y2="{y_rule:.2f}" stroke="{rule}" stroke-width="1"/>')   # from the first dot to the last: no line, no arrow tip past the last step
            for k, st in enumerate(steps):
                x = k * cw; hi = st.get("highlight")
                out.append(f'<circle cx="{x + r:.2f}" cy="{y_rule:.2f}" r="{r:.2f}" fill="{accent if hi else fg}"/>')
                y = y_rule + r + small * 1.5
                for ln in label_lines[k]:
                    text(x, y, ln, small, fg, weight=500); y += small * 1.35
                for ln in note_lines[k]:
                    text(x, y + cap * 0.1, ln, cap, muted); y += cap * lead
        else:
            r = small * 0.32; x_rule = r; y = 0; row = []
            tw = min(W - small * 2, charts.slot_width(fmt, "column") * MM) if page else W - small * 2   # a page keeps a reading measure
            for k, st in enumerate(steps):
                ls = named(st["label"], tw); ns = lines(st.get("note", ""), tw, cap) if st.get("note") else []
                row.append((st, ls, ns))
            H = sum(len(ls) * small * 1.35 + len(ns) * cap * lead + small * 1.3 for _, ls, ns in row)
            extra = max(0.0, (min(field, n * 34 * MM) - H) / max(n - 1, 1)) if page else 0   # on a page the steps share the field
            H += extra * (n - 1)
            ys = []
            for k, (st, ls, ns) in enumerate(row):
                ys.append(y); y += len(ls) * small * 1.35 + len(ns) * cap * lead + small * 1.3 + (extra if k < n - 1 else 0)
            out.append(f'<line x1="{x_rule:.2f}" y1="{small * 0.7:.2f}" x2="{x_rule:.2f}" y2="{ys[-1] + small * 0.7:.2f}" stroke="{rule}" stroke-width="1"/>')   # from the first step to the last, no further
            for (st, ls, ns), y0 in zip(row, ys):
                hi = st.get("highlight")
                out.append(f'<circle cx="{x_rule:.2f}" cy="{y0 + small * 0.7:.2f}" r="{r:.2f}" fill="{accent if hi else fg}"/>')
                y = y0 + small
                for ln in ls: text(small * 1.4, y, ln, small, fg, weight=500); y += small * 1.35
                for ln in ns: text(small * 1.4, y, ln, cap, muted); y += cap * lead
    elif kind == "cycle":
        steps = spec["steps"]; n = len(steps)
        voice = charts.brands.load(brand).faces["heading"]; serif, sw = voice["family"], voice["weight"]   # the centre speaks in the display voice
        ms = charts.Metrics(charts.brands.load(brand).file("heading"))
        rr = small * 0.36; gap = small * 0.9          # dot radius; space between a dot and its label
        side_w = min(W * 0.28, (90 if fmt == "s169" else 50 if page else 46) * MM)   # widest a side label may wrap to (a slide has room beside the ring)
        mid_w = min(W * 0.62, (130 if fmt == "s169" else 80 if page else 70) * MM)   # top and bottom labels run wider; on a slide, on one line
        cs = {"s169": s["small"], "pocket": s["small"]}.get(fmt, s["lead"])   # the centre label: on a slide, the 20 pt reading size
        R_max = min({"s169": 32, "pocket": 30}.get(fmt, 56 if page else 34) * MM, W * (0.3 if page else 0.2))
        R_min = 14 * MM
        if spec.get("centre"):                         # the centre label sets a floor on the circle: the smallest ring whose chords hold it in three lines at most
            def holds(R_):
                ch = lambda nl: 2 * math.sqrt(max(0.0, (R_ - small * 0.5) ** 2 - (nl * 0.6 * cs) ** 2))
                return any(len(lines(spec["centre"], ch(nl), cs, ms)) <= nl and all(ms.width(w_, cs) <= ch(nl) for w_ in str(spec["centre"]).split()) for nl in (1, 2, 3))
            while R_min < R_max and not holds(R_min): R_min += 2
        side_w = max(min(side_w, (W - 2 * R_min) / 2 - gap - rr), small * 4)
        longest = max([mb.width(w_, small) for st in steps for w_ in str(st["label"]).split()] +
                      [m.width(w_, cap) for st in steps for w_ in str(st.get("note", "")).split()])
        if longest > side_w or fmt == "pocket":   # a phone page reads the loop as a list: a ring there would be a third of the width
            # too narrow for a ring with labels beside it: the same loop, stacked, with a return line to the start
            y = 0; out_v = []
            # stacked, the loop takes no title of its own: the page heading names it (a ring keeps its centre label)
            r = small * 0.32; xr = small * 2.4; xt = xr + small * 1.1; dots = []   # room for the return line's top leg to show before its head (6 pt and more)
            rows = [(st, named(st["label"], W - xt), lines(st["note"], W - xt, cap) if st.get("note") else []) for st in steps]
            natural = sum(small + len(ls) * small * 1.35 + len(ns) * cap * lead + small * 0.9 for _, ls, ns in rows)   # each row as drawn below: its first baseline, its lines, its gap
            extra = max(0.0, (min(field - y - small * 0.6 - 2, n * 30 * MM) - natural) / max(n - 1, 1)) if page else 0   # on a page the loop shares the field, its return line included
            for k, (st, ls, ns) in enumerate(rows):
                dots.append((y + small * 0.7, st.get("highlight")))
                yy = y + small
                for ln in ls: text(xt, yy, ln, small, fg, weight=500); yy += small * 1.35
                for ln in ns: text(xt, yy, ln, cap, muted); yy += cap * lead
                y = yy + small * 0.9 + (extra if k < n - 1 else 0)
            y0, y1 = dots[0][0], dots[-1][0]; xl = r
            out.append(f'<line x1="{xr:.2f}" y1="{y0:.2f}" x2="{xr:.2f}" y2="{y1:.2f}" stroke="{rule}" stroke-width="1"/>')
            out.append(f'<path d="M{xr:.2f},{y1:.2f} L{xr:.2f},{y1 + small * 0.6:.2f} L{xl:.2f},{y1 + small * 0.6:.2f} L{xl:.2f},{y0:.2f} L{xr - r - 3 - 4 * small / 8:.2f},{y0:.2f}" fill="none" stroke="{rule}" stroke-width="1"/>')
            k_ = small / 8; tip = xr - r - 3   # the return arrow stops clear of the first dot, with a closed head as on the ring
            out.append(f'<path d="M{tip - 6 * k_:.2f},{y0 - 2.6 * k_:.2f} L{tip:.2f},{y0:.2f} L{tip - 6 * k_:.2f},{y0 + 2.6 * k_:.2f} Z" fill="{rule}" stroke="{rule}" stroke-width="{max(1, small / 8 * 0.8):.2f}" stroke-linejoin="miter"/>')
            for cy_, hi in dots:
                out.append(f'<circle cx="{xr:.2f}" cy="{cy_:.2f}" r="{r:.2f}" fill="{accent if hi else fg}"/>')
            H = max(y, y1 + small * 0.6 + 2)
            return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W / MM:.2f}mm" height="{H / MM:.2f}mm" '
                    f'viewBox="0 0 {W:.2f} {H:.2f}" role="img">' + "".join(out) + "</svg>")

        def blocks():
            out_ = []
            for k, st in enumerate(steps):
                a = -math.pi / 2 + 2 * math.pi * k / n; c, sn = math.cos(a), math.sin(a)
                mid = abs(c) < 0.3; lw = mid_w if mid else side_w   # top and bottom labels stand centred above and below their nodes, clear of every arrowhead
                ls = named(st["label"], lw); ns = lines(st["note"], lw, cap) if st.get("note") else []
                w = max([mb.width(l, small) for l in ls] + [m.width(l, cap) for l in ns])
                h = len(ls) * small * 1.3 + len(ns) * cap * 1.4
                out_.append((st, a, c, sn, mid, ls, ns, w, h))
            return out_
        B = blocks()
        side = max([b[7] for b in B if not b[4]], default=0)
        R = max(R_min, min(R_max, (W - 2 * (side + gap + 3.5)) / 2))
        if height:   # a slide that gives the ring its field: as large as the field and the side labels allow
            top_h = max([b[8] for b in B if b[4] and b[3] < 0] or [0]); bot_h = max([b[8] for b in B if b[4] and b[3] > 0] or [0])
            reach = top_h + bot_h + 2 * (rr + gap * 0.6)   # the labels above the top node and below the bottom one
            R = max(R, min((height * MM - reach - 8) / 2, (W - 2 * (side + gap + 3.5)) / 2, 44 * MM))   # the ring takes the rest of the field

        def place(R, cy):
            o = []; cx = W / 2
            o.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{R:.2f}" fill="none" stroke="{rule}" stroke-width="{max(1, small / 8 * 0.8):.2f}"/>')   # the ring as heavy as its arrowheads
            ext = [cy - R, cy + R]; lab = []
            for st, a, c, sn, mid, ls, ns, w, h in B:
                x, y = cx + R * c, cy + R * sn
                b_ = a + math.pi / n; ax, ay = cx + R * math.cos(b_), cy + R * math.sin(b_)
                tx, ty, nx, ny = -math.sin(b_), math.cos(b_), math.cos(b_), math.sin(b_)
                k_ = small / 8 * (0.9 if fmt == "s169" else 1)   # arrowheads scale with the labels: a closed head at the ring's weight
                o.append(f'<path d="M{ax - 6 * k_ * tx + 2.6 * k_ * nx:.2f},{ay - 6 * k_ * ty + 2.6 * k_ * ny:.2f} L{ax:.2f},{ay:.2f} '
                         f'L{ax - 6 * k_ * tx - 2.6 * k_ * nx:.2f},{ay - 6 * k_ * ty - 2.6 * k_ * ny:.2f} Z" fill="{rule}" stroke="{rule}" stroke-width="{max(1, small / 8 * 0.8):.2f}" stroke-linejoin="miter"/>')
                o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{rr:.2f}" fill="{accent if st.get("highlight") else fg}"/>')
                if mid:
                    anchor, lx = "middle", x; x0 = x - w / 2
                    top = y - rr - gap * 0.6 - h if sn < 0 else y + rr + gap * 0.6
                else:
                    anchor = "start" if c > 0 else "end"; lx = x + (rr + gap) * (1 if c > 0 else -1)
                    x0 = lx if c > 0 else lx - w; top = y - h / 2
                lab.append({"ls": ls, "ns": ns, "lx": lx, "anchor": anchor, "x0": x0, "x1": x0 + w, "top": top, "h": h, "fixed": (("top" if sn < 0 else "bottom") if mid else "")})
            # labels that would touch are eased apart vertically
            pad = small * 0.5
            for _ in range(60):
                moved = False
                for p_ in range(len(lab)):
                    for q in range(p_ + 1, len(lab)):
                        A_, B_ = sorted((lab[p_], lab[q]), key=lambda d: d["top"])
                        if A_["x1"] <= B_["x0"] or B_["x1"] <= A_["x0"]: continue
                        over = A_["top"] + A_["h"] + pad - B_["top"]
                        if over <= 0.01: continue
                        # a top label can always rise and a bottom label sink; side labels share the difference
                        if A_["fixed"] == "top": A_["top"] -= over
                        elif B_["fixed"] == "bottom": B_["top"] += over
                        else: A_["top"] -= over / 2; B_["top"] += over / 2
                        moved = True
                if not moved: break
            for d in lab:                  # a side label clears the ring over its whole height, arrowheads included
                if d["anchor"] != "middle":
                    lo_, hi_ = d["top"] - cy, d["top"] + d["h"] - cy
                    dy = 0 if lo_ <= 0 <= hi_ else min(abs(lo_), abs(hi_))
                    half = math.sqrt(max(R * R - dy * dy, 0)) + (3.5 if dy < R else 0)
                    sgn = 1 if d["anchor"] == "start" else -1
                    d["lx"] = sgn * max(sgn * (d["lx"] - cx), half + gap * 0.5) + cx
                ly = d["top"] + small * 0.95
                for ln in d["ls"]: o.append(("t", d["lx"], ly, ln, small, fg, d["anchor"], 500)); ly += small * 1.3
                for ln in d["ns"]: o.append(("t", d["lx"], ly - small * 0.95 + cap * 0.95, ln, cap, muted, d["anchor"], 400)); ly += cap * 1.4
                ext += [d["top"], d["top"] + d["h"]]
            if spec.get("centre"):
                # the centre label sets in the chord the ring leaves at its lines' height, broken by the page's order
                # (never "The / decision / habit" when "The / decision habit" fits)
                chord = lambda nl, sz: 2 * math.sqrt(max(0.0, (R - small * 0.5) ** 2 - (nl * 0.6 * sz) ** 2))
                cs_, cl = cs, [str(spec["centre"])]
                if ms.width(cl[0], cs) > chord(1, cs):
                    cl = lines(spec["centre"], chord(2, cs), cs, ms)
                    if len(cl) > 2: cl = lines(spec["centre"], chord(3, cs), cs, ms)
                    if len(cl) > 1 and ms.width(str(spec["centre"]), small) <= chord(1, small): cl, cs_ = [str(spec["centre"])], small   # a small ring: the centre steps down to its labels' size, on one line
                y0 = cy - (len(cl) - 1) * cs_ * 0.6 + cs_ * 0.35
                for ln in cl:
                    o.append(f'<text x="{cx:.2f}" y="{y0:.2f}" font-family="{serif}" font-size="{cs_}" font-weight="{sw}" '
                             f'fill="{fg}" text-anchor="middle">{html.escape(ln)}</text>'); y0 += cs_ * 1.2
            return o, min(ext), max(ext)
        def fits_frame(R_):   # every label inside the drawing's width at this ring size
            o_, _, _ = place(R_, 0)
            for e in o_:
                if isinstance(e, tuple):
                    w_ = max(mb.width(e[3], e[4]), m.width(e[3], e[4]))
                    x0_ = {"middle": e[1] - w_ / 2, "end": e[1] - w_}.get(e[6], e[1])
                    if x0_ < -0.5 or x0_ + w_ > W + 0.5: return False
            return True
        while R > R_min and not fits_frame(R): R -= 2
        def tall_(R_):   # the drawing, labels above and below the ring included, taller than the field it is given
            _, lo_, hi_ = place(R_, 0)
            lim = height * MM if height else field   # a slide gives its drawing the field under its own heading
            return lim and width == "full" and hi_ - lo_ + 2 > lim
        while R > 14 * MM and tall_(R): R -= 2   # the ring is sized from the field: as large as the width and the height allow (the field wins over the centre label's floor)
        _, lo, hi = place(R, 0)
        o, lo2, hi2 = place(R, -lo)
        H = hi2 + 2
        for e in o:
            if isinstance(e, tuple): text(*e[1:])
            else: out.append(e)
    else:  # tree
        br = spec["branches"]; n = len(br)
        vertical = fmt == "pocket" or not fits([(b["label"], small, mb) for b in br] + [(l, cap, m) for b in br for l in b.get("leaves") or []], (W + scale.geometry(fmt)["gutter"] * MM) / n - max(small, scale.geometry(fmt)["gutter"] * MM))
        if not vertical:
            cw = (W + scale.geometry(fmt)["gutter"] * MM) / n; y_root = small; y_bar = small * (4.4 if page else 2.0 if fmt == "s169" else 3.2); y_dot = y_bar + small * (2.2 if page else 1.0 if fmt == "s169" else 1.4)
            rr = small * 0.3
            xm = (n - 1) * cw / 2 + rr   # the root stands over the middle of its branches, not over the first one
            tw = mb.width(str(spec["root"]), small)
            text(max(0.0, min(xm - tw / 2, W - tw)), y_root, spec["root"], small, fg, weight=500)   # centred, inside the frame
            out.append(f'<line x1="{xm:.2f}" y1="{y_root + small * 0.5:.2f}" x2="{xm:.2f}" y2="{y_bar:.2f}" stroke="{rule}" stroke-width="1"/>')   # a stem from the root's label to the bar: one dot per child, none at the junction
            out.append(f'<line x1="{rr:.2f}" y1="{y_bar:.2f}" x2="{(n - 1) * cw + rr:.2f}" y2="{y_bar:.2f}" stroke="{rule}" stroke-width="1"/>')
            H = y_dot
            for k, b in enumerate(br):
                x = k * cw; hi = b.get("highlight")
                out.append(f'<line x1="{x + rr:.2f}" y1="{y_bar:.2f}" x2="{x + rr:.2f}" y2="{y_dot:.2f}" stroke="{rule}" stroke-width="1"/>')
                out.append(f'<circle cx="{x + rr:.2f}" cy="{y_dot:.2f}" r="{rr:.2f}" fill="{accent if hi else fg}"/>')
                y = y_dot + small * (1.4 if fmt == "s169" else 1.6)
                for ln in named(b["label"], cw - max(small, scale.geometry(fmt)["gutter"] * MM)): text(x, y, ln, small, fg, weight=500); y += small * (1.25 if fmt == "s169" else 1.35)
                y += cap * 0.3
                leaves = [lines(l, cw - max(small, scale.geometry(fmt)["gutter"] * MM), cap) for l in b.get("leaves") or []]
                sep = cap * 0.5 if any(len(l) > 1 for ls_ in [leaves] for l in ls_) else 0   # wrapped leaves stay distinct
                for ls_ in leaves:
                    for ln in ls_: text(x, y, ln, cap, muted); y += cap * (1.3 if fmt == "s169" else lead)
                    y += sep
                H = max(H, y - sep)
            H += 4
        else:
            rr = small * 0.3; ind = small * 1.6; y = small
            text(rr * 2 + small * 0.5, y, spec["root"], small, fg, weight=500)   # the root stands out to the left of its branches, beside its own dot
            out.append(f'<circle cx="{rr:.2f}" cy="{y - small * 0.33:.2f}" r="{rr:.2f}" fill="{fg}"/>')
            top = y - small * 0.33; y += small * 1.6; last_y = top
            rows = [(b, named(b["label"], W - ind - small), [lines(l, W - ind - small, cap) for l in b.get("leaves") or []]) for b in br]
            natural = sum(small * 0.6 + len(ls) * small * 1.35 + sum(len(l) * cap * lead for l in lv) + small * 0.8 for _, ls, lv in rows)
            extra = max(0.0, min(field - y - natural, n * 10 * MM) / n) if page else 0   # on a page the branches share the field, the root's gap included
            y += extra
            for k, (b, ls, leaves) in enumerate(rows):
                hi = b.get("highlight"); yy = y + small * 0.2
                out.append(f'<line x1="{rr:.2f}" y1="{yy:.2f}" x2="{ind - 4:.2f}" y2="{yy:.2f}" stroke="{rule}" stroke-width="1"/>')
                out.append(f'<circle cx="{ind - 2:.2f}" cy="{yy:.2f}" r="{rr:.2f}" fill="{accent if hi else fg}"/>')
                last_y = yy; y += small * 0.6
                for ln in ls: text(ind + small * 0.4, y, ln, small, fg, weight=500); y += small * 1.35
                sep = cap * 0.5 if any(len(l) > 1 for l in leaves) else 0
                for ls_ in leaves:
                    for ln in ls_: text(ind + small * 0.4, y, ln, cap, muted); y += cap * lead
                    y += sep
                y += small * 0.8 + (extra if k < n - 1 else 0)
            out.append(f'<line x1="{rr:.2f}" y1="{top:.2f}" x2="{rr:.2f}" y2="{last_y:.2f}" stroke="{rule}" stroke-width="1"/>')
            H = y
    out = [o for o in out if o]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W / MM:.2f}mm" height="{H / MM:.2f}mm" '
            f'viewBox="0 0 {W:.2f} {H:.2f}" role="img">' + "".join(out) + "</svg>")


def matrix(grid, brand="neutral", fmt="a4", width_mm=100.0, height_mm=100.0, ticks=("", "", "", ""), xname="", yname=""):
    """a matrix page's drawing: `grid` rows from the top, each a list of cells, each a list of {label, hl}; `ticks`
    (x low, x high, y low, y high). Drawn for its page (design standard P4): the two axes as one path, every cell
    ruled the same hairline whatever the size, a vector dot per item and its label beside it, as large as the cells
    allow (lead size on paper, body on Pocket, small on slides), balanced over at most two lines. Returns (svg, key):
    the key is empty, or, when the labels cannot fit their cells, [(number, label, highlighted)] for the page to list."""
    t, family = charts.brand_tokens(brand)
    s = scale.FORMATS[fmt]["scale"]
    m = charts.Metrics(charts.brands.load(brand).file("text"))
    mb = charts.Metrics(charts.brands.load(brand).file("text", "strong"))
    fg, muted, accent = t["color-graphite"], t["color-muted-on-paper"], t["accent"]
    import re as _re
    plain = lambda v: html.unescape(_re.sub(r"<[^>]+>", "", str(v))).replace("\u00a0", " ")
    grid = [[[dict(it, label=plain(it["label"])) for it in cell] for cell in row] for row in grid]
    ticks = tuple(plain(v) for v in ticks)
    n = len(grid); W, Hmax = width_mm * MM, height_mm * MM
    tick = s["body"] if fmt in ("a4", "letter") else s["small"]
    xlo, xhi, ylo, yhi = ticks
    gut = max(m.width(ylo, tick), m.width(yhi, tick)) + tick          # the y ticks stand left of the grid
    ylead = s["caption"] * 1.8 if yname else 0                         # a slide names its y axis up the left edge
    gut += ylead
    foot = tick * 2.2                                                  # the x ticks under it
    gw = W - gut
    # the x axis is named on its tick line, between its two ends (one line less under the grid), else on a line below
    cap = s["caption"]; tr = cap * float(str(t.get("tracking-label", "0.24em")).replace("em", ""))
    arrow = " →" if charts.brands.load(brand).has("→", "text", "strong") else ""   # a face with no arrow names its axes without one: the ends say which way
    name = plain(xname).upper() + arrow if xname else ""; nw = mb.width(name, cap) + tr * len(name)
    inline_name = False   # the axis title on its own line under the tick labels: the tick row holds values only
    if name and not inline_name: foot += cap * 2
    gh = min(gw, Hmax - foot) if fmt in ("a4", "letter") else Hmax - foot        # paper: square cells; a slide or a phone: the field it has (a phone's tall page gives the cells their height)
    cw, ch = gw / n, gh / n
    pad = tick * 0.6
    out = []

    def text(x, y, txt, size, fill, anchor="start", weight=400):
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
                   f'fill="{fill}" text-anchor="{anchor}">{html.escape(str(txt))}</text>')

    def wrap2(txt, w, size, mt):
        """a label on two lines carries its weight below: "Log / falls behind", never "Log falls / behind" """
        ls = charts.wrap(txt, w, size, mt)
        if len(ls) == 2 and len(ls[1].split()) < len(ls[0].split()):
            words = txt.split(); k = len(words) // 2
            a, b = " ".join(words[:k]), " ".join(words[k:])
            if mt.width(b, size) <= w: return [a, b]
        return ls
    # the largest size at which every cell's items fit, each label on two lines at most; a slide sets its labels
    # closer (the room reads short lines), so two lines fit a slide's shorter cells
    lp = 1.1 if fmt == "s169" else 1.3
    if fmt == "s169": pad = tick * 0.25
    steps = {"a4": ("lead", "body", "small"), "letter": ("lead", "body", "small"), "pocket": ("lead", "body"), "s169": ("small",)}[fmt]   # a phone: lead or body size in the cells, else a numbered key
    def layout(size, strict=True, below=True):
        # each item a dot over its label, the label centred under it: the dot stands on its row's and column's ticks.
        # When the cells are too short for that (a slide), the label stands beside its dot, the cell's items centred
        r = size * 0.27; tw = (cw - size * 0.6) if below else (cw - 2 * r - size * 0.45 - size * 0.8)   # below: a label centred on its column may use the column, less the air between two labels
        for row in grid:
            for cell in row:
                lines = [wrap2(str(it["label"]), tw, size, mb if it.get("hl") else m) for it in cell]
                # a label holds one line, or two of two words at least: never a word alone
                # relaxed: a two-word label may stack one over one, never two words over one
                if any(len(l) > 2 or (len(l) == 2 and (min(len(x.split()) for x in l) < 2 if strict else len(l[-1].split()) < len(l[0].split()))) or any((mb if it.get("hl") else m).width(w, size) > tw for w in it["label"].split()) for l, it in zip(lines, cell)): return None
                need = (sum(2 * r + size * 0.55 + len(l) * size * lp for l in lines) + (len(lines) - 1) * size * 0.6) if below else (sum(len(l) * size * lp for l in lines) + (len(lines) - 1) * size * 0.5)
                if need + 2 * pad > ch: return None
        # a lone item's label hangs under its dot and may run past its cell's half (no rules inside): it must clear
        # every other item and stay above the x axis
        boxes = [b for _, _, _, _, b in place(size, r, below)]
        if any(b[3] > gh - size * 0.2 or b[1] < 0 for b in boxes): return None
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                A, B = boxes[a], boxes[b]
                if A[0] < B[2] and B[0] < A[2] and A[1] < B[3] + size * 0.4 and B[1] < A[3] + size * 0.4: return None
        return r
    def place(size, r, below=True):
        """[(item, dot x, dot top, label lines, box)]: each cell's items as one block centred on the cell; below, a lone
        item's dot on its ticks; beside, the dot at the cell's left, its label after it"""
        res = []
        for i, row in enumerate(grid):
            for j, cell in enumerate(row):
                tw = (cw - size * 0.6) if below else (cw - 2 * r - size * 0.45 - size * 0.8)
                blocks = [(it, wrap2(str(it["label"]), tw, size, mb if it.get("hl") else m)) for it in cell]
                if below and len(cell) == 2:   # two items share the cell side by side, both dots on the row's tick
                    half = [wrap2(str(it["label"]), cw / 2 - size * 0.6, size, mb if it.get("hl") else m) for it in cell]
                    if all(len(ls) <= 2 and all((mb if it.get("hl") else m).width(w, size) <= cw / 2 - size * 0.6 for w in it["label"].split()) for it, ls in zip(cell, half)):
                        for k_, (it, ls) in enumerate(zip(cell, half)):
                            cx = x0 + (j + 0.25 + 0.5 * k_) * cw; y = (i + 0.5) * ch - r
                            w_ = max((mb if it.get("hl") else m).width(l_, size) for l_ in ls)
                            res.append((it, cx, y, ls, (cx - w_ / 2, y, cx + w_ / 2, y + 2 * r + size * 1.55 + (len(ls) - 1) * size * lp)))
                        continue
                if below:
                    hs = [2 * r + size * 0.55 + len(ls) * size * lp for _, ls in blocks]
                    cx = x0 + (j + 0.5) * cw
                    y = (i + 0.5) * ch - r if len(blocks) == 1 else (i + 0.5) * ch - (sum(hs) + (len(hs) - 1) * size * 0.6) / 2
                    for (it, ls), h_ in zip(blocks, hs):
                        w_ = max((mb if it.get("hl") else m).width(l_, size) for l_ in ls)
                        res.append((it, cx, y, ls, (cx - w_ / 2, y, cx + w_ / 2, y + 2 * r + size * 1.55 + (len(ls) - 1) * size * lp)))
                        y += h_ + size * 0.6
                else:
                    hs = [len(ls) * size * lp for _, ls in blocks]
                    # one item: its dot on the row's tick and its label centred on the dot, whatever its line count
                    y = (i + 0.5) * ch - (sum(hs) + (len(hs) - 1) * size * 0.5) / 2 + (size * (lp - 1) / 2 if len(blocks) == 1 else 0)
                    cx = x0 + (j + 0.5) * cw
                    for (it, ls), h_ in zip(blocks, hs):
                        w_ = max((mb if it.get("hl") else m).width(l_, size) for l_ in ls)
                        res.append((it, cx, y, ls, (cx - r, y, cx + r + size * 0.45 + w_, y + h_)))
                        y += h_ + size * 0.5
        return res
    x0 = gut
    below = True
    # the largest size that holds (a two-word label may stack one over one: "Owners / overloaded" at lead size reads
    # better than both words at body size)
    def pairs_fit(size):   # every cell of two items can set them side by side, both dots on the row's tick
        for row in grid:
            for cell in row:
                if len(cell) == 2:
                    for it in cell:
                        mt = mb if it.get("hl") else m
                        if len(wrap2(str(it["label"]), cw / 2 - size * 0.6, size, mt)) > 2 or any(mt.width(w, size) > cw / 2 - size * 0.6 for w in it["label"].split()): return False
        return True
    ok = lambda k: layout(s[k]) is not None or layout(s[k], False) is not None
    # a size at which shared cells sit side by side beats a larger one that stacks them off their tick
    size = next((s[k] for k in steps if ok(k) and pairs_fit(s[k])), None) or next((s[k] for k in steps if ok(k)), None)
    if size is None:   # too short for a label under each dot: beside it. The dot still stands on its ticks; its label
        # runs to the next column's tick, so the grid gives up half a column on its right for the last column's labels
        below = False
        gw = (W - gut) / (1 + 0.5 / n); cw = gw / n
        size = next((s[k] for k in steps if layout(s[k], True, False) is not None or layout(s[k], False, False) is not None), None)
    keyed = size is None
    if keyed: below = True; gw = W - gut; cw = gw / n   # a key: the grid takes its full width again
    items = [it for row in grid for cell in row for it in cell]
    if keyed:
        # too many words for the cells (a dense grid on a phone): each dot carries a number and the labels stand in a
        # key under the drawing, set as text by the page, so it can run on like any list (returned with the drawing).
        # The grid gives the key its room
        size = s["small"]
        if True:
            kw = (W - 4 * MM) / 2 - size * 1.8
            rows = [len(charts.wrap(str(it["label"]), kw, size, m)) for it in items]
            half = (len(rows) + 1) // 2
            key_h = max(sum(rows[:half]), sum(rows[half:])) * size * 1.6 + half * size * 0.4 + tick * 2
            gh = max(min(gw, Hmax - foot - key_h), n * size * 2.2); ch = gh / n
    r = size * 0.27
    x0, y1 = gut, gh                                                   # the grid's left edge and its baseline
    # hairline rules inside, one path; the axes over them, one path
    # the two axes alone: no rules inside, white space keeps the cells apart (D3)
    out.append(f'<path d="M{x0:.2f},0 V{y1:.2f} H{x0 + gw:.2f}" fill="none" stroke="{fg}" stroke-width="1" stroke-linejoin="miter"/>')
    # a tick at every level, so a middle row reads as one; the ends are named
    tl = 6 if fmt == "s169" else 3   # a tick a room can see
    ticks_d = "".join(f"M{x0 - tl:.2f},{(k + 0.5) * ch:.2f} H{x0:.2f} " for k in range(n)) + "".join(f"M{x0 + (k + 0.5) * cw:.2f},{y1:.2f} V{y1 + tl:.2f} " for k in range(n))
    out.append(f'<path d="{ticks_d}" fill="none" stroke="{fg}" stroke-width="1"/>')
    text(x0 - tick * 0.7, 0.5 * ch + tick * 0.35, ticks[3], tick, muted, anchor="end")
    text(x0 - tick * 0.7, (n - 0.5) * ch + tick * 0.35, ticks[2], tick, muted, anchor="end")
    # the x ends centre on their ticks, or, when wider than half a cell allows, align to the grid's own edges
    right = W - (x0 + gw)   # the room right of the grid (labels beside their dots keep half a column there)
    lo_c = m.width(xlo, tick) / 2 <= 0.5 * cw + gut - 1; hi_c = m.width(xhi, tick) / 2 <= 0.5 * cw + right - 1
    text(x0 + 0.5 * cw if lo_c else x0, y1 + tick * 1.6, ticks[0], tick, muted, anchor="middle" if lo_c else "start")
    text(x0 + (n - 0.5) * cw if hi_c else W, y1 + tick * 1.6, ticks[1], tick, muted, anchor="middle" if hi_c else "end")
    if yname:   # a slide has no line to spare above the grid: the y axis is named up its left edge, rotated
        cap_ = s["caption"]; yn = plain(yname).upper() + arrow
        tr_y = max(0.0, min(tr, (gh - mb.width(yn, cap_)) / len(yn)))   # the tracking gives way before the name outruns the grid
        out.append(f'<text transform="translate({cap_ * 0.95:.2f},{gh / 2:.2f}) rotate(-90)" font-family="{family}" font-size="{cap_}" font-weight="500" fill="{muted}" '
                   f'text-anchor="middle" letter-spacing="{tr_y:.2f}">{html.escape(yn)}</text>')
    if name:
        ny = y1 + tick * 1.6 if inline_name else y1 + tick * 1.6 + cap * 2
        nx = min(max(x0 + gw / 2, nw / 2), W - nw / 2)   # centred on the grid, kept inside the drawing
        out.append(f'<text x="{nx:.2f}" y="{ny:.2f}" font-family="{family}" font-size="{cap}" font-weight="500" fill="{muted}" '
                   f'text-anchor="middle" letter-spacing="{tr:.2f}">{html.escape(name)}</text>')
    tw = cw - 2 * pad
    num = 0; key_x, key_y = {}, {}
    for i, row in enumerate(grid):
        for j, cell in enumerate(row):
            if keyed:
                for it in cell:   # dot and number, side by side along the cell, then the next row
                    hl = it.get("hl"); num += 1
                    kx = x0 + j * cw + pad + key_x.get((i, j), 0)
                    if kx + 2 * r + size * 1.6 > x0 + (j + 1) * cw - pad and key_x.get((i, j), 0): key_x[(i, j)] = 0; key_y[(i, j)] = key_y.get((i, j), 0) + size * lp; kx = x0 + j * cw + pad
                    ky = i * ch + pad + size * 0.95 + key_y.get((i, j), 0)
                    out.append(f'<circle cx="{kx + r:.2f}" cy="{ky - size * 0.34:.2f}" r="{r:.2f}" fill="{accent if hl else fg}"/>')
                    text(kx + 2 * r + size * 0.3, ky, num, size, fg, weight=500 if hl else 400)
                    key_x[(i, j)] = key_x.get((i, j), 0) + 2 * r + size * 0.3 + m.width(str(num), size) + size * 0.8
                continue
    if not keyed:
        for it, cx, y, ls, _ in place(size, r, below):
            hl = it.get("hl")
            if below:
                out.append(f'<circle cx="{cx:.2f}" cy="{y + r:.2f}" r="{r:.2f}" fill="{accent if hl else fg}"/>')
                ty = y + 2 * r + size * 1.3   # the label's cap height half a size under the dot
                for ln in ls:
                    text(cx, ty, ln, size, fg, anchor="middle", weight=500 if hl else 400); ty += size * lp
            else:
                ty = y + size * 0.75   # the first baseline under the block's top
                dy = (len(ls) - 1) * size * lp / 2 + size * 0.09   # the dot on the middle of the label's lines, and a lone item's on its tick: one row, one dot height
                out.append(f'<circle cx="{cx:.2f}" cy="{ty - size * 0.34 + dy:.2f}" r="{r:.2f}" fill="{accent if hl else fg}"/>')
                for ln in ls:
                    text(cx + r + size * 0.45, ty, ln, size, fg, weight=500 if hl else 400); ty += size * lp
    H = y1 + foot
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W / MM:.2f}mm" height="{H / MM:.2f}mm" '
           f'viewBox="0 0 {W:.2f} {H:.2f}" role="img">' + "".join(out) + "</svg>")
    return svg, ([(k + 1, it["label"], bool(it.get("hl"))) for k, it in enumerate(items)] if keyed else [])
