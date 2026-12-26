"""Bluewaves — Griffe Studio · what grows and what fades: themes over periods, as SVG.

    diagram: strata
    periods: [2023, 2024, 2025, 2026]                  # 3 to 8
    levels: [faint, present, strong, dominant]         # the four strengths in words, from the weakest
    themes:                                            # 2 to 10, 6 on a slide; one strength from 1 to 4 a period
      - { label: Supply, strength: [1, 2, 3, 4] }
      - { label: Trade rules, strength: [null, null, 1, 4], highlight: true }   # “not yet seen” is written

The strength is the weight of the stroke, and the word at its end says where it stands now.
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import charts
from pen import CAP, FOOT, Pen, Refused

KINDS = ("strata",)
WEIGHT = {1: 0.09, 2: 0.25, 3: 0.5, 4: 0.82}   # ems


def validate(spec):
    e = []; ps, ls, ts = spec.get("periods"), spec.get("levels"), spec.get("themes")
    if not isinstance(ps, list) or not 3 <= len(ps) <= 8: return ["`periods` needs 3 to 8 → write `periods: [2023, 2024, 2025, 2026]`"]
    if not isinstance(ls, list) or len(ls) != 4 or len({str(x) for x in ls}) != 4: return ["`levels` needs four different words, from the weakest → write `levels: [faint, present, strong, dominant]`"]
    if any(count(x) > 2 for x in ps + ls): e.append("a period or a level has more than 2 words → shorten it")
    if not isinstance(ts, list) or not 2 <= len(ts) <= 10: return e + [f"{len(ts) if isinstance(ts, list) else 'no'} themes, expected 2 to 10 → " + ("keep the ones that grew, faded or arrived" if isinstance(ts, list) and len(ts) > 10 else "write `- { label: Supply, strength: [1, 2, 3, 4] }`, one a line")]
    for n, t in enumerate(ts, 1):
        if not isinstance(t, dict) or not t.get("label"): e.append(f"themes[{n}] needs a label → write `- {{ label: Supply, strength: [1, 2, 3, 4] }}`"); continue
        s = t.get("strength")
        if not isinstance(s, list) or len(s) != len(ps): e.append(f"themes[{n}] ({t['label']}): {len(s) if isinstance(s, list) else 'no'} strengths for {len(ps)} periods → give one a period, and `null` where it is not seen"); continue
        bad = next((x for x in s if x is not None and (isinstance(x, bool) or x not in (1, 2, 3, 4))), None)
        if bad is not None: e.append(f"themes[{n}] ({t['label']}): `{bad}` → give a strength from 1, {ls[0]}, to 4, {ls[3]}, or `null` where it is not seen"); continue
        seen = [k for k, x in enumerate(s) if x is not None]
        if len(seen) < 2: e.append(f"themes[{n}] ({t['label']}) is seen in {len(seen)} period{'s' * (len(seen) != 1)} → a stroke needs two; say this one in the text")
        elif None in s[seen[0]:seen[-1] + 1]: e.append(f"themes[{n}] ({t['label']}) disappears between two periods → write 1 where it was {ls[0]}; `null` stands before a theme is seen, or after")
    if sum(isinstance(t, dict) and bool(t.get("highlight")) for t in ts) > 1: e.append("more than one highlighted theme → keep `highlight: true` on the one that matters")
    return e


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    if fmt == "s169":
        if slot != "full": raise Refused("strata beside other content on a slide → give them a `figure` page of their own")
        if len(spec["themes"]) > 6: raise Refused(f"{len(spec['themes'])} themes on a slide → keep the 6 that matter; the rest belongs in a report")
    first = Pen(brand, fmt, slot, room, lang); why = None
    for z in dict.fromkeys([first.z] if first.slide else [first.z, first.zs]):
        for air in (1.0, 1.25, 1.6, 0.8):
            p = Pen(brand, fmt, slot, room, lang); p.z = z
            try: return draw(spec, p, air)
            except Refused as x: why = why or x
    raise why


def draw(spec, p, air):
    z = p.z; ps = [str(x) for x in spec["periods"]]; ls = [str(x) for x in spec["levels"]]; ts = spec["themes"]; n = len(ps); lead = 1.2 * z; w = 1.0 if p.slide else 0.6
    end = max(p.width(x, strong=True) for x in ls) + 0.7 * z; most = p.W * (0.34 if p.fmt == "pocket" else 0.3); hot = lambda t: bool(t.get("highlight"))
    said = [charts.wrap(str(t["label"]), most, z, p.mb if hot(t) else p.m) for t in ts]
    if max(map(len, said)) > 3: raise Refused(p.longest([(t["label"], hot(t)) for t in ts], most, lines=2.6))
    # years stand at their true distance; other periods are steps of one length
    true = all(isinstance(x, int) and not isinstance(x, bool) for x in spec["periods"]) and all(a < b for a, b in zip(spec["periods"], spec["periods"][1:]))
    share = [(x - spec["periods"][0]) / (spec["periods"][-1] - spec["periods"][0]) for x in spec["periods"]] if true else [k / (n - 1) for k in range(n)]
    def place(notes):
        x0 = p.column(max(p.width(l, strong=hot(t) and l not in q) for t, s, q in zip(ts, said, notes) for l in s + q) + (0.3 * z if p.fmt == "pocket" else 0), 2 if p.slide else 1)
        right = p.W - end
        if p.slide: right = int((right + 0.7 * z) / p.pitch) * p.pitch - 0.7 * z   # the words at the end stand on a column
        return x0, right, lambda k: x0 + share[k] * (right - x0)
    notes = [[] for _ in ts]; before = [None] * len(ts); after = [None] * len(ts); x0, right, X = place(notes)
    late = lambda t: next(j for j, x in enumerate(t["strength"]) if x is not None)
    fits = all(p.width(p.w["unseen"]) + 0.5 * z <= X(late(t)) - x0 for t in ts if late(t)); ends = [max(j for j, x in enumerate(t["strength"]) if x is not None) for t in ts]; stay = all(X(j) + 0.5 * z + p.width(p.w["gone"]) <= p.W for j in ends if j < n - 1)   # said one way in the whole drawing
    for k, t in enumerate(ts):   # not yet seen, no longer seen: on the row itself, else under the name with its date
        seen = [j for j, x in enumerate(t["strength"]) if x is not None]
        if seen[0] and fits: before[k] = p.w["unseen"]
        elif seen[0]: notes[k].append(p.w["seenfrom"].format(ps[seen[0]]))
        if seen[-1] < n - 1: after[k] = p.w["gone"] if stay else None
        if seen[-1] < n - 1 and not after[k]: notes[k].append(p.w["seenlast"].format(ps[seen[-1]]))
    x0, right, X = place(notes)
    for k, j in enumerate(ends):   # the notes may push the rows aside: what no longer holds at its row's end goes under the name too
        if after[k] and X(j) + 0.5 * z + p.width(after[k]) > p.W: after[k] = None; notes[k].append(p.w["seenlast"].format(ps[j])); x0, right, X = place(notes)
    if right - x0 < 9 * z or x0 > p.W * 0.5: raise Refused(p.longest([(t["label"], hot(t)) for t in ts], most, lines=1.8) + ", or shorten the words of `levels`")
    head = p.head(*ps); axis = head + 0.55 * z; step = max(2.6 * z * air, max((len(s) + len(q) - 1) * 1.2 for s, q in zip(said, notes)) * z + 1.7 * z); top = axis + 0.55 * z + step * 0.62
    low = top + (len(ts) - 1) * step + max(0.41, 0.36 + (len(said[-1]) + len(notes[-1]) - 1) * 0.6 + FOOT) * z
    if low > p.room and max(map(len, said)) > 1: raise Refused(p.longest([(t["label"], hot(t)) for t in ts], most))   # names on one line first: fewer themes only when that is not enough
    if low > p.room: raise Refused(f"{len(ts)} themes are too tight on {p.fmt} → keep {max(2, int(len(ts) * p.room / low))}, or leave out the line under it if there is one")
    p.line(x0, axis, right, axis, w); taken = []
    for k in [0, n - 1] + list(range(1, n - 1)):   # every tick, and the names that fit: the first and the last always
        wd = p.width(ps[k]); x = x0 if k == 0 else right - wd if k == n - 1 else X(k) - wd / 2; p.line(X(k), axis, X(k), axis + 0.3 * z, w)
        if all(x + wd + 0.6 * z <= a or x - 0.6 * z >= b for a, b in taken): p.text(x, head, ps[k], p.muted); taken.append((x, x + wd))
    for k, t in enumerate(ts):
        y = top + k * step; s = t["strength"]; seen = [j for j, x in enumerate(s) if x is not None]; h = hot(t); rows = [(l, h, None) for l in said[k]] + [(l, False, p.muted) for l in notes[k]]
        for j, (l, strong, c) in enumerate(rows): p.text(0, y + 0.36 * z + (j - (len(rows) - 1) / 2) * lead, l, c, strong=strong)
        up = [(X(j), y - WEIGHT[s[j]] * z / 2) for j in seen]; dn = [(X(j), y + WEIGHT[s[j]] * z / 2) for j in reversed(seen)]
        run = lambda pts: "".join(f" C{(a[0] + b[0]) / 2:.2f},{a[1]:.2f} {(a[0] + b[0]) / 2:.2f},{b[1]:.2f} {b[0]:.2f},{b[1]:.2f}" for a, b in zip(pts, pts[1:]))
        p.out.append(f'<path d="M{up[0][0]:.2f},{up[0][1]:.2f}{run(up)} L{dn[0][0]:.2f},{dn[0][1]:.2f}{run(dn)} Z" fill="{p.accent if h else p.fg}"/>')
        if before[k]: p.text(X(seen[0]) - 0.5 * z, y + 0.36 * z, before[k], p.muted, "end")
        if after[k]: p.text(X(seen[-1]) + 0.5 * z, y + 0.36 * z, after[k], p.muted)
        elif seen[-1] == n - 1: p.text(right + 0.7 * z, y + 0.36 * z, ls[s[-1] - 1], p.accent_text if h else p.muted, strong=h)
    return p.svg(low)
