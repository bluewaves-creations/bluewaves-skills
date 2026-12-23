"""Bluewaves — Griffe Studio · the three drawings of risk, as SVG.

Each is a small YAML file placed like any diagram (core/diagrams.py). Areas and levels are the author's words, and
scores the author's numbers: Griffe checks that they agree and never computes one.

    diagram: terrain                      # where the risks stand: four areas of charcoal, the darker the more urgent
    x: [Rare, Possible, Likely, Frequent]
    y: [Minor, Moderate, Major, Critical] # from the bottom of the map
    areas: [Decide, Act, Watch, Accept]   # from the most urgent
    cells:                                # as the map is seen, its top row first: a score and its area
      - [4 Watch, 8 Act, 12 Decide, 16 Decide]
      - [3 Watch, 6 Watch, 9 Act, 12 Decide]
      - [2 Accept, 4 Watch, 6 Watch, 8 Act]
      - [1 Accept, 2 Accept, 3 Watch, 4 Watch]
    risks:                                # twelve at most, each by its name
      - { label: Sole source, x: Frequent, y: Critical, highlight: true }

    diagram: drift                        # where they move: last year, today and the target, one line a risk
    scale: [1, 16]
    act: 8                                # optional: the score from which the reader acts
    names: { before: 2025, now: 2026 }    # optional: last year, today and target, in other words
    risks:
      - { label: Sole source, before: 9, now: 16, target: 6, highlight: true }

    diagram: ledger                       # which come first: one column an area
    areas: [Decide, Act, Watch]           # from the most urgent
    risks:
      - { label: Sole source, score: 16, area: Decide, change: 7, owner: Buying, control: weak, highlight: true }
"""
import html, math, os, re, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
import scale, charts, brand as brands, words

MM = 72 / 25.4
KINDS = ("terrain", "drift", "ledger")
MOST = {"terrain": (12, 12), "drift": (7, 12), "ledger": (10, 12)}   # on a slide, on paper
CAP = 0.72   # a capital's height, in ems, as the design standard's white space is read


class Refused(Exception):
    """a drawing its place cannot hold to the standard: what is wrong → what to change"""


# ---------------------------------------------------------------- the check

def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool)
def show(v): return f"{v:g}".replace("-", "−")


def cell(v):
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s+(\S.*?)\s*", str(v))
    return (float(m[1]), m[2]) if m else None


def validate(spec):
    kind = spec["diagram"]; e = []; risks = spec.get("risks")
    if not isinstance(risks, list) or not risks: return ["no risks → list them under `risks:`, one `- { label: … }` each"]
    if len(risks) > MOST[kind][1]:
        what = {"terrain": "a map holds twelve risks: keep those the reader must decide on", "drift": "a page shows twelve moves: keep those that matter", "ledger": "a page ranks twelve risks: keep the first"}[kind]
        e.append(f"{len(risks)} risks → {what}")
    for i, r in enumerate(risks, 1):
        if not isinstance(r, dict) or not r.get("label"): e.append(f"risks[{i}] needs a label → write `- {{ label: Sole source, … }}`")
        elif len(str(r["label"]).split()) > 4: e.append(f"risks[{i}].label has more than 4 words → shorten it")
    if e: return e
    if sum(1 for r in risks if r.get("highlight")) > 1: e.append("more than one highlighted risk → keep `highlight: true` on the one that matters")
    return e + {"terrain": check_terrain, "drift": check_drift, "ledger": check_ledger}[kind](spec, risks)


def names(spec, key, lo, hi, order):
    v = spec.get(key)
    if not isinstance(v, list) or not lo <= len(v) <= hi or any(isinstance(x, (dict, list)) or not str(x).strip() for x in v) or len(set(map(str, v))) != len(v):
        want = f"{lo}" if lo == hi else f"{lo} to {hi}"
        return [f"`{key}` needs {want} different names, {order} → write `{key}: [{'Decide, Act, Watch, Accept' if key == 'areas' else 'Rare, Possible, Likely, Frequent' if key == 'x' else 'Minor, Moderate, Major, Critical'}]`"]
    return []


