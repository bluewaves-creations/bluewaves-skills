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


def marks(a, b, lang, wide):
    """the names on the scale: (day, words, strong): its first day, years, and months as close as their names allow"""
    months = words.MONTHS.get(str(lang).split("-")[0], words.MONTHS["en"]).split(); days = (b - a).days
    for every in (1, 2, 3, 6, 12, 24, 60, 120):
        got = [(a, str(a.year), True)]; y, m = a.year + a.month // 12, a.month % 12 + 1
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
        many = sum(len(l["work"]) for l in lanes)
        if len(lanes) > 6 or many > 10: raise Refused(f"{len(lanes)} lanes and {many} pieces of work on a slide → keep 6 lanes and 10 pieces; the rest belongs in a report")
    p = Pen(brand, fmt, slot, room, lang); state = {"done": p.w["done"], "ready": p.w["ready"], "not ready": p.w["unready"]}; why = None
    for z, place, whole in [(z, q, t) for z in dict.fromkeys([p.z] if p.slide else [p.z, p.zs, p.sizes["caption"]]) for q in ("beside", "under") for t in ((True, False) if now else (False,))]:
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
