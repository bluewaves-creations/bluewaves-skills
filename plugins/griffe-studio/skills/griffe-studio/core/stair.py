"""Bluewaves — Griffe Studio · from a start to an end, step by step, as SVG; or a level over time, on the same line.

    diagram: stair
    from: { label: Today, value: 10 }
    steps:                        # 2 to 8, each signed; Griffe checks that they add up
      - { label: Second source, change: -3 }
      - { label: New site, change: 1 }
    to: { label: Next year, value: 8 }

    diagram: stair                # a level over time: 3 to 10 dates
    levels:
      - { label: 2024, value: 10 }
      - { label: 2025, value: 7 }
      - { label: 2026, value: 8 }

The tread is the level, the riser the change; nothing is stacked. The end carries the accent, unless a step has
`highlight: true`. Where the steps have no width for their words the stair turns: one row a step, the level across.
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
import charts
from pen import CAP, FOOT, Pen, Refused, decimals, number, show

KINDS = ("stair",)


def validate(spec):
    e = []; over = spec.get("levels")
    def named(at, x, key):
        if not isinstance(x, dict) or not str(x.get("label") or "").strip(): e.append(f"{at} needs a label → write `{{ label: Today, {key}: 10 }}`"); return
        if len(str(x["label"]).split()) > 4: e.append(f"{at}: the label has more than 4 words → shorten it")
        if not number(x.get(key)): e.append(f"{at} ({x['label']}): `{key}` is not a number → write `{key}: {10 if key == 'value' else -3}`")
    if over is not None:
        if spec.get("steps") or spec.get("from") or spec.get("to"): return ["a stair with `levels` and with steps → keep one: `levels` for a level over time, `from`, `steps` and `to` for what changes it"]
        if not isinstance(over, list) or not 3 <= len(over) <= 10: return [f"{len(over) if isinstance(over, list) else 'no'} levels, expected 3 to 10 → " + ("keep the dates where the level changes" if isinstance(over, list) and len(over) > 10 else "say it in a sentence")]
        for n, x in enumerate(over, 1): named(f"levels[{n}]", x, "value")
        every, moves = over, [x.get("value") for x in over if isinstance(x, dict)]
        if not e and len(set(moves)) == 1: e.append("the level never changes → say it in a sentence")
    else:
        steps = spec.get("steps")
        if not isinstance(steps, list) or not 2 <= len(steps) <= 8: return [f"{len(steps) if isinstance(steps, list) else 'no'} steps, expected 2 to 8 → " + ("group the smallest" if isinstance(steps, list) and len(steps) > 8 else "write one `- { label: Second source, change: -3 }` a step")]
        named("`from`", spec.get("from"), "value"); named("`to`", spec.get("to"), "value")
        for n, x in enumerate(steps, 1): named(f"steps[{n}]", x, "change")
        every = steps
        if not e:
            got = spec["from"]["value"] + sum(x["change"] for x in steps)
            if abs(got - spec["to"]["value"]) > 1e-6: e.append(f"the steps lead from {show(spec['from']['value'])} to {show(round(got, 6))}, and `to` says {show(spec['to']['value'])} → correct the one that is wrong")
            for x in steps:
                if x["change"] == 0: e.append(f"“{x['label']}” changes nothing → leave it out, or say so in the text")
    if not e and decimals([x[k] for x in every + [spec.get("from") or {}, spec.get("to") or {}] for k in ("value", "change") if x.get(k) is not None]) > 2: e.append("figures with more than 2 decimals → round them first, so that the steps on the page add up")
    if not e and sum(bool(x.get("highlight")) for x in every) > 1: e.append("more than one highlighted step → keep `highlight: true` on the one that matters")
    return e


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    if fmt == "s169" and slot != "full": raise Refused("a stair beside other content on a slide → give it a `figure` page of its own")
    first = Pen(brand, fmt, slot, room, lang); why = None
    for form in (across, down):
        for z in dict.fromkeys([first.z] if first.slide else [first.z, first.zs]):
            for air in (1.0, 1.25, 1.6, 2.0):
                p = Pen(brand, fmt, slot, room, lang); p.z = z
                try: return form(treads(spec, p), p, air)
                except Refused as x: why = why or x
    raise why


def treads(spec, p):
    """[(label, level, what is printed, is an end, accent)]"""
    unit = spec.get("unit", ""); over = spec.get("levels")
    p.digits = decimals([v for x in (over or spec["steps"] + [spec["from"], spec["to"]]) for v in [x.get("value", x.get("change"))]])
    val = lambda v: p.exact(v) + (unit if unit in ("%", "×", "x") else "")
    if over:
        hot = next((n for n, x in enumerate(over) if x.get("highlight")), len(over) - 1)
        return [(str(x["label"]), x["value"], val(x["value"]), n == hot, n == hot) for n, x in enumerate(over)]
    out = [(str(spec["from"]["label"]), spec["from"]["value"], val(spec["from"]["value"]), True, False)]; at = spec["from"]["value"]; any_ = any(x.get("highlight") for x in spec["steps"])
    for x in spec["steps"]: at += x["change"]; out.append((str(x["label"]), at, ("+" if x["change"] > 0 else "") + (p.w["pts"].format(p.exact(x["change"])) if unit == "%" else val(x["change"])), False, bool(x.get("highlight"))))
    return out + [(str(spec["to"]["label"]), at, val(spec["to"]["value"]), True, not any_)]


def across(ts, p, air):
    z = p.z; n = len(ts); tw = p.W / n; pad = 0.5 * z; lead = 1.2 * z; w = 1.2 if p.slide else 0.7
    big = p.sizes["lead"]
    says = []
    for k, (label, _, said, end, hot) in enumerate(ts):
        for gap in ((1.0, 0.7) if k < n - 1 and ts[k + 1][1] == ts[k][1] else (0.4,)):   # beside a step on its own level a label stands well apart, or a little less when it must
            room = tw - (0 if k == 0 else pad) - gap * z; ls = charts.wrap(label, room, z, p.mb if end or hot else p.m)
            fits = len(ls) <= 3 and all(p.width(l, strong=end or hot) <= room for l in ls) and p.width(said, big if end else z, hot and not end) <= room
            if fits: break
        if not fits: raise Refused(f"“{label}” is wider than its step on {p.fmt} → shorten it, or group two steps")
        says.append(ls)
    lo, hi = min(t[1] for t in ts), max(t[1] for t in ts)
    under = lambda k: (0.6 + CAP + 1.2 * (len(says[k]) - 1) + FOOT) * z   # a label's depth under its tread
    lift = lambda k: 0.32 * big + 2 * w if ts[k][3] else 0.45 * z   # a figure over its tread
    over = lambda k: lift(k) + CAP * (big if ts[k][3] else z)
    tall = min((0.3 if p.slide else 0.24) * p.W * air, p.room - 2 * z - max(over(k) for k in range(n)) - max(under(k) for k in range(n)))
    if tall < 3 * z: raise Refused(f"the stair has no height on {p.fmt} → leave out the source line if there is one, or shorten the labels")
    rise = lambda v: (hi - v) / (hi - lo) * tall; top = max(over(k) - rise(ts[k][1]) for k in range(n)) + 0.3 + 0.06 * big; Y = lambda k: top + rise(ts[k][1])
    for k, (label, _, said, end, hot) in enumerate(ts):
        x, y = k * tw, Y(k); c = p.accent if hot else p.fg; wide = 2.6 * w if end else w; tx = x if k == 0 or ts[k - 1][1] == ts[k][1] else x + pad
        if k: a, b = sorted((Y(k - 1), y)); p.line(x, a - w / 2, x, b + w / 2, w)
        p.line(x, y, x + tw, y, 2.6 * w if hot else wide, c)
        p.text(tx, y - lift(k), said, p.accent_text if hot else p.fg, strong=hot and not end, size=big if end else z)
        for j, l in enumerate(says[k]): p.text(tx, y + (0.6 + CAP) * z + j * lead, l, p.fg if end or hot else p.muted, strong=end or hot)
    return p.svg(max(Y(k) + under(k) for k in range(n)))


def down(ts, p, air):
    """the stair turned: one row a step, its level across"""
    z = p.z; n = len(ts); w = 1.2 if p.slide else 0.7; most = p.W * 0.42; lead = 1.2 * z
    says = [charts.wrap(t[0], most, z, p.mb if t[3] or t[4] else p.m) for t in ts]; x0 = max(p.width(l, strong=t[3] or t[4]) for t, ls in zip(ts, says) for l in ls) + 1.6 * z
    if x0 > most + 1.7 * z or max(map(len, says)) > 2: raise Refused(f"the labels leave the steps no room on {p.fmt} → shorten the longest")
    fig = max(p.width(t[2], strong=True) for t in ts); right = p.W - fig - 0.6 * z
    if right - x0 < 6 * z: raise Refused(f"the labels leave the steps no room on {p.fmt} → shorten the longest")
    step = ((2.1 if p.slide else 2.6) + 1.2 * (max(map(len, says)) - 1)) * z * air; lo, hi = min(t[1] for t in ts), max(t[1] for t in ts); X = lambda k: x0 + (ts[k][1] - lo) / (hi - lo) * (right - x0)
    if n * step > p.room: raise Refused(f"{n} steps are too tight on {p.fmt} → group the smallest")
    top = p.head(*says[0]) - 0.36 * z + (len(says[0]) - 1) * lead / 2; edge = 0.36 * z   # from the first capital's top to the last one's foot
    for k, (_, _, said, end, hot) in enumerate(ts):
        y = top + k * step; a = y - (step / 2 if k else edge); b = y + (step / 2 if k < n - 1 else edge); c = p.accent if hot else p.fg; wide = 2.6 * w if end or hot else w
        if k: q, r = sorted((X(k - 1), X(k))); p.line(q - w / 2, a, r + w / 2, a, w)
        p.line(X(k), a, X(k), b, wide, c)
        for j, l in enumerate(says[k]): p.text(0, y + 0.36 * z + (j - (len(says[k]) - 1) / 2) * lead, l, p.fg if end or hot else p.muted, strong=end or hot)
        p.text(X(k) + 0.55 * z, y + 0.36 * z, said, p.accent_text if hot else p.fg, strong=end or hot)
    return p.svg(top + (n - 1) * step + (0.36 + FOOT) * z + (len(says[-1]) - 1) * lead / 2)