def check_terrain(spec, risks):
    e = names(spec, "x", 4, 4, "from the left") + names(spec, "y", 4, 4, "from the bottom") + names(spec, "areas", 4, 4, "from the most urgent")
    grid = spec.get("cells")
    if not isinstance(grid, list) or len(grid) != 4 or any(not isinstance(row, list) or len(row) != 4 for row in grid):
        return e + ["`cells` needs 4 rows of 4, the top row first → write each cell as its score and its area: `[4 Watch, 8 Act, 12 Decide, 16 Decide]`"]
    if e: return e
    xs, ys, areas = ([str(v) for v in spec[k]] for k in ("x", "y", "areas")); got = []
    for j, row in enumerate(grid):
        for i, v in enumerate(row):
            c = cell(v)
            if not c or c[1] not in areas: e.append(f"cells, row {j + 1}, cell {i + 1}: “{v}” is not a score and one of the areas → write `12 {areas[0]}`"); continue
            got.append((c[0], areas.index(c[1]), j, i))
    if e: return e
    for a in got:   # a higher score never stands in a calmer area
        b = next((b for b in got if b[0] >= a[0] and b[1] > a[1]), None)
        if b: e.append(f"cells: a score of {show(a[0])} is “{areas[a[1]]}” and one of {show(b[0])} is “{areas[b[1]]}” → give the higher score the more urgent area, and equal scores the same one"); break
    at = {(j, i): (s, areas[a]) for s, a, j, i in got}
    for n, r in enumerate(risks, 1):
        for k, known in (("x", xs), ("y", ys)):
            if str(r.get(k)) not in known: e.append(f"risks[{n}] ({r['label']}): `{k}: {r.get(k)}` is not a level of the map → use one of {', '.join(known)}")
        if str(r.get("x")) in xs and str(r.get("y")) in ys:
            s, a = at[(3 - ys.index(str(r["y"])), xs.index(str(r["x"])))]
            if r.get("score") is not None and r["score"] != s: e.append(f"risks[{n}] ({r['label']}): its score is {r['score']}, and its cell says {show(s)} → correct the score or the place")
            if r.get("area") is not None and str(r["area"]) != a: e.append(f"risks[{n}] ({r['label']}): its area is {r['area']}, and its cell says {a} → correct the area or the place")
    return e


def check_drift(spec, risks):
    s = spec.get("scale")
    if not isinstance(s, list) or len(s) != 2 or not all(map(number, s)) or s[0] >= s[1]: return ["`scale` needs its lowest and highest score → write `scale: [1, 16]`"]
    if len(risks) < 2: return ["one risk → say its move in a sentence; a drawing of moves needs at least two"]
    said = spec.get("names") or {}
    if not isinstance(said, dict) or not set(said) <= {"before", "now", "target"} or any(len(str(v).split()) > 2 for v in said.values()): return ["`names` renames `before`, `now` and `target`, two words at most → write `names: { before: 2025, now: 2026 }`"]
    e = []; lo, hi = s; inside = lambda v: number(v) and lo <= v <= hi
    if spec.get("act") is not None and not inside(spec["act"]): e.append(f"`act: {spec['act']}` is off the scale → give a score from {show(lo)} to {show(hi)}")
    for n, r in enumerate(risks, 1):
        if not inside(r.get("now")): e.append(f"risks[{n}] ({r['label']}): `now` needs a score from {show(lo)} to {show(hi)} → write `now: 12`")
        for k in ("before", "target"):
            if r.get(k) is not None and not inside(r[k]): e.append(f"risks[{n}] ({r['label']}): `{k}: {r[k]}` is off the scale → give a score from {show(lo)} to {show(hi)}, or leave `{k}` out when there is none")
    if not e and all(r.get("before") in (None, r["now"]) for r in risks): e.append("no risk moved → a drawing of moves needs one; to rank risks use `diagram: ledger`")
    return e


def check_ledger(spec, risks):
    e = names(spec, "areas", 2, 4, "from the most urgent")
    if e: return e
    areas = [str(a) for a in spec["areas"]]; low = {}
    for n, r in enumerate(risks, 1):
        if not number(r.get("score")): e.append(f"risks[{n}] ({r['label']}): no score → write `score: 12`")
        if str(r.get("area")) not in areas: e.append(f"risks[{n}] ({r['label']}): `area: {r.get('area')}` is not one of the areas → use one of {', '.join(areas)}")
        if r.get("change") is not None and r["change"] != "new" and not number(r["change"]): e.append(f"risks[{n}] ({r['label']}): `change: {r['change']}` is not a number of points → write `change: 7`, `change: -3` or `change: new`")
        if r.get("control") is not None and r["control"] not in ("weak", "partial", "good", "proven"): e.append(f"risks[{n}] ({r['label']}): `control: {r['control']}` → use weak, partial, good or proven")
        if r.get("owner") and len(str(r["owner"]).split()) > 3: e.append(f"risks[{n}] ({r['label']}): the owner has more than 3 words → name the person or the team")
    if e: return e
    for k, a in enumerate(areas):
        held = [r["score"] for r in risks if str(r["area"]) == a]
        if not held: e.append(f"“{a}” holds no risk → remove it from `areas`, or add its first risk")
        elif low and max(held) >= min(low.values()): b = min(low, key=low.get); e.append(f"a score of {show(max(held))} is “{a}” and one of {show(low[b])} is “{b}” → give the higher score the more urgent area, and equal scores the same one")
        if held: low[a] = min(held)
    for a, v in (spec.get("total") or {}).items():
        held = sum(str(r["area"]) == str(a) for r in risks)
        if str(a) not in areas or not number(v) or v < held: e.append(f"`total`: {a}: {v} → give, for one of the areas, how many risks it holds in all ({held} or more)")
    return e


