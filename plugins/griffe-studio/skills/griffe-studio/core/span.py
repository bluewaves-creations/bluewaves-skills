"""Bluewaves — Griffe Studio · what happens when, as SVG: work on a true time scale. Weight says what is not ready.

    diagram: span
    from: 2027-01                 # the scale: months, or days written 2027-01-15
    to: 2028-12
    today: 2027-06-15             # optional: the one accent
    lanes:                        # 1 to 12 lanes and 20 pieces of work at most; 6 and 10 on a slide, in 6 rows
      - label: Contracts
        work:
          - { label: Renew, from: 2027-01, to: 2027-05, state: done }
          - { label: Second source, from: 2027-09, to: 2028-04, state: not ready, gate: signed, owner: Legal }

Work that must be ready for a day has another form, one piece of work a lane (6 on a slide, 12 on paper):

    diagram: span
    from: 2030-06
    to: 2034-12
    due: applies                  # optional: what the day to meet is called, said once
    lanes:
      - { label: Kettle Act, from: 2030-06, to: 2031-05, done: 75, due: 2031-06-01 }   # done: a share of the work, in %
      - { label: Door Rule, from: 2031-09, to: 2032-04, due: 2032-01-01 }              # past its day: in the accent, by how long
      - { label: Repair Label, from: 2031-06, to: 2032-03, due: 2032-09-01, slip: 2033-09-01 }   # the day may move

`state` is done, ready or not ready, and is printed as a word. A `gate` is what must be true at the end, with its owner.
"""
import datetime as dt, os, re, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import words
from pen import CAP, FOOT, Pen, Refused

KINDS = ("span",)
STATES = ("done", "ready", "not ready")


