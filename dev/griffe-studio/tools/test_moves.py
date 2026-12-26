"""Bluewaves — Griffe Studio · what moves and how far: stair (core/stair.py), strata (core/strata.py), range and profile
(core/ranges.py), signs (core/limits.py).

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_moves.py [--sheets DIR] [--only NAME]

The same suite as tools/test_answers.py, over its own drawings: what the check refuses, each drawing at its least, its
most and its longest in every format, place and language, and the pages of every template, built and audited.
"""
import copy, os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_answers import ALL, PAPER, main

def of(spec, **k): return dict(copy.deepcopy(spec), **k)
def at(label, value, **k): return dict(label=label, value=value, **k)
def by(label, change, **k): return dict(label=label, change=change, **k)
def stair(a, b, *steps, **k): return {"diagram": "stair", "from": a, "steps": list(steps), "to": b, **k}
def theme(label, *strength, **k): return dict(label=label, strength=list(strength), **k)
def far(label, low, likely, high, **k): return dict(label=label, low=low, likely=likely, high=high, **k)

STAIR = stair(at("Today", 10), at("Next year", 6), by("Second source", -3), by("Audits", -2), by("New site", 1))
OVER = {"diagram": "stair", "levels": [at(2022, 6), at(2023, 9), at(2024, 12, highlight=True), at(2025, 10), at(2026, 7)]}
def told(label, when, value, **k): return dict(label=label, at=when, value=value, **k)
RIVER = {"diagram": "stair", "levels": [told("Mon 06:40", "2026-11-23 06:40", 1), told("Mon 11:15", "2026-11-23 11:15", 1), told("Mon 20:00", "2026-11-23 20:00", 2), told("Tue 05:30", "2026-11-24 05:30", None),
    told("Tue 13:00", "2026-11-24 13:00", 5), told("Tue 23:45", "2026-11-24 23:45", 5), told("Wed 14:00", "2026-11-25 14:00", 2), told("Wed 21:30", "2026-11-25 21:30", 2)]}
STRATA = {"diagram": "strata", "periods": [2023, 2024, 2025, 2026, 2027], "levels": ["faint", "present", "strong", "dominant"], "themes": [theme("Supply", 1, 2, 3, 4, 4), theme("Climate", 1, 1, 2, 2, 3), theme("Cyber", 2, 3, 3, 3, 2), theme("People", 3, 2, 2, 1, 1), theme("Trade rules", None, None, 1, 2, 4, highlight=True)]}
RANGE = {"diagram": "range", "unit": "€ million", "scale": [0, 40], "limit": {"value": 25, "label": "We can carry"}, "rows": [far("Recall", 8, 18, 36, highlight=True), far("Port strike", 10, 16, 24), far("Cyber", 4, 12, 30), far("Late permits", 6, 9, 14), far("Flood", 1, 3, 9)]}
PROFILE = {"diagram": "profile", "unit": "Points", "scale": [0, 20], "limit": {"value": 12, "label": "Pass from"}, "rows": [at("Delivery", 17), at("Price", 15), at("Quality", 14), at("Safety", 13), at("Finances", 12), at("Training", 9), at("Traceability", 6, highlight=True)]}

WIDE = {"diagram": "range", "unit": "Million crowns a year", "scale": [0.1, 20], "tens": True, "rows": [dict(label=l, low=a, likely=b, high=c, **({"highlight": True} if "Ambry" in l else {})) for l, a, b, c in (("Kettles recalled", 0.4, 3.1, 14),
    ("Stopped at Port Ambry", 2.2, 2.8, 3.5), ("Enamel runs out", 0.3, 2, 9), ("Papers arrive late", 1, 1.6, 2.6), ("Low Quay floods", 0.1, 0.9, 6.5))]}
SIGNS = {"diagram": "signs", "rows": [dict(label="Conductors per train", unit="people", stop=2, alert=2.4, before=2.8, now=1.9, highlight=True), dict(label="Coldest cabin", unit="degrees", stop=12, alert=16, before=20, now=17.4),
    dict(label="Minutes late", unit="minutes", stop=60, alert=35, before=25, now=41), dict(label="Clean sheet sets", unit="sets", stop=1200, alert=2400, before=5200, now=3400), dict(label="Toilets out of order", unit="of 168", stop=20, alert=10, before=9, now=6)]}