# ---------------------------------------------------------------- the pen

class Pen:
    def __init__(self, brand, fmt, slot, room, lang):
        b = brands.load(brand); t = b.tokens; self.family = charts.brand_tokens(brand)[1]
        self.m, self.mb = charts.Metrics(b.file("text")), charts.Metrics(b.file("text", "strong"))
        self.fg, self.bg, self.muted = t["fg"], t["bg"], t["muted"]; self.tones = b.tones(); self.soft = brands.mix(t["fg"], t["bg"], 0.86)
        self.accent, self.accent_text = b.colors()["highlight"], t["accent-text"]
        self.quiet_dark, self.accent_dark = t.get("color-muted-on-graphite"), t.get("accent-on-dark")
        self.fmt, self.slot, self.slide = fmt, slot, fmt == "s169"; self.w = words.risk(lang)
        g = scale.geometry(fmt); self.gutter = g["gutter"] * MM; self.pitch = (g["col"] + g["gutter"]) * MM
        self.W = charts.slot_width(fmt, slot) * MM; self.room = (room or scale.field(fmt)) * MM; self.out = []
        self.sizes = scale.FORMATS[fmt]["scale"]
        # a drawing with a page to itself is set larger than one in running text; a slide has one size
        page = slot == "full"; s = self.sizes
        self.z = s["body"] if page and fmt in ("a4", "letter") else s["small"]
        self.zs = s["small"] if page else s["caption"]

    def width(self, txt, size=None, strong=False): return (self.mb if strong else self.m).width(str(txt), size or self.z)
    def text(self, x, y, txt, fill=None, anchor="start", strong=False, size=None):
        self.out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{self.family}" font-size="{size or self.z}" font-weight="{500 if strong else 400}" fill="{fill or self.fg}" text-anchor="{anchor}">{html.escape(str(txt))}</text>')
    def line(self, x1, y1, x2, y2, w=1.0, c=None): self.out.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c or self.fg}" stroke-width="{w}"/>')
    def dot(self, x, y, r, c=None): self.out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{c or self.fg}"/>')
    def ring(self, x, y, r, c=None, w=1.0): self.out.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r - w / 2:.2f}" fill="{self.bg}" stroke="{c or self.fg}" stroke-width="{w}"/>')
    def column(self, width, least=1):
        """the first column line a text of this width stands clear of; on a phone, whose columns are wide, the width itself"""
        if self.fmt == "pocket": return width + 0.9 * self.z
        return max(least, math.ceil((width + 0.9 * self.z) / self.pitch)) * self.pitch
    def svg(self, H):
        if H > self.room + 0.5: raise Refused(f"the drawing is {H / MM:.0f} mm tall on {self.fmt}, and its place holds {self.room / MM:.0f} mm → keep fewer risks, or leave out the source line if there is one")
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.W / MM:.2f}mm" height="{H / MM:.2f}mm" viewBox="0 0 {self.W:.2f} {H:.2f}">' + "".join(self.out) + "</svg>"


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    kind = spec["diagram"]; most = MOST[kind][0]
    if fmt == "s169":
        if slot != "full": raise Refused(f"a {kind} beside other content on a slide → give it a `figure` page of its own")
        if len(spec["risks"]) > most: raise Refused(f"{len(spec['risks'])} risks on a slide → keep the {most} that matter; the rest belongs in a report")
    pen = Pen(brand, fmt, slot, room, lang)
    return {"terrain": terrain, "drift": drift, "ledger": ledger}[kind](spec, pen)


# ---------------------------------------------------------------- terrain

HEAD, FOOT = 1.34, 0.25   # ems from the map to the baseline of its columns' names on paper, and what hangs under a last line