def day(v, end=False):
    """a date, or a month's first day (its last, for an end)"""
    if isinstance(v, dt.date): return v
    m = re.fullmatch(r"(\d{4})-(\d\d)(?:-(\d\d))?", str(v))
    try:
        y, mo, d = int(m[1]), int(m[2]), int(m[3] or 1)
        return dt.date(y, mo, d) if m[3] or not end else dt.date(y + mo // 12, mo % 12 + 1, 1) - dt.timedelta(1)
    except (TypeError, ValueError): return None


def validate(spec):
    a, b = day(spec.get("from")), day(spec.get("to"), True); lanes = spec.get("lanes"); e = []
    if not a or not b or not 60 <= (b - a).days <= 3700: return ["`from` and `to` need two months, from 2 months to 10 years apart → write `from: 2027-01` and `to: 2028-12`"]
    now = day(spec["today"]) if spec.get("today") is not None else None
    if spec.get("today") is not None and (not now or not a <= now <= b): e.append(f"`today: {spec['today']}` is not a day of the scale → write `today: {a.isoformat()}`, or leave it out")
    if not isinstance(lanes, list) or not 1 <= len(lanes) <= 12: return e + ["`lanes` needs 1 to 12 of them → " + ("group them, or make one drawing per subject" if isinstance(lanes, list) and lanes else "write `- { label: Contracts, work: [ … ] }` under `lanes:`")]
    if dated(spec): return e + meets(spec, lanes, a, b)
    if spec.get("due") is not None: e.append("`due` names a day to meet, and no lane has one → write `- { label: Permit, from: 2027-01, to: 2027-05, due: 2027-06-01 }`, or leave `due` out")
    pieces = 0
    for n, l in enumerate(lanes, 1):
        if not isinstance(l, dict) or not l.get("label") or not isinstance(l.get("work"), list) or not l["work"]: e.append(f"lanes[{n}] needs a label and its work → write `- {{ label: Contracts, work: [{{ label: Renew, from: 2027-01, to: 2027-05, state: ready }}] }}`"); continue
        for k, w in enumerate(l["work"], 1):
            pieces += 1; at = f"lanes[{n}].work[{k}]"
            if not isinstance(w, dict) or not w.get("label"): e.append(f"{at} needs a label → write `- {{ label: Renew, from: 2027-01, to: 2027-05, state: ready }}`"); continue
            at += f" ({w['label']})"; f, t = day(w.get("from")), day(w.get("to"), True)
            if not f or not t or f >= t: e.append(f"{at}: `from: {w.get('from')}`, `to: {w.get('to')}` → give a start and a later end, as months or days: `from: 2027-01, to: 2027-05`"); continue
            if f < a or t > b: e.append(f"{at} runs outside the scale → widen the scale's `from` and `to`, or cut the work to it and say so in its label")
            if w.get("state") not in STATES: e.append(f"{at}: `state: {w.get('state')}` → write done, ready or not ready")
            elif w["state"] == "done" and now and t > now: e.append(f"{at} is done, and ends after today → correct its end or its state")
            for q, most in (("gate", 3), ("owner", 2)):
                if w.get(q) is not None and count(w[q]) > most: e.append(f"{at}: `{q}` has more than {most} words → shorten it")
            if w.get("owner") and not w.get("gate"): e.append(f"{at}: an owner without a gate → write what they must see done: `gate: signed`")
    if pieces > 20: e.append(f"{pieces} pieces of work → keep the 20 the reader must follow, or make one drawing per subject")
    return e


def dated(spec):
    """does the work have days it must be ready for?"""
    return any(isinstance(x, dict) and any(k in x for k in ("due", "slip")) for l in spec["lanes"] if isinstance(l, dict) for x in [l, *(l["work"] if isinstance(l.get("work"), list) else ())])


def meets(spec, lanes, a, b):
    e = []; one = "`- { label: Permit, from: 2027-01, to: 2027-05, due: 2027-06-01 }`"; whole = lambda v: day(v) if isinstance(v, dt.date) or re.fullmatch(r"\d{4}-\d\d-\d\d", str(v)) else None
    if spec.get("due") is not None and count(spec["due"]) not in (1, 2): e.append(f"`due: {spec['due']}` names the day to meet in one or two words → write `due: applies`, or leave it out")
    for n, l in enumerate(lanes, 1):
        at = f"lanes[{n}]"
        if not isinstance(l, dict) or not l.get("label") or "work" in l: e.append(f"{at}: with days to meet, a lane is one piece of work → write {one}"); continue
        at += f" ({l['label']})"; f, t = day(l.get("from")), day(l.get("to"), True)
        if not f or not t or f >= t: e.append(f"{at}: `from: {l.get('from')}`, `to: {l.get('to')}` → give a start and a later end, as months or days: `from: 2027-01, to: 2027-05`"); continue
        if f < a or t > b: e.append(f"{at} runs outside the scale → widen the scale's `from` and `to`")
        if (odd := next((k for k in ("state", "gate", "owner") if l.get(k) is not None), None)): e.append(f"{at}: `{odd}` is not printed beside a day to meet → " + ("write how much is done, `done: 40`" if odd == "state" else "leave it out, or say it in the text"))
        if l.get("done") is not None and (not isinstance(l["done"], (int, float)) or isinstance(l["done"], bool) or not 0 <= l["done"] <= 100): e.append(f"{at}: `done: {l['done']}` → write the share of the work that is done, from 0 to 100")
        d, s = whole(l.get("due")), whole(l.get("slip"))
        for k, v in (("due", d), ("slip", s)):
            if l.get(k) is not None and not v: e.append(f"{at}: `{k}: {l[k]}` is not a day → write the whole date, `{k}: 2027-06-01`")
            elif v and not a <= v <= b: e.append(f"{at}: `{k}: {l[k]}` is outside the scale → widen the scale's `from` and `to`")
        if l.get("slip") is not None and l.get("due") is None: e.append(f"{at}: a `slip` without a `due` → write the day it holds today, `due: 2027-06-01`")
        elif d and s and s <= d: e.append(f"{at}: `slip: {l['slip']}` is not after `due` → write the later day it may move to")
        if d and d <= f: e.append(f"{at} is due before it starts → correct its dates")
    return e


def apart(a, b, says):
    """how long from a day to a later one, in words: days under two months, then months, then whole years"""
    n = (b - a).days; months = round(n / 30.4375)
    if n < 60: return says[0 if n == 1 else 1].format(n)
    if months % 12 or len(says) == 4 and months < 24: return says[2].format(months)
    return says[3] if months == 12 else says[-1].format(months // 12)


def due(spec, p):
    """work and the day it must be ready for: a row each, its name, its stroke (thin what is done, heavy the rest), a tick at
    its day. What runs past the day is the accent, and says by how long"""
    lanes = spec["lanes"]; a, b = day(spec["from"]), day(spec["to"], True); now = day(spec["today"]) if spec.get("today") is not None else None; why = None
    if p.slide and len(lanes) > 6: raise Refused(f"{len(lanes)} lanes on a slide → keep 6; the rest belongs in a report")
    late = lambda l: l.get("due") is not None and day(l["to"], True) > day(l["due"])
    # the name before its stroke; where that leaves the words no room, over it
    for over, z in [(False, p.z)] if p.slide else [(o, z) for o in (False, True) for z in dict.fromkeys([p.z, p.zs])]:
        p.z = z; x0 = 0 if over else p.column(max(p.width(l["label"], strong=late(l)) for l in lanes), 2 if p.slide else 1); wide = p.W - x0; w1 = 1.0 if p.slide else 0.6; gap = 0.6 * z
        if wide < 0.5 * p.W: why = p.longest([(l["label"], late(l)) for l in lanes], (int(0.5 * p.W / p.pitch) if p.fmt != "pocket" else 0.5 * p.W / p.pitch) * p.pitch - 0.9 * z); continue
        X = lambda d: x0 + (d - a).days / ((b - a).days + 1) * wide
        names = marks(a, b, p.lang, lambda t, s, share: p.width(t, strong=s) + 0.8 * z < share * wide)
        rows, once, bad = [], {}, None
        for l in lanes:
            x1, x2 = X(day(l["from"])), X(day(l["to"], True) + dt.timedelta(1)); x2 = max(x2, x1 + 0.6 * z); d, s = (day(l[k]) if l.get(k) is not None else None for k in ("due", "slip"))
            says = apart(d, day(l["to"], True), p.w["late"]) if late(l) else apart(d, s, p.w["slip"]) if s else str(spec.get("due") or p.w["due"]) if d else ""
            end = max(x2, X(d) if d else 0, X(s) if s else 0); wd = p.width(says, strong=late(l)) if says else 0; tx = end + gap
            if tx + wd > p.W: tx = x1 - gap - wd   # no room after it: before it
            tx = next((X(q[0]) for q in names if 0 < abs(X(q[0]) - tx) < 0.2 * z and X(q[0]) + wd <= p.W), tx)   # on a year's line, or clearly off it
            if over and 0 < tx < 0.6 * z: tx = 0   # the same of the names' line
            up = over and p.fmt == "pocket" and tx < 0 and p.width(l["label"], strong=late(l)) + 0.9 * z + wd <= p.W; tx = p.W - wd if up else tx   # a phone: at the end of the name's line
            row = dict(l=l, x1=x1, x2=x2, d=d, s=s, says="", tx=tx, wd=0, late=late(l), up=up); rows.append(row)
            if not says: continue
            # how late is said on each; what the day is called, and how far it may move, once: on the first row that has the room
            key = (says, len(rows) if late(l) else 0); once.setdefault(key, None)
            if once[key] is None and tx >= x0: once[key] = row; row.update(says=says, wd=wd)
            elif once[key] is None: bad = bad or key
        if bad and once[bad] is not None: bad = next((k for k, v in once.items() if v is None), None)
        if bad: bad = f"“{bad[0]}” has no room beside its work on {p.fmt} → end the time scale later" + (", or give `due` a shorter word" if bad[0] == str(spec.get("due")) else "")
        if bad: why = bad; continue
        head = p.head(*(t for _, t, _ in names)); axis = head + 0.55 * z; first = axis + (1.6 if p.slide else 1.75) * z; drop = 1.3 * z if over else 0; foot = drop + (2.0 * z if now else 0.75 * z) + FOOT * z
        words_ = sum(p.width(t, strong=s) for _, t, s in names) + sum(p.width(r["l"]["label"], strong=r["late"]) + r["wd"] for r in rows) + (p.width(p.w["now"], strong=True) if now else 0)
        gaps = len(rows) - 1; spare = p.room - first - foot; step = min((2.05 if p.slide else 3.5 if over else 2.5) * z, spare / gaps) if gaps else 0; least = (3.0 if over else 1.75) * z
        if step < least and gaps: why = f"{len(rows)} lanes are too tight on {p.fmt} → keep {max(1, int(spare / least) + 1)}"; continue
        need = words_ * CAP * z / (0.157 * p.W)
        if gaps: step = min(max(step, (need - first - foot) / gaps), spare / gaps, 4.0 * z if over else 3.4 * z)
        under = max(0, need - first - foot - step * gaps)
        if first + foot + step * gaps + under > p.room + 0.01: why = f"the words fill the drawing on {p.fmt} → keep fewer lanes, or shorten the names"; continue
        break
    else: raise Refused(why)
    p.line(x0, axis, p.W, axis, w1)
    for d, t, s in names:
        x = X(d); p.line(x, axis, x, axis + 0.3 * z, w1)
        if x + p.width(t, strong=s) <= p.W: p.text(x, head, t, None if s else p.muted, strong=s)
    tick = 0.5 * z; heavy = 5.0 * w1; at = X(now) if now else None; anyone = any(r["late"] for r in rows); cuts = []
    for k, r in enumerate(rows):
        p.text(0, first + k * step, r["l"]["label"], strong=r["late"]); base = first + k * step + drop; y = base - 0.36 * z
        xd = X(r["d"]) if r["d"] else None; upto = r["x1"] + (r["x2"] - r["x1"]) * (r["l"].get("done") or 0) / 100
        stops = sorted({r["x1"], r["x2"], upto, *([xd] if r["late"] else [])})
        for u, v in zip(stops, stops[1:]): p.line(u, y, v, y, w1 * 1.5 if v <= upto + 0.01 else heavy, p.accent if r["late"] and u >= xd - 0.01 else p.fg)
        if xd: p.line(xd, y - tick, xd, y + tick, 2 * w1)
        if r["s"]: xs = X(r["s"]); p.broken([(xd + w1, y), (xs, y)], w1); p.line(xs, y - tick, xs, y + tick, w1)
        if r["says"]: p.text(r["tx"], base - drop * r["up"], r["says"], p.accent_text if r["late"] else p.muted, strong=r["late"])
        if at and (r["says"] and r["tx"] - 0.4 * z < at < r["tx"] + r["wd"] + 0.4 * z or xd and abs(xd - at) < 0.3 * z): cuts.append((y - drop * r["up"] - 0.75 * z, y - drop * r["up"] + 0.75 * z))
        if over and at and at < p.width(r["l"]["label"], strong=r["late"]) + 0.4 * z: cuts.append((base - drop - 1.1 * z, base - drop + 0.4 * z))
    end = first + gaps * step + drop + 0.5 * z
    if now:   # today is the accent, unless work runs late: then it is ink, and the accent is what is late
        t = p.w["now"]; wd = p.width(t, strong=True); y = axis; c1, c2 = (p.fg, p.fg) if anyone else (p.accent, p.accent_text); weight = w1 if anyone else 1.5 * w1; stop = end + 0.35 * z
        for u, v in sorted(cuts):
            if u > y: p.line(at, y, at, u, weight, c1)
            y = max(y, v)
        p.line(at, y, at, stop, weight, c1); p.text(min(max(at, x0 + wd / 2), p.W - wd / 2), stop + 1.15 * z, t, c2, "middle", strong=True)
    return p.svg(first + gaps * step + foot + under)


def marks(a, b, lang, wide):
    """the names on the scale: (day, words, strong): its first day, years, and months as close as their names allow"""
    months = words.MONTHS.get(str(lang).split("-")[0], words.MONTHS["en"]).split(); days = (b - a).days
    for every in (1, 2, 3, 6, 12, 24, 60, 120):
        got = [(a, str(a.year) if a.month == 1 else f"{months[a.month - 1]} {a.year}", True)]; y, m = a.year + a.month // 12, a.month % 12 + 1
        while (d := dt.date(y, m, 1)) <= b:
            if every <= 12 and (m - 1) % every == 0 or every > 12 and m == 1 and y % (every // 12) == 0: got.append((d, str(y) if m == 1 else months[m - 1], m == 1))
            y, m = y + m // 12, m % 12 + 1
        tight = lambda q, r: not wide(q[1], q[2], (r[0] - q[0]).days / days)
        if len(got) > 2 and tight(got[0], got[1]) and got[1][2]: got.pop(0)   # a scale that starts just before a year is named by that year
        elif len(got) > 2 and tight(got[0], got[1]): got.pop(1)
        if not any(tight(q, r) for q, r in zip(got, got[1:])): break
    return got


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    lanes = spec["lanes"]; a, b = day(spec["from"]), day(spec["to"], True); now = day(spec["today"]) if spec.get("today") is not None else None
    if fmt == "s169":
        if slot != "full": raise Refused("a span beside other content on a slide → give it a `figure` page of its own")
    if dated(spec): return due(spec, Pen(brand, fmt, slot, room, lang))
    if fmt == "s169":
        many = sum(len(l["work"]) for l in lanes)
        if len(lanes) > 6 or many > 10: raise Refused(f"{len(lanes)} lanes and {many} pieces of work on a slide → keep 6 lanes and 10 pieces; the rest belongs in a report")
    p = Pen(brand, fmt, slot, room, lang); state = {"done": p.w["done"], "ready": p.w["ready"], "not ready": p.w["unready"]}; why = None
    for z, place, whole in [(z, q, t) for z in dict.fromkeys([p.z] if p.slide else [p.z, p.zs, p.sizes["small" if fmt == "pocket" else "caption"]]) for q in ("beside", "under") for t in ((True, False) if now else (False,))]:
        # every gate has the same place in a drawing: beside its end, else under it. Words slide to leave today's
        # line `whole`; when they cannot, today is a mark on the scale and every word stands at the start of its stroke
        p.z = z; x0 = p.column(max(p.width(l["label"]) for l in lanes), 2 if p.slide else 1); wide = p.W - x0
        if wide < 0.5 * p.W: why = p.longest([(l["label"], False) for l in lanes], (int(0.5 * p.W / p.pitch) if p.fmt != "pocket" else 0.5 * p.W / p.pitch) * p.pitch - 0.9 * z); continue
        X = lambda d: x0 + (d - a).days / ((b - a).days + 1) * wide; gap = 0.45 * z; at = X(now) if now else None
        names = marks(a, b, lang, lambda t, s, share: p.width(t, strong=s) + 0.8 * z < share * wide)
        laid, bad, crossed = [], None, bool(now) and not whole
        for l in lanes:   # each piece of work: its words over its stroke; those that would touch take a row of their own
            rows = []
            for w in sorted(l["work"], key=lambda w: day(w["from"])):
                x1, x2 = X(day(w["from"])), X(day(w["to"], True) + dt.timedelta(1)); short = x2 - x1 < 0.6 * z
                if short: x1 = min(x1, p.W - 0.6 * z); x2 = x1 + 0.6 * z   # the least stroke whose weight can be read
                gate = ", ".join(str(w[q]) for q in ("gate", "owner") if w.get(q)); gw = p.width(gate) if gate else 0; lw = p.width(w["label"]); sw = p.width(state[w["state"]])
                full = lw + gap + sw
                if max(full, gw) > wide: bad = f"“{w['label'] if full > wide else gate}” is wider than the time scale on {fmt} → shorten it to about {p.letters(w['label'], wide - gap - sw) if full > wide else p.letters(gate, wide)} letters"; break
                tx = min(x1, p.W - full); clear = 0.4 * z
                if whole and tx - clear < at < tx + full + clear:   # words slide along their stroke to leave today's line whole
                    if at + clear < x2 and at + clear + full <= p.W: tx = at + clear
                    elif at - clear - full >= x0 and at - clear > x1 and at - clear - full > x1 - 1.5 * z: tx = at - clear - full
                    else: crossed = True
                gx = x2 + gap; box = [min(tx, x1), max(tx + full, x2)]
                if gate and place == "beside":
                    if tx + full - x2 <= 1.2 * z: gx = max(gx, tx + full + 0.5 * z)   # its own words overhang its end a little: the gate stands clear of them
                    if gx + gw > p.W or tx + full + 0.4 * z > gx: bad = f"“{gate}” has no room beside its work on {fmt} → " + (f"shorten it to about {p.letters(gate, p.W - gx)} letters" if p.W - gx > 2 * z else "leave it out, or end the time scale later"); break
                if gate and place == "under": gx = x2 - gw if x2 - gw >= x0 else min(x1, p.W - gw)
                if gate:
                    box = [min(box[0], gx), max(box[1], gx + gw)]
                    if whole and gx - clear < at < gx + gw + clear: crossed = True
                item = dict(w=w, x1=x1, x2=x2, tx=tx, lw=lw, sw=sw, gate=gate, gx=gx, short=short)
                row = next((r for r in rows if all(box[1] + 1.2 * z <= o[1] or box[0] >= o[2] + 1.2 * z for o in r)), None)
                if row is None: rows.append(row := [])
                row.append((item, *box))
            if bad: break
            laid.append(rows)
        if bad or crossed and whole: why = bad or why; continue
        flat = [(n, r) for n, rows in enumerate(laid) for r in rows]; deep = lambda r: 0.65 * z if not any(i["gate"] for i, _, _ in r) else 2.15 * z if place == "under" else (0.85 if p.slide else 0.95) * z
        new = [flat[k + 1][0] != n for k, (n, _) in enumerate(flat[:-1])]
        head = p.head(*(t for _, t, _ in names)); axis = head + 0.55 * z; first = axis + (1.45 if p.slide else 1.75) * z
        if crossed:   # today is a mark on the scale, its word on the first row where that row is free, else over it
            wd = p.width(p.w["now"], strong=True); nx = at + 0.45 * z if at + 0.45 * z + wd <= p.W else at - 0.45 * z - wd; ny = first
            if any(l < max(at, nx + wd) + z and h > min(at, nx) - z for _, l, h in flat[0][1]): ny = axis + 1.4 * z; first += 1.45 * z
        foot = (0 if not now or crossed else 1.4 if p.slide else 1.8) * z + FOOT * z; tail = deep(flat[-1][1]); tail = max(tail, 0.95 * z) if tail > 0.65 * z else tail   # nothing hangs under the last row's gate but the edge
        over = lambda r, o: any(i["gate"] and i["gx"] - 0.5 * z < h and i["gx"] + p.width(i["gate"]) + 0.5 * z > l for i, _, _ in r for _, l, h in o)
        need = [deep(r) + (0 if p.slide or place == "under" or not over(r, o) else 0.35 * z) if place == "under" or over(r, o) else 0.65 * z for (_, r), (_, o) in zip(flat, flat[1:])]   # a gate beside its work takes depth only where the next row's words stand under it
        least = [d + (CAP + (0.42 if q else 0.35)) * z for d, q in zip(need, new)]; spare = p.room - first - tail - foot - sum(least)
        if spare < 0: why = f"{len(flat)} rows of work are too tight on {fmt} → keep fewer pieces, or shorten the labels so that two of a lane share a row" + (f", the lanes' names to about {p.letters(max((l['label'] for l in lanes), key=p.width), x0 - p.pitch - 0.9 * z)} letters" if p.slide and x0 > 2.5 * p.pitch else ""); continue
        most = [max(v, ((2.6 if q else 2.2) + (0.6 if p.fmt == "pocket" else 0)) * z, v + 0.75 * z if place == "under" and deep(r) > z else 0) for v, (_, r), q in zip(least, flat, new)]
        low, high = 0, max(most, default=0)   # what is spare goes to the tightest rows first, so that they step evenly
        for _ in range(40):
            mid = (low + high) / 2
            if sum(max(v, min(t, mid)) for v, t in zip(least, most)) <= sum(least) + spare: low = mid
            else: high = mid
        steps = [max(v, min(t, low)) for v, t in zip(least, most)]
        # rows open until the words leave the drawing its air (design standard W9), and what one row cannot open the foot does
        words_ = sum(p.width(t, strong=s) for _, t, s in names) + sum(p.width(l["label"]) for l in lanes) + (p.width(p.w["now"], strong=True) if now else 0) + sum(i["lw"] + i["sw"] + (p.width(i["gate"]) if i["gate"] else 0) for _, r in flat for i, _, _ in r)
        tall = first + sum(steps) + tail + foot; air = max(0, words_ * CAP * z / (0.157 * p.W) - tall)
        if tall + air > p.room + 0.01: why = f"the words fill the drawing on {fmt} → keep fewer pieces, or shorten the labels"; continue
        each = min(air / len(least), 1.2 * z) if least else 0; under = air - each * len(least); Y = [first]
        for v in steps: Y.append(Y[-1] + v + each)
        break
    else: raise Refused(why)
    w1 = 1.0 if p.slide else 0.6; cuts = []
    p.line(x0, axis, p.W, axis, w1)
    for d, t, s in names:
        x = X(d); p.line(x, axis, x, axis + 0.3 * z, w1)
        if x + p.width(t, strong=s) <= p.W: p.text(x, head, t, None if s else p.muted, strong=s)
    seen = set()
    for (n, r), y in zip(flat, Y):
        if n not in seen: seen.add(n); p.text(0, y, lanes[n]["label"])
        for i, _, _ in r:
            heavy = i["w"]["state"] == "not ready"; s = y + 0.55 * z; t = 3.2 * w1 if heavy else w1; x = i["tx"] + i["lw"] + gap
            p.text(i["tx"], y, i["w"]["label"]); p.text(x, y, state[i["w"]["state"]], p.muted); p.line(i["x1"], s, i["x2"], s, t)
            if i["short"] and at and i["x1"] - 0.3 * z < at < i["x2"] + 0.3 * z: cuts.append((s - 0.35 * z, s + 0.35 * z))   # today's line leaves a short stroke whole
            if i["gate"]:
                p.line(i["x2"] - w1 / 2, s - t / 2, i["x2"] - w1 / 2, s + 0.3 * z, w1)
                p.text(i["gx"], s + (1.5 if place == "under" else 0.36) * z, i["gate"], p.muted)
    end = Y[-1] + tail
    if now:
        t = p.w["now"]; wd = p.width(t, strong=True)
        if crossed:
            p.line(at, axis, at, ny, 2 * w1, p.accent); p.text(nx, ny, t, p.accent_text, strong=True)
        else:
            y = axis; stop = end + (0.25 if p.slide else 0.55) * z
            for c, d in sorted(cuts):
                p.line(at, y, at, c, 1.5 * w1, p.accent); y = d
            p.line(at, y, at, stop, 1.5 * w1, p.accent); end = stop + (CAP + (0.4 if p.slide else 0.5)) * z
            p.text(min(max(at, x0 + wd / 2), p.W - wd / 2), end, t, p.accent_text, "middle", strong=True)
    return p.svg(end + under + FOOT * z)
