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
    axes: { x: Likelihood, y: Impact }    # optional: what the two axes are called, in other words
    risks:                                # twelve at most, ten on a slide, each by its name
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
import html, itertools, math, os, re, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import scale, charts, words, brand as brands
from pen import CAP, FOOT, FULL, MM, Pen, Refused, number, show

KINDS = ("terrain", "drift", "ledger")
MOST = {"terrain": (10, 12), "drift": (7, 12), "ledger": (10, 12)}   # on a slide, on paper


# ---------------------------------------------------------------- the check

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
    said = spec.get("axes")
    if said is not None and (not isinstance(said, dict) or not set(said) <= {"x", "y"} or any(isinstance(v, (dict, list)) or not str(v).strip() for v in said.values())): e.append("`axes` names the map's two axes → write `axes: { x: Likelihood, y: Impact }`")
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
    if len(e) > 3: e = [e[0].replace(" → ", f", nor are {len(e) - 1} other cells what they should be → ", 1)]   # one fault made sixteen times is said once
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
    if not isinstance(said, dict) or not set(said) <= {"before", "now", "target"} or any(count(v) > 2 for v in said.values()): return ["`names` renames `before`, `now` and `target`, two words at most → write `names: { before: 2025, now: 2026 }`"]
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
        if r.get("owner") and count(r["owner"]) > 3: e.append(f"risks[{n}] ({r['label']}): the owner has more than 3 words → name the person or the team")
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


# ---------------------------------------------------------------- the drawing

def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    kind = spec["diagram"]; most = MOST[kind][0]
    if fmt == "s169":
        if slot != "full": raise Refused(f"a {kind} beside other content on a slide → give it a `figure` page of its own")
        if len(spec["risks"]) > most: raise Refused(f"{len(spec['risks'])} risks on a slide → keep the {most} that matter; the rest belongs in a report")
    pen = lambda: Pen(brand, fmt, slot, room, lang)
    if kind != "ledger": return {"terrain": terrain, "drift": drift}[kind](spec, pen())
    why = None
    for air in (1.0, 1.25, 1.5):   # as it likes to stand, then opened until its words leave it air
        try: return ledger(spec, pen(), air)
        except Refused as x: why = why or x
    raise why


# ---------------------------------------------------------------- terrain

HEAD = 1.34   # ems from the map to the baseline of its columns' names on paper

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


def axes(spec, w):
    """what the map's two axes are called: the author's words, or the language's"""
    said = spec.get("axes") or {}
    return str(said.get("x") or w["likelihood"]), str(said.get("y") or w["impact"])


def says(svg):
    """every text of a drawn map, by which the audit knows the page its charcoal may stand on"""
    return [html.unescape(t) for t in re.findall(r"<text[^>]*>([^<]+)</text>", svg)]


def terrain(spec, p):
    """every cell one size, always. The names stand in the cells while the fullest holds them; else a dot stands for
    each risk, the cell prints its score, and the names are listed by score beside the map (under it on a phone)"""
    xs, ys, areas = ([str(v) for v in spec[k]] for k in ("x", "y", "areas"))
    grid = [[cell(v) for v in row] for row in spec["cells"]]; tone = {a: p.tones[k] for k, a in enumerate(reversed(areas))}
    held = {}
    for r in spec["risks"]: held.setdefault((3 - ys.index(str(r["y"])), xs.index(str(r["x"]))), []).append(r)
    if p.slide:
        if whole(p, xs, ys, areas, grid, held, tone, spec.get("axes") and axes(spec, p.w)): return p.svg(p.tall)
    else:
        s = p.sizes
        for z, zl in dict.fromkeys([(p.z, p.zs), (s["small"], s["small" if p.fmt == "pocket" else "caption"])]):
            if inside(p, z, zl, xs, ys, areas, grid, held, tone, axes(spec, p.w)): return p.svg(p.tall)
    return beside(p, xs, ys, areas, grid, held, tone, axes(spec, p.w))


def ground(p, areas, grid, tone, X, Y):
    for a in areas:
        cells = [(j, i) for j in range(4) for i in range(4) if grid[j][i][1] == a]
        if cells and tone[a] != p.bg: p.out.append(f'<path d="{outline(cells, X, Y)}" fill="{tone[a]}"/>')


