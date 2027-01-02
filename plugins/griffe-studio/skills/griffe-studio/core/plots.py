"""Bluewaves — Griffe Studio · a chart read against a limit or a plan, or with its running total, as SVG.

A chart (core/charts.py) that says `limit`, `plan` or `running` is drawn here. The limit is one thin rule that says its own words
where it stands; a plan is a short tick on its bar, or a thin grey line. No legend, and a unit in words is said once.

    type: bar                                       # or column
    unit: days
    limit: { value: 10, label: We accept }          # printed “We accept 10 days”
    items:
      - { label: Harbour, value: 14, highlight: true }

    type: bar                                       # actual and plan: a tick on each bar, both figures in columns
    items:
      - { label: Audits, value: 12, plan: 9, highlight: true }

    type: bar                                       # each bar and the total so far, checked to add up
    items:
      - { label: Harbour, value: 14, running: 14 }
      - { label: Depot, value: 11, running: 25 }

    type: line
    limit: { value: 55, label: We stop at }         # optional, with or without a plan
    items:                                          # a plan for every point, or for none
      - { label: January, value: 30, plan: 30 }

    type: line                                      # what is expected after what happened: a broken line, its value and its assumption
    assumes: at this pace
    items:
      - { label: Q3 2026, value: 2.9, plan: 4.3 }   # 2 or more that happened, then what is expected; Griffe never extends a line itself
      - { label: Q1 2027, expected: 2.3, plan: 4.9 }

    type: line                                      # a limit that holds at one point of a scale of figures
    unit: "%"
    x: { label: Loss in a year, unit: million }
    limit: { at: 25, value: 5, label: we accept }   # printed “25 million, we accept 5%”, with what each line reads there
    names: { value: with the plan, plan: today }
    items:                                          # each point at its true distance, one of them at the limit
      - { at: 10, value: 12, plan: 22 }

`names: { value: Spent, plan: Budget }` renames the two figures (`running` too).
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import charts
from pen import CAP, FOOT, Pen, Refused, decimals, number


def takes(spec):
    """whether a chart is read against something"""
    items = spec.get("items") if isinstance(spec.get("items"), list) else []
    return "diagram" not in spec and (spec.get("limit") is not None or any(isinstance(i, dict) and any(i.get(k) is not None for k in ("plan", "running", "expected", "at")) for i in items))


def curved(spec): return any(isinstance(i, dict) and i.get("at") is not None for i in spec["items"]) or isinstance(spec.get("limit"), dict) and spec["limit"].get("at") is not None


def validate(spec):
    if isinstance(spec.get("items"), list) and curved(spec): return curve_check(spec)
    items = spec.get("items") or []; ahead = [isinstance(i, dict) and i.get("expected") is not None for i in items]
    if any(ahead):
        k = ahead.index(True); e = []
        if spec.get("type") != "line": e.append("`expected` on bars → use `type: line`, where a broken line shows what has not happened")
        for n, i in enumerate(items, 1):
            if ahead[n - 1] and i.get("value") is not None: e.append(f"items[{n}] ({i.get('label')}) has a value and an expected one → keep `value` if it happened, `expected` if not")
            elif ahead[n - 1] and not number(i["expected"]): e.append(f"items[{n}] ({i.get('label')}): `expected: {i['expected']}` is not a number → write it without its unit")
        if not all(ahead[k:]): e.append(f"items[{k + 1 + ahead[k:].index(False)}] happened after what is expected → put the expected values last")
        if k < 2: e.append("fewer than 2 values that happened → a line needs what happened before what is expected")
        if not str(spec.get("assumes") or "").strip() or count(spec["assumes"]) > 5: e.append("expected values rest on something → say it in 1 to 5 words: `assumes: at this pace`")
        if e: return e
        spec = dict(spec, items=[{**{q: v for q, v in i.items() if q != "expected"}, "value": i["expected"]} if a else i for i, a in zip(items, ahead)])
    elif spec.get("assumes") is not None: return ["`assumes` without an expected value → give the last items `expected` in place of `value`, or leave it out"]
    e = charts.validate(spec)
    if e: return e
    items, limit = spec["items"], spec.get("limit"); plans = [i.get("plan") is not None for i in items]
    if limit is not None and (not isinstance(limit, dict) or not number(limit.get("value")) or not str(limit.get("label") or "").strip()): return ["`limit` needs its value and its words → write `limit: { value: 10, label: We accept }`"]
    if limit and count(limit["label"]) > 4: e.append("`limit.label` has more than 4 words → shorten it; the value and its unit are printed after it")
    if any(plans) and not all(plans): e.append(f"items[{plans.index(False) + 1}] ({items[plans.index(False)]['label']}) has no plan, and others have one → give every item its `plan`, or none")
    for n, i in enumerate(items, 1):
        for k in ("value", "plan", "running"):
            if i.get(k) is not None and not number(i[k]): e.append(f"items[{n}] ({i['label']}): `{k}: {i[k]}` is not a number → write it without its unit")
    said = spec.get("names")
    if said is not None and (not isinstance(said, dict) or not set(said) <= {"value", "plan", "running"} or any(count(v) > 2 for v in said.values())): e.append("`names` renames `value`, `plan` and `running`, two words at most → write `names: { value: Spent, plan: Budget }`")
    if isinstance(said, dict) and spec.get("unit") and {x for v in said.values() for x in str(v).lower().split()} & set(str(spec["unit"]).lower().split()): e.append(f"`names` repeats the unit → write what the figure is, without “{spec['unit']}”: `names: {{ value: Spent, plan: Budget }}`")
    sums = [i.get("running") is not None for i in items]
    if any(sums) and not e:
        if spec["type"] == "line": e.append("a running total on a line → give the running total as the line's own values, or use bars")
        elif any(plans) or limit: e.append(f"a running total and a {'plan' if any(plans) else 'limit'} on the same bars → keep the one the page is about")
        elif not all(sums): e.append(f"items[{sums.index(False) + 1}] ({items[sums.index(False)]['label']}) has no running total, and others have one → give every item its `running`, or none")
        elif decimals([i["value"] for i in items]) > 2: e.append("values with more than 2 decimals → round them first, and write the running totals of the rounded values, so that the sums on the page add up")
        else:
            so = 0
            for n, i in enumerate(items, 1):
                so += i["value"]
                if abs(so - i["running"]) > 1e-6: e.append(f"items[{n}] ({i['label']}): the values so far add up to {so:g}, and `running` says {i['running']} → correct the one that is wrong"); break
    if e or spec["type"] == "line": return e
    if limit and any(plans): e.append("a limit and a plan on the same bars → keep the one the page is about, or show both on a line")
    if min([i[k] for i in items for k in ("value", "plan") if i.get(k) is not None] + ([limit["value"]] if limit else [])) < 0: e.append("a value below zero on bars read against a limit or a plan → use a line")
    elif not any(i["value"] for i in items): e.append("every value is zero → say it in a sentence")
    return e


def curve_check(spec):
    e = []; items, limit, x = spec["items"], spec.get("limit"), spec.get("x"); two = any(isinstance(i, dict) and i.get("plan") is not None for i in items)
    if spec.get("type") != "line": return ["points on a scale of figures (`at`) → use `type: line`"]
    if not 3 <= len(items) <= 24: e.append(f"{len(items)} points, expected 3 to 24 → " + ("keep the ones that shape the line" if len(items) > 24 else "add points, or state the figures in the text"))
    for n, i in enumerate(items, 1):
        if not isinstance(i, dict) or not all(number(i.get(k)) for k in ["at", "value"] + ["plan"] * two): return e + [f"items[{n}] needs {'`at`, `value` and `plan`' if two else '`at` and `value`'} as numbers → write `- {{ at: 10, value: 12{', plan: 22' if two else ''} }}`"]
    if any(b["at"] <= a["at"] for a, b in zip(items, items[1:])): e.append("the points are not in order → sort them by `at`, each one once")
    if not isinstance(x, dict) or not str(x.get("label") or "").strip() or count(x["label"]) > 5: e.append("the scale has no name → write `x: { label: Loss in a year, unit: million }`, 5 words at most")
    if not isinstance(limit, dict) or not number(limit.get("at")) or not number(limit.get("value")) or not str(limit.get("label") or "").strip(): return e + ["a line on a scale of figures is read at its limit → write `limit: { at: 25, value: 5, label: we accept }`"]
    if count(limit["label"]) > 4: e.append("`limit.label` has more than 4 words → shorten it; the point, the value and its unit are printed with it")
    if limit["at"] not in [i["at"] for i in items]: e.append(f"no point stands at the limit, {limit['at']:g} → give the values there: Griffe reads them and never works them out")
    elif limit["at"] in (items[0]["at"], items[-1]["at"]): e.append("the limit stands at the end of the scale → add a point beyond it, or use bars")
    said = spec.get("names") if isinstance(spec.get("names"), dict) else {}
    if any(not str(said.get(k) or "").strip() or count(said[k]) > 4 for k in ["value"] + ["plan"] * two): e.append("each line is named where it is read → write `names: { value: with the plan" + (", plan: today" if two else "") + " }`, 4 words at most each")
    if min(v for i in items for v in (i["value"], i.get("plan") or 0)) < 0 or limit["value"] < 0: e.append("a value below zero on a line read at its limit → use a line without `at`")
    if spec.get("series") is not None: e.append("`series` is not printed here → say it in `x.label`, or in the caption")
    if any(i.get(k) is not None for i in items for k in ("label", "expected", "running", "highlight")): e.append("a point on a scale takes `at`, `value` and `plan` alone → leave the others out")
    return e


def curve(spec, p):
    """one or two lines on a scale of figures, read at the point where a limit holds: a rule there, a tick at the limit, and what each line reads"""
    items, limit, z = spec["items"], spec["limit"], p.z; unit = spec.get("unit", ""); w = 1.0 if p.slide else 0.6; R = 0.28 * z; lead = 1.2 * z; gap = R + 0.45 * z; xu = spec["x"].get("unit") or ""
    here = next(i for i in items if i["at"] == limit["at"]); a, b = items[0]["at"], items[-1]["at"]; two = items[0].get("plan") is not None; hi = max(max(i["value"], i.get("plan") or 0) for i in items); hi = max(hi, limit["value"])
    foot = 2.0 * z + FOOT * z; top = 0.3 * z; tall = min(p.room - top - foot, p.W * (1 if p.slide else 0.55 if p.fmt != "pocket" else 1.15)); base = top + tall
    if tall < 9 * z: raise Refused(f"the lines have {tall / 2.835:.0f} mm on {p.fmt} → give the chart a page of its own, or leave out the line under it if there is one")
    X = lambda v: (v - a) / (b - a) * p.W; Y = lambda v: base - v / hi * tall; x = X(limit["at"]); runs = [[(X(i["at"]), Y(i[k])) for i in items] for k in ["value"] + ["plan"] * two]
    def high(run, q):
        (x1, y1), (x2, y2) = next(((s, t) for s, t in zip(run, run[1:]) if s[0] <= q <= t[0]), run[-2:]); return y1 + (y2 - y1) * (q - x1) / (x2 - x1)
    boxes = []
    def free(x1, x2, y1, y2):   # clear of the lines, of the words already set, and of the page's edges
        pad = 0.3 * z
        if x1 < 0 or x2 > p.W or y1 < 0 or y2 > base - 0.25 * z: return False
        if any(x1 < u2 + pad and x2 > u1 - pad and y1 < v2 + air and y2 > v1 - air for u1, u2, v1, v2, air in boxes): return False
        return all(max(ys) < y1 - pad or min(ys) > y2 + pad for run in runs for ys in [[high(run, min(max(x1 - pad + (x2 - x1 + 2 * pad) * k / 40, 0), p.W)) for k in range(41)]])
    put = []
    def place(ls, strong, c, spots, what):
        wd = max(p.width(l, strong=strong) for l in ls); deep = (len(ls) - 1) * lead
        for side, first in spots(deep):
            x1 = x + gap if side > 0 else x - gap - wd
            if free(x1, x1 + wd, first - CAP * z, first + deep):
                boxes.append((x1, x1 + wd, first - CAP * z, first + deep, 1.05 * z)); put.append((x + gap if side > 0 else x - gap, first, ls, c, strong, "start" if side > 0 else "end")); return first
        raise Refused(f"“{' '.join(ls)}” has no room beside the limit on {p.fmt} → shorten {what}, or leave out the highest points, so that the lines open by the limit; if neither helps, give the figures as a table")
    tick = Y(limit["value"]); boxes.append((x - 0.5 * z, x + 0.5 * z, tick, tick, 0.3 * z))
    for k, c, strong in [("value", p.accent_text, True)] + [("plan", p.fg, False)] * two:
        y = Y(here[k]); said = f"{p.value(here[k], unit)} {spec['names'][k]}", (p.value(here[k], unit), str(spec["names"][k])); at = lambda deep, y=y: [(s, y + 0.36 * z - deep / 2 + v * z) for k in range(21) for v in (-k / 10, k / 10) for s in (1, -1) if (y - deep / 2 + v * z <= tick) == (y <= tick)]   # the figure on its own side of the limit
        try: place([said[0]], strong, c, at, f"`names.{k}`")
        except Refused:
            if p.fmt != "pocket": raise
            try: place(list(said[1]), strong, c, at, f"`names.{k}`")   # a phone sets the name under its figure
            except Refused: place([said[0]], strong, c, at, f"`names.{k}`")
    up = min([tick] + [Y(here[k]) for k in ["value"] + ["plan"] * two])   # over all that is read on the rule, its own tick included
    head = place([f"{p.value(limit['at'], xu)},", f"{limit['label']} {p.value(limit['value'], unit)}"], True, p.fg, lambda deep: [(s, up - deep - v * z / 4) for v in range(5, 80) for s in (1, -1)], "`limit.label`")
    p.line(0, base, p.W, base, w, p.muted); p.line(x, base, x, head - CAP * z, w)
    if two: p.out.append('<polyline points="{}" fill="none" stroke="{}" stroke-width="{}" stroke-linejoin="round"/>'.format(" ".join(f"{u:.2f},{v:.2f}" for u, v in runs[1]), p.muted, 1.5 * w))
    p.out.append('<polyline points="{}" fill="none" stroke="{}" stroke-width="{}" stroke-linejoin="round"/>'.format(" ".join(f"{u:.2f},{v:.2f}" for u, v in runs[0]), p.fg, 2.5 * w))
    p.line(x - 0.5 * z, tick, x + 0.5 * z, tick, 2.5 * w)
    if two: p.dot(x, Y(here["plan"]), R)
    p.dot(x, Y(here["value"]), R, p.accent)
    for tx, ty, ls, c, strong, side in put:
        for j, l in enumerate(ls): p.text(tx, ty + j * lead, l, c, side, strong=strong)
    fy = base + foot - FOOT * z; l, r = f"{spec['x']['label']}: {p.value(a, '' if xu and not near(xu) else xu)}", p.value(b, xu)
    if p.width(l) + p.width(r) + z > p.W: raise Refused(f"the names under the scale touch on {p.fmt} → shorten `x.label`")
    p.text(0, fy, l, p.muted); p.text(p.W, fy, r, p.muted, "end")
    return p.svg(fy + FOOT * z)


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    if fmt == "s169" and slot != "full": raise Refused("a chart with a limit or a plan beside other content on a slide → give it a `figure` page of its own")
    p = Pen(brand, fmt, slot, room, lang)
    if curved(spec): return curve(spec, p)
    if spec["type"] == "line": return line(spec, p)
    if spec["type"] == "column" and spec.get("limit"):
        drawn = columns(spec, p)
        if drawn: return drawn
    return bars(spec, p)   # columns with a second figure are bars too: the two figures need columns of their own


def near(unit): return unit in ("%", "×", "x", "€", "$", "£")   # a sign stays with every figure; a word is said once


def names(p, items, most):
    """each item's label in lines, and the first column line all of them stand clear of"""
    said = [charts.wrap(str(i["label"]), most, p.z, p.mb if i.get("highlight") else p.m) for i in items]
    wide = max((p.width(l, strong=bool(i.get("highlight"))), l) for i, ls in zip(items, said) for l in ls)
    if wide[0] > most: raise Refused(f"“{wide[1]}” is too wide beside its bar on {p.fmt} → shorten the label to about {int(len(wide[1]) * most / wide[0])} characters a line")
    return said, p.column(wide[0], 2 if p.slide else 1)


