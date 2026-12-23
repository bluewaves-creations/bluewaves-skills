"""Bluewaves — Griffe Studio · the white space of every drawing, never worse.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_drawings.py [--update]

Two halves. First the instrument: a clean drawing must have no finding, and each fault planted in it must be reported
under its own id and nothing else. Then the drawings: every chart, diagram and matrix at its limits, in every format
and slot, counted against tests/drawings.json. The baseline only moves down: --update refuses a count that rises.
"""
import json, os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import WORKSHOP
import drawings   # it opens the way to the skill's own modules
import charts, diagrams, scale
from test_figures import SPECS

BASE = os.path.join(WORKSHOP, "tests", "drawings.json")
C = [round(k * (scale.geometry("s169")["col"] + scale.geometry("s169")["gutter"]) * 72 / 25.4, 2) for k in range(12)]


def text(x, y, t, anchor="start", size=20):
    return f'<text x="{x}" y="{y}" font-family="Inter Display" font-size="{size}" font-weight="400" fill="#28282D" text-anchor="{anchor}">{t}</text>'


CLEAN = [text(0, 20 + 40 * k, t) for k, t in enumerate(("Harbour", "Field", "Depot", "Office"))] + \
        [text(C[4], 20 + 40 * k, t) for k, t in enumerate(("Clear", "Shared", "Unclear", "Clear"))] + \
        [f'<rect x="{C[8]}" y="0" width="200" height="80" fill="#28282D"/>', text(C[8] + 100, 47, "Decide", "middle"),
         f'<path d="M0,190L846,190" stroke="#28282D" stroke-width="1" fill="none"/>']
FAULTS = {
    "D4": [text(846.6 - 30, 230, "Clipped")],
    "W1": [text(75, 20, "late")],
    "W1 corner": [text(C[2], 230, "Not ready", "end"), text(C[2] + 3, 247, "trained")],
    "W2": [text(C[2], 189, "On the rule")],
    "W3": [text(C[8] + 4, 47, "In")],
    "W4": [text(C[4] + 20, 36.5, "Below", "middle")],
    "W5": [text(3.5, 230, "Nearly in line")],
    "W6": [text(0, 181.5, "Late row")],
    "W7": [text(C[6], 230, "7"), text(C[6] + 40, 230, "9", "end")],
    "W8": [text(C[2] + 50, 220 + 40 * k, t) for k, t in enumerate(("One", "Two", "Three"))],
    "W9": [text(0, 230 + 25 * k, "Every owner writes a note before the meeting and records the decision made that day") for k in range(1)],
}


def drawing(parts, height=320): return f'<svg viewBox="0 0 846.6 {height}">{"".join(parts)}</svg>'


def instrument():
    fails = []
    for cid, extra in {"none": [], **FAULTS}.items():
        parts = [p for p in CLEAN if not (cid == "W6" and "<path" in p)]
        svg = drawing(parts + extra)
        if cid == "W9": svg = drawing(extra[0:1], 236).replace('y="230"', 'y="20"').replace("236", "30")
        found = sorted({i for i, _ in drawings.findings(svg, slide=True)}); want = [] if cid == "none" else [cid.split()[0]]
        if found != want: fails.append(f"planted {want or 'nothing'}, the tool reports {found or 'nothing'}")
    return fails


def drawn():
    """(name, format, slot, svg) for every drawing Griffe makes, at the limits the validators accept"""
    for name, spec in SPECS.items():
        for fmt in scale.FORMATS:
            for slot in ("column", "full", "half", "exhibit"):
                yield name, fmt, slot, diagrams.render(spec, "neutral", fmt, slot) if "diagram" in spec else charts.chart(spec, "neutral", fmt, slot)
    grid = [[[{"label": "Second source"}], [], [{"label": "Single owner", "hl": True}]], [[], [{"label": "Shared log"}], []], [[{"label": "Weekly note"}], [], [{"label": "New site"}]]]
    for fmt, (w, h) in {"a4": (178, 170), "letter": (183, 160), "pocket": (84, 110), "s169": (298.6, 95)}.items():
        yield "matrix", fmt, "full", diagrams.matrix(grid, "neutral", fmt, w, h, ("Low", "High", "Low", "High"), "Effort", "Effect")[0]


def main():
    fails = instrument()
    base = json.load(open(BASE)) if os.path.isfile(BASE) else None
    now, detail, n = {}, {}, 0
    for name, fmt, slot, svg in drawn():
        n += 1
        for cid, what in drawings.findings(svg, slide=fmt == "s169" and slot == "full"):
            key = f"{name} {fmt} {slot}"; now.setdefault(key, {}); now[key][cid] = now[key].get(cid, 0) + 1
            detail.setdefault((key, cid), []).append(what)
    if base is not None:
        for key, counts in now.items():
            for cid, k in counts.items():
                was = base.get(key, {}).get(cid, 0)
                if k > was: fails.append(f"{key}: {cid} {was} → {k}: {detail[key, cid][0]}")
    if "--update" in sys.argv[1:] and not fails:
        json.dump(now, open(BASE, "w"), indent=0, sort_keys=True); print("baseline written")
    elif base is None: fails.append("no baseline: run with --update")
    left = sum(sum(c.values()) for c in now.values())
    print("\n".join(fails) if fails else f"ok: {len(FAULTS)} planted faults seen, {n} drawings no worse than their baseline ({left} findings left to bring down)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
