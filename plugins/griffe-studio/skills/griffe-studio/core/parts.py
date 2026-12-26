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
from pen import CANNOT, blanks, CAP, FOOT, Pen, Refused, decimals, number, show
from words import count

KINDS = ("measure",)


def validate(spec):
    parts, rows, most = spec.get("parts"), spec.get("rows"), spec.get("most"); e = []
    if not isinstance(parts, list) or not 2 <= len(parts) <= 4 or any(not str(x or "").strip() for x in parts) or len(set(map(str, parts))) != len(parts): e.append("`parts` needs 2 to 4 different names → " + ("group the smallest parts" if isinstance(parts, list) and len(parts) > 4 else "write `parts: [Quality, Delivery, Cost]`"))
    if not isinstance(rows, list) or not 2 <= len(rows) <= 12: e.append(f"{len(rows) if isinstance(rows, list) else 'no'} rows, expected 2 to 12 → " + ("keep those the reader must compare" if isinstance(rows, list) and len(rows) > 12 else "list them under `rows:`, one `- { label: …, values: […], total: … }` each"))
    if most is not None and (not number(most) or most <= 0): e.append(f"`most: {most}` → give the most one part can hold, as a number: `most: 10`")
    if e: return e
    parts = [str(x) for x in parts]
    e += blanks(spec, [x for r in rows if isinstance(r, dict) for x in (r["values"] if isinstance(r.get("values"), list) else ())]); absent = spec.get("absent")
    if absent is not None and str(absent) not in parts: e.append(f"`absent: {absent}` is not one of the parts → name the one that counts what has no answer: `absent: {parts[-1]}`")
    rows = [dict(r, values=[None if x in CANNOT else x for x in r["values"]]) if isinstance(r, dict) and isinstance(r.get("values"), list) else r for r in rows]
    if any(count(x) > 2 for x in parts): e.append("a part has more than 2 words → shorten its name")
    for n, r in enumerate(rows, 1):
        if not isinstance(r, dict) or not r.get("label"): e.append(f"rows[{n}] needs a label → write `- {{ label: Field, values: [5, 8], total: 13 }}`"); continue
        v = r.get("values")
        if not isinstance(v, list) or len(v) != len(parts): e.append(f"rows[{n}] ({r['label']}): {len(v) if isinstance(v, list) else 'no'} values for {len(parts)} parts → give one per part, in the same order, `null` for one that is not scored and “–” for one that cannot be"); continue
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
    dash = [[x in CANNOT for x in r["values"]] for r in rows]; rows = [dict(r, values=[None if d else x for d, x in zip(ds, r["values"])]) for ds, r in zip(dash, rows)]; never = f"– {spec['never']}" if spec.get("never") else ""; unscored = lambda k: any(x is None and not d for x, d in zip(rows[k]["values"], dash[k]))
    p = Pen(brand, fmt, slot, room, lang); why = None; top = max(x for r in rows for x in r["values"] if x is not None); p.digits = decimals([x for r in rows for x in r["values"] if x is not None]); val = p.exact; hot = lambda r: r.get("highlight") is not None
    of = lambda k: p.w["of"].format(p.value(round(most * k, 6))); lack = lambda r: None in r["values"] and most is not None
    aside = any(map(lack, rows)); full = p.w["total"] + (f" {of(m)}" if most is not None and not aside else "")   # “Total of 40”, or two columns when a row has its own “of 30”
    accent = next((str(r["highlight"]) for r in rows if hot(r)), None)
    # the words of a blank stand in its cell; where no layout holds them there, its open dot stands alone and is explained once under the table
    ways = [(p.z, 3, 2), (p.z, 2, 2), (p.z, 3, 3), (p.z, 2, 3), (p.z, 2, 4)] if p.slide else [(z, 0, 0) for z in dict.fromkeys([p.z, p.zs, p.sizes["small" if fmt == "pocket" else "caption"]])]   # a slide's names take more columns before they take a second line that has no room
    for alone, (z, per, cols) in [(a, q) for a in ((False, True) if any(map(unscored, range(n))) else (False,)) for q in ways]:
        p.z = z; gap = 0.45 * z; lead = 1.15 * z; least = cols * p.pitch - (0.45 if (per, cols) == (2, 3) else 0.9) * z if p.slide else p.W * 0.24
        said = [charts.wrap(str(r["label"]), max(least, *(p.width(w, strong=hot(r)) for w in str(r["label"]).split())), z, p.mb if hot(r) else p.m) for r in rows]
        if max(map(len, said)) > 3: why = p.longest([(r["label"], hot(r)) for r in rows], least, lines=2.6); continue
        name = max(p.width(l, strong=hot(r)) for r, ls in zip(rows, said) for l in ls); x0 = name + 1.0 * z if p.fmt == "pocket" else cols * p.pitch if p.slide and name <= least else p.column(name + (0 if p.slide else 0.5 * z), 2 if p.slide else 1)
        tail = max([p.width(of(sum(x is not None for x in r["values"]))) + gap for r in rows if lack(r)] + ([p.width(of(m)) + gap] if aside else []), default=0)   # said where a part is missing; for the others the head says it
        end = p.W - tail; total = max([p.width(full)] + [p.width(val(r["total"])) for r in rows]); fig = max(p.width(val(x), strong=True) for r in rows for x in r["values"] if x is not None)
        cw = per * p.pitch if p.slide else (end - total - 0.9 * z - x0) / m; phone = p.fmt == "pocket"; bar = cw - (0 if phone else fig + gap) - 0.9 * z   # a phone's bar stands under its figure
        # on a slide the total stands clear of the last part's name and of its longest bar, not of its whole column
        last_ = x0 + (m - 1) * cw; most_ = max((r["values"][-1] or 0 for r in rows), default=0); tight_ = last_ + p.width(parts[-1], strong=parts[-1] == accent) + 0.8 * z > end - p.width(full) or last_ + fig + gap + bar * most_ / top + 0.8 * z > end - max(p.width(val(r["total"])) for r in rows)
        tight_ = tight_ or not alone and any(r["values"][-1] is None and not dash[k][-1] and last_ + p.dotted + p.width(str(spec.get("unseen") or p.w["unscored"])) + 0.8 * z > end - p.width(val(r["total"])) for k, r in enumerate(rows))
        if p.slide and tight_ or bar < 1.4 * z or cw < fig + 0.5 * z: why = why if p.slide and (per, cols) != (2, 2) else f"the parts have no room on {fmt} → " + (f"shorten the longest name, “{max((str(r['label']) for r in rows), key=p.width)}”, to about {p.letters(max((str(r['label']) for r in rows), key=p.width), least)} letters" if name > p.W * 0.24 else "round the figures, or keep fewer parts"); continue
        wide = next((x for x in parts if p.width(x, strong=x == accent) > cw - 0.4 * z), None)
        if wide: why = f"“{wide}” is wider than its column on {fmt} → shorten it to about {p.letters(wide, cw - 0.4 * z)} letters, or keep fewer parts"; continue
        blank = str(spec.get("unseen") or p.w["unscored"]); lines = [""] if alone else charts.wrap(blank, cw - 0.5 * z - p.dotted, z, p.m); notes = [("○", blank)] * alone + [("–", str(spec.get("never")))] * bool(never)
        if never and p.width(never) > p.W: why = f"“{never[2:]}” is too long on {fmt} → shorten `never` to about {p.letters(never, p.W) - 2} letters"; continue
        if any(map(unscored, range(n))) and any(p.width(l) > cw - 0.5 * z - p.dotted for l in lines): why = f"“{blank}” is wider than its column on {fmt} → keep fewer parts"; continue
        tall = [max(len(ls), len(lines) if unscored(k) else 1) for k, ls in enumerate(said)]; head = p.head(full, *parts)
        last = max((tall[-1] - 1) / 2 * lead + (0.36 + FOOT) * z, 1.1 * z if phone else 0); tight = (2.0 if phone else 1.6) * z + (max(tall) - 1) * lead
        more = 1.4 if notes else 0; low = 1.35 * z * max(0, len(notes) - 1); step = min((p.room - low - head - last + 0.36 * z) / (n + more), max((2.0 if p.slide else 2.7) * z, tight))
        if step < tight and max(map(len, said)) > 1 and step >= 1.6 * z: why = p.longest([(r["label"], hot(r)) for r in rows], least); continue
        if step < tight: why = f"{n} rows are too tight on {fmt} → keep {max(2, int((p.room - head - last) / tight - more))}, or leave out the line under it if there is one"; continue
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
                if dash[k][j]: p.text(x if phone else x + fig, base, "–", p.muted, "start" if phone else "end")
                else: p.unseen(x, base - (len(lines) - 1) / 2 * lead, [] if alone else lines, lead)
                continue
            if phone:
                p.text(x, base, val(v), p.accent_text if this else p.fg, strong=this); low_ = base + 0.55 * z; thin = v and parts[j] == spec.get("absent")
                if v: p.line(x, low_, x + max(v * u, 0.3 * z), low_, 0.8 if thin else 0.24 * z, p.accent if this else p.muted)
                continue
            p.text(x + fig, base, val(v), p.accent_text if this else p.fg, "end", strong=this)
            if v and parts[j] == spec.get("absent"): p.line(x + fig + gap, y, x + fig + gap + max(v * u, 0.3 * z), y, 1.5 if p.slide else 0.8, p.accent if this else p.muted)   # what has no answer is a thin line, never a bar
            elif v: p.rect(x + fig + gap, y - thick / 2, max(v * u, 0.3 * z), thick, p.accent if this else p.muted)
            else: p.line(x + fig + gap, y - 0.3 * z, x + fig + gap, y + 0.3 * z, 1.0 if p.slide else 0.6, p.muted)
        p.text(end, base, val(r["total"]), anchor="end")
        if lack(r): p.text(p.W, base, of(sum(x is not None for x in r["values"])), p.muted, "end")
    if notes: p.under(Y(n - 1) + more * step + 0.36 * z, notes); last = max(last, more * step + low + (0.36 + FOOT) * z)
    return p.svg(Y(n - 1) + last, 0 if notes else step)