def bars(spec, p):
    items, limit, z = spec["items"], spec.get("limit"), p.z; unit = spec.get("unit", ""); plan = items[0].get("plan") is not None; more = "plan" if plan else "running" if items[0].get("running") is not None else None
    if more == "running": p.digits = decimals([i["value"] for i in items])
    val = p.exact if more == "running" else p.value; said, x0 = names(p, items, p.W * 0.38); hot = lambda i: bool(i.get("highlight")); n = len(items)
    heads = {k: str((spec.get("names") or {}).get(k) or p.w[w]) for k, w in (("value", "actual"), (more or "plan", more or "plan"))}; tick = 0.55 * z if plan else 0
    if more == "running" and not (spec.get("names") or {}).get("value"): heads["value"] = unit[:1].upper() + unit[1:]; unit = ""   # the unit names the bars' own figures
    fig = max(p.width(val(i["value"]), strong=hot(i)) for i in items); most = max([i["value"] for i in items] + [i.get("plan") or 0 for i in items] + [limit["value"] if limit else 0])
    if more:   # two columns of figures at the right edge, each under its name; the plan's name carries the mark it has on the bars
        wide = {k: max(p.width(heads[k]) + (tick if k == more else 0), *(p.width(val(i[k]), strong=hot(i)) for i in items)) for k in heads}
        ends = {more: p.W, "value": p.W - wide[more] - 1.4 * z}; right = ends["value"] - wide["value"] - 1.4 * z
    else: right = p.W - fig - 0.5 * z
    aside = False
    if limit:   # near the limit a figure would cut the rule: then all of them stand in a column of their own
        x = x0 + limit["value"] * (right - x0) / most
        aside = any(x0 + i["value"] * (right - x0) / most <= x + 0.35 * z and x0 + i["value"] * (right - x0) / most + 0.45 * z + p.width(val(i["value"]), strong=hot(i)) + 0.35 * z > x for i in items) or any(0 < x0 + i["value"] * (right - x0) / most - x < 0.35 * z for i in items)
        if aside: right = p.W - fig - 1.2 * z
    if right - x0 < 5 * z: raise Refused(f"the labels and the figures leave the bars no room on {p.fmt} → shorten the labels, or the names of the figures")
    u = (right - x0) / most; lines = max(map(len, said)); lead = 1.2 * z; thick = 0.8 * z
    high = lambda ls: (len(ls) - 1) / 2 * lead   # what a label of several lines takes over its bar's middle, and under it
    top = (CAP + 1.2) * z + high(said[0]) if more else 0.9 * z + high(said[0])   # to the middle of the first bar
    foot = 2.3 * z + CAP * z + high(said[-1]) if limit else (0.45 if more == "running" else 0.65) * z + high(said[-1])   # from the middle of the last one to the limit's own words
    tight = max((lines - 1) * lead + 1.6 * z, 1.6 * z); step = min((p.room - top - foot - FOOT * z) / max(1, n - 1), (2.4 if p.slide else 2.7) * z + (lines - 1) * lead)
    if more:   # the names of the figures stand one row over the first
        row = min(step, (p.room - (CAP + 0.36) * z - foot - FOOT * z) / n)
        over = p.head(*heads.values(), unit[:1].upper()) - 0.36 * z
        if row >= 1.56 * z + high(said[0]): step = row; top = over + step
        elif 0.88 * step < top - over < step: top = over + 0.88 * step   # the names step like the rows, or clearly not
    if n > 1 and step < tight: raise Refused(f"{n} bars are too tight on {p.fmt} → keep {max(2, int((p.room - top - foot - FOOT * z) / tight) + 1)}, or shorten the labels that take two lines")
    Y = lambda k: top + k * step; end = Y(n - 1) + foot; w = 1.0 if p.slide else 0.6
    for k, (i, ls) in enumerate(zip(items, said)):
        y = Y(k); ink = p.accent_text if hot(i) else p.fg
        for j, l in enumerate(ls): p.text(0, y + 0.36 * z + (j - (len(ls) - 1) / 2) * lead, l, strong=hot(i))
        if i["value"]: p.rect(x0, y - thick / 2, max(i["value"] * u, (limit["value"] * u + 3 * w) if limit and i["value"] > limit["value"] else 0), thick,   # past the limit is seen, however little
               p.accent if hot(i) else p.muted)
        else: p.line(x0, y - thick / 2, x0, y + thick / 2, w, p.muted)
        if plan:
            x = x0 + i["plan"] * u; reach = thick / 2 + 0.25 * z; over = (i["value"] - i["plan"]) * u
            if over > 4 * w:   # ink on the paper, paper on the bar
                p.line(x, y - reach, x, y - thick / 2, 1.5 * w); p.line(x, y - thick / 2, x, y + thick / 2, 1.5 * w, p.bg); p.line(x, y + thick / 2, x, y + reach, 1.5 * w)
            else: p.line(x, y - reach, x, y + reach, 1.5 * w)
        if more: p.text(ends["value"], y + 0.36 * z, val(i["value"]), ink, "end", strong=hot(i)); p.text(ends[more], y + 0.36 * z, val(i[more]), p.muted, "end")
        elif aside: p.text(p.W, y + 0.36 * z, val(i["value"]), ink, "end", strong=hot(i))
        else: p.text(x0 + i["value"] * u + 0.45 * z, y + 0.36 * z, val(i["value"]), ink, strong=hot(i))
    if more:
        y = p.head(*heads.values(), unit[:1].upper())
        for k in heads:
            if heads[k]: p.text(ends[k], y, heads[k], p.muted, "end")
        if plan: x = p.W - p.width(heads["plan"]) - tick + 0.1 * z; p.line(x, y - 1.01 * z + 0.3, x, y + 0.29 * z, 1.5 * w)
        if unit: p.text(0, y, unit[:1].upper() + unit[1:] if len(unit) > 3 else unit, p.muted)   # the unit is said once, over the labels
    if limit:
        x = x0 + limit["value"] * u; y = 0
        for k, i in enumerate(items):
            if i["value"] > limit["value"]: p.line(x, y, x, Y(k) - thick / 2, w); p.line(x, Y(k) - thick / 2, x, Y(k) + thick / 2, 1.5 * w, p.bg); y = Y(k) + thick / 2
        p.line(x, y, x, end - (CAP + 0.55) * z, w)
        t = f"{limit['label']} {val(limit['value'], unit)}"; wd = p.width(t, strong=True)
        if wd > p.W: raise Refused(f"“{t}” is wider than the drawing on {p.fmt} → shorten `limit.label`")
        p.text(min(max(x - wd / 2, 0), p.W - wd), end, t, strong=True)
    return p.svg(end + FOOT * z, step if more else 0)


