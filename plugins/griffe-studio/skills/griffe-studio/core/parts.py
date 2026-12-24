"""Bluewaves — Griffe Studio · where the points come from, as SVG: parts side by side, each from its own zero.

    diagram: measure
    parts: [Quality, Delivery, Cost, Ethics]   # 2 to 4
    most: 10                                   # optional: the most a part can hold; the head says “Total of 40”
    rows:                                      # 2 to 12, 6 at most on a slide
      - { label: Field, values: [5, 8, 6, 3], total: 22 }                        # Griffe checks the sum
      - { label: Depot, values: [4, 3, 9, 1], total: 17, highlight: Cost }       # one part carries the accent
      - { label: Office, values: [2, 2, 3, null], total: 7 }                     # null: “– not scored”, never a zero
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
import charts
from pen import CAP, FOOT, Pen, Refused, decimals, number, show
from words import count

KINDS = ("measure",)


def validate(spec):
    parts, rows, most = spec.get("parts"), spec.get("rows"), spec.get("most"); e = []
    if not isinstance(parts, list) or not 2 <= len(parts) <= 4 or any(not str(x or "").strip() for x in parts) or len(set(map(str, parts))) != len(parts): e.append("`parts` needs 2 to 4 different names → " + ("group the smallest parts" if isinstance(parts, list) and len(parts) > 4 else "write `parts: [Quality, Delivery, Cost]`"))
    if not isinstance(rows, list) or not 2 <= len(rows) <= 12: e.append(f"{len(rows) if isinstance(rows, list) else 'no'} rows, expected 2 to 12 → " + ("keep those the reader must compare" if isinstance(rows, list) and len(rows) > 12 else "list them under `rows:`, one `- { label: …, values: […], total: … }` each"))
    if most is not None and (not number(most) or most <= 0): e.append(f"`most: {most}` → give the most one part can hold, as a number: `most: 10`")
    if e: return e
    parts = [str(x) for x in parts]
    if any(count(x) > 2 for x in parts): e.append("a part has more than 2 words → shorten its name")
    for n, r in enumerate(rows, 1):
        if not isinstance(r, dict) or not r.get("label"): e.append(f"rows[{n}] needs a label → write `- {{ label: Field, values: [5, 8], total: 13 }}`"); continue
        v = r.get("values")
        if not isinstance(v, list) or len(v) != len(parts): e.append(f"rows[{n}] ({r['label']}): {len(v) if isinstance(v, list) else 'no'} values for {len(parts)} parts → give one per part, in the same order, and `null` for one that is not scored"); continue
        bad = next((x for x in v if x is not None and (not number(x) or x < 0 or most is not None and x > most)), None)
        if bad is not None: e.append(f"rows[{n}] ({r['label']}): `{bad}` → give a number from 0{f' to {show(most)}' if most is not None else ''}, or `null` for a part that is not scored"); continue
        if all(x is None for x in v): e.append(f"rows[{n}] ({r['label']}) has no value → leave the row out, and say so in the text"); continue
        got = sum(x for x in v if x is not None)
        if not number(r.get("total")): e.append(f"rows[{n}] ({r['label']}): no total → write `total: {show(round(got, 6))}` if that is its sum")
        elif abs(got - r["total"]) > 1e-6: e.append(f"rows[{n}] ({r['label']}): the parts add up to {show(round(got, 6))}, and the total says {show(r['total'])} → correct the part or the total")
        h = r.get("highlight")
        if h is not None and (str(h) not in parts or v[parts.index(str(h))] is None): e.append(f"rows[{n}] ({r['label']}): `highlight: {h}` names no part to show → write the part that matters: `highlight: {parts[0]}`")
    if sum(isinstance(r, dict) and r.get("highlight") is not None for r in rows) > 1: e.append("more than one highlighted part → keep `highlight` on the one that matters")
    if not e and decimals([x for r in rows for x in r["values"] if x is not None]) > 2: e.append("values with more than 2 decimals → round them first, and write the totals of the rounded values, so that the sums on the page add up")
    if not e and not any(x for r in rows for x in r["values"]): e.append("every value is zero → say it in a sentence")
    return e


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    parts, rows, most = [str(x) for x in spec["parts"]], spec["rows"], spec.get("most"); n = len(rows); m = len(parts)
    if fmt == "s169":
        if slot != "full": raise Refused("a measure beside other content on a slide → give it a `figure` page of its own")
        if n > 6: raise Refused(f"{n} rows on a slide → keep the 6 that matter; the rest belongs in a report")
    p = Pen(brand, fmt, slot, room, lang); why = None; top = max(x for r in rows for x in r["values"] if x is not None); p.digits = decimals([x for r in rows for x in r["values"] if x is not None]); val = p.exact; hot = lambda r: r.get("highlight") is not None
    of = lambda k: p.w["of"].format(p.value(round(most * k, 6))); lack = lambda r: None in r["values"] and most is not None
    aside = any(map(lack, rows)); full = p.w["total"] + (f" {of(m)}" if most is not None and not aside else "")   # “Total of 40”, or two columns when a row has its own “of 30”
    accent = next((str(r["highlight"]) for r in rows if hot(r)), None)
    for z, per, cols in [(p.z, 3, 2), (p.z, 2, 2), (p.z, 3, 3), (p.z, 2, 3), (p.z, 2, 4)] if p.slide else [(z, 0, 0) for z in dict.fromkeys([p.z, p.zs, p.sizes["caption"]])]:   # a slide's names take more columns before they take a second line that has no room
        p.z = z; gap = 0.45 * z; lead = 1.15 * z; least = cols * p.pitch - 0.9 * z if p.slide else p.W * 0.24
        said = [charts.wrap(str(r["label"]), max(least, *(p.width(w, strong=hot(r)) for w in str(r["label"]).split())), z, p.mb if hot(r) else p.m) for r in rows]
        if max(map(len, said)) > 3: why = p.longest([(r["label"], hot(r)) for r in rows], least, lines=2.6); continue
        name = max(p.width(l, strong=hot(r)) for r, ls in zip(rows, said) for l in ls); x0 = name + 1.0 * z if p.fmt == "pocket" else p.column(name + (0 if p.slide else 0.5 * z), 2 if p.slide else 1)
        tail = max([p.width(of(sum(x is not None for x in r["values"]))) + gap for r in rows if lack(r)] + ([p.width(of(m)) + gap] if aside else []), default=0)   # said where a part is missing; for the others the head says it
        end = p.W - tail; total = max([p.width(full)] + [p.width(val(r["total"])) for r in rows]); fig = max(p.width(val(x), strong=True) for r in rows for x in r["values"] if x is not None)
        cw = per * p.pitch if p.slide else (end - total - 0.9 * z - x0) / m; bar = cw - fig - gap - 0.9 * z
        if p.slide and x0 + m * cw > end - total + p.gutter or bar < 1.4 * z: why = why if p.slide and (per, cols) != (2, 2) else f"the parts have no room on {fmt} → " + (f"shorten the longest name, “{max((str(r['label']) for r in rows), key=p.width)}”, to about {p.letters(max((str(r['label']) for r in rows), key=p.width), least)} letters" if name > p.W * 0.24 else "round the figures, or keep fewer parts"); continue
        wide = next((x for x in parts if p.width(x, strong=x == accent) > cw - 0.35 * z), None)
        if wide: why = f"“{wide}” is wider than its column on {fmt} → shorten it to about {p.letters(wide, cw - 0.35 * z)} letters, or keep fewer parts"; continue
        lines = charts.wrap(f"–\u00a0{p.w['unscored']}", cw - 0.5 * z, z, p.m)
        if any(None in r["values"] for r in rows) and any(p.width(l) > cw - 0.5 * z for l in lines): why = f"“{p.w['unscored']}” is wider than its column on {fmt} → keep fewer parts"; continue
        tall = [max(len(ls), len(lines) if None in r["values"] else 1) for r, ls in zip(rows, said)]; head = p.head(full, *parts)
        last = (tall[-1] - 1) / 2 * lead + (0.36 + FOOT) * z; tight = 1.6 * z + (max(tall) - 1) * lead
        step = min((p.room - head - last + 0.36 * z) / n, max((2.0 if p.slide else 2.7) * z, tight))
        if step < tight and max(map(len, said)) > 1 and step >= 1.6 * z: why = p.longest([(r["label"], hot(r)) for r in rows], least); continue
        if step < tight: why = f"{n} rows are too tight on {fmt} → keep {max(2, int((p.room - head - last) / tight))}, or leave out the source line if there is one"; continue
        break
    else: raise Refused(why or f"the parts have no room on {fmt} → shorten the names, or keep fewer parts")
    Y = lambda k: head - 0.36 * z + (k + 1) * step + (tall[0] - 1) / 2 * lead * (step < 2 * z + (max(tall) - 1) * lead); u = bar / top; thick = 0.26 * z
    for j, x in enumerate(parts): p.text(x0 + j * cw, head, x, p.fg if x == accent else p.muted, strong=x == accent)   # its row and its part cross at the bar that matters, in grey print too
    p.text(end, head, full, p.muted, "end")
    if aside: p.text(p.W, head, of(m), p.muted, "end")
    for k, (r, ls) in enumerate(zip(rows, said)):
        y = Y(k); base = y + 0.36 * z
        for i, l in enumerate(ls): p.text(0, base + (i - (len(ls) - 1) / 2) * lead, l, strong=hot(r))
        for j, v in enumerate(r["values"]):   # the figure stands before its bar, in a column of figures
            x = x0 + j * cw; this = hot(r) and str(r["highlight"]) == parts[j]
            if v is None:
                for i, l in enumerate(lines): p.text(x, base + (i - (len(lines) - 1) / 2) * lead, l)
                continue
            p.text(x + fig, base, val(v), p.accent_text if this else p.fg, "end", strong=this)
            if v: p.rect(x + fig + gap, y - thick / 2, max(v * u, 0.3 * z), thick, p.accent if this else p.muted)
            else: p.line(x + fig + gap, y - 0.3 * z, x + fig + gap, y + 0.3 * z, 1.0 if p.slide else 0.6, p.muted)
        p.text(end, base, val(r["total"]), anchor="end")
        if lack(r): p.text(p.W, base, of(sum(x is not None for x in r["values"])), p.muted, "end")
    return p.svg(Y(n - 1) + last, step)