def outline(cells, X, Y):
    """one closed line round an area, whatever its shape, so no seam shows inside it"""
    edges = set()
    for j, i in cells:
        a, b, c, d = (X[i], Y[j]), (X[i + 1], Y[j]), (X[i + 1], Y[j + 1]), (X[i], Y[j + 1])
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            if (q, p) in edges: edges.remove((q, p))
            else: edges.add((p, q))
    after = {}
    for p, q in sorted(edges): after.setdefault(p, []).append(q)
    d = ""
    while after:   # (two cells that touch at a corner make two rings)
        first = p = min(after); d += f"M{p[0]:.2f},{p[1]:.2f}"
        while True:
            q = after[p].pop()
            if not after[p]: del after[p]
            if q == first: break
            d += f" L{q[0]:.2f},{q[1]:.2f}"; p = q
        d += " Z"
    return d


def parts(cells):
    """an area's cells, a list for each piece that holds together"""
    left = set(cells); out = []
    while left:
        piece, todo = [], [min(left)]; left.discard(todo[0])
        while todo:
            j, i = todo.pop(); piece.append((j, i))
            for c in ((j - 1, i), (j + 1, i), (j, i - 1), (j, i + 1)):
                if c in left: left.discard(c); todo.append(c)
        out.append(piece)
    return out


def terrain(spec, p):
    xs, ys, areas = ([str(v) for v in spec[k]] for k in ("x", "y", "areas"))
    grid = [[cell(v) for v in row] for row in spec["cells"]]; tone = {a: p.tones[k] for k, a in enumerate(reversed(areas))}
    held = {}
    for r in spec["risks"]: held.setdefault((3 - ys.index(str(r["y"])), xs.index(str(r["x"]))), []).append(r)
    first = {}   # the cell where each piece of an area says its name
    for a in areas:
        for piece in parts([(j, i) for j in range(4) for i in range(4) if grid[j][i][1] == a]): first[min(piece)] = a
    # the largest setting its place holds
    zs = [(p.z, p.zs)] + ([(p.zs, p.sizes["caption"])] if not p.slide and p.zs < p.z else []) + ([(p.sizes["caption"],) * 2] if p.fmt == "pocket" else [])
    why = None
    for (z, zl), inset in [(s, 0.8 if p.fmt != "pocket" else 0.7) for s in dict.fromkeys(zs)] if not p.slide else [(zs[0], 0.6), (zs[0], 0.45)]:
        p.z = z
        if p.slide and max(p.width(y, zl) for y in ys) + 0.9 * z > 3 * p.pitch: raise Refused("the levels of `y` are too wide for a slide → shorten their names")
        x0 = p.column(max(p.width(y, zl) for y in ys), 2 if p.slide else 1); cw = 2 * p.pitch if p.slide else (p.W - x0) / 4   # a slide's cells stand on its columns
        laid, bad = lay(p, z, zl, cw, inset * z, xs, grid, held, first); why = why or bad
        if laid: return paint(p, z, zl, x0, cw, laid, xs, ys, areas, grid, first, tone)
    raise Refused(why)


def level(need, room):
    """the rows that say least share what height is left, so the rows of a map differ as little as they can"""
    spare = min(room, 4 * max(need)) - sum(need); rows = list(need)
    while spare > 0.01:
        low = min(rows); short = [k for k, h in enumerate(rows) if h < low + 0.01]; more = min([h for h in rows if h >= low + 0.01], default=low + spare) - low
        more = min(more, spare / len(short)); spare -= more * len(short)
        for k in short: rows[k] += more
    return rows