SPECS = {
    "stair": (STAIR, ALL),
    "stair, two steps": (stair(at("Today", 10), at("Next year", 12), by("New site", 5), by("Audits", -3)), ALL),
    "stair, five steps, level at the end": (stair(at("Today", 48), at("Next year", 30), by("Second source", -9), by("Audits", -4), by("New site", 3), by("Training", -8), by("Insurance", 0.5), unit="%", to=at("Next year", 30.5)), ALL),
    "stair, eight steps": (stair(at("Today", 40), at("Next year", 31), *[by(f"Step {k}", c) for k, c in zip("ABCDEFGH", (-6, 3, -4, 2, -5, 4, -2, -1))]), PAPER),
    "stair, long labels": (stair(at("The score of today", 10), at("The score next year", 6), by("Second source in Asia", -3, highlight=True), by("Audits of every site", -2), by("Opening of the warehouse", 1)), ALL),
    "stair, below zero": (stair(at("Cash today", 1.5), at("Cash in June", -0.75), by("Tax", -3.25), by("Late payments", 1)), ALL),
    "stair, large figures": (stair(at("Budget", 1250000), at("Forecast", 1184500), by("Freight", 84500), by("Energy", -120000), by("Staff", -30000), unit="€"), ALL),
    "stair, a level over time": (OVER, ALL),
    "stair, in per cent": (stair(at("Today", 48), at("Next year", 35), by("Second source", -9), by("Audits", -4), unit="%"), ALL),
    "stair, ten dates": ({"diagram": "stair", "unit": "%", "levels": [at(2017 + k, v) for k, v in enumerate((40, 42, 42, 47, 51, 49, 55, 58, 58, 61))]}, PAPER),
    "stair, three dates": ({"diagram": "stair", "levels": [at("January", 4), at("June", 4), at("December", 9)]}, ALL),
    "stair, true time": (RIVER, ALL),
    "stair, true time, the last never came": (of(RIVER, unseen="not heard", levels=RIVER["levels"][:6] + [told("Wed 21:30", "2026-11-25 21:30", None)]), ALL),
    "stair, true time, years": ({"diagram": "stair", "unit": "%", "levels": [told("2019", "2019-01-01", 42), told("2021", "2021-01-01", 47), told("2022", "2022-01-01", 51, highlight=True), told("2026", "2026-01-01", 38)]}, ALL),
    "stair, a report that never came": (of(RIVER, levels=[{k: v for k, v in x.items() if k != "at"} for x in RIVER["levels"][2:]]), ALL),
    "strata": (STRATA, ALL),
    "strata, two": (of(STRATA, periods=[2025, 2026, 2027], themes=[theme("Supply", 1, 2, 4), theme("People", 4, 1, None)]), ALL),
    "strata, ten over eight": (of(STRATA, periods=list(range(2020, 2028)), themes=[theme(f"Theme {k}", *[1 + (j * (n + 1) // 5) % 4 for j in range(8)]) for n, k in enumerate("ABCDEFGHIJ")]), PAPER),
    "strata, six on a slide": (of(STRATA, themes=STRATA["themes"] + [theme("Energy", 4, 4, 3, None, None)]), ALL),
    "strata, first seen early and late": (of(STRATA, themes=[theme("Supply", None, 1, 2, 3, 4), theme("Climate", None, None, None, 1, 3), theme("Cyber", 4, 3, 1, None, None), theme("People", 3, 2, 1, 1, None)]), ALL),
    "strata, long words": (of(STRATA, levels=["barely there", "often heard", "very strong", "above all"], themes=[theme("Supply of critical materials", 1, 2, 3, 4, 4), theme("People and their skills", None, 1, 2, 2, 3, highlight=True)]), "a4 letter s169"),
    "range": (RANGE, ALL),
    "range, no limit": ({k: v for k, v in RANGE.items() if k != "limit"}, ALL),
    "range, narrow first": (of(RANGE, rows=[far("Flood", 14, 16, 19), far("Recall", 8, 18, 36, highlight=True)]), ALL),
    "range, small to large": (of(RANGE, rows=RANGE["rows"][::-1]), ALL),
    "range, all near zero": (of(RANGE, rows=[far("Flood", 0, 1, 3), far("Late permits", 0, 2, 4)]), ALL),
    "range, likely at an end": (of(RANGE, rows=[far("Flood", 8, 8, 20), far("Recall", 12, 30, 30)]), ALL),
    "range, limit at zero": (of(RANGE, scale=[-10, 40], limit={"value": -10, "label": "Nothing under"}), ALL),
    "range, twelve": (of(RANGE, rows=RANGE["rows"] + [far(f"Site {k}", v, v + 4, v + 11) for k, v in zip("ABCDEFG", (2, 5, 9, 12, 16, 21, 25))]), PAPER),
    "range, on the limit": (of(RANGE, rows=[far("Recall", 5, 25, 38, highlight=True), far("Cyber", 25, 27, 30), far("Flood", 2, 9, 25)]), ALL),
    "profile": (PROFILE, ALL),
    "profile, in per cent": (of(PROFILE, unit="%", scale=[0, 100], limit={"value": 80, "label": "Pass from"}, rows=[at("Delivery", 99), at("Price", 80), at("Quality", 79, highlight=True), at("Safety", 81), at("Training", 12)]), ALL),
    "profile, two kinds of blank": (of(PROFILE, unseen="to score", never="no stock there, so no count", rows=PROFILE["rows"][:4] + [at("Training", None), at("Stock", "–")]), ALL),
    "range, tens": (WIDE, ALL),
    "range, tens, with a limit": (of(WIDE, limit={"value": 5, "label": "We can carry"}), ALL),
    "range, tens, a limit on a mark": (of(WIDE, limit={"value": 10, "label": "We can carry"}), ALL),
    "signs": (SIGNS, ALL),
    "signs, without a trail": (of(SIGNS, rows=[{k: v for k, v in q.items() if k != "before"} for q in SIGNS["rows"]]), ALL),
    "signs, two, renamed": (of(SIGNS, names={"stop": "we close", "alert": "we call"}, since="in November", rows=SIGNS["rows"][:2]), ALL),
    "signs, six": (of(SIGNS, rows=SIGNS["rows"] + [dict(label="Spare drivers", unit="people", stop=1, alert=3, before=4, now=2)]), ALL),
    "signs, eight": (of(SIGNS, rows=SIGNS["rows"] + [dict(label="Spare drivers", unit="people", stop=1, alert=3, before=4, now=2), dict(label="Doors that jam", stop=12, alert=6, before=8, now=5), dict(label="Fuel", unit="%", stop=20, alert=35, before=70, now=64)]), PAPER),
    "signs, far from both": (of(SIGNS, rows=SIGNS["rows"][:3] + [dict(label="Water", unit="%", stop=20, alert=30, before=40, now=58), dict(label="Beds", unit="sets", stop=100, alert=200, before=150, now=-60)]), ALL),
    "profile, two": (of(PROFILE, rows=PROFILE["rows"][:2]), ALL),
    "profile, twelve close to it": (of(PROFILE, rows=[at(f"Test {k}", v) for k, v in zip("ABCDEFGHIJKL", (20, 13, 12.5, 12, 11.9, 11.5, 11, 10.5, 10, 9, 4, 0))]), PAPER),
    "profile, long names": (of(PROFILE, unit="Points of twenty", limit={"value": 12, "label": "We accept from"}, rows=[at("Delivery to every site", 17), at("Traceability of each batch", 6, highlight=True)]), ALL),
}
PAGES = {"stair, true time": "The river is back at level 2", "stair": "The supply score falls from ten to six", "stair, a level over time": "The score peaked in 2024", "strata": "Trade rules now match supply", "range": "A recall could cost more than we carry", "profile": "One supplier fails on two criteria"}


def wrong():
    """(what is wrong, the spec, what the check must say)"""
    yield "steps that do not add up", stair(at("Today", 10), at("Next year", 7), by("A", -3), by("B", -1)), "the steps lead from 10 to 6, and `to` says 7"
    yield "one step", stair(at("Today", 10), at("Next year", 7), by("A", -3)), "1 steps, expected 2 to 8"
    yield "a step of nothing", stair(at("Today", 10), at("Next year", 7), by("A", -3), by("B", 0)), "changes nothing"
    yield "a stair without its start", {"diagram": "stair", "steps": STAIR["steps"], "to": STAIR["to"]}, "`from` needs a label"
    yield "both stairs", dict(STAIR, levels=OVER["levels"]), "keep one"
    yield "a flat level", {"diagram": "stair", "levels": [at("A", 1), at("B", 1), at("C", 1)]}, "the level never changes"
    n = RIVER["levels"]
    yield "a time for some", of(RIVER, levels=n[:3] + [{"label": "Sun", "value": 1}]), "have no `at`"
    yield "a time that is none", of(RIVER, levels=n[:3] + [told("Sun", "Sunday", 1)]), "is not a day"
    yield "times out of order", of(RIVER, levels=[n[0], n[4], n[2]]), "in the order of time"
    yield "a start nobody reported", of(RIVER, levels=n[3:]), "a line cannot start"
    yield "an accent on no report", of(RIVER, levels=[dict(x, **({"highlight": True} if x["value"] is None else {})) for x in n]), "the accent stands on a report that never came"
    yield "a date with its level forgotten", of(RIVER, levels=n[:3] + [{"label": "Sun"}]), "`value` is not a number"
    yield "words for no gap", of(OVER, unseen="not heard"), "every date has its level"
    yield "two themes highlighted", of(STRATA, themes=[dict(t, highlight=True) for t in STRATA["themes"]]), "more than one highlighted theme"
    yield "a strength of five", of(STRATA, themes=[theme("Supply", 1, 2, 3, 4, 5)] + STRATA["themes"]), "give a strength from 1, faint, to 4, dominant"
    yield "a theme that blinks", of(STRATA, themes=[theme("Supply", 1, None, 3, 4, 4)] + STRATA["themes"]), "disappears between two periods"
    yield "a strength too few", of(STRATA, themes=[theme("Supply", 1, 2)] + STRATA["themes"]), "2 strengths for 5 periods"
    yield "three levels", of(STRATA, levels=["a", "b", "c"]), "four different words"
    yield "a range out of order", of(RANGE, rows=[far("Recall", 8, 38, 36), far("Flood", 1, 3, 9)]), "write them in that order"
    yield "a range off the scale", of(RANGE, rows=[far("Recall", 8, 18, 46), far("Flood", 1, 3, 9)]), "or widen `scale`"
    yield "a limit off the scale", of(RANGE, limit={"value": 60, "label": "We can carry"}), "is off the scale"
    yield "tens from zero", of(WIDE, scale=[0, 20]), "never reaches 0"
    yield "tens for near values", of(WIDE, rows=WIDE["rows"][1:2] + WIDE["rows"][3:4]), "near enough for a plain scale"
    yield "tens on a profile", of(PROFILE, scale=[1, 20], tens=True), "`tens` on a profile"
    q = SIGNS["rows"]
    yield "a stop that is the alert", of(SIGNS, rows=[dict(q[0], alert=2)] + q[1:]), "the stop and the alert are the same"
    yield "a sign nobody watches", of(SIGNS, rows=[dict(q[1], now=40)] + q[2:]), "far on the safe side"
    yield "a sign long past", of(SIGNS, rows=[dict(q[1], now=-40)] + q[2:]), "far past its stop"
    yield "a sign without today", of(SIGNS, rows=[{k: v for k, v in q[1].items() if k != "now"}] + q[2:]), "`now: None` is not a number"
    yield "a day for no dot", of(SIGNS, since="in May", rows=[{k: v for k, v in x.items() if k != "before"} for x in q]), "no row has a `before`"
    yield "a profile with no score", of(PROFILE, rows=[at("Delivery", None), at("Price", None)]), "no row has a score"
    yield "a profile without a mark", {k: v for k, v in PROFILE.items() if k != "limit"}, "a profile without a mark to pass"
    yield "one row", of(PROFILE, rows=PROFILE["rows"][:1]), "1 rows, expected 2 to 12"


def true_time():
    """years on strata stand at their true distance; periods that are not years are steps of one length"""
    import re, diagrams
    out = []
    for ps, want in (([2026, 2029, 2036], 0.3), (["Then", "Now", "Next"], 0.5)):
        svg = diagrams.render(of(STRATA, periods=ps, themes=[theme("Supply", 1, 2, 3), theme("Heat", 2, 3, 4)]), "neutral", "a4", "full")
        x = sorted({float(a) for a, _, b, _ in re.findall(r'<line x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)"', svg) if a == b})
        if len(x) != 3 or abs((x[1] - x[0]) / (x[2] - x[0]) - want) > 0.01: out.append(f"strata, {ps}: ticks at {x}, the second expected at {want:.0%}")
    levels = RIVER["levels"]; day = lambda x: __import__("datetime").datetime.fromisoformat(x["at"])
    span = day(levels[-1]) - day(levels[0]); want = [(day(x) - day(levels[0])) / span for x in levels]
    for fmt, seen in (("a4", 0), ("pocket", 1)):   # every report has its mark on the line of time, and none is joined across the one that never came
        svg = diagrams.render(RIVER, "neutral", fmt, "full", lang="en"); ls = [tuple(map(float, q)) for q in re.findall(r'<line x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)"', svg)]
        rule = ls[0]; along = [(q[seen], q[1 - seen], q[3 - seen]) for q in ls[1:] if abs(q[seen] - q[2 + seen]) < 0.01 and abs(q[1 - seen] - rule[1 - seen]) < 0.01]; marks = sorted({a for a, _, _ in along}); far = marks[-1] - marks[0]
        if len(marks) != len(want) or any(abs((m - marks[0]) / far - w) > 0.01 for m, w in zip(marks, want)): out.append(f"stair, {fmt}: marks at {marks}, wanted at {want}")
        if "no report" not in svg and ">no<" not in svg: out.append(f"stair, {fmt}: the report that never came is not said")
        gap = [marks[0] + far * (want[3] + (want[4] - want[3]) * s) for s in (0.4, 0.6)]
        if any(min(q[seen], q[2 + seen]) < gap[1] and max(q[seen], q[2 + seen]) > gap[0] for q in ls[1:]): out.append(f"stair, {fmt}: a line runs across the report that never came")
    print("\n".join(out) or "ok: years and hours stand at their true distance, and a report that never came breaks the line")
    return bool(out)


if __name__ == "__main__":
    sys.exit(main(SPECS, wrong, PAGES) or true_time())