def columns(spec, p):
    """columns under a level rule, its words at its end; None when a label or a figure does not fit its column. A column
    is a slim mark at the left of its place, never a slab: the rule is the subject"""
    items, limit, z = spec["items"], spec["limit"], p.z; unit = spec.get("unit", ""); val = p.value; n = len(items); hot = lambda i: bool(i.get("highlight"))
    words = [str(limit["label"]), val(limit["value"], unit)]
    # the widest places that leave the limit its words; a slide's columns stand on its columns
    for told, pitch in [(ls, q) for ls in ([" ".join(words)], words) for q in ([k * p.pitch for k in (3, 2, 1)] if p.slide else [min(8 * z, (p.W * share + p.gutter) / n) for share in (0.84, 0.76, 0.68)])]:   # on one line, else broken before its figure
        own = pitch - p.gutter if p.slide else pitch - max(p.gutter, 0.6 * z); cw = min(own, 2.4 * z)
        said = [charts.wrap(str(i["label"]), own, z, p.mb if hot(i) else p.m) for i in items]
        if max(map(len, said)) > 2 or any(p.width(l, strong=hot(i)) > own for i, ls in zip(items, said) for l in ls) or any(p.width(val(i["value"]), strong=True) > own for i in items): continue
        right = (n - 1) * pitch + max(cw, *(p.width(l, strong=hot(items[-1])) for l in said[-1])); left = p.W - right - 0.9 * z
        if all(p.width(l, strong=True) <= left for l in told): break
    else: return None
    lead = 1.2 * z; names = 1.5 * z + (max(map(len, said)) - 1) * lead + FOOT * z; top = 1.3 * z; most = max([i["value"] for i in items] + [limit["value"]]); w = 1.0 if p.slide else 0.6
    for under in (False, True):   # near the limit a figure would cut the rule: then all of them stand under the columns
        foot = names + (1.5 * z if under else 0); head = 0.5 * z if under else top
        tall = min(p.room - head - foot, p.W * (0.45 if not p.slide else 1)); base = head + tall; u = tall / most; y = base - limit["value"] * u
        if tall < 6 * z: return None
        if under or not any(base - i["value"] * u - (0.45 + CAP + 0.35) * z < y < base - i["value"] * u + 0.1 * z for i in items): break
    p.line(0, base, right, base, w); x = 0
    for k, (i, ls) in enumerate(zip(items, said)):
        a = k * pitch; h = max(i["value"] * u, (limit["value"] * u + 3 * w) if i["value"] > limit["value"] else 0); ink = p.accent_text if hot(i) else p.fg
        if h: p.rect(a, base - h, cw, h, p.accent if hot(i) else p.muted)
        p.text(a, base + 1.5 * z if under else base - h - 0.45 * z, val(i["value"]), ink, strong=hot(i))
        for j, l in enumerate(ls): p.text(a, base + (3.0 if under else 1.5) * z + j * lead, l, strong=hot(i))
        if i["value"] > limit["value"]:
            if a > x: p.line(x, y, a, y, w)
            p.line(a, y, a + cw, y, 1.5 * w, p.bg); x = a + cw
    p.line(x, y, right + 0.3 * z, y, w)
    first = max(CAP * z + 0.3, min(y + 0.36 * z, base - (len(told) - 1) * lead - 0.3 * z))
    for j, l in enumerate(told): p.text(right + 0.9 * z, first + j * lead, l, strong=True)
    return p.svg(base + foot)