def axis(p, x, y, name, up, z, end=False):
    """an axis's name and the way it rises, drawn: not every typeface holds an arrow"""
    long = 0.72 * z; wide = 0.5 * z if up else long; w = p.width(name, z) + 0.4 * z + wide
    if end: x -= w
    p.text(x, y, name, p.muted, size=z); a = x + w - wide; h = 0.22 * z; k = max(0.8, 0.075 * z)
    if up: m = a + wide / 2; d = f"M{m:.2f},{y:.2f} V{y - long:.2f} M{m - h:.2f},{y - long + h:.2f} L{m:.2f},{y - long:.2f} L{m + h:.2f},{y - long + h:.2f}"
    else: m = y - CAP * z / 2; d = f"M{a:.2f},{m:.2f} H{a + long:.2f} M{a + long - h:.2f},{m - h:.2f} L{a + long:.2f},{m:.2f} L{a + long - h:.2f},{m + h:.2f}"
    p.out.append(f'<path d="{d}" fill="none" stroke="{p.muted}" stroke-width="{k:.2f}"/>')


def inside(p, z, zl, xs, ys, areas, grid, held, tone, named):
    """draws the names in their cells and says how tall, or draws nothing when one does not hold: a name takes two lines at most, and
    a cell is never taller than wide"""
    corner = max([p.width(y, zl) for y in ys] + [p.width(named[1], zl) + 0.9 * zl, p.width(named[0], zl) + 1.12 * zl])   # the axes are named in the corner, each at the end of its levels
    x0 = p.column(corner) if p.slot == "full" else corner + 0.9 * zl; cw = (p.W - x0) / 4; pad = (0.7 if p.fmt == "pocket" else 0.8) * z; wide = cw - 2 * pad; step = 1.3 * z
    first = {}   # the cell where each piece of an area says its name
    for a in areas:
        for piece in parts([(j, i) for j in range(4) for i in range(4) if grid[j][i][1] == a]): first[min(piece)] = a
    if any(p.width(x, zl) > wide for x in xs): return False
    if any(p.width(p.show(grid[j][i][0]), zl, True) + 0.55 * zl + p.width(a, zl) > wide for (j, i), a in first.items()): return False
    said = {c: [(r, charts.wrap(str(r["label"]), wide, z, p.mb if r.get("highlight") else p.m)) for r in rs] for c, rs in held.items()}
    if any(len(ls) > 2 or any(p.width(l, z, bool(r.get("highlight"))) > wide for l in ls) for rs in said.values() for r, ls in rs): return False
    apart = {c: 0.5 * z if len(rs) > 1 and any(len(ls) > 1 for _, ls in rs) else 0 for c, rs in said.items()}   # a name on two lines never reads as two risks
    top = 0.9 * z; lead = 0.72 * z   # over a cell's score, and under it before the first name
    need = max(top + CAP * zl + 2.2 * zl, *(top + CAP * zl + lead + CAP * z + step * (sum(len(ls) for _, ls in rs) - 1) + apart[c] * (len(rs) - 1) + 0.9 * z for c, rs in said.items()))
    under = (HEAD + FOOT) * zl; most = min(cw, (p.room - under) / 4)
    if need > most: return False
    ch = max(need, min(0.62 * cw, most)); X = [x0 + k * cw for k in range(5)]; Y = [k * ch for k in range(5)]
    if p.inked + sum(p.width(l, z) * CAP * z for rs in said.values() for _, ls in rs for l in ls) > 0.9 * FULL * p.W * (Y[4] + under): return False
    ground(p, areas, grid, tone, X, Y)
    for j in range(4):
        base = Y[j] + top + CAP * zl; p.text(0, base, ys[3 - j], p.muted, size=zl)
        for i in range(4):
            score, a = grid[j][i]; ink, quiet, red = inks(p, tone[a]); rs = said.get((j, i), []); hot = any(r.get("highlight") for r, _ in rs)
            p.text(X[i] + pad, base, p.show(score), red if hot else quiet, strong=hot, size=zl)
            if (j, i) in first: p.text(X[i] + pad + p.width(p.show(score), zl, hot) + 0.55 * zl, base, first[(j, i)], quiet, size=zl)
            y = base + lead + CAP * z
            for r, ls in rs:
                for l in ls: p.text(X[i] + pad, y, l, ink, strong=bool(r.get("highlight")), size=z); y += step
                y += apart[(j, i)]
    H = Y[4] + HEAD * zl
    for i, x in enumerate(xs): p.text(X[i] + pad, H, x, p.muted, size=zl)
    axis(p, 0, H, named[0], False, zl); axis(p, 0, H - 1.5 * zl, named[1], True, zl)
    p.tall = H + FOOT * zl
    return True


