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

    diagram: stair                # each report at its true distance; one that never came breaks the line
    unseen: no report             # optional: the words of that break
    levels:
      - { label: Mon 06:40, at: 2026-11-23 06:40, value: 1 }
      - { label: Tue 05:30, at: 2026-11-24 05:30, value: null }
      - { label: Tue 13:00, at: 2026-11-24 13:00, value: 5 }

The tread is the level, the riser the change; nothing is stacked. The end carries the accent, unless a step has
`highlight: true`. Where the steps have no width for their words the stair turns: one row a step, the level across.
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from datetime import date, datetime
import charts
from pen import CAP, FOOT, Pen, Refused, blanks, decimals, number, show

KINDS = ("stair",)


def when(x):
    """the moment of a report, or None when `at` is not one"""
    v = x.get("at")
    if isinstance(v, datetime): return v.replace(tzinfo=None)
    if isinstance(v, date): return datetime(v.year, v.month, v.day)
    try: return datetime.fromisoformat(str(v)).replace(tzinfo=None)
    except ValueError: return None


def validate(spec):
    e = []; over = spec.get("levels")
    def named(at, x, key):
        if not isinstance(x, dict) or not str(x.get("label") or "").strip(): e.append(f"{at} needs a label → write `{{ label: Today, {key}: 10 }}`"); return
        if over is not None and "value" in x and x["value"] is None:
            if x.get("highlight"): e.append(f"{at} ({x['label']}): the accent stands on a report that never came → put `highlight: true` on a level")
            return
        if not number(x.get(key)): e.append(f"{at} ({x['label']}): `{key}` is not a number → write `{key}: {10 if key == 'value' else -3}`")
    if over is not None:
        if spec.get("steps") or spec.get("from") or spec.get("to"): return ["a stair with `levels` and with steps → keep one: `levels` for a level over time, `from`, `steps` and `to` for what changes it"]
        if not isinstance(over, list) or not 3 <= len(over) <= 10: return [f"{len(over) if isinstance(over, list) else 'no'} levels, expected 3 to 10 → " + ("keep the dates where the level changes" if isinstance(over, list) and len(over) > 10 else "say it in a sentence")]
        for n, x in enumerate(over, 1): named(f"levels[{n}]", x, "value")
        if e: return e
        every, moves = over, [x["value"] for x in over if x["value"] is not None]; e += blanks(spec, [])
        if over[0]["value"] is None: e.append(f"levels[1] ({over[0]['label']}): a line cannot start on a report that never came → start at the first level that is known")
        if spec.get("unseen") is not None and len(moves) == len(over): e.append("`unseen` names a report that never came, and every date has its level → write `value: null` at that date, or leave it out")
        timed = [x for x in over if x.get("at") is not None]
        if timed and len(timed) < len(over): e.append(f"{len(over) - len(timed)} of {len(over)} dates have no `at` → give each one its day and hour, `at: 2026-11-21 07:30`, or none")
        elif timed:
            T = [when(x) for x in over]
            for x, t in zip(over, T):
                if t is None: e.append(f"“{x['label']}”: `at: {x['at']}` is not a day or a day and an hour → write `at: 2026-11-21` or `at: 2026-11-21 07:30`")
            if not e: e += [f"“{b['label']}” does not come after “{a['label']}” → write the reports in the order of time" for a, b, s, t in zip(over, over[1:], T, T[1:]) if t <= s][:1]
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
    for form in ((clock, clock_down)[first.fmt == "pocket":] if any(x.get("at") is not None for x in spec.get("levels") or []) else (across, down)):
        for z in dict.fromkeys([first.z] if first.slide else [first.z, first.zs]):
            for air in (1.0, 1.25, 1.6, 2.0):
                p = Pen(brand, fmt, slot, room, lang); p.z = z
                try: return form(spec if form in (clock, clock_down) else treads(spec, p), p, air)
                except Refused as x: why = why or x
    raise why


def treads(spec, p):
    """[(label, level, what is printed, is an end, accent, nobody reported)]; a report that never came stands at the last level known"""
    unit = spec.get("unit", ""); over = spec.get("levels")
    p.digits = decimals([v for x in (over or spec["steps"] + [spec["from"], spec["to"]]) for v in [x.get("value", x.get("change"))] if v is not None])
    val = lambda v: p.exact(v) + (unit if unit in ("%", "×", "x") else "")
    if over:
        hot = next((n for n, x in enumerate(over) if x.get("highlight")), max(n for n, x in enumerate(over) if x["value"] is not None)); out = []
        for n, x in enumerate(over):
            gone = x["value"] is None
            out.append((str(x["label"]), out[-1][1] if gone else x["value"], str(spec.get("unseen") or p.w["unreported"]) if gone else val(x["value"]), n == hot, n == hot, gone))
        return out
    out = [(str(spec["from"]["label"]), spec["from"]["value"], val(spec["from"]["value"]), True, False, False)]; at = spec["from"]["value"]; any_ = any(x.get("highlight") for x in spec["steps"])
    for x in spec["steps"]: at += x["change"]; out.append((str(x["label"]), at, ("+" if x["change"] > 0 else "") + (p.w["pts"].format(p.exact(x["change"])) if unit == "%" else val(x["change"])), False, bool(x.get("highlight")), False))
    return out + [(str(spec["to"]["label"]), at, val(spec["to"]["value"]), True, not any_, False)]


