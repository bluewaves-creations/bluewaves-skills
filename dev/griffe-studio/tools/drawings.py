"""Bluewaves — Griffe Studio · the white space of a drawing, measured.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/drawings.py <drawing.svg>… [--slide]

The audit asks whether a drawing is broken; this asks whether it is crowded. It reads a chart's, a diagram's or a
ready-made drawing's SVG in points and holds it to the criteria W1 to W9 of docs/design-standard.md, each as a share
of the label's own size, so paper, phone and slide are read by one rule. --slide also holds the text to the twelve
columns. Exit status 0 only when no drawing has a finding.
"""
import html, itertools, math, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import charts, scale

# in ems, but FULL: a share of the drawing, measured on the fullest slide of the house's examples. Rows further apart than ROWS are blocks, not one list
SIDE, MARK, INSIDE, LINE, NEAR, NUMBERS, LEAD, ROWS, FULL = 0.4, 0.25, 0.45, 0.35, 0.35, 2.5, 2.0, 3.0, 0.16
WORDS = 0.28   # the same for a drawing of words alone (a path's numbered steps), which is read as a page's text is
CAP, DESCENT = 0.72, 0.2
EVEN = 0.6   # pt: two positions closer than this are one
SAYS = {"D4": "clipped", "W1": "side by side", "W2": "against a mark", "W3": "against the edge of its area", "W4": "line on line",
        "W5": "almost aligned", "W6": "almost even", "W7": "two numbers, one meaning unsaid", "W8": "off the columns", "W9": "too full"}


class Text:
    def __init__(self, a, body, brand):
        self.t, self.z = html.unescape(body), float(a["font-size"])
        w = charts._metrics(brand, a.get("font-family", ""), a.get("font-weight", "400")).width(self.t, self.z) + len(self.t) * float(a.get("letter-spacing", 0))
        self.y, self.anchor = float(a["y"]), a.get("text-anchor", "start")
        x = float(a["x"]); self.x0 = {"middle": x - w / 2, "end": x - w}.get(self.anchor, x); self.x1 = self.x0 + w
        self.top = self.y - CAP * self.z
        self.edge = {"middle": x, "end": self.x1}.get(self.anchor, self.x0)


def segments(d):
    """a path's straight pieces (curves are read by their end points, close enough for the ribbons Griffe draws)"""
    out, p, start = [], (0.0, 0.0), (0.0, 0.0)
    for c, body in re.findall(r"([MLHVCSQAZz])([^MLHVCSQAZz]*)", d):
        n = [float(v) for v in re.findall(r"-?\d*\.?\d+", body)]
        if c in "Zz": out.append((p, start)); p = start; continue
        pts = [(v, p[1]) for v in n] if c == "H" else [(p[0], v) for v in n] if c == "V" else [(n[-2], n[-1])] if c in "CSQA" else list(zip(n[::2], n[1::2]))
        for k, q in enumerate(pts):
            if c == "M" and k == 0: start = q
            else: out.append((p, q))
            p = q
    return out


def read(svg, brand):
    attrs = lambda s: dict(re.findall(r'([\w-]+)="([^"]*)"', s))
    texts = [Text(attrs(a), b, brand) for a, b in re.findall(r"<text ([^>]*)>([^<]*)</text>", svg) if "transform" not in a and b.strip()]
    lines, areas = [], []   # (segment, half its width) · (its edge, as segments)
    for a in map(attrs, re.findall(r"<path ([^>]*)>", svg)):
        seg = segments(a.get("d", ""))
        if a.get("fill", "none") != "none": areas.append(seg)
        if a.get("stroke", "none") != "none": lines += [(s, float(a.get("stroke-width", 1)) / 2) for s in seg]
    for a in map(attrs, re.findall(r"<line ([^>]*)>", svg)):
        lines.append((((float(a["x1"]), float(a["y1"])), (float(a["x2"]), float(a["y2"]))), float(a.get("stroke-width", 1)) / 2))
    for a in map(attrs, re.findall(r"<rect ([^>]*)>", svg)):
        x, y, w, h = (float(a.get(k, 0)) for k in ("x", "y", "width", "height"))
        areas.append(segments(f"M{x},{y} L{x + w},{y} L{x + w},{y + h} L{x},{y + h} Z"))
    dots = []
    for a in map(attrs, re.findall(r"<circle ([^>]*)>", svg)):
        cx, cy, r = (float(a[k]) for k in ("cx", "cy", "r"))
        if r <= 12 and a.get("fill", "none") != "none": dots.append((cx, cy, r + float(a.get("stroke-width", 0)) / 2))
        else: lines += [(((cx + r * math.cos(k * math.pi / 48), cy + r * math.sin(k * math.pi / 48)),) * 2, float(a.get("stroke-width", 1)) / 2) for k in range(96)]
    return texts, lines, areas, dots