def line(spec, p, joined=False):
    items, limit, z = spec["items"], spec.get("limit"), p.z; unit = spec.get("unit", ""); n = len(items); lead = 1.2 * z; w = 1.0 if p.slide else 0.6
    now = next((k for k, i in enumerate(items) if i.get("expected") is not None), n) - 1   # the last point that happened
    act = [i["value"] if k <= now else i["expected"] for k, i in enumerate(items)]; plan = [i["plan"] for i in items] if items[0].get("plan") is not None else None; said = spec.get("names") or {}
    every = unit if near(unit) else ""; val = lambda v: p.value(v, every); last = p.value(act[-1], unit if every or not limit else "")   # a unit in words is said once: by the limit, else at the end of the line
    ends = [([last] + ([str(spec["assumes"])] if now < n - 1 else [str(said["value"]).lower()] if said.get("value") else []), p.accent_text, True)]
    if joined:   # broken before the last word and its figure: “We stop / at 55%”
        first, _, final = str(limit['label']).rpartition(" "); ends.append(([x for x in (first, f"{final} {p.value(limit['value'], unit)}") if x], p.fg, True))
    if plan: ends.append(([val(plan[-1]), str(said.get("plan") or p.w["planned"]).lower()], p.muted, False))
    most = p.W * (0.3 if p.fmt != "pocket" else 0.36); told = []
    for parts, c, s in ends:   # a figure never parts from its unit: a line breaks before the name alone
        one = " ".join(parts); told.append(([one] if p.width(one, strong=s) <= most and not (joined and c == p.fg) else parts, c, s))
    side = max(p.width(l, strong=s) for ls, _, s in told for l in ls)
    if side > p.W * 0.45: raise Refused(f"the words at the end of the lines are too wide on {p.fmt} → shorten `names`, or round the figures")
    R = 0.32 * z; x0 = p.width(val(act[0])) + R * 0.7 + 0.35 * z; right = p.W - max(side + R + 0.6 * z, p.width(items[-1]["label"]) / 2)
    if p.slide: right = min(right, int((right + R + 0.6 * z) / p.pitch) * p.pitch - R - 0.6 * z)   # the words stand on a column
    if right - x0 < 8 * z: raise Refused(f"the words at the end of the lines leave no room for them on {p.fmt} → shorten `names`, or round the figures")
    title = charts.wrap(str((spec.get("series") or {}).get("label") or ""), p.W, z, p.mb) if spec.get("series") else []
    seen = act + (plan or []) + ([limit["value"]] if limit else []); lo, hi = min(seen), max(seen); zero = 0 <= lo < (hi - lo) * 0.8
    if zero: lo = 0
    if hi == lo: raise Refused("a line that never moves → say it in a sentence")
    top = (len(title) * lead + 0.9 * z if title else 0) + (1.4 * z if limit and limit["value"] > hi - (hi - lo) * 0.12 else 0.6 * z); foot = (1.9 if zero else 2.4) * z + FOOT * z
    tall = min(p.room - top - foot, p.W * (0.55 if not p.slide else 1)); base = top + tall
    if tall < 6 * z: raise Refused(f"the lines have {tall / 2.835:.0f} mm on {p.fmt} → give the chart a page of its own, or leave out the line under it if there is one")
    X = lambda k: x0 + (right - x0) * k / (n - 1); Y = lambda v: base - (v - lo) / (hi - lo) * tall
    for j, l in enumerate(title): p.text(0, CAP * z + 0.3 + j * lead, l, strong=True)
    draw = lambda vs, c, wide: p.out.append('<polyline points="{}" fill="none" stroke="{}" stroke-width="{}" stroke-linejoin="round"/>'.format(" ".join(f"{X(k):.2f},{Y(v):.2f}" for k, v in enumerate(vs)), c, wide))
    if zero: p.line(x0, base, right, base, 0.6 * w, p.muted)
    boxes = []; deep = lambda ls: (len(ls) - 1) * lead   # the words set on the lines: none of them on another
    at = lambda vs, x: Y(vs[min(n - 2, int((x - x0) / (right - x0) * (n - 1)))] + (lambda q, k: (vs[k + 1] - vs[k]) * (q - k))((x - x0) / (right - x0) * (n - 1), min(n - 2, int((x - x0) / (right - x0) * (n - 1)))))
    def free(a, b, c, d): return all(not c < at(vs, a + (b - a) * q / 24) < d for vs in (act, plan or act) for q in range(25)) and not any(a < f and b > e and c < h and d > g for e, f, g, h in boxes)
    if joined: p.line(x0, Y(limit["value"]), right, Y(limit["value"]), w)
    elif limit:   # the limit says its words on itself, where no line passes: from its start, else back from its end
        t = f"{limit['label']} {p.value(limit['value'], unit)}"; wd = p.width(t, strong=True); y = Y(limit["value"])
        spots = [(a, f) for a in (x0, right - wd - R, (x0 + right - wd) / 2) for f in (y - 0.45 * z, y + (0.45 + CAP) * z) if f - CAP * z >= top - 1.4 * z - 0.01 and f + 0.3 * z < base]
        spot = next((q for q in spots if free(q[0], q[0] + wd, q[1] - (CAP + 0.35) * z, q[1] + 0.35 * z)), None)
        if not spot or wd > right - x0: return line(spec, Pen(p.brand, p.fmt, p.slot, p.given, p.lang), True)   # no room on the rule: its words stand with the ends of the lines
        p.line(x0, y, right, y, w); p.text(*spot, t, strong=True); boxes.append((spot[0], spot[0] + wd, spot[1] - CAP * z, spot[1]))
    if plan: draw(plan, p.muted, w)
    draw(act[:now + 1], p.fg, 2.5 * w); p.dot(x0, Y(act[0]), 0.7 * R)
    if now < n - 1:   # what is expected: broken, from the last point that happened, whose figure stands by it
        p.broken([(X(k), Y(act[k])) for k in range(now, n)], 2.5 * w, p.accent); p.dot(X(now), Y(act[now]), 0.85 * R)
        says = [x for x in (val(act[now]), str(said.get("value") or "").lower()) if x]; t = " ".join(says); xn, yn = X(now), Y(act[now]); rule = Y(limit["value"]) if limit else None
        def beside(ls):   # on the side of the limit where the point is: the words alone must already say the truth
            wd = max(p.width(l, strong=True) for l in ls); more = deep(ls)
            clear = lambda f: rule is None or (f + more + 0.3 * z <= rule if act[now] >= limit["value"] else f - (CAP + 0.3) * z >= rule)
            spots = [(a, f) for v in (0.65, 1.0, 1.4, 1.9, 2.5) for f in (yn - v * z - more, yn + (v + CAP) * z) for a in (xn - wd / 2, xn - wd, xn) if f - CAP * z > 0 and f + more < base - 0.3 * z and a >= x0 and a + wd <= right and clear(f)]
            return next((q for q in spots if free(q[0] - 0.2 * z, q[0] + wd + 0.2 * z, q[1] - (CAP + 0.3) * z, q[1] + more + 0.3 * z)), None)
        ls = next((l for l in ([t], says) if beside(l)), None)   # its name under the figure where one line has no room
        if not ls: raise Refused(f"“{t}” has no room by the last point that happened on {p.fmt} → " + ("shorten `names.value`, or leave it out" if len(says) > 1 and beside(says[:1]) else "give the chart a page of its own, or leave out the plan" if plan else "give the chart a page of its own, or a table"))
        a, f = beside(ls)
        for j, l in enumerate(ls): p.text(a, f + j * lead, l, strong=True)
    p.dot(right, Y(act[-1]), R, p.accent)
    p.text(x0 - 0.7 * R - 0.35 * z, Y(act[0]) + 0.36 * z, val(act[0]), p.muted, "end")
    # the figure of the line stands on its dot; the other words keep clear of it, each on its own side
    tx = right + R + 0.6 * z; at = [act[-1]] + ([limit["value"]] if joined else []) + ([plan[-1]] if plan else [])
    main = Y(act[-1]) + 0.36 * z; put = [(main, told[0])]; up, down = main, main + deep(told[0][0])
    for v, q in sorted(zip(at[1:], told[1:]), key=lambda t: abs(t[0] - act[-1])):
        own = Y(v) + 0.36 * z - deep(q[0]) / 2; above = min(own, up - 1.7 * z - deep(q[0])); below = max(own, down + 1.7 * z)   # half a line between two labels
        rise = v > act[-1] and above >= CAP * z + 0.6 or below + deep(q[0]) > base + 0.5 * z
        if rise and above < CAP * z + 0.6: raise Refused(f"the words at the end of the lines have no room on {p.fmt} → use bars, or leave the limit to the text")
        put.append((above if rise else below, q))
        if rise: up = above
        else: down = below + deep(q[0])
    for y, (ls, c, s) in put:
        for j, l in enumerate(ls): p.text(tx, y + j * lead, l, c, strong=s)
    fy = base + foot - FOOT * z
    if now < n - 1 and X(now) - p.width(items[now]["label"]) / 2 > max(p.width(items[0]["label"]), x0 + p.width(items[0]["label"]) / 2) + z and X(now) + p.width(items[now]["label"]) / 2 + z < right - p.width(items[-1]["label"]) / 2: p.text(X(now), fy, items[now]["label"], p.muted, "middle")
    p.text(max(0, x0 - p.width(items[0]["label"]) / 2), fy, items[0]["label"], p.muted); p.text(right, fy, items[-1]["label"], p.muted, "middle")
    return p.svg(fy + FOOT * z)