def reports(spec, p):
    """[(label, level, what is printed, accent, share of the whole time, nobody reported)] of the reports that say something:
    the first, the last, each change and each that never came; and the shares of those that change nothing"""
    ts = treads(spec, p); T = [when(x) for x in spec["levels"]]; at = [(t - T[0]) / (T[-1] - T[0]) for t in T]; n = len(ts)
    told = [k for k, t in enumerate(ts) if k in (0, n - 1) or t[4] or t[5] or ts[k - 1][5] or t[1] != ts[k - 1][1]]
    return [(ts[k][0], ts[k][1], ts[k][2], ts[k][4], at[k], ts[k][5]) for k in told], [at[k] for k in range(n) if k not in told]


def near(p, a, b): return Refused(f"“{a}” and “{b}” are too close at their true distance on {p.fmt} → leave out the one that matters less, shorten the labels, or leave out every `at`, and the steps are equal")


def clock(spec, p, air):
    """a level over time, each report at its true distance: the dates on one line under it, a tick for a report that changes nothing"""
    z = p.z; big = p.sizes["lead"]; w = 1.2 if p.slide else 0.7; thin = 1.0 if p.slide else 0.6; rs, ticks = reports(spec, p); n = len(rs); why = None
    word = lambda t, s=False: max(p.width(x, strong=s) for x in t.split())
    for whole in (True, False):   # every date on one line, else every date on as many as the closest two ask
        tail = max((p.width if whole else word)(rs[-1][0], strong=True) if whole else word(rs[-1][0], True), p.dotted + p.width(rs[-1][2]) if rs[-1][5] else p.width(rs[-1][2], big) + 0.5 * z) + 0.3 * z
        X = [r[4] * (p.W - tail) for r in rs]; free = [b - a - 0.6 * z for a, b in zip(X, X[1:])] + [tail]; says = []
        for k, (label, _, said, hot, _, gone) in enumerate(rs):
            ls = [label] if whole else charts.wrap(label, word(label, hot) + 0.1, z, p.mb if hot else p.m)
            if len(ls) > 2: ls = charts.wrap(label, free[k], z, p.mb if hot else p.m)
            if len(ls) > 2 or any(p.width(l, strong=hot) > free[k] + 0.1 for l in ls) or not gone and p.width(said, big) > free[k] - 0.3 * z: why = near(p, *(rs[k][0], rs[k + 1][0]) if k < n - 1 else (rs[k - 1][0], rs[k][0])); break
            says.append(ls)
        else: break
    else: raise why
    lost = {}   # the words of a report that never came: beside its dot in the break, else under it
    for k, r in enumerate(rs):
        if r[5]:
            ls = [r[2]] if p.dotted + p.width(r[2]) <= free[k] + 0.1 else charts.wrap(r[2], free[k], z, p.m); lost[k] = ls
            if any(p.width(l) > free[k] + 0.1 for l in ls): raise near(p, r[0], rs[min(k + 1, n - 1)][0])
    beside = lambda k: p.dotted + p.width(rs[k][2]) <= free[k] + 0.1
    lo, hi = min(r[1] for r in rs), max(r[1] for r in rs); deep = max([1.5 * z] + [(2.3 + 1.2 * (len(ls) - 1)) * z for k, ls in lost.items() if not beside(k)]); foot = (1.45 + 1.2 * (max(map(len, says)) - 1) + FOOT) * z
    lift = 0.32 * big + 2 * w; top = CAP * big + lift + 0.3 + 0.06 * big; tall = min((0.3 if p.slide else 0.22) * p.W * air, p.room - top - deep - foot)
    if tall < 3 * z: raise Refused(f"the levels have no height on {p.fmt} → leave out the line under it if there is one, or shorten the labels")
    Y = lambda v: top + (hi - v) / (hi - lo) * tall; base = Y(lo) + deep
    p.line(0, base, p.W, base, thin, p.muted)
    for t in ticks: x = t * (p.W - tail); p.line(x, base, x, base + 0.22 * z, thin, p.muted)
    for k, (label, v, said, hot, _, gone) in enumerate(rs):
        x, y = X[k], Y(v); fall = k and not rs[k - 1][5] and rs[k - 1][1] != v
        p.line(x + thin / 2 * (k == 0), base, x + thin / 2 * (k == 0), base + 0.45 * z, thin, p.muted)
        for j, l in enumerate(says[k]): p.text(x, base + (1.45 + 1.2 * j) * z, l, p.fg if hot else p.muted, strong=hot)
        if gone:
            p.ring(x, y, 0.22 * z, w=1.6 if p.slide else 0.9)
            if beside(k): p.text(x + p.dotted, y + 0.36 * z, said)
            else:
                for j, l in enumerate(lost[k]): p.text(x, y + (1.4 + 1.2 * j) * z, l)
            continue
        if fall: a, b = sorted((Y(rs[k - 1][1]), y)); p.line(x, a - w / 2, x, b + w / 2, w)
        p.line(x, y, X[k + 1] if k < n - 1 else p.W, y, 2.6 * w if hot else w, p.accent if hot else p.fg)
        p.text(x + 0.5 * z * bool(fall), y - lift, said, p.accent_text if hot else p.fg, size=big)
    return p.svg(base + foot)