def inks(p, on):
    """on one of the map's tones: the ink of a name, the quieter ink of an area, and the accent, or the ink where the accent cannot be read"""
    dark = on == p.fg; ink = p.bg if dark else p.fg; red = p.accent_dark if dark else p.accent_text
    quiet = (p.quiet_dark if dark else p.muted if on == p.bg else p.soft if brands.ratio(p.soft, on) >= 4.5 else p.fg) or ink
    return ink, quiet, red if red and brands.ratio(red, on) >= 4.5 else ink


def whole(p, xs, ys, areas, grid, held, tone, named):
    """a slide's map across the page: each name in its cell, two lines a cell at most, the levels along both sides, each
    area in one of its free cells. Draws nothing, and says so, when a name or an area has no such place. The two axes
    are named when the author names them: the levels say the rest"""
    z = p.z; pad = 0.5 * z; x0 = p.column(max(p.width(y) for y in ys), 2); cw = (p.W - x0) / 4; wide = cw - 2 * pad; under = (1.3 + (1.35 if named else 0) + FOOT) * z; ch = (p.room - under) / 4; said, at = {}, {}
    if any(p.width(x) > wide for x in xs): return False
    for c, rs in held.items():
        said[c] = [(l, bool(r.get("highlight"))) for r in rs for l in charts.wrap(str(r["label"]), wide, z, p.mb if r.get("highlight") else p.m)]
        if len(said[c]) > 2 or any(p.width(l, strong=h) > wide for l, h in said[c]) or len(rs) > 1 and len(said[c]) != len(rs): return False
    for a in areas:
        cells = [(j, i) for j in range(4) for i in range(4) if grid[j][i][1] == a]; free = [c for c in cells if c not in held] or [c for c in cells if len(said[c]) == 1]   # an area without a free cell is named over a name of one line
        if cells and (not free or p.width(a) > wide): return False
        if cells: at[min(free)] = a
    if ch < (1.6 + 1.2 * (max(len(said.get(c, ())) + (c in at) for c in {*said, *at}) - 1)) * z: return False
    X = [x0 + k * cw for k in range(5)]; Y = [k * ch for k in range(5)]; ground(p, areas, grid, tone, X, Y); before = p.inked
    for j in range(4):
        mid = Y[j] + ch / 2 + CAP * z / 2; p.text(0, mid, ys[3 - j], p.muted)
        for i in range(4):
            ink, quiet, red = inks(p, tone[grid[j][i][1]]); ls = said.get((j, i), [])
            ls = ([(at[(j, i)], False, quiet)] if (j, i) in at else []) + [(l, h, red if h else ink) for l, h in ls]
            for k, (l, h, c) in enumerate(ls): p.text(X[i] + pad, mid + (k - (len(ls) - 1) / 2) * 1.2 * z, l, c, strong=h)
    foot = Y[4] + 1.3 * z
    for i, x in enumerate(xs): p.text(X[i] + pad, foot, x, p.muted)
    if named: foot += 1.35 * z; axis(p, x0 + pad, foot, named[0], False, z); axis(p, p.W - pad, foot, named[1], True, z, end=True)
    p.tall = foot + FOOT * z; p.inked = before   # (the names stand on the map's own shapes, not on the paper)
    return True


def places(order, grid, xs, ys):
    """what the list says beside each cell's risks: its area, and where two cells share a score, the level that tells them apart"""
    out = {}
    for c in order:
        same = [d for d in order if grid[d[0]][d[1]][0] == grid[c[0]][c[1]][0]]; by = [xs[c[1]]] if len({i for _, i in same}) == len(same) else [ys[3 - c[0]]] if len({j for j, _ in same}) == len(same) else [ys[3 - c[0]], xs[c[1]]]
        low = [w[:1].lower() + w[1:] if w[1:] == w[1:].lower() else w for w in by]
        out[c] = ", ".join([grid[c[0]][c[1]][1]] + (low if len(same) > 1 else []))
    return out


