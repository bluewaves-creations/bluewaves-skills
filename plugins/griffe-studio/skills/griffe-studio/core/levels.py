"""Bluewaves — Griffe Studio · a table of levels, as SVG: the word is the cell, and its weight says where to look.

    diagram: levels
    levels: [none, partial, good, proven]      # the author's words, from the weakest: 3 to 5
    criteria: [Policy, Training, Testing]      # 1 to 6, 4 at most on a slide
    empty: not reviewed yet                    # optional: what a row with nothing says
    rows:                                      # 2 to 12, 8 at most on a slide, fewer when the words are long
      - { label: Harbour, levels: [good, none, partial], highlight: Training }   # the accent; `[Policy, Training]`, or the
                                                                               # same criterion on several rows, when they hold one level
      - { label: North, levels: [partial, null, good] }                          # null: “– no data”, never a zero
      - { label: South }                                                         # nothing known, said once
"""
import os, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import charts
from pen import CANNOT, blanks, CAP, FOOT, Pen, Refused

KINDS = ("levels",)


def words(v, lo, hi): return isinstance(v, list) and lo <= len(v) <= hi and all(isinstance(x, (str, int, float)) and not isinstance(x, bool) and str(x).strip() for x in v) and len(set(map(str, v))) == len(v)


def lit(r): h = r.get("highlight"); return [str(x) for x in h] if isinstance(h, list) else [] if h is None else [str(h)]   # the criteria whose cells carry the accent