def clock_down(spec, p, air):
    """the same turned, for a phone: time runs down the page, the level across"""
    z = p.z; w = 1.2 if p.slide else 0.7; thin = 1.0 if p.slide else 0.6; rs, ticks = reports(spec, p); n = len(rs)
    names = max(p.width(r[0], strong=r[3]) for r in rs); axis = names + 0.6 * z; x0 = axis + 1.6 * z
    after = max(p.dotted + p.width(r[2]) if r[5] else 0.5 * z + p.width(r[2], strong=True) for r in rs); right = p.W - after
    if names > 0.42 * p.W or right - x0 < 4 * z: raise Refused(p.longest([(r[0], r[3]) for r in rs], 0.42 * p.W))
    top = p.head(rs[0][0]) - 0.36 * z; end = 1.5 * z; least, pair = min((b[4] - a[4], (a[0], b[0])) for a, b in zip(rs, rs[1:])); held = p.room - top - end - FOOT * z
    if least * held < 1.5 * z: raise near(p, *pair)
    tall = min(held, max(1.5 * z / least, (1.05 if p.fmt == "pocket" else 0.4) * p.W * air)); lo, hi = min(r[1] for r in rs), max(r[1] for r in rs)
    Y = lambda r: top + r[4] * tall; X = lambda v: x0 + (v - lo) / (hi - lo) * (right - x0)
    p.line(axis, top, axis, top + tall + end, thin, p.muted)
    for t in ticks: p.line(axis, top + t * tall, axis + 0.22 * z, top + t * tall, thin, p.muted)
    for k, r in enumerate(rs):
        label, v, said, hot, _, gone = r; y, x = Y(r), X(v)
        p.text(0, y + 0.36 * z, label, p.fg if hot else p.muted, strong=hot); p.line(axis, y, axis + 0.45 * z, y, thin, p.muted)
        if gone: p.ring(x, y, 0.22 * z, w=1.6 if p.slide else 0.9); p.text(x + p.dotted, y + 0.36 * z, said); continue
        if k and not rs[k - 1][5] and rs[k - 1][1] != v: a, b = sorted((X(rs[k - 1][1]), x)); p.line(a - w / 2, y, b + w / 2, y, w)
        p.line(x, y, x, Y(rs[k + 1]) if k < n - 1 else y + end, 2.6 * w if hot else w, p.accent if hot else p.fg)
        p.text(x + 0.5 * z, y + 1.15 * z, said, p.accent_text if hot else p.fg, strong=True)
    return p.svg(top + tall + end + FOOT * z)