def beside(p, xs, ys, areas, grid, held, tone, named):
    """a dot a risk on the map, under or beside its cell's score, and the list: each name whole on its line, ranked by
    score and then as the map is read, a score once a cell and an area once"""
    z = p.z; zl = p.zs; phone = p.fmt == "pocket"
    for r in (r for rs in held.values() for r in rs):
        if str(r["label"]).strip() == "": raise Refused("a risk without a name → give it one")
    order = sorted(held, key=lambda c: (-grid[c[0]][c[1]][0], c)); n = sum(map(len, held.values()))
    # the list, measured: scores, names, areas
    xl = 0 if phone else (4 if p.slide else 5 if p.slot == "full" else 3) * p.pitch
    place = places(order, grid, xs, ys); figures = max(p.width(p.show(grid[j][i][0]), z, True) for j, i in order); xn = xl + figures + 0.6 * z
    longest = max(p.width(r["label"], z, bool(r.get("highlight"))) for rs in held.values() for r in rs)
    if phone and xn + longest + 0.6 * z + max(p.width(a, zl) for a in place.values()) > p.W: place = {c: a.split(", ", 1) if len(held[c]) > 1 else [a] for c, a in place.items()}   # a phone may say the level under the area
    else: place = {c: [a] for c, a in place.items()}
    far = max(p.width(l, zl) for a in place.values() for l in a); left = p.W - far - (0.6 if phone else 0.9) * z - xn
    for r in (r for rs in held.values() for r in rs):
        w = p.width(r["label"], z, bool(r.get("highlight")))
        if w > left: raise Refused(f"“{r['label']}” is too long for one line beside the map on {p.fmt} → shorten it to about {p.letters(r['label'], left, z)} letters")
    end = xn + max(p.width(r["label"], z, bool(r.get("highlight"))) for rs in held.values() for r in rs) + 0.9 * z
    xa = math.ceil(end / p.pitch - 0.01) * p.pitch; flush = phone or xa + far > p.W
    step = (1.26 if p.slide else 1.4) * z; under = (CAP + 0.62 + FOOT) * zl
    if not phone and max(p.width(x, zl) for x in named) * 2 + 2.6 * zl > 4 * p.pitch - p.gutter and p.width(named[0], zl) + p.width(named[1], zl) + 2.6 * zl > xl - p.gutter:
        raise Refused(f"the axes' names are too wide for the map on {p.fmt} → shorten “{max(named, key=len)}”")
    head = CAP * z + 0.3 + 0.28 * z   # the first line, with room for a capital's accent
    if not phone: head = max(p.head(*(r["label"] for rs in held.values() for r in rs), *areas) * z / p.z, CAP * z + 0.3)
    tall = lambda k, g, gap: head + (k - 1) * step + (g - 1) * gap + FOOT * z
    # on a phone the list stands under the map, which keeps cells tall enough for their dots
    least = 4 * 17 + under + 1.4 * z if phone else 0; room = p.room - least; gap = 0.45 * z
    if len(order) > 1: gap = min(gap, (room - tall(n, 1, 0)) / (len(order) - 1))
    if tall(n, len(order), max(gap, 0.15 * z)) > room + 0.1:
        fits = next((k for k in range(n - 1, 0, -1) if tall(k, min(k, len(order)), 0.15 * z) <= room), 0)
        raise Refused(f"{n} risks are too many to list {'under' if phone else 'beside'} the map on {p.fmt}: its place holds {fits} → keep {fits}, or leave out the line under it if there is one")
    gap = max(gap, 0.15 * z); listed = tall(n, len(order), gap)
    # the map
    mw = p.W if phone else xl - p.gutter; cw = mw / 4; ch = min((0.6 if phone else 0.87) * cw, (p.room - under - (listed + 1.4 * z if phone else 0)) / 4)
    if ch < 15: raise Refused(f"the map has no room on {p.fmt} → give it a page of its own")
    X = [k * cw for k in range(5)]; Y = [k * ch for k in range(5)]; ground(p, areas, grid, tone, X, Y)
    for (j, i), rs in held.items():
        m = len(rs); most = min(0.1 * min(cw, ch * 1.15), 0.4 * z)
        ink, _, red = inks(p, tone[grid[j][i][1]]); hot = any(x.get("highlight") for x in rs); score = p.show(grid[j][i][0]); pad = 0.5 * zl
        size = lambda k, r=1: (2.6 + (k - 1) * 2.7) * r; beyond = figures * zl / z + 0.45 * zl; low = (CAP + 0.4) * zl
        # the dots under the score, or beside it where the cell is low: in the rows that keep them largest, three across when they can
        r, under_, back = max((round(min(most, (cw - pad - 0.35 * zl - (0 if u else beyond)) / size(min(m, a)), (ch - 0.9 * zl - low if u else ch - 0.5 * zl) / size(math.ceil(m / a))), 2), u, -a) for u in (True, False) for a in range(3, 7))
        across = -back; rows = math.ceil(m / across)
        if under_: base = Y[j] + (ch - low - size(rows, r)) / 2 + CAP * zl; left = X[i] + pad; mid = base + 0.4 * zl + size(rows, r) / 2
        else: mid = (Y[j] + Y[j + 1]) / 2; base = mid + CAP * zl / 2; left = X[i] + pad + beyond
        by = 2.7 * r; p.text(X[i] + pad, base, score, red if hot else ink, strong=hot, size=zl)
        for k, x in enumerate(sorted(rs, key=lambda x: not x.get("highlight"))):
            q, c = divmod(k, across)
            p.dot(left + 1.3 * r + c * by, mid + (q - (rows - 1) / 2) * by, 1.3 * r if x.get("highlight") else r, p.accent if x.get("highlight") else p.bg if tone[grid[j][i][1]] == p.fg else p.fg)
    for a in areas:   # an area without a risk is not in the list: it says its name in itself, where it has the room
        if any(grid[j][i][1] == a for j, i in held): continue
        runs = [(sum(1 for _ in itertools.takewhile(lambda q: grid[j][q][1] == a, range(i, 4))), -j, -i) for j in range(4) for i in range(4) if grid[j][i][1] == a]
        if runs and p.width(a, zl) + 0.9 * zl <= max(runs)[0] * cw:
            m, j, i = max(runs); p.text(X[-i] + 0.45 * zl, (Y[-j] + Y[-j + 1]) / 2 + CAP * zl / 2, a, p.bg if tone[a] == p.fg else p.fg, size=zl)
    foot = Y[4] + (CAP + 0.62) * zl; axis(p, 0, foot, named[0], False, zl); axis(p, mw, foot, named[1], True, zl, end=True)
    before = p.inked; top = foot + FOOT * zl + 1.4 * z if phone else 0; y = top + head; told = None
    for j, i in order:
        score, a = grid[j][i]; rs = sorted(held[(j, i)], key=lambda x: not x.get("highlight")); hot = bool(rs[0].get("highlight"))
        p.text(xl + figures, y, p.show(score), p.accent_text if hot else p.fg, "end", strong=True, size=z)
        if place[(j, i)] != told:
            told = place[(j, i)]
            for k, l in enumerate(told): p.text(p.W if flush else xa, y + k * step, l + "," * (k < len(told) - 1), p.muted, "end" if flush else "start", size=zl)
        for x in rs: p.text(xn, y, x["label"], strong=bool(x.get("highlight")), size=z); y += step
        y += gap
    H = max(top + listed, foot + FOOT * zl)
    y = foot + FOOT * zl if phone else 0
    return p.svg(H, words=(xl, y, p.W - xl, H - y), said=p.inked - before)