def away(t, seg):
    """how far a text's ink stands from a segment"""
    (ax, ay), (bx, by) = seg; best = 1e9
    n = max(1, int(math.dist(*seg) / 2))
    for k in range(n + 1):
        x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
        best = min(best, math.hypot(max(t.x0 - x, 0, x - t.x1), max(t.top - y, 0, y - t.y)))
    return best


def holds(area, x, y):
    return sum((a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0] for a, b in area) % 2 == 1


def findings(svg, brand="neutral", slide=False):
    """[(id, what)] for one drawing"""
    texts, lines, areas, dots = read(svg, brand)
    W, H = map(float, re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
    out = []; say = lambda cid, what: out.append((cid, f"{SAYS[cid]}: {what}"))
    for t in texts:
        if t.x0 < -0.5 or t.x1 > W + 0.5 or t.top < -0.5 or t.y + DESCENT * t.z > H + 0.5: say("D4", f"'{t.t}' runs out of its drawing")
    for a, b in itertools.combinations(texts, 2):
        z = min(a.z, b.z); side = max(a.x0, b.x0) - min(a.x1, b.x1); level = max(a.top, b.top) - min(a.y, b.y)
        if level < 0 and side < SIDE * z - 0.1: say("W1", f"'{a.t}' and '{b.t}' stand {side:.1f} pt apart, {SIDE * z:.1f} at least")
        elif side < 0 and 0 <= level < LINE * z - 0.1: say("W4", f"'{a.t}' and '{b.t}' leave {level:.1f} pt between two lines, {LINE * z:.1f} at least")
        elif side >= 0 and level >= 0 and math.hypot(side, level) < LINE * z - 0.1: say("W1", f"'{a.t}' and '{b.t}' nearly touch, corner to corner")
        number = lambda t: re.fullmatch(r"[+−-]?\d+", t.t)
        named = lambda t: any(0 <= t.x0 - x - r < 0.8 * t.z and t.top < y < t.y for x, y, r in dots)
        if level < 0 and number(a) and number(b) and side < NUMBERS * z and named(a) == named(b) and abs(a.z - b.z) < 0.1 and a.anchor != b.anchor:
            say("W7", f"{a.t} and {b.t} stand side by side at one size and nothing tells them apart")
    for t in texts:
        own = [s for s in areas if holds(s, (t.x0 + t.x1) / 2, t.y - CAP * t.z / 2)]
        for area in areas:
            d = min(away(t, s) for s in area)
            need = (INSIDE if area in own else MARK) * t.z
            if d < need - 0.1: say("W3" if area in own else "W2", f"'{t.t}' stands {d:.1f} pt from an edge, {need:.1f} at least"); break
        near = [away(t, s) - w for s, w in lines] + [away(t, ((x, y), (x, y))) - r for x, y, r in dots]
        if near and min(near) < MARK * t.z - 0.1: say("W2", f"'{t.t}' stands {min(near):.1f} pt from a rule or a dot, {MARK * t.z:.1f} at least")
    tick = lambda x, z: any(abs(s[0][0] - s[1][0]) < 0.1 and abs(s[0][1] - s[1][1]) < 0.5 * z and abs(s[0][0] - x) < EVEN for s, _ in lines)   # what stands on a tick of a scale is where the scale says
    marks = [(q[0], q[1]) for s, _ in lines for q in s]
    carried = lambda t: any(0 < x - r - t.x1 < 0.8 * t.z and t.top < y < t.y for x, y, r in dots) or any(0 <= t.x0 - o.x1 < t.z and abs(o.y - t.y) < EVEN for o in texts if o is not t) or any(-EVEN < t.x0 - x < t.z and abs(y - t.y) < 1.2 * t.z or 0 < t.x0 - x < 1.8 * t.z and abs(y - t.y) < 0.5 * t.z or abs(t.x1 - x) < EVEN and 0 < t.y - y < 1.7 * t.z for x, y in marks) or any(abs(a[1] - b[1]) < 0.1 and 0.3 * t.z < a[1] - t.y < 0.8 * t.z and min(a[0], b[0]) < t.x1 and max(a[0], b[0]) > t.x0 and abs(a[0] - b[0]) < 0.9 * W or abs(a[0] - b[0]) < 0.1 and 0 < t.x0 - a[0] < t.z and min(a[1], b[1]) < t.y < max(a[1], b[1]) or abs(a[1] - b[1]) < 0.1 and 0 < t.x0 - min(a[0], b[0]) < t.z and 0 < t.y - a[1] < 4 * t.z and t.x1 < max(a[0], b[0]) and abs(a[0] - b[0]) < 0.4 * W for (a, b), _ in lines)   # a figure just before its own dot, a word that follows another on its line, stands at the end of its own stroke, over it, beside it, hung under its start or under its closing tick, is where that one is
    for kind in ("start", "end", "middle"):
        run = [t for t in texts if t.anchor == kind]
        held = [t for t in run if sum(abs(t.edge - o.edge) < EVEN for o in run) >= 3]
        for t in run:
            o = min((abs(t.edge - h.edge) for h in held if abs(t.edge - h.edge) >= EVEN), default=1e9)
            if t not in held and o < NEAR * t.z and not tick(t.edge, t.z) and not (kind == "start" and carried(t)): say("W5", f"'{t.t}' stands {o:.1f} pt off the line the others share")
        for x, z in sorted({(round(t.edge, 0), t.z) for t in held}):   # a label and its note keep a pitch each
            col = sorted({round(t.y, 2) for t in held if abs(t.edge - x) < 1 and t.z == z}); gaps = [b - a for a, b in zip(col, col[1:])]
            if any(g < ROWS * z and h < ROWS * z and EVEN < abs(g - h) < 0.12 * z for g, h in zip(gaps, gaps[1:])): say("W6", f"the rows at x {x:.0f} step by {', '.join(f'{g:.1f}' for g in gaps)} pt")
        if slide and kind == "start":
            g = scale.geometry("s169"); pitch = (g["col"] + g["gutter"]) * 72 / 25.4
            line = lambda x: abs(x - round(x / pitch) * pitch) <= 0.75
            gutter = g["gutter"] * 72 / 25.4; shape = [q[0] for a in areas for s in a for q in s]; filled = shape and line(min(shape)) and (line(max(shape)) or line(max(shape) + gutter))
            inner = set(shape) if filled else set()   # areas that together fill whole columns may divide the space between them
            on = lambda x: line(x) or any(abs(x - v) < EVEN for v in inner)
            starts = [t.edge for t in run] + [min(t.x0 for t in texts if t.anchor == "end" and abs(t.x1 - e) < EVEN) for e in {t.x1 for t in texts if t.anchor == "end"}] + [x for s, _ in lines for x in (s[0][0], s[1][0])] + [q[0] for a in areas for s in a for q in s] + [x - r for x, _, r in dots]
            for x in sorted({round(t.edge, 1) for t in held if not carried(t)}):
                led = any(on(s) and 0 < x - s < LEAD * z for s in starts for z in [max(t.z for t in held if abs(t.edge - x) < EVEN)])   # a text led by its numeral, its dot or its line, which holds the column
                if not on(x) and not led and not tick(x, max(t.z for t in held if abs(t.edge - x) < EVEN)): say("W8", f"{sum(abs(t.edge - x) < EVEN for t in held)} texts start {x - round(x / pitch) * pitch:+.1f} pt off a column line")
    ink = lambda held: sum((t.x1 - t.x0) * CAP * t.z for t in held); listed = re.search(r'data-words="([-\d. ]+)"', svg)
    parts = [(texts, W * H, WORDS if 'class="words"' in svg else FULL, "the drawing")]
    if listed:   # a list beside a drawing is read as words, the drawing as a drawing
        x, y, w, h = map(float, listed[1].split()); own = [t for t in texts if t.x0 >= x - 0.5 and t.top >= y - 0.5]
        parts = [(own, w * h, WORDS, "its list"), ([t for t in texts if t not in own], W * H - w * h, FULL, "the drawing")]
    for held, room, full, what in parts:
        if ink(held) > full * room: say("W9", f"text inks {ink(held) / room:.0%} of {what}, {full:.0%} at most")
    return list(dict.fromkeys(out))


def main(args):
    if not args or {"-h", "--help"} & set(args): print(__doc__.strip()); return 0
    slide = "--slide" in args; bad = 0
    for p in (a for a in args if a != "--slide"):
        found = findings(open(p, encoding="utf-8").read(), slide=slide); bad += len(found)
        print(f"{'✗' if found else '✓'}  {os.path.basename(p)}")
        for cid, what in found: print(f"     {cid} {what}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
