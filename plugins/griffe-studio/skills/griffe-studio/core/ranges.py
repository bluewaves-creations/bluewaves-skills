"""Bluewaves — Griffe Studio · how far it could go, and what passes: Drift's line and dots on one scale, as SVG.

    diagram: range                # what it could cost: low, likely, high
    unit: € million
    scale: [0, 40]
    limit: { value: 25, label: We can carry }      # optional, printed “We can carry 25”
    rows:                         # 2 to 12, 7 on a slide
      - { label: Recall, low: 8, likely: 18, high: 36, highlight: true }

    diagram: profile              # one score a line, against the mark to pass
    unit: Points
    scale: [0, 20]
    limit: { value: 12, label: Pass from }
    rows:
      - { label: Delivery, value: 17 }
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import charts
from pen import CAP, FOOT, Pen, Refused, number, show

KINDS = ("range", "profile")


def validate(spec):
    e = []; kind = spec["diagram"]; s = spec.get("scale"); rows = spec.get("rows"); keys = ("low", "likely", "high") if kind == "range" else ("value",)
    if not isinstance(s, list) or len(s) != 2 or not all(map(number, s)) or s[0] >= s[1]: return ["`scale` needs its lowest and highest value → write `scale: [0, 40]`"]
    ask = "- { label: Recall, low: 8, likely: 18, high: 36 }" if kind == "range" else "- { label: Delivery, value: 17 }"
    if not isinstance(rows, list) or not 2 <= len(rows) <= 12: return [f"{len(rows) if isinstance(rows, list) else 'no'} rows, expected 2 to 12 → " + ("keep the ones that matter" if isinstance(rows, list) and len(rows) > 12 else f"write `{ask}`, one a line")]
    lim = spec.get("limit")
    if lim is not None:
        if not isinstance(lim, dict) or not number(lim.get("value")) or not str(lim.get("label") or "").strip(): return ["`limit` needs its value and its words → write `limit: { value: 25, label: We can carry }`"]
        if not s[0] <= lim["value"] <= s[1]: e.append(f"the limit, {show(lim['value'])}, is off the scale → widen `scale`")
        if count(lim["label"]) > 4: e.append("`limit.label` has more than 4 words → shorten it; the value is printed after it")
    elif kind == "profile": e.append("a profile without a mark to pass → add `limit: { value: 12, label: Pass from }`, or draw a bar chart")
    for n, r in enumerate(rows, 1):
        if not isinstance(r, dict) or not r.get("label"): e.append(f"rows[{n}] needs a label → write `{ask}`"); continue
        bad = next((k for k in keys if not number(r.get(k)) or not s[0] <= r[k] <= s[1]), None)
        if bad: e.append(f"rows[{n}] ({r['label']}): `{bad}` is not a number from {show(s[0])} to {show(s[1])} → write `{ask}`, or widen `scale`")
        elif kind == "range" and not r["low"] <= r["likely"] <= r["high"]: e.append(f"rows[{n}] ({r['label']}): low {show(r['low'])}, likely {show(r['likely'])}, high {show(r['high'])} → write them in that order")
        elif kind == "range" and r["low"] == r["high"]: e.append(f"rows[{n}] ({r['label']}): low and high are the same → give its range, or use `diagram: profile`")
    if sum(isinstance(r, dict) and bool(r.get("highlight")) for r in rows) > 1: e.append("more than one highlighted row → keep `highlight: true` on the one that matters")
    if count(spec.get("unit") or "") > 3: e.append("`unit` has more than 3 words → shorten it")
    return e


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    kind, rows = spec["diagram"], spec["rows"]; n = len(rows)
    if fmt == "s169":
        if slot != "full": raise Refused(f"a {kind} beside other content on a slide → give it a `figure` page of its own")
        if n > 7: raise Refused(f"{n} rows on a slide → keep the 7 that matter; the rest belongs in a report")
    first = Pen(brand, fmt, slot, room, lang); why = None
    for z in dict.fromkeys([first.z] if first.slide else [first.z, first.zs]):
        for air in (1.0, 1.2, 1.45):
            p = Pen(brand, fmt, slot, room, lang); p.z = z
            try: return draw(spec, p, air)
            except Refused as x: why = why or x
    raise why


def draw(spec, p, air):
    kind, rows, z = spec["diagram"], spec["rows"], p.z; n = len(rows); lo, hi = spec["scale"]; lim = spec.get("limit"); hot = lambda r: bool(r.get("highlight")); w = 1.0 if p.slide else 0.6
    unit = str(spec.get("unit") or ""); val = p.value; R = 0.32 * z
    said = [charts.wrap(str(r["label"]), p.W * (0.36 if p.fmt == "pocket" else 0.32), z, p.mb if hot(r) else p.m) for r in rows]; deep = max(map(len, said)) - 1; lead = 1.15 * z
    x0 = p.column(max([p.width(unit)] + [p.width(l, strong=hot(r)) for r, ls in zip(rows, said) for l in ls]), 2 if p.slide else 1)
    if deep > 1: raise Refused(p.longest([(r["label"], hot(r)) for r in rows], p.W * (0.36 if p.fmt == "pocket" else 0.32), lines=1.8))
    if x0 > p.W * 0.5: raise Refused(p.longest([(r["label"], hot(r)) for r in rows], p.W * (0.36 if p.fmt == "pocket" else 0.32)))
    tail = max(p.width(val(r["value"]), strong=True) for r in rows) + 0.5 * z if kind == "profile" else 0
    right = p.W - max(p.width(val(hi)) / 2 + 1, R + tail); under = False   # under the mark, the figures stand all on one side of their dots: the left when one of them would near the rule
    for _ in range(2):
        left = x0 + max(p.width(val(lo)) / 2 + 1, R + (tail if under else 0)); X = lambda v: left + (v - lo) / (hi - lo) * (right - left)
        under = under or kind == "profile" and any(r["value"] < lim["value"] and X(r["value"]) + R + 0.45 * z + p.width(val(r["value"]), strong=hot(r)) + 0.8 * z > X(lim["value"]) for r in rows)
    def D(v):
        """where a score's dot stands: on its value, and never across the mark it misses or passes"""
        if v == lim["value"]: return X(v)
        return min(X(v), X(lim["value"]) - R - 0.12 * z) if v < lim["value"] else max(X(v), X(lim["value"]) + R + 0.12 * z)
    # low, likely and high are named once: over the first row, else low and high beside its ends, else the three together beside the first line that has the room
    over, beside = [], []
    if kind == "range":
        r = rows[0]; ws = [p.width(p.w["low"]), p.width(p.w["likely"], strong=hot(r)), p.width(p.w["high"])]; xs = [X(r[k]) for k in ("low", "likely", "high")]
        at = [min(max(x - wd / 2, x0), p.W - wd) for x, wd in zip(xs, ws)]
        if at[0] + ws[0] + 0.7 * z <= at[1] and at[1] + ws[1] + 0.7 * z <= at[2]: over = [(at[0], p.w["low"], False), (at[1], p.w["likely"], True), (at[2], p.w["high"], False)]
        elif min(xs[0], xs[1] - R) - 0.5 * z - ws[0] >= x0 - 0.4 * z and xs[2] + 0.5 * z + ws[2] <= p.W: over = [(at[1], p.w["likely"], True)]; beside = [(0, min(xs[0], xs[1] - R) - 0.5 * z - ws[0], p.w["low"]), (0, max(xs[2], xs[1] + R) + 0.5 * z, p.w["high"])]
        else:
            t = ", ".join(p.w[k] for k in ("low", "likely", "high")); wd = p.width(t); ends = [(min(X(r["low"]), X(r["likely"]) - R) - 0.6 * z - wd, max(X(r["high"]), X(r["likely"]) + R) + 0.6 * z) for r in rows]
            beside = next(([(k, a, t)] for k, (l, h) in enumerate(ends) for a in (h, l) if x0 - 0.4 * z <= a and a + wd <= p.W), None)
            if not beside: raise Refused(f"no line leaves room to name low, likely and high on {p.fmt} → widen `scale`, or shorten the names")
    head = p.head() + 0.95 * z + 0.36 * z if kind == "range" else 0.36 * z + 0.3 + 0.28 * z + (len(said[0]) - 1) * lead / 2
    step = min((p.room - head - (0.36 + FOOT) * z) / (n + 0.3), ((2.1 if p.slide else 2.6 if p.fmt == "pocket" else 2.2) * air + 1.0 * deep) * z)
    if step < (1.4 + 1.15 * deep) * z and deep and step >= 1.4 * z: raise Refused(p.longest([(r["label"], hot(r)) for r in rows], p.W * (0.36 if p.fmt == "pocket" else 0.32)))
    if step < (1.4 + 1.15 * deep) * z: raise Refused(f"{n} rows are too tight on {p.fmt} → keep {max(2, int((p.room - head) / (1.4 * z) - 1.3))}, or leave out the source line if there is one")
    Y = lambda k: head + k * step; fy = Y(n - 1) + 0.36 * z + 1.3 * step; cuts = []; put = []
    for k, r in enumerate(rows):   # what the limit's rule breaks round: a dot on it, a word across it
        at = X(r["likely"]) if kind == "range" else D(r["value"]); spans = [(at - R, at + R)] if kind == "range" or r["value"] == lim["value"] else []
        if kind == "profile":
            wd = p.width(val(r["value"]), strong=hot(r)); tx = at - R - 0.45 * z - wd if under and r["value"] < lim["value"] else at + R + 0.45 * z
            put.append(tx); spans.append((tx, tx + wd))
        spans += [(a, a + p.width(t)) for j, a, t in beside if j == k]
        if lim and any(a - 0.35 * z < X(lim["value"]) < b + 0.35 * z for a, b in spans): cuts.append((Y(k) - R - 0.35 * z, Y(k) + R + 0.35 * z))
    if lim:
        x = X(lim["value"]); y = Y(0) - (0.75 * z if kind == "range" else 0.5 * z)
        for a, b in cuts + [(fy - (CAP + 0.6) * z, None)]:
            if a - y > 0.25 * z: p.line(x, y, x, a, w)
            y = b
    for x, t, likely in over: p.text(x, p.head(), t, p.accent_text if likely and hot(rows[0]) else p.fg if likely else p.muted, strong=likely and hot(rows[0]))
    for k, x, t in beside: p.text(x, Y(k) + 0.36 * z, t, p.muted)
    for k, r in enumerate(rows):
        y = Y(k); h = hot(r); c = p.accent if h else p.fg
        for j, l in enumerate(said[k]): p.text(0, y + 0.36 * z + (j - (len(said[k]) - 1) / 2) * lead, l, strong=h)
        if kind == "range": p.line(X(r["low"]), y, X(r["high"]), y, (2.0 if p.slide else 1.0) * (1.6 if h else 1), c); p.dot(X(r["likely"]), y, R, c)
        else: p.dot(D(r["value"]), y, R, c); p.text(put[k], y + 0.36 * z, val(r["value"]), p.accent_text if h else p.fg, strong=h)
    p.text(0, fy, unit, p.muted) if unit else None; mid = None
    if lim:
        t = f"{lim['label']} {val(lim['value'])}"; wd = p.width(t, strong=True); x = min(max(X(lim["value"]) - wd / 2, x0, p.width(unit) + 1.6 * z if unit else 0), p.W - wd)
        a, b = X(lo) + p.width(val(lo)) / 2 + 0.7 * z, X(hi) - p.width(val(hi)) / 2 - 0.7 * z - wd   # between the two ends of the scale, as long as the words still stand under their rule
        if a <= b and a <= X(lim["value"]) <= b + wd: x = min(max(x, a), b)
        mid = (x, x + wd)
        if wd > p.W - x0: raise Refused(f"“{t}” is wider than the scale on {p.fmt} → shorten `limit.label` to about {p.letters(t, p.W - x0)} letters, its value included")
        p.text(x, fy, t, strong=True)
    for v in (lo, hi):
        wd = p.width(val(v)); x = X(v) - wd / 2
        if not mid or x + wd + 0.6 * z <= mid[0] or x - 0.6 * z >= mid[1]: p.text(x, fy, val(v), p.muted)
    return p.svg(fy + FOOT * z)