def lay(p, z, zl, cw, pad, xs, grid, held, first):
    """(row heights, extra line per row, each risk's lines), or what does not fit"""
    step = (1.175 if p.slide else 1.3) * z; inner = cw - 2 * pad
    for x in xs:
        if p.width(x, zl) > inner: return None, f"“{x}” is wider than its column on {p.fmt} → shorten the level's name"
    said = {}
    for c, rs in held.items():
        for r in rs:
            strong = bool(r.get("highlight")); ls = charts.wrap(str(r["label"]), inner, z, p.mb if strong else p.m)
            wide = next((l for l in ls if p.width(l, z, strong) > inner), None)
            if wide: return None, f"“{wide}” is wider than its cell on {p.fmt} → shorten the risk's name"
            said.setdefault(c, []).append((r, ls))
    extra = []
    for j in range(4):   # an area's name follows its first score, so it never reads as the next cell's; a row where one cannot gives them a line of their own
        tight = False
        for i in range(4):
            a = first.get((j, i))
            if a and p.width(a, zl) > inner: return None, f"“{a}” is wider than its cell on {p.fmt} → shorten the area's name"
            if a and p.width(show(grid[j][i][0]), z, True) + 0.55 * z + p.width(a, zl) > inner: tight = True
        extra.append(step if tight else 0)
    apart = {c: 0.5 * z if len(rs) > 1 and any(len(ls) > 1 for _, ls in rs) else 0 for c, rs in said.items()}   # a name on two lines never reads as two risks
    names = lambda c: step * sum(len(ls) for _, ls in said.get(c, [])) + apart.get(c, 0) * (len(said.get(c, [])) - 1)
    tall = [CAP * z + extra[j] + max(0, *(names((j, i)) + 0.3 * z * (len(said.get((j, i), [])) > 1) for i in range(4))) for j in range(4)]
    # rows close up when the place is short, to the least an area allows; a slide's columns are named one row below the last
    loose, least = (0.63, 0.45) if p.slide else (0.9, 0.7); under = CAP * z if p.slide else HEAD * zl
    top = min(loose * z, max(least * z, (p.room - FOOT * zl - under - sum(tall)) / (9 if p.slide else 8))); under += top if p.slide else 0
    room = p.room - FOOT * zl - under; need = [2 * top + h for h in tall]
    # even rows when the place holds them, but for a row that grows with a cell of several risks; on paper a cell keeps some height of its own
    single = [h for j, h in enumerate(need) if all(len(said.get((j, i), [])) < 2 for i in range(4))]
    even = [max(h, max(single, default=0), 0 if p.slide else min(cw * 0.62, room / 4)) for h in need]
    if sum(even) <= room: need = even
    elif sum(need) > room + 0.5:
        long = [str(r["label"]) for rs in said.values() for r, ls in rs if len(ls) > 1]
        two = ", or shorten the names that take two lines: " + ", ".join(f"“{x}”" for x in long) if long else ""
        return None, f"its rows are {sum(need) / MM:.0f} mm tall on {p.fmt}, and its place holds {room / MM:.0f} mm → keep fewer risks in one cell{', or leave out the source line if there is one' if p.slide else ''}{two}"
    else: need = level(need, room)
    return (need, extra, said, pad, top, step, under, apart), None


def paint(p, z, zl, x0, cw, laid, xs, ys, areas, grid, first, tone):
    rows, extra, said, pad, top, step, under, apart = laid
    X = [x0 + k * cw for k in range(5)]; Y = [sum(rows[:k]) for k in range(5)]
    for a in areas:
        cells = [(j, i) for j in range(4) for i in range(4) if grid[j][i][1] == a]
        if cells and tone[a] != p.bg: p.out.append(f'<path d="{outline(cells, X, Y)}" fill="{tone[a]}"/>')
    for j in range(4):
        base = Y[j] + top + CAP * z + extra[j]; p.text(0, base, ys[3 - j], p.muted, size=zl)
        for i in range(4):
            score, a = grid[j][i]; ground = tone[a]; dark = ground == p.fg
            ink = p.bg if dark else p.fg; quiet = p.quiet_dark if dark else p.muted if ground == p.bg else p.soft if brands.ratio(p.soft, ground) >= 4.5 else p.fg
            rs = said.get((j, i), []); hot = any(r.get("highlight") for r, _ in rs)
            red = p.accent_dark if dark else p.accent_text
            if not red or brands.ratio(red, ground) < (3 if z >= 18 else 4.5): red = ink   # where the accent cannot be read, the weight alone says it
            p.text(X[i] + pad, base, show(score), red if hot else quiet or ink, strong=hot, size=z)
            if (j, i) in first:
                if extra[j]: p.text(X[i] + pad, base - step, first[(j, i)], quiet or ink, size=zl)
                else: p.text(X[i] + pad + p.width(show(score), z, hot) + 0.55 * z, base, first[(j, i)], quiet or ink, size=zl)
            y = base
            for n, (r, ls) in enumerate(rs):
                y += apart.get((j, i), 0) * (n > 0)
                for l in ls: y += step; p.text(X[i] + pad, y, l, ink, strong=bool(r.get("highlight")), size=z)
    H = Y[4] + under
    for i, x in enumerate(xs): p.text(X[i] + pad, H, x, p.muted, size=zl)
    return p.svg(H + FOOT * zl)


# ---------------------------------------------------------------- drift