def validate(spec):
    e = []; lv, cr, rows = spec.get("levels"), spec.get("criteria"), spec.get("rows")
    if not words(lv, 3, 5): e.append("`levels` needs 3 to 5 different words, from the weakest → write `levels: [none, partial, good, proven]` (a bare yes or no needs its quotes)")
    if not words(cr, 1, 6): e.append("`criteria` needs 1 to 6 different names → " + ("split the table by theme" if isinstance(cr, list) and len(cr) > 6 else "write `criteria: [Policy, Training]`"))
    if not isinstance(rows, list) or not 2 <= len(rows) <= 12: e.append(f"{len(rows) if isinstance(rows, list) else 'no'} rows, expected 2 to 12 → " + ("keep those the reader must see, or make one table per subject" if isinstance(rows, list) and len(rows) > 12 else "list them under `rows:`, one `- { label: …, levels: […] }` each"))
    if e: return e
    if any(count(x) > 2 for x in lv + cr): e.append("a level or a criterion has more than 2 words → shorten it")
    if spec.get("empty") is not None and count(spec["empty"]) > 4: e.append("`empty` has more than 4 words → shorten it")
    lv, cr = [str(x) for x in lv], [str(x) for x in cr]; e += blanks(spec, [x for r in rows if isinstance(r, dict) for x in (r["levels"] if isinstance(r.get("levels"), list) else ())])
    for n, r in enumerate(rows, 1):
        if not isinstance(r, dict) or not r.get("label"): e.append(f"rows[{n}] needs a label → write `- {{ label: Harbour, levels: [{', '.join(lv[:2])}, …] }}`"); continue
        v = r.get("levels")
        if v is not None and (not isinstance(v, list) or len(v) != len(cr)): e.append(f"rows[{n}] ({r['label']}): {len(v) if isinstance(v, list) else 1} levels for {len(cr)} criteria → give one per criterion, in the same order, `null` where nobody has looked and “–” where it cannot happen"); continue
        for c, x in zip(cr, v or []):
            if x is not None and x not in CANNOT and str(x) not in lv: e.append(f"rows[{n}] ({r['label']}), {c}: “{x}” is not one of the levels → use one of {', '.join(lv)}, `null` where nobody has looked, or “–” where it cannot happen")
        for h in lit(r):
            if h not in cr or not v or v[cr.index(h)] in (None, *CANNOT): e.append(f"rows[{n}] ({r['label']}): `highlight: {h}` names no level to show → write the criterion whose cell matters: `highlight: {cr[0]}`")
    if not e:
        red = [(n, h, str(r["levels"][cr.index(h)])) for n, r in enumerate(rows) for h in dict.fromkeys(lit(r))]
        if len({x for _, _, x in red}) > 1: e.append(f"the highlighted cells hold different levels, {' and '.join(dict.fromkeys(x for _, _, x in red))} → keep `highlight` on the one that matters, or on cells of one level")
        elif len({n for n, _, _ in red}) > 1 and len({h for _, h, _ in red}) > 1: e.append("the highlighted cells stand in several rows and several columns → keep those of one row or of one column: the title says one thing")
    if not e and not any(any(x is not None for x in r.get("levels") or []) for r in rows): e.append("no level in the whole table → say in a sentence that nothing is known yet")
    return e


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    lv, cr, rows = [str(x) for x in spec["levels"]], [str(x) for x in spec["criteria"]], spec["rows"]
    if fmt == "s169":
        if slot != "full": raise Refused("a table of levels beside other content on a slide → give it a `figure` page of its own")
        if len(rows) > 8: raise Refused(f"{len(rows)} rows on a slide → keep the 8 that matter; the rest belongs in a report")
        if len(cr) > 4: raise Refused(f"{len(cr)} criteria on a slide → keep the 4 that matter, or make two slides")
    p = Pen(brand, fmt, slot, room, lang); why = None; n = len(rows)
    none = str(spec.get("unseen") or p.w["none"]); empty = str(spec.get("empty") or none); never = f"– {spec['never']}" if spec.get("never") else ""   # what is not known has a voice of its own: it is neither the weakest level nor a good one
    known = lambda r: any(x is not None for x in r.get("levels") or []); hot = [r for r in rows if lit(r)]; asked = {h for r in hot for h in lit(r)}; gaps = any(known(r) and None in r["levels"] for r in rows)
    # the largest size its place holds; where no size holds the words of a blank, its open dot stands alone and is explained once under the table
    for alone, z in [(a, z) for a in ((False, True) if gaps else (False,)) for z in dict.fromkeys([p.z] if p.slide else [p.z, p.zs, p.sizes["small" if p.fmt == "pocket" else "caption"]])]:
        p.z = z; name = max(p.width(r["label"], strong=r in hot) for r in rows); x0 = name + 1.4 * z if p.fmt == "pocket" else p.column(name, 3 if p.slide else 1)
        if x0 > p.W * 0.45: why = p.longest([(r["label"], r in hot) for r in rows], p.W * 0.45 - 0.9 * z); continue
        held = [(x, True) for x in lv] + [(c, True) for c in cr]; wide = max([p.width(t, strong=s) for t, s in held] + [p.dotted + p.width(none)] * (gaps and not alone)); notes = [("○", none)] * alone + [("–", str(spec.get("never")))] * bool(never); gap = 0.8 * z
        cw = (3 if len(cr) < 4 else 2) * p.pitch if p.slide else (p.W - x0 + gap) / len(cr)
        fair = p.W - (len(cr) - 1) * cw - wide if p.slide else 0; fair = int(fair / p.pitch + 0.01) * p.pitch   # the column line the names may reach
        if wide <= cw - gap and 3 * p.pitch - 0.1 <= fair < x0 and p.slide: why = p.longest([(r["label"], r in hot) for r in rows], fair - 0.9 * z); continue
        if wide > cw - gap or x0 + (len(cr) - 1) * cw + wide > p.W + 0.1:
            t = max(held, key=lambda q: p.width(q[0], strong=q[1]))[0]; t = none if gaps and not alone and p.dotted + p.width(none) >= wide else t; why = f"“{t}” is wider than its column on {fmt} → " + (("shorten `unseen`, or " if spec.get("unseen") else "") + "split the criteria into two tables" if t == none else f"shorten it to about {p.letters(t, cw - gap)} letters, or split the criteria into two tables"); continue
        if x0 + p.dotted + p.width(empty) > p.W: why = f"“{empty}” is too long on {fmt} → shorten `empty` to about {p.letters(empty, p.W - x0 - p.dotted)} letters"; continue
        if never and p.width(never) > p.W: why = f"“{never[2:]}” is too long on {fmt} → shorten `never` to about {p.letters(never, p.W) - 2} letters"; continue
        head = p.head(*cr); rule = head + 0.7 * z; first = rule + 1.7 * z; more = 1.4 if notes else 0; low = 1.35 * z * max(0, len(notes) - 1); held_ = (p.room - low - first - FOOT * z) / (n - 1 + more)   # why it cannot happen stands under the table, further than a row
        # rows open until the words leave the drawing its air (design standard W9), as far as the place allows
        inked = sum(p.width(t, z, True) for t in cr + [t for r in rows for t in [r["label"]] + (["" if x is None and alone else none if x is None else x for x in r["levels"]] if known(r) else [empty])] + [t for _, t in notes]) * CAP * z
        air = (inked / (0.155 * p.W) - low - first - FOOT * z) / (n - 1 + more); step = min(held_, max((1.9 if p.slide else 2.7) * z, air))
        if step < 1.45 * z: why = f"{n} rows are too tight on {fmt} → keep {max(2, int((p.room - first - FOOT * z) / (1.45 * z) - more) + 1)}, or leave out the line under it if there is one"; continue
        if step < air - 0.01: why = f"{n} rows of {len(cr)} levels fill {fmt} with text → keep fewer rows, use shorter words, or split the criteria into two tables"; continue
        break
    else: raise Refused(why)
    for k, c in enumerate(cr): p.text(x0 + k * cw, head, c, p.fg if c in asked else p.muted, strong=c in asked)   # its row and its criterion cross at the cell that matters, in grey print too
    p.line(0, rule, p.W, rule, 1.0 if p.slide else 0.6)
    for k_, r in enumerate(rows):
        y = first + k_ * step; p.text(0, y, r["label"], strong=r in hot)
        if not known(r): p.unseen(x0, y, [empty]); continue
        for k, x in enumerate(r["levels"]):   # the weakest in medium, the next in ink, the others in grey: the eye goes where the work is
            if x is None: p.unseen(x0 + k * cw, y, [] if alone else [none]); continue
            if x in CANNOT: p.text(x0 + k * cw, y, "–", p.muted); continue
            rank = lv.index(str(x)); this = cr[k] in lit(r)
            p.text(x0 + k * cw, y, x, p.accent_text if this else p.fg if rank < 2 else p.muted, strong=this or rank == 0)
    if notes: p.under(first + (n - 1 + more) * step, notes)
    return p.svg(first + (n - 1 + more) * step + low + FOOT * z, 0 if notes else step)