# ---------------------------------------------------------------- drift

def drift(spec, p):
    risks = spec["risks"]; lo, hi = spec["scale"]; z = p.z; w = dict(p.w, **{k: str(v) for k, v in (spec.get("names") or {}).items() if k in ("before", "now", "target")})
    label = str(spec.get("label") or w["score"])
    x0 = p.column(max([p.width(label)] + [p.width(r["label"], strong=bool(r.get("highlight"))) for r in risks]), 2 if p.slide else 1)
    if x0 > p.W * 0.5: raise Refused(p.longest([(r["label"], bool(r.get("highlight"))) for r in risks], (int(0.5 * p.W / p.pitch) if p.fmt != "pocket" else 0.5 * p.W / p.pitch) * p.pitch - 0.9 * z))
    R = 0.32 * z; small = 0.14 * z; edge = max(p.width(p.show(v)) for v in (lo, hi)) / 2 + 1
    left, right = x0 + max(edge, R), p.W - max(edge, R); X = lambda v: left + (v - lo) / (hi - lo) * (right - left)
    head = 2 * z; n = len(risks); room = p.room - head - (0.36 + FOOT) * z
    step = min(room / (n + 0.3), (3.2 if p.slide else 2.6 if p.fmt == "pocket" else 2.1) * z)   # the scale stands 1.3 rows under the last
    if step < 1.4 * z: raise Refused(f"{n} rows are too tight on {p.fmt} → keep {max(2, int(room / (1.4 * z) - 0.3))}, or leave out the line under it if there is one")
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
            if x is None and step >= 2.3 * z:   # under its own dot, never beside the other end of the move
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
            else:   # under its own dot, clear of the other words there
                wd = p.width(word)
                for k, r in enumerate(risks if step >= 2.3 * z else ()):
                    if r.get("before") in (None, r["now"]): continue
                    x = min(max(X(r[key]) + (R - wd if r[key] == max(r["before"], r["now"]) else -R), 0), p.W - wd)
                    if all(q != k or x + wd + 0.6 * z <= a or x >= a + b + 0.6 * z for q, a, b, _ in below): below.append((k, x, wd, word)); break
                else:
                    r = risks[0]   # or over the first row's dot, where nothing else stands
                    if not over and r.get("before") not in (None, r["now"]): over = [(min(max(X(r[key]) + (R - wd if r[key] == max(r["before"], r["now"]) else -R), x0), p.W - wd), word, key == "now" and bool(r.get("highlight")))]; continue
                    raise Refused(f"no room to name “{word}” on {p.fmt} → put first the risk that moved the furthest, or shorten the names")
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
    for x, word, hot in over: p.text(x, p.head(word), word, p.accent_text if hot else p.muted, strong=hot)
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
        t = w["act"].format(p.show(act)); wd = p.width(t, strong=True); x = min(max(X(act) - wd / 2, x0), p.W - wd); mid = (x, x + wd); p.text(x, fy, t, strong=True)
    for v in (lo, hi):
        wd = p.width(p.show(v)); x = X(v) - wd / 2
        if not mid or x + wd + 0.6 * z <= mid[0] or x - 0.6 * z >= mid[1]: p.text(x, fy, p.show(v), p.muted)
    return p.svg(fy + FOOT * z)