def drift(spec, p):
    risks = spec["risks"]; lo, hi = spec["scale"]; z = p.z; w = dict(p.w, **{k: str(v) for k, v in (spec.get("names") or {}).items() if k in ("before", "now", "target")})
    label = str(spec.get("label") or w["score"])
    x0 = p.column(max([p.width(label)] + [p.width(r["label"], strong=bool(r.get("highlight"))) for r in risks]), 2 if p.slide else 1)
    if x0 > p.W * 0.5: raise Refused(f"the names take {x0 / p.W:.0%} of the drawing on {p.fmt} → shorten the longest")
    R = 0.32 * z; small = 0.14 * z; edge = max(p.width(show(v)) for v in (lo, hi)) / 2 + 1
    left, right = x0 + max(edge, R), p.W - max(edge, R); X = lambda v: left + (v - lo) / (hi - lo) * (right - left)
    head = 2 * z; n = len(risks); room = p.room - head - (0.36 + FOOT) * z
    step = min(room / (n + 0.3), (3.2 if p.slide else 2.6 if p.fmt == "pocket" else 2.1) * z)   # the scale stands 1.3 rows under the last
    if step < 1.4 * z: raise Refused(f"{n} rows are too tight on {p.fmt} → keep {max(2, int(room / (1.4 * z) - 0.3))}, or leave out the source line if there is one")
    Y = lambda k: head + k * step
    act = spec.get("act"); wide = 2.0 if p.slide else 1.0; clear = 0.35 * z + R
    taken = [[] for _ in risks]   # what each row holds already: (from, to)
    on = [[(X(v), X(v)) for v in (r.get("before"), r["now"], r.get("target")) if v is not None] for r in risks]   # what the rule where action starts breaks round: a dot or a word on it, never a line it crosses
    for k, r in enumerate(risks):
        t, a, b = r.get("target"), r.get("before"), r["now"]
        if a is not None and a != b: taken[k].append((X(min(a, b)) - R, X(max(a, b)) + R))
        else: taken[k].append((X(b) - R, X(b) + R))
        if t is not None and t != b: taken[k].append((X(t) - small, X(t) + small))
    own = [p.width(r["label"], strong=bool(r.get("highlight"))) + 0.9 * z for r in risks]   # where a row's name ends
    def beside(k, x, r, txt, order=(1, -1)):
        """a word beside a mark, on the side that has the room for it; None when neither has"""
        wd = p.width(txt); gap = 0.45 * z
        for over in (False, True):   # clear of the rule where action starts, else across it: the rule breaks round the word
            for side in order:
                a = x + r + gap if side > 0 else x - r - gap - wd; b = a + wd
                if a >= own[k] and b <= p.W and all(b + 0.3 * z <= c or a - 0.3 * z >= d for c, d in taken[k] + ([(X(act) - 0.5, X(act) + 0.5)] if act is not None and not over else [])):
                    taken[k].append((a, b)); on[k].append((a, b)); return a
        return None
    said, below = [], []   # (row, x, words), beside a mark and under one
    for k, r in enumerate(risks):   # what a mark alone cannot say
        a, b, t = r.get("before"), r["now"], r.get("target")
        if not any(q.get("before") is not None for q in risks): break
        word = [w["new"]] if a is None else [w["same"]] if a == b else []
        if t is not None and t == b: word.append(w["reached"])
        if word:
            order = (1, -1) if a is None or a <= b else (-1, 1)
            x = beside(k, X(b), R, ", ".join(word), order)
            if x is None and step >= 2.4 * z:   # under its own dot, never beside the other end of the move
                wd = p.width(", ".join(word)); below.append((k, min(max(X(b) + R - wd, 0), p.W - wd), wd, ", ".join(word))); continue
            if x is None: raise Refused(f"no room beside “{r['label']}” for “{', '.join(word)}” on {p.fmt} → give the drawing a page of its own, or shorten the names")
            said.append((k, x, ", ".join(word)))
    # each mark is named once: last year and today over the first row's ends when they stand apart, else beside a mark
    r0 = risks[0]; a, b = r0.get("before"), r0["now"]; over = []
    if a is not None and a != b:
        s = 1 if b > a else -1; wa, wb = p.width(w["before"]), p.width(w["now"], strong=bool(r0.get("highlight")))
        xa = X(a) - R if s > 0 else X(a) + R - wa; xb = X(b) + R - wb if s > 0 else X(b) - R
        xa, xb = min(max(xa, x0), p.W - wa), min(max(xb, x0), p.W - wb)
        if s > 0: xa = max(min(xa, xb - 1.2 * z - wa), x0)   # the two words keep apart, as long as each still stands over its own end
        else: xa = min(max(xa, xb + wb + 1.2 * z), p.W - wa)
        if not xa - 0.3 * z <= X(a) <= xa + wa + 0.3 * z: pass
        elif (xb - xa - wa if s > 0 else xa - xb - wb) >= 1.2 * z: over = [(xa, w["before"], False), (xb, w["now"], bool(r0.get("highlight")))]
    if not over:
        for key, word in (("before", w["before"]), ("now", w["now"])):
            for k, r in enumerate(risks):
                a, b = r.get("before"), r["now"]
                if a is None or a == b: continue
                v = r[key]; away = 1 if v == max(a, b) else -1
                x = beside(k, X(v), R, word, (away,))
                if x is not None: said.append((k, x, word)); break
            else: raise Refused(f"no room to name “{word}” on {p.fmt} → put first the risk that moved the furthest, or shorten the names")
    if any(r.get("target") is not None and r["target"] != r["now"] for r in risks):
        for k, r in enumerate(risks):
            if r.get("target") in (None, r["now"]): continue
            x = beside(k, X(r["target"]), small, w["target"], (-1, 1))
            if x is not None: said.append((k, x, w["target"])); break
        else: raise Refused(f"no room to name “{w['target']}” on {p.fmt} → leave the targets out, or give the drawing a page of its own")
    # the scale stands clearly further from the last row than the rows from each other: it is no risk
    last = Y(n - 1); under = 1.3 * step; fy = last + 0.36 * z + under
    if act is not None:   # the rule breaks round every mark that stands on it
        cuts = [(Y(k) - clear, Y(k) + clear) for k in range(n) if any(a - 0.35 * z < X(act) < b + 0.35 * z for a, b in on[k])]
        cuts = sorted(cuts + [(Y(k) + R + 0.2 * z, Y(k) + R + 1.4 * z) for k, x, wd, _ in below if x - 0.35 * z < X(act) < x + wd + 0.35 * z])
        y = head - 0.7 * z
        for a, b in cuts + [(fy - (CAP + 0.75) * z, None)]:
            if a - y > 0.3 * z: p.line(X(act), y, X(act), a, 1.0 if p.slide else 0.6)
            y = b
    for x, word, hot in over: p.text(x, CAP * z + 0.3, word, p.accent_text if hot else p.muted, strong=hot)
    for k, r in enumerate(risks):
        y = Y(k); hot = bool(r.get("highlight")); c = p.accent if hot else p.fg; a, b, t = r.get("before"), r["now"], r.get("target")
        p.text(0, y + 0.36 * z, r["label"], strong=hot)
        if a is not None and a != b:
            p.line(X(a), y, X(b), y, wide * (1.6 if hot else 1), c)   # (grey print keeps the one that matters)
            p.ring(X(a), y, R * 0.95, c, wide * 0.8)
        if t is not None and t != b:
            if a is not None and min(a, b) <= t <= max(a, b) and t != a: p.dot(X(t), y, small + 0.12 * z, p.bg)
            p.dot(X(t), y, small)
        p.dot(X(b), y, R, c)
    for k, x, word in said: p.text(x, Y(k) + 0.36 * z, word, p.muted)
    for k, x, _, word in below: p.text(x, Y(k) + R + 1.1 * z, word, p.muted)
    p.text(0, fy, label, p.muted)
    mid = None
    if act is not None:
        t = w["act"].format(show(act)); wd = p.width(t, strong=True); x = min(max(X(act) - wd / 2, x0), p.W - wd); mid = (x, x + wd); p.text(x, fy, t, strong=True)
    for v in (lo, hi):
        wd = p.width(show(v)); x = X(v) - wd / 2
        if not mid or x + wd + 0.6 * z <= mid[0] or x - 0.6 * z >= mid[1]: p.text(x, fy, show(v), p.muted)
    return p.svg(fy + FOOT * z)


