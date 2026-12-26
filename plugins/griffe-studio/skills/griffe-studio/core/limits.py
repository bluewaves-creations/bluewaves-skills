"""Bluewaves — Griffe Studio · are we still safe, as SVG: signs in different units between the same two rules.

    diagram: signs
    since: a week ago             # optional: what the open dot is; “a week ago” without it
    rows:                         # 2 to 8, 6 on a slide
      - { label: Conductors per train, unit: people, stop: 2, alert: 2.4, before: 2.8, now: 1.9, highlight: true }
      - { label: Toilets out of order, unit: of 168, stop: 20, alert: 10, before: 9, now: 6 }

Every row is drawn on its own scale, so that its stop and its alert stand on the same two rules, the safe side on the right
whether a high or a low value is good: a stop under the alert says high is good. The open dot is `before`, the full one `now`,
and the drawing says so in words; only today's value is printed, in its own unit. `names: { stop: we close, alert: we call }` renames the two rules.
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
from pen import CAP, FOOT, Pen, Refused, number

KINDS = ("signs",)
NEAR = (-0.8, 2.3)   # what the drawing shows past its stop and past its alert, in the distance between the two
FAR = (-2.0, 4.0)    # and the most it opens for today's values


def place(r, v): return (v - r["stop"]) / (r["alert"] - r["stop"])


def validate(spec):
    e = []; rows = spec.get("rows"); ask = "- { label: Coldest cabin, unit: degrees, stop: 12, alert: 16, before: 20, now: 18 }"
    if not isinstance(rows, list) or not 2 <= len(rows) <= 8: return [f"{len(rows) if isinstance(rows, list) else 'no'} rows, expected 2 to 8 → " + ("keep the signs someone acts on" if isinstance(rows, list) and len(rows) > 8 else f"write `{ask}`, one a line")]
    for n, r in enumerate(rows, 1):
        if not isinstance(r, dict) or not str(r.get("label") or "").strip(): e.append(f"rows[{n}] needs a label → write `{ask}`"); continue
        at = f"rows[{n}] ({r['label']})"; bad = next((k for k in ("stop", "alert", "now") if not number(r.get(k))), None) or ("before" if r.get("before") is not None and not number(r["before"]) else None)
        if bad: e.append(f"{at}: `{bad}: {r.get(bad)}` is not a number → write `{ask}`; the unit goes in `unit`"); continue
        if r["stop"] == r["alert"]: e.append(f"{at}: the stop and the alert are the same → give two values, the alert on the safe side of the stop"); continue
        if r.get("unit") is not None and count(r["unit"]) > 3: e.append(f"{at}: `unit` has more than 3 words → shorten it")
        p = place(r, r["now"])
        if p > FAR[1]: e.append(f"{at} stands far on the safe side of its alert → leave it out: a sign to watch is one that can still move somebody")
        elif p < FAR[0]: e.append(f"{at} stands far past its stop → check its `stop` and `alert`, or say it in the title: nobody is watching it any more")
    if sum(isinstance(r, dict) and bool(r.get("highlight")) for r in rows) > 1: e.append("more than one highlighted row → keep `highlight: true` on the one that matters")
    said = spec.get("names")
    if said is not None and (not isinstance(said, dict) or not set(said) <= {"stop", "alert"} or any(not 1 <= count(v) <= 2 for v in said.values())): e.append("`names` renames `stop` and `alert`, two words at most → write `names: { stop: we close, alert: we call }`")
    if spec.get("since") is not None and not 1 <= count(spec["since"]) <= 4: e.append("`since` names the day of the open dot in 1 to 4 words → write `since: a month ago`")
    if spec.get("since") is not None and not any(isinstance(r, dict) and r.get("before") is not None for r in rows): e.append("`since` names an open dot, and no row has a `before` → give one, or leave `since` out")
    return e


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    rows = spec["rows"]
    if fmt == "s169":
        if slot != "full": raise Refused("signs beside other content on a slide → give them a `figure` page of their own")
        if len(rows) > 6: raise Refused(f"{len(rows)} rows on a slide → keep the 6 that matter; the rest belongs in a report")
    first = Pen(brand, fmt, slot, room, lang); why = None
    # a name before its line, its value after it; where that leaves the line no room, both over it
    for over in (False, True) if not first.slide else (False,):
        for z in dict.fromkeys([first.z] if first.slide else [first.z, first.zs]):
            for air in (1.0, 1.2, 1.45, 1.75):
                p = Pen(brand, fmt, slot, room, lang); p.z = z
                try: return draw(rows, spec, p, over, air)
                except Refused as x: why = x if over or why is None else why
    raise why


def draw(rows, spec, p, over, air):
    z = p.z; n = len(rows); w = 1.0 if p.slide else 0.6; R = 0.3 * z; hot = lambda r: bool(r.get("highlight")); said = spec.get("names") or {}
    says = [p.value(r["now"], str(r.get("unit") or "")) for r in rows]; name = max(p.width(r["label"], strong=hot(r)) for r in rows); fig = max(p.width(t, strong=hot(r)) for r, t in zip(rows, says))
    if over:
        x0, x1 = R, p.W - R
        long = max(rows, key=lambda r: p.width(r["label"], strong=hot(r)) + p.width(says[rows.index(r)], strong=hot(r))); t = says[rows.index(long)]
        if p.width(long["label"], strong=hot(long)) + p.width(t, strong=hot(long)) + 1.2 * z > p.W: raise Refused(p.longest([(long["label"], hot(long))], p.W - p.width(t, strong=hot(long)) - 1.2 * z))
    else:
        x0 = p.column(name, 2 if p.slide else 1); x1 = p.W - fig - 1.6 * z
        if x1 - x0 < 0.42 * p.W: raise Refused(p.longest([(r["label"], hot(r)) for r in rows], max(4 * z, 0.58 * p.W - fig - 2.5 * z)))
    at = [place(r, r["now"]) for r in rows]; lo, hi = max(FAR[0], min(NEAR[0], min(at) - 0.2)), min(FAR[1], max(NEAR[1], max(at) + 0.2))
    X = lambda u: x0 + (u - lo) / (hi - lo) * (x1 - x0); names = [str(said.get(k) or p.w[k]) for k in ("stop", "alert")]; ws = [p.width(names[0], strong=True), p.width(names[1])]
    apart = X(1) - X(0) < sum(ws) / 2 + 0.7 * z; heads = (X(0) - ws[0], X(1)) if apart else (X(0) - ws[0] / 2, X(1) - ws[1] / 2)   # two long names end and start at their rules
    if X(1) - X(0) < 0.7 * z or heads[0] < 0 or heads[1] + ws[1] > p.W: raise Refused(f"“{names[0]}” and “{names[1]}” have no room over their rules on {p.fmt} → shorten `names`")
    head = p.head(*names); top = head + (2.7 if over else 1.55) * z; drop = 1.35 * z if over else 0   # `drop`: from a name to its line, when it stands over it
    trail = any(r.get("before") is not None for r in rows); note = p.w["open"].format(spec.get("since") or p.w["since"]); safe = f"{p.w['safer']} →"
    foot = drop + (2.1 if over else 2.3) * z; step = min((p.room - top - foot - FOOT * z) / (n - 1), ((3.7 if over else 2.2) if p.slide or over else 2.4) * z * air)
    least = (3.1 if over else 1.6) * z
    if step < least: raise Refused(f"{n} rows are too tight on {p.fmt} → keep {max(2, int((p.room - top - foot - FOOT * z) / least) + 1)}, or leave out the line under it if there is one")
    Y = lambda k: top + k * step + drop; end = Y(n - 1) + 0.75 * z; fy = top + (n - 1) * step + foot; fy += max(0, min(0.7 * z, p.room - FOOT * z - fy))
    row = top + (n - 1) * step + (0.36 * z)   # the last name's line: words almost a row under it stand a whole row under it
    if abs(fy - row - step) < 0.12 * step and row + step + FOOT * z <= p.room: fy = row + step
    for u, t, hx, strong in ((0, names[0], heads[0], True), (1, names[1], heads[1], False)):
        p.text(hx, head, t, p.fg if strong else p.muted, strong=strong)
        for a, b in [(Y(k) - 0.5 * z, Y(k) + 0.5 * z) for k in range(n)] if over else [(head + 0.4 * z, end)]: p.line(X(u), a, X(u), b, 1.5 * w if strong else w, p.fg if strong else p.muted)
    for k, (r, u, t) in enumerate(zip(rows, at, says)):
        y = Y(k); base = y - 0.99 * z if over else y + 0.36 * z; h = hot(r); c = p.accent if h else p.fg
        p.text(0, base, r["label"], strong=h); p.text(p.W, base, t, p.accent_text if h else p.fg, "end", strong=h)
        if r.get("before") is not None:
            q = place(r, r["before"]); inside = lo <= q <= hi; p.line(X(min(max(q, lo), hi)), y, X(u), y, 1.6 * w, c)
            if inside and abs(X(q) - X(u)) > 0.5 * R: p.ring(X(q), y, 0.8 * R, c, 1.4 * w)
            if not inside:   # a trail from beyond the drawing has no open dot: a point says that it runs on
                e_, s_ = X(min(max(q, lo), hi)), 0.28 * z * (1 if q > hi else -1); p.line(e_ - s_, y - abs(s_), e_, y, 1.6 * w, c); p.line(e_ - s_, y + abs(s_), e_, y, 1.6 * w, c)
        p.dot(X(u), y, R, c)
    p.text(p.W if over else x1, fy, safe, p.muted, "end")
    if trail:   # said in words once, never a key
        if p.width(note) + p.width(safe) + 1.2 * z > (p.W if over else x1): raise Refused(f"“{note}” has no room under the drawing on {p.fmt} → shorten `since`")
        p.text(0, fy, note, p.muted)
    return p.svg(fy + FOOT * z)