def across(ts, p, air):
    z = p.z; n = len(ts); tw = p.W / n; pad = 0.5 * z; lead = 1.2 * z; w = 1.2 if p.slide else 0.7
    big = p.sizes["lead"]
    says = []
    for k, (label, _, said, end, hot, gone) in enumerate(ts):
        for gap in ((1.0, 0.7) if k < n - 1 and ts[k + 1][1] == ts[k][1] else (0.4,)):   # beside a step on its own level a label stands well apart, or a little less when it must
            room = tw - (0 if k == 0 else pad) - gap * z; ls = charts.wrap(label, room, z, p.mb if end or hot else p.m)
            fits = len(ls) <= 3 and all(p.width(l, strong=end or hot) <= room for l in ls) and p.width(said, big if end else z, hot and not end) <= room
            if fits: break
        if not fits: raise Refused(f"“{label}” is too long for its step on {p.fmt} → shorten it to about {p.letters(label, 2.6 * room)} letters, its longest word to {p.letters(label, room)}, or group two steps")
        says.append(ls)
    lo, hi = min(t[1] for t in ts), max(t[1] for t in ts)
    under = lambda k: (0.6 + CAP + 1.2 * (len(says[k]) - 1) + FOOT) * z   # a label's depth under its tread
    lift = lambda k: 0.32 * big + 2 * w if ts[k][3] else 0.45 * z   # a figure over its tread
    over = lambda k: lift(k) + CAP * (big if ts[k][3] else z)
    tall = min((0.3 if p.slide else 0.24) * p.W * air, p.room - 2 * z - max(over(k) for k in range(n)) - max(under(k) for k in range(n)))
    if tall < 3 * z: raise Refused(f"the stair has no height on {p.fmt} → leave out the line under it if there is one, or shorten the labels")
    rise = lambda v: (hi - v) / (hi - lo) * tall; top = max(over(k) - rise(ts[k][1]) for k in range(n)) + 0.3 + 0.06 * big; Y = lambda k: top + rise(ts[k][1])
    for k, (label, _, said, end, hot, gone) in enumerate(ts):
        x, y = k * tw, Y(k); c = p.accent if hot else p.fg; wide = 2.6 * w if end else w; tx = x if k == 0 or ts[k - 1][1] == ts[k][1] else x + pad
        if gone: p.ring(x, y, 0.22 * z, w=1.6 if p.slide else 0.9); tx = x if k == 0 else x + pad
        else:
            if k and not ts[k - 1][5]: a, b = sorted((Y(k - 1), y)); p.line(x, a - w / 2, x, b + w / 2, w)
            p.line(x, y, x + tw, y, 2.6 * w if hot else wide, c)
        p.text(tx, y - lift(k), said, p.accent_text if hot else p.fg, strong=hot and not end, size=big if end else z)
        for j, l in enumerate(says[k]): p.text(tx, y + (0.6 + CAP) * z + j * lead, l, p.fg if end or hot else p.muted, strong=end or hot)
    return p.svg(max(Y(k) + under(k) for k in range(n)))


def down(ts, p, air):
    """the stair turned: one row a step, its level across"""
    z = p.z; n = len(ts); w = 1.2 if p.slide else 0.7; most = p.W * 0.42; lead = 1.2 * z
    says = [charts.wrap(t[0], most, z, p.mb if t[3] or t[4] else p.m) for t in ts]; x0 = max(p.width(l, strong=t[3] or t[4]) for t, ls in zip(ts, says) for l in ls) + 1.6 * z
    if x0 > most + 1.7 * z or max(map(len, says)) > 2: raise Refused(p.longest([(t[0], t[3] or t[4]) for t in ts], most, lines=1.8))
    fig = max(p.width(t[2], strong=True) for t in ts); right = p.W - fig - 0.6 * z
    if right - x0 < 6 * z: raise Refused(p.longest([(t[0], t[3] or t[4]) for t in ts], most, lines=1.8))
    step = ((2.1 if p.slide else 2.6) + 1.2 * (max(map(len, says)) - 1)) * z * air; lo, hi = min(t[1] for t in ts), max(t[1] for t in ts); X = lambda k: x0 + (ts[k][1] - lo) / (hi - lo) * (right - x0)
    if n * step > p.room: raise Refused(f"{n} steps are too tight on {p.fmt} → group the smallest")
    top = p.head(*says[0]) - 0.36 * z + (len(says[0]) - 1) * lead / 2; edge = 0.36 * z   # from the first capital's top to the last one's foot
    for k, (_, _, said, end, hot, gone) in enumerate(ts):
        y = top + k * step; a = y - (step / 2 if k else edge); b = y + (step / 2 if k < n - 1 else edge); c = p.accent if hot else p.fg; wide = 2.6 * w if end or hot else w
        if gone: p.line(X(k), a, X(k), y, w); p.ring(X(k), y, 0.22 * z, w=1.6 if p.slide else 0.9)   # beside its words
        else:
            if k and not ts[k - 1][5]: q, r = sorted((X(k - 1), X(k))); p.line(q - w / 2, a, r + w / 2, a, w)
            p.line(X(k), a, X(k), b, wide, c)
        for j, l in enumerate(says[k]): p.text(0, y + 0.36 * z + (j - (len(says[k]) - 1) / 2) * lead, l, p.fg if end or hot else p.muted, strong=end or hot)
        p.text(X(k) + 0.55 * z, y + 0.36 * z, said, p.accent_text if hot else p.fg, strong=end or hot)
    return p.svg(top + (n - 1) * step + (0.36 + FOOT) * z + (len(says[-1]) - 1) * lead / 2)