# ---------------------------------------------------------------- ledger

def ledger(spec, p, air=1.0):
    areas = [str(a) for a in spec["areas"]]; z = p.z; w = p.w; total = {str(k): v for k, v in (spec.get("total") or {}).items()}
    held = {a: sorted((r for r in spec["risks"] if str(r["area"]) == a), key=lambda r: -r["score"]) for a in areas}
    z2 = z if p.slide else p.zs; line = (1.175 if p.slide else 1.25) * z; gap = 0.45 * z
    num = max(p.width(p.show(r["score"]), strong=True) for r in spec["risks"]) + 0.65 * z
    # silence means the control is there: a weak one is said, and one nobody assessed where others were. When most were not, the
    # few that were each say their own, and one line under the ranking says the others were not; a slide says only how many were not
    asked = sum(bool(r.get("control")) for r in spec["risks"]); few = 0 < asked < len(spec["risks"]) / 2
    rest = w["without"].format(len(spec["risks"]) - asked) if p.slide else w["others"]
    weak = lambda r: (w[r["control"]] if few and not p.slide or r["control"] == "weak" else "") if r.get("control") else w["unassessed"] if asked and not few else ""; owner = lambda r: str(r.get("owner") or "")
    change = lambda r: "" if r.get("change") is None else w["same"] if r["change"] == 0 else w["new"] if r["change"] == "new" else w["up" if r["change"] > 0 else "down"].format(p.show(abs(r["change"])))
    run = lambda *ws: sum(ws) + gap * (sum(x > 0 for x in ws) - 1)
    first = lambda r: num + run(p.width(r["label"], strong=bool(r.get("highlight"))), p.width(change(r)) if change(r) else 0)
    second = lambda r: run(*(p.width(t, z2) if t else 0 for t in (owner(r), weak(r)))) if owner(r) or weak(r) else 0
    def fault(cw):
        for a in areas:
            if run(p.width(a, strong=True), p.width(w["part"].format(len(held[a]), total[a])) if a in total else 0) > cw: return f"“{a}” is wider than its column on {p.fmt} → shorten the area's name to about {p.letters(a, cw)} letters"
            for r in held[a]:
                if first(r) > cw: return f"“{r['label']}” and its change are wider than their column on {p.fmt} → shorten the name to about {p.letters(r['label'], cw - first(r) + p.width(r['label'], strong=bool(r.get('highlight'))))} letters"
                if num + second(r) > cw: return f"“{owner(r) or w['weak']}” is wider than its column on {p.fmt} → shorten the owner's name to about {p.letters(owner(r) or w['weak'], cw - num - second(r) + p.width(owner(r) or w['weak'], z2), z2)} letters"
    n = len(areas); why = None
    for cols in {4: (4, 2, 1), 3: (3, 1), 2: (2, 1)}[n]:   # side by side, four areas two by two, then one under the other
        if p.slide and cols != n: break
        cw = (p.W + p.gutter) / cols - p.gutter; bad = fault(cw); why = why or bad
        if not bad: break
    if bad: raise Refused(why)
    bands = [areas[k:k + cols] for k in range(0, n, cols)]; two = any(second(r) for r in spec["risks"])
    # one area under the other: who owns a risk stands on its line, in a column of its own, when both fit
    ends = max(map(first, spec["risks"])); beside = False; middle = (p.W + p.gutter) / 2
    for z2 in dict.fromkeys((z2, p.sizes["small" if p.fmt == "pocket" else "caption"])) if two and cols == 1 else ():   # a phone may need its smaller size for it
        widest = max(map(second, spec["risks"])); side = middle if ends + 0.8 * z <= middle <= cw - widest else min(ends + 1.4 * z, cw - widest)
        beside = side >= ends + 0.8 * z
        if beside: break
    two = two and not beside
    tall = [max(len(held[a]) for a in b) for b in bands]; entry = (line if two else 0) + CAP * z
    fixed = len(bands) * (3.45 * z + entry - CAP * z) + (len(bands) - 1) * 1.9 * z + 0.3 * z 
    # that line stands at the foot of the first column when it ends above the others, else under them all
    foot = few and len(held[bands[-1][0]]) < tall[-1] and p.width(rest, z2) <= cw; fixed += 1.9 * z if few and not foot else 0
    under = between = 1.9 * z
    if few and not foot and two and (p.room - fixed) / max(1, sum(t - 1 for t in tall)) < entry + 0.7 * z: under = 1.45 * z; between = 1.75 * z; fixed -= 0.45 * z + 0.15 * z * (len(bands) - 1)   # a full phone closes up
    gaps = sum(t - 1 for t in tall); loose = ((3.5 if p.slide else 3.1) * z if two else 2.2 * z) * air
    step = min(loose, (p.room - fixed) / gaps) if gaps else loose
    if not two and 0 < step - 1.95 * z < 0.13 * z: step = 1.95 * z   # an area's name and its rows step alike, or clearly not
    drop = step if not two and 0 < 1.95 * z - step < 0.13 * z else 1.95 * z
    if step < entry + 0.7 * z: raise Refused(f"{max(tall)} risks in one column are too tight on {p.fmt} → keep {max(1, int((p.room - fixed) / len(bands) / (entry + 0.7 * z)) + 1)} a column, or leave out the line under it if there is one")
    y0 = 0
    for b, t in zip(bands, tall):
        for k, a in enumerate(b):
            x = k * (cw + p.gutter); rank = areas.index(a); heavy = (3, 1.5, 0.75, 0.75) if p.slide else (2, 1, 0.5, 0.5)
            p.line(x, y0 + heavy[0] / 2, x + cw, y0 + heavy[0] / 2, heavy[rank], p.muted if rank == 3 else p.fg)
            p.text(x, y0 + 1.5 * z, a, strong=True)
            if a in total and total[a] > len(held[a]): p.text(x + p.width(a, strong=True) + gap, y0 + 1.5 * z, w["part"].format(len(held[a]), total[a]), p.muted)
            for i, r in enumerate(held[a]):
                y = y0 + 1.5 * z + drop + i * step; hot = bool(r.get("highlight"))
                p.text(x, y, p.show(r["score"]), p.accent_text if hot else p.fg, strong=hot); p.text(x + num, y, r["label"], strong=hot)
                if change(r): p.text(x + num + p.width(r["label"], strong=hot) + gap, y, change(r), p.muted)
                at, y = (side, y) if beside else (x + num, y + line)
                if owner(r): p.text(at, y, owner(r), p.muted, size=z2); at += p.width(owner(r), z2) + gap
                if weak(r): p.text(at, y, weak(r), size=z2)   # the control to act on is not a part of the owner's name
        end = y0 + 1.5 * z + drop + (t - 1) * step + (line if two else 0); y0 = end + between
    if few: end += 0 if foot else under; p.text(0, end, rest, p.muted, size=z2)
    return p.svg(end + 0.3 * z)