# ---------------------------------------------------------------- ledger

def ledger(spec, p):
    areas = [str(a) for a in spec["areas"]]; z = p.z; w = p.w; total = {str(k): v for k, v in (spec.get("total") or {}).items()}
    held = {a: sorted((r for r in spec["risks"] if str(r["area"]) == a), key=lambda r: -r["score"]) for a in areas}
    z2 = z if p.slide else p.zs; line = (1.175 if p.slide else 1.25) * z; gap = 0.45 * z
    num = max(p.width(show(r["score"]), strong=True) for r in spec["risks"]) + 0.65 * z
    weak = lambda r: w["weak"] if r.get("control") == "weak" else ""; owner = lambda r: str(r.get("owner") or "")
    change = lambda r: "" if not r.get("change") else w["new"] if r["change"] == "new" else w["up" if r["change"] > 0 else "down"].format(show(abs(r["change"])))
    run = lambda *ws: sum(ws) + gap * (sum(x > 0 for x in ws) - 1)
    first = lambda r: num + run(p.width(r["label"], strong=bool(r.get("highlight"))), p.width(change(r)) if change(r) else 0)
    second = lambda r: run(*(p.width(t, z2) if t else 0 for t in (owner(r), weak(r)))) if owner(r) or weak(r) else 0
    def fault(cw):
        for a in areas:
            if run(p.width(a, strong=True), p.width(w["part"].format(len(held[a]), total[a])) if a in total else 0) > cw: return f"“{a}” is wider than its column on {p.fmt} → shorten the area's name"
            for r in held[a]:
                if first(r) > cw: return f"“{r['label']}” and its change are wider than their column on {p.fmt} → shorten the risk's name"
                if num + second(r) > cw: return f"“{owner(r) or w['weak']}” is wider than its column on {p.fmt} → shorten the owner's name"
    n = len(areas); why = None
    for cols in {4: (4, 2, 1), 3: (3, 1), 2: (2, 1)}[n]:   # side by side, four areas two by two, then one under the other
        if p.slide and cols != n: break
        cw = (p.W + p.gutter) / cols - p.gutter; bad = fault(cw); why = why or bad
        if not bad: break
    if bad: raise Refused(why)
    bands = [areas[k:k + cols] for k in range(0, n, cols)]; two = any(second(r) for r in spec["risks"])
    # one area under the other: who owns a risk stands on its line, in a column of its own, when both fit
    ends = max(map(first, spec["risks"])); beside = False; middle = (p.W + p.gutter) / 2
    for z2 in dict.fromkeys((z2, p.sizes["caption"])) if two and cols == 1 else ():   # a phone may need its smaller size for it
        widest = max(map(second, spec["risks"])); side = middle if ends + 0.8 * z <= middle <= cw - widest else min(ends + 1.4 * z, cw - widest)
        beside = side >= ends + 0.8 * z
        if beside: break
    two = two and not beside
    tall = [max(len(held[a]) for a in b) for b in bands]; entry = (line if two else 0) + CAP * z
    fixed = len(bands) * (3.45 * z + entry - CAP * z) + (len(bands) - 1) * 1.9 * z + 0.3 * z
    gaps = sum(t - 1 for t in tall); loose = (3.5 if p.slide else 3.1) * z if two else 2.2 * z
    step = min(loose, (p.room - fixed) / gaps) if gaps else loose
    if step < entry + 0.7 * z: raise Refused(f"{max(tall)} risks in one column are too tight on {p.fmt} → keep fewer, or leave out the source line if there is one")
    y0 = 0
    for b, t in zip(bands, tall):
        for k, a in enumerate(b):
            x = k * (cw + p.gutter); rank = areas.index(a); heavy = (3, 1.5, 0.75, 0.75) if p.slide else (2, 1, 0.5, 0.5)
            p.line(x, y0 + heavy[0] / 2, x + cw, y0 + heavy[0] / 2, heavy[rank], p.muted if rank == 3 else p.fg)
            p.text(x, y0 + 1.5 * z, a, strong=True)
            if a in total and total[a] > len(held[a]): p.text(x + p.width(a, strong=True) + gap, y0 + 1.5 * z, w["part"].format(len(held[a]), total[a]), p.muted)
            for i, r in enumerate(held[a]):
                y = y0 + 3.45 * z + i * step; hot = bool(r.get("highlight"))
                p.text(x, y, show(r["score"]), p.accent_text if hot else p.fg, strong=hot); p.text(x + num, y, r["label"], strong=hot)
                if change(r): p.text(x + num + p.width(r["label"], strong=hot) + gap, y, change(r), p.muted)
                at, y = (side, y) if beside else (x + num, y + line)
                if owner(r): p.text(at, y, owner(r), p.muted, size=z2); at += p.width(owner(r), z2) + gap
                if weak(r): p.text(at, y, weak(r), size=z2)   # the control to act on is not a part of the owner's name
        end = y0 + 3.45 * z + (t - 1) * step + (line if two else 0); y0 = end + 1.9 * z
    return p.svg(end + 0.3 * z)
