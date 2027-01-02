"""Bluewaves — Griffe Studio · the measured drawings beside risk: a limit, a plan (core/plots.py), levels, measure and
span (core/levels.py, core/parts.py, core/span.py).

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_answers.py [--sheets DIR] [--only NAME]

- what the check refuses: a wrong file for each rule, named with its fix;
- each drawing at its least, an ordinary, its most and its longest content, in every format, place and language: drawn
  without a finding of the white space rules (tools/drawings.py), or refused with what to change;
- the drawings on the pages of every template that takes a figure, built and audited.

`--sheets DIR` also writes the built pages as PNG, in colour and in grey, for the jury (docs/design-standard.md).
`--only NAME` draws the cases whose name starts so, and nothing else. GRIFFE_BRANDS and GRIFFE_BRAND run it all in another brand.
"""
import itertools, copy, os, re, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_risk import BRAND, FRONT, OPEN, PARA, draw
import pymupdf, yaml
import build, diagrams, document, scale
from pen import Refused

ALL, PAPER = "a4 letter pocket s169", "a4 letter pocket"
def it(label, value, plan=None, **k): return dict(label=label, value=value, **({} if plan is None else {"plan": plan}), **k)
def row(label, levels=None, **k): return dict(label=label, **({} if levels is None else {"levels": levels}), **k)

LIMIT = {"type": "bar", "unit": "days", "limit": {"value": 10, "label": "We accept"}, "items": [it("Harbour", 14, highlight=True), it("Depot", 11), it("Field", 7), it("North", 6), it("South", 4)]}
PLAN = {"type": "bar", "unit": "days", "items": [it("Audits", 12, 9, highlight=True), it("Contracts", 10, 11), it("Training", 8, 8), it("Systems", 6, 10), it("Recalls", 3, 4)]}
MONTHS = "January February March April May June July August September October November December".split()
LINE = {"type": "line", "unit": "%", "limit": {"value": 55, "label": "We stop at"}, "items": [it(m, v, q) for m, v, q in zip(MONTHS, (30, 33, 31, 36, 39, 43, 46, 51), (30, 32, 34, 36, 38, 40, 42, 44))]}
BLANKS = {"diagram": "levels", "levels": ["Severe", "High", "Watch", "Low"], "criteria": ["Icy ramp", "Fog", "Night landing", "Swell", "Worn lines"], "unseen": "to inspect", "never": "no evening boat, so no night landing",
    "rows": [row("Hestry", ["Severe", "Watch", "High", "Severe", "Watch"], highlight="Swell"), row("Orlasund", ["High", "Severe", "High", "Watch", "Low"]), row("Marrowick", ["Watch", "High", "Watch", "High", None]),
             row("Brae Lodd", ["Low", None, "–", "High", "Watch"]), row("Pennisk", ["Watch", "Watch", "Low", "Low", "High"]), row("Ixholm", [None, "Low", "–", "Low", "Low"])]}
LEVELS = {"diagram": "levels", "levels": ["none", "partial", "good", "proven"], "criteria": ["Policy", "Training", "Testing", "Records"], "empty": "not reviewed yet",
          "rows": [row("Harbour", ["good", "none", "partial", "good"], highlight="Training"), row("Depot", ["proven", "partial", "none", "partial"]), row("Field", ["good", "good", "partial", "proven"]),
                   row("North", ["partial", None, "good", "good"]), row("South"), row("Office", ["proven", "good", "good", "proven"])]}
MORE = [row(x, ["good", "good", "partial", "proven"]) for x in ("Quay", "Mill", "Tower", "Garage", "Annex", "Archive")]
def score(label, *values, **k): return dict(label=label, values=list(values), total=sum(v for v in values if v is not None), **k)
def job(label, start, end, state, **k): return dict(label=label, **{"from": start, "to": end}, state=state, **k)
def lane(label, *work): return dict(label=label, work=list(work))
MEASURE = {"diagram": "measure", "parts": ["Quality", "Delivery", "Cost", "Ethics"], "most": 10,
           "rows": [score("Field", 5, 8, 6, 3), score("Harbour", 9, 6, 4, 2), score("Depot", 4, 3, 9, 1, highlight="Cost"), score("North", 6, 4, 2, 2), score("South", 3, 5, 1, 4), score("Office", 2, 2, 3, None)]}
def cut(r, key): return dict(r, **({key: r[key][:3]} if r.get(key) else {}), **({"total": sum(x for x in r[key][:3] if x)} if key == "values" else {}))
THREE = dict(LEVELS, criteria=LEVELS["criteria"][:3], rows=[cut(r, "levels") for r in LEVELS["rows"]])
SCORES = dict(MEASURE, parts=["Works", "Time", "Cost"], rows=[{k: v for k, v in cut(r, "values").items() if k != "highlight"} for r in MEASURE["rows"]])
PORTS = {"diagram": "measure", "parts": ["Critical", "Watch", "Low", "Not scored"], "absent": "Not scored", "rows": [score("Tarnsey", 9, 12, 14, 2, highlight="Critical"), score("Skarnwick", 3, 11, 19, 1), score("Brannoch Head", 2, 8, 16, 4),
    score("Vennermouth", 1, 6, 15, 0), score("Little Fennet, Skerries", 1, 3, 5, 12), score("Corriesound", 0, 5, 13, 1)]}
MEET = {"diagram": "span", "from": "2030-06", "to": "2034-12", "due": "applies", "lanes": [
    {"label": "Quiet Kettle Act", "from": "2030-06", "to": "2031-05", "done": 75, "due": "2031-06-01"}, {"label": "Stove Door Rule", "from": "2031-09", "to": "2032-04", "due": "2032-01-01"},
    {"label": "Clear Enamel Order", "from": "2030-10", "to": "2032-02", "done": 30, "due": "2032-06-01"}, {"label": "Repair Label", "from": "2031-06", "to": "2032-03", "due": "2032-09-01", "slip": "2033-09-01"},
    {"label": "Spare Parts Decree", "from": "2032-01", "to": "2032-12", "due": "2033-07-01", "slip": "2034-07-01"}, {"label": "Returned Boxes Levy", "from": "2033-03", "to": "2033-11", "due": "2034-01-01"}]}
CASH = {"type": "line", "unit": "M€", "assumes": "at this pace", "limit": {"value": 2.5, "label": "Floor"}, "items": [dict(label=l, plan=q, **{"value" if k < 7 else "expected": v}) for k, (l, v, q) in enumerate(zip(
    ("Q1 2025", "Q2 2025", "Q3 2025", "Q4 2025", "Q1 2026", "Q2 2026", "Q3 2026", "Q4 2026", "Q1 2027"), (6, 5.5, 4.9, 4.2, 3.6, 3.2, 2.9, 2.6, 2.3), (6, 5.4, 4.9, 4.5, 4.2, 4.1, 4.2, 4.5, 4.9)))]}
LOSS = {"type": "line", "unit": "%", "x": {"label": "Loss in a year", "unit": "million"}, "limit": {"at": 25, "value": 5, "label": "we accept"}, "names": {"value": "with the plan", "plan": "today"},
    "items": [{"at": a, "value": v, "plan": q} for a, v, q in ((15, 11.2, 26.8), (20, 5.7, 15.1), (25, 3.2, 8.8), (30, 1.9, 5.3), (40, 0.7, 2.2))]}
SPAN = {"diagram": "span", "from": "2027-01", "to": "2028-12", "today": "2027-06-12",
        "lanes": [lane("Contracts", job("Renew", "2027-01", "2027-05", "done"), job("Second source", "2027-09", "2028-04", "not ready", gate="signed", owner="Legal")), lane("Audits", job("Three sites", "2027-07", "2028-01", "ready", gate="report")),
                  lane("Systems", job("Supplier portal", "2027-08", "2028-08", "not ready", gate="live")), lane("People", job("Training", "2028-01", "2028-06", "not ready"))]}
RUNNING = {"type": "bar", "unit": "days", "items": [dict(it(n, v, highlight=n == "Harbour") if n == "Harbour" else it(n, v), running=r) for n, v, r in (("Harbour", 14, 14), ("Depot", 11, 25), ("Field", 7, 32), ("North", 6, 38), ("South", 4, 42))]}
def plain(spec): return dict(spec, items=[{k: v for k, v in i.items() if k != "plan"} for i in spec["items"]])
def of(spec, **k): return dict(copy.deepcopy(spec), **k)

SPECS = {   # name: (spec, the formats that must draw it on a page of its own)
    "limit": (LIMIT, ALL),
    "limit, two bars": (of(LIMIT, items=LIMIT["items"][:2]), ALL),
    "limit, twelve bars": (of(LIMIT, items=LIMIT["items"] + [it(f"Site {k}", v) for k, v in zip("ABCDEFG", (12, 10, 9.5, 9, 8, 3, 0))]), PAPER),
    "limit, long labels": (of(LIMIT, items=[dict(i, label=f"{i['label']} and its suppliers abroad") for i in LIMIT["items"]]), ALL),
    "limit, far beyond": (of(LIMIT, limit={"value": 40, "label": "The contract allows"}), ALL),
    "limit, close to every end": (of(LIMIT, items=[it("Harbour", 10), it("Depot", 9.8), it("Field", 9), it("North", 10.2, highlight=True)]), ALL),
    "limit, columns": (of(LIMIT, type="column"), ALL),
    "limit, columns close to it": (of(LIMIT, type="column", items=[it("Harbour", 10), it("Depot", 9.4), it("Field", 8.6), it("North", 10.6, highlight=True)]), ALL),
    "limit, twelve columns": (of(LIMIT, type="column", unit="", items=[it(m[:3], v) for m, v in zip(MONTHS, (4, 6, 7, 9, 11, 14, 12, 9, 8, 8, 6, 5))]), PAPER),
    "plan": (PLAN, ALL),
    "plan, two bars": (of(PLAN, items=PLAN["items"][:2]), ALL),
    "plan, twelve bars": (of(PLAN, items=PLAN["items"] + [it(f"Site {k}", v, v + 1) for k, v in zip("ABCDEFG", range(2, 9))]), PAPER),
    "plan, columns": (of(PLAN, type="column"), ALL),
    "plan, money": (of(PLAN, unit="€", names={"value": "Spent", "plan": "Budget"}, items=[dict(i, value=i["value"] * 1250, plan=i["plan"] * 1250) for i in PLAN["items"]]), "a4 letter s169"),
    "running total": (RUNNING, ALL),
    "running total, columns, money": (of(RUNNING, type="column", unit="€", names={"value": "Spent"}, items=[dict(i, value=i["value"] * 1250, running=i["running"] * 1250) for i in RUNNING["items"]]), ALL),
    "running total, cents": (of(RUNNING, items=[it("Harbour", 1.45, running=1.45), it("Depot", 1.25, running=2.7), it("Field", 0.85, running=3.55)]), ALL),
    "measure, cents": (of(MEASURE, parts=["Quality", "Cost"], most=None, rows=[score("Field", 7.25, 2.2), score("Harbour", 4, 4.05)]), ALL),
    "line, plan ends on the limit": (of(LINE, limit={"value": 44, "label": "We stop at"}), ALL),
    "line, plan and limit": (LINE, ALL),
    "line, limit alone": (plain(LINE), ALL),
    "line, plan alone": ({k: v for k, v in LINE.items() if k != "limit"}, ALL),
    "line, expected": (CASH, ALL),
    "line, expected, no plan": (plain(CASH), ALL),
    "line, expected, no limit": ({k: v for k, v in CASH.items() if k != "limit"}, ALL),
    "line, expected, rising": (of(LINE, assumes="with two more sites", items=LINE["items"][:5] + [dict({k: v for k, v in i.items() if k != "value"}, expected=i["value"]) for i in LINE["items"][5:]]), ALL),
    "line, expected, one step": (of(CASH, items=CASH["items"][:8]), ALL),
    "line, limit at a point": (LOSS, ALL),
    "line, limit at a point, from high": (of(LOSS, items=[{"at": 10, "value": 24, "plan": 38}] + LOSS["items"]), PAPER),
    "line, limit at a point, one line": (of(LOSS, names={"value": "today"}, items=[{k: v for k, v in i.items() if k != "plan"} for i in LOSS["items"]]), ALL),
    "line, limit at a point, rising": (of(LOSS, x={"label": "Hours of outage", "unit": "hours"}, limit={"at": 24, "value": 30, "label": "we can lose"}, items=[{"at": a, "value": v, "plan": q} for a, v, q in ((0, 0, 0), (4, 2, 5), (12, 9, 18), (24, 22, 41), (48, 38, 70), (72, 45, 88))]), ALL),
    "line, three points": (of(LINE, items=LINE["items"][:3]), ALL),
    "line, from zero": (of(LINE, items=[it(m, v, q) for m, v, q in zip(MONTHS, (0, 8, 14, 25, 31, 40, 48, 60), (0, 7, 14, 21, 28, 35, 42, 49))]), ALL),
    "line, all ends together": (of(LINE, items=[dict(i, plan=i["value"] + 1) for i in LINE["items"]], limit={"value": 53, "label": "We stop at"}), ALL),
    "line, named, with its series": (of(LINE, series={"label": "Share of the yearly budget spent"}, names={"value": "spent", "plan": "budget"}), ALL),
    "line, two years of months": (of(LINE, items=[it(f"M{k}", 30 + k * 0.9, 30 + k) for k in range(1, 25)]), PAPER),
    "levels": (LEVELS, "a4 letter s169"),
    "levels, three criteria": (THREE, ALL),   # as many as a phone reads at its small size
    "levels, two red in a row": (of(THREE, rows=[row("Harbour", ["none", "partial", "none"], highlight=["Policy", "Testing"])] + THREE["rows"][1:]), ALL),
    "levels, two red in a column": (of(THREE, rows=[row("Harbour", ["good", "none", "partial"], highlight="Training"), row("Depot", ["partial", "none", "good"], highlight="Training"), row("Field", ["good", "good", "partial"])]), ALL),
    "levels, least": (of(LEVELS, levels=["no", "partly", "yes"], criteria=["Policy", "Training"], rows=[row("Harbour", ["yes", "no"]), row("Depot", ["partly", "yes"])]), ALL),
    "levels, one criterion": (of(LEVELS, criteria=["Policy"], rows=[row("Harbour", ["good"]), row("Depot", ["partial"]), row("Field", ["none"], highlight="Policy")]), ALL),
    "levels, two kinds of blank": (BLANKS, "a4 letter"),
    "levels, two kinds of blank, four": (of(BLANKS, criteria=["Ice", "Fog", "Night", "Swell"], rows=[dict(q, levels=q["levels"][:4]) for q in BLANKS["rows"]]), ALL),
    "levels, eight rows": (of(LEVELS, rows=LEVELS["rows"] + MORE[:2]), "a4 letter s169"),
    "levels, eight rows of three": (of(THREE, rows=[cut(r, "levels") for r in LEVELS["rows"] + MORE[:2]]), ALL),
    "levels, twelve by six": (of(LEVELS, criteria=LEVELS["criteria"] + ["Audit", "Backup"], rows=[dict(r, **({"levels": r["levels"] + ["good", "none"]} if r.get("levels") else {})) for r in LEVELS["rows"] + MORE]), "a4 letter"),
    "measure": (MEASURE, "a4 letter s169"),
    "measure, three parts": (SCORES, ALL),
    "measure, six by four": (PORTS, "a4 letter s169"),
    "measure, six by four, of forty": (of(MEASURE, rows=[dict(q, label=l) for q, l in zip(MEASURE["rows"], ("Tarnsey", "Skarnwick", "Brannoch Head", "Vennermouth", "Little Fennet", "Corriesound"))]), "a4 letter s169"),
    "measure, two kinds of blank": (of(MEASURE, most=None, never="no quay there, so no delivery", unseen="to score", rows=[dict(score("Field", 5, 8, 6, 3)), dict(label="Harbour", values=[9, "–", 4, 2], total=15), score("Depot", 4, 3, None, 1), score("Office", 2, 2, 3, 6)]), "a4 letter"),
    "measure, two by two": (of(MEASURE, parts=["Quality", "Cost"], most=None, rows=[score("Field", 5, 6), score("Harbour", 9, 4)]), ALL),
    "measure, twelve rows": (of(MEASURE, rows=MEASURE["rows"] + [score(x, 3, 4, 5, k) for k, x in enumerate(("Quay", "Mill", "Tower", "Garage", "Annex", "Archive"))]), "a4 letter"),
    "measure, large numbers": (of(MEASURE, most=None, parts=["Wages", "Rent", "Energy"], rows=[score("Harbour", 1250, 480, 310), score("Depot", 980, 720, 205), score("Field", 610, None, 90)]), ALL),
    "measure, long names": (of(MEASURE, rows=[dict(r, label=f"{r['label']} and suppliers") for r in MEASURE["rows"]]), "a4 letter"),
    "span": (SPAN, ALL),
    "span, days to meet": (MEET, ALL),
    "span, days to meet, today": (of(MEET, today="2032-02-10"), ALL),
    "span, days to meet, none late": (of(MEET, today="2031-11-10", lanes=[l for l in MEET["lanes"] if l["label"] != "Stove Door Rule"]), ALL),
    "span, days to meet, late at the edge": (of(MEET, to="2032-04", lanes=MEET["lanes"][:2]), ALL),
    "span, days to meet, twelve": (of(MEET, lanes=MEET["lanes"] + [dict(l, label=l["label"].split()[0] + " Two") for l in MEET["lanes"]]), "a4 letter"),
    "span, days to meet, one lane": (of(MEET, lanes=MEET["lanes"][1:2]), ALL),
    "span, one lane": (of(SPAN, lanes=SPAN["lanes"][:1]), ALL),
    "span, without today": ({k: v for k, v in SPAN.items() if k != "today"}, ALL),
    "span, ten on a slide": (of(SPAN, lanes=SPAN["lanes"] + [lane("Sites", job("Survey", "2027-01", "2027-03", "done"), job("Works", "2027-08", "2028-06", "not ready")), lane("Finance", job("Budget", "2027-02", "2027-05", "done"), job("Audit", "2028-03", "2028-05", "ready"))]), ALL),
    "span, twenty": (of(SPAN, lanes=[lane(f"Site {n}", job("Survey", "2027-01", "2027-04", "done"), job("Works", "2027-09", "2028-05", "not ready", gate="open")) for n in range(1, 11)]), "a4 letter"),
    "span, two months": (of(SPAN, **{"from": "2027-03", "to": "2027-04", "today": "2027-03-20"}, lanes=[lane("Move", job("Pack", "2027-03-01", "2027-03-12", "done"), job("Ship", "2027-03-22", "2027-04-09", "ready", gate="signed", owner="Legal"))]), ALL),
    "span, five years": (of(SPAN, to="2031-12"), "a4 letter"),
    "span, at the edge": (of(SPAN, lanes=[lane("Systems", job("Supplier portal", "2028-09", "2028-12", "not ready", gate="live", owner="IT")), lane("People", job("Training", "2028-11", "2028-12", "not ready"))]), ALL),
    "line, past its limit": (of(LINE, limit={"value": 45, "label": "We stop at"}), ALL),
    "measure, ordinary names": (of(MEASURE, rows=[dict(r, label=f"{r['label']} depot") for r in MEASURE["rows"][:3]] + [dict(MEASURE["rows"][5], label="Entrepôt du port")]), "a4 letter s169"),
    "measure, accents": (of(MEASURE, parts=["Éthique", "Coût", "État"], rows=[score("Port", 5, 8, 2.5), score("Dépôt", 4, 3, 0)]), ALL),
    "span, one lane, two pieces, no today": ({k: v for k, v in of(SPAN, lanes=[lane("Contracts", job("Renew", "2027-01", "2027-05", "done"), job("Sign", "2027-09", "2028-04", "not ready"))]).items() if k != "today"}, ALL),
    "span, ten years": (of(SPAN, to="2036-12", lanes=[lane("Sites", job("Works", "2028-01", "2033-05", "not ready"))]), ALL),
    "span, from mid-month": (of(SPAN, **{"from": "2027-01-15", "to": "2027-06"}, today="2027-03-10", lanes=[lane("Sites", job("Works", "2027-02-01", "2027-05", "ready"))]), ALL),
    "span, two days of work": (of(SPAN, lanes=[lane("Contracts", job("Sign", "2027-06-11", "2027-06-13", "not ready")), lane("Audits", job("Survey", "2027-09-01", "2027-09-02", "ready"))]), ALL),
    "span, overlaps in a lane": (of(SPAN, lanes=[lane("Systems", job("Portal", "2027-02", "2027-10", "not ready", gate="live"), job("Data", "2027-04", "2027-12", "ready"), job("Training", "2027-07", "2028-03", "not ready", gate="signed"))]), ALL),
    "span, five lanes of two": (of(SPAN, lanes=[lane(x, job("Survey", "2027-01", "2027-04", "done", gate="report"), job("Works", "2027-09", "2028-05", "not ready", gate="open")) for x in ("Quay", "Mill", "Tower", "Garage", "Annex")]), "a4 letter s169"),
    "levels, long words": (of(LEVELS, levels=["not started", "under way", "in place", "checked twice"], rows=[row("Suppliers of raw materials", ["in place", "not started", "under way", "checked twice"]), row("Depot", ["in place", None, "in place", "in place"])]), "a4 letter"),
}


def wrong():
    """(what is wrong, the spec, what the check must say)"""
    b, l, v = LIMIT, LINE, LEVELS; r = v["rows"]
    yield "a limit without words", of(b, limit={"value": 10}), "`limit` needs its value and its words"
    yield "a limit as a number", of(b, limit=10), "`limit` needs its value and its words"
    yield "a long limit", of(b, limit={"value": 10, "label": "We would rather not go"}), "more than 4 words"
    yield "a plan for some", of(PLAN, items=PLAN["items"][:2] + [it("Training", 8)]), "items[3] (Training) has no plan"
    yield "a running total that does not add up", of(RUNNING, items=[dict(i, running=i["running"] + (n == 2)) for n, i in enumerate(RUNNING["items"])]), "add up to 32, and `running` says 33"
    yield "a running total of thousandths", of(RUNNING, items=[it("Harbour", 1.455, running=1.455), it("Depot", 1.25, running=2.705)]), "more than 2 decimals"
    yield "a running total for some", of(RUNNING, items=RUNNING["items"][:2] + [it("Field", 7)]), "items[3] (Field) has no running total"
    yield "a running total and a limit", of(RUNNING, limit=LIMIT["limit"]), "keep the one the page is about"
    yield "a running total on a line", of(RUNNING, type="line"), "a running total on a line"
    yield "a plan in words", of(PLAN, items=[it("Audits", 12, "nine"), it("Contracts", 10, 11)]), "is not a number"
    yield "a limit and a plan on bars", of(PLAN, limit=b["limit"]), "keep the one the page is about"
    yield "a value below zero", of(b, items=[it("A", -2), it("B", 3)]), "below zero"
    yield "nothing but zeros", of(b, items=[it("A", 0), it("B", 0)]), "say it in a sentence"
    yield "a name for nothing", of(PLAN, names={"target": "Goal"}), "`names` renames"
    yield "two points", of(l, items=l["items"][:2]), "expected 3 to 24"
    yield "two levels", of(v, levels=["no", "yes"]), "3 to 5 different words"
    yield "a yes without its quotes", of(v, levels=[False, "partly", True]), "needs its quotes"
    yield "seven criteria", of(v, criteria=list("ABCDEFG")), "split the table by theme"
    yield "thirteen rows", of(v, rows=r + MORE + MORE[:1]), "one table per subject"
    yield "a row too short", of(v, rows=[row("Harbour", ["good"])] + r[1:]), "one per criterion"
    yield "an unknown level", of(v, rows=[row("Harbour", ["good", "fair", "good", "good"])] + r[1:]), "“fair” is not one of the levels"
    yield "a dash that is not explained", {k: q for k, q in BLANKS.items() if k != "never"}, "the page must say why"
    yield "a reason without its dash", of(v, never="no evening boat"), "there is none"
    yield "a part that is not one", of(MEASURE, absent="Speed"), "is not one of the parts"
    yield "an accent on nothing", of(v, rows=[row("Harbour", ["good", None, "good", "good"], highlight="Training")] + r[1:]), "names no level to show"
    yield "two accents of two levels", of(v, rows=[r[0], dict(r[1], highlight="Policy")]), "hold different levels, none and proven"
    yield "two accents, two rows, two columns", of(v, rows=[r[0], dict(r[1], highlight="Testing")]), "several rows and several columns"
    m, t = MEASURE, SPAN
    c, l = CASH["items"], LOSS["items"]
    yield "expected without what it rests on", {k: v for k, v in CASH.items() if k != "assumes"}, "say it in 1 to 5 words"
    yield "expected before what happened", of(CASH, items=c[:3] + c[7:] + c[3:5]), "put the expected values last"
    yield "expected on bars", of(CASH, type="bar"), "`expected` on bars"
    yield "a value and an expected one", of(CASH, items=c[:-1] + [dict(c[-1], value=2)]), "has a value and an expected one"
    yield "assumes nothing", of(LINE, assumes="at this pace"), "`assumes` without an expected value"
    yield "a limit where no point stands", of(LOSS, limit=dict(LOSS["limit"], at=22)), "no point stands at the limit"
    yield "points out of order", of(LOSS, items=l[::-1]), "not in order"
    yield "lines without names", {k: v for k, v in LOSS.items() if k != "names"}, "each line is named where it is read"
    yield "a scale without its name", {k: v for k, v in LOSS.items() if k != "x"}, "the scale has no name"
    d = MEET["lanes"]; wants = lambda **k: of(MEET, lanes=[dict(d[0], **k)] + d[1:])
    yield "a day to meet that is a month", wants(due="2031-06"), "write the whole date"
    yield "a day to meet off the scale", wants(due="2036-01-01"), "outside the scale"
    yield "a slip that comes first", wants(slip="2031-01-01"), "is not after `due`"
    yield "a slip without its day", of(MEET, lanes=[{k: v for k, v in d[3].items() if k != "due"}] + d[:2]), "a `slip` without a `due`"
    yield "due before it starts", wants(due="2030-06-01"), "is due before it starts"
    yield "a state beside a day to meet", wants(state="done"), "write how much is done"
    yield "more than all of it done", wants(done=120), "from 0 to 100"
    yield "days to meet in a lane of several", of(MEET, lanes=[lane("Systems", dict(job("Portal", "2031-01", "2031-06", "ready"), due="2031-07-01"))] + d), "a lane is one piece of work"
    yield "a name for a day no lane has", of(SPAN, due="applies"), "no lane has one"
    yield "five parts", of(m, parts=list("ABCDE")), "group the smallest parts"
    yield "a wrong total", of(m, rows=[dict(m["rows"][0], total=23)] + m["rows"][1:]), "add up to 22, and the total says 23"
    yield "no total", of(m, rows=[{"label": "A", "values": [1, 2, 3, 4]}] + m["rows"][1:]), "write `total: 10`"
    yield "a part beyond its most", of(m, rows=[score("A", 12, 1, 1, 1)] + m["rows"][1:]), "from 0 to 10"
    yield "a value too few", of(m, rows=[score("A", 1, 2)] + m["rows"][1:]), "one per part"
    yield "a row with nothing", of(m, rows=[score("A", None, None, None, None)] + m["rows"][1:]), "has no value"
    yield "no scale of time", of(t, to=None), "`from` and `to` need two months"
    yield "a day that does not exist", of(t, today="2027-02-31"), "not a day of the scale"
    yield "work that ends before it starts", of(t, lanes=[lane("A", job("B", "2027-05", "2027-02", "ready"))]), "a start and a later end"
    yield "work off the scale", of(t, lanes=[lane("A", job("B", "2026-05", "2027-02", "ready"))]), "outside the scale"
    yield "an unknown state", of(t, lanes=[lane("A", job("B", "2027-05", "2027-07", "late"))]), "done, ready or not ready"
    yield "done in the future", of(t, lanes=[lane("A", job("B", "2027-05", "2027-09", "done"))]), "ends after today"
    yield "an owner of nothing", of(t, lanes=[lane("A", job("B", "2027-05", "2027-09", "ready", owner="IT"))]), "an owner without a gate"
    yield "an empty lane", of(t, lanes=[lane("A")]), "a label and its work"
    yield "nothing known", of(v, rows=[row("A"), row("B")]), "nothing is known yet"


def check(fails, specs, wrong):
    n = 0
    for name, spec, want in wrong():
        n += 1; said = diagrams.measured(spec).validate(spec)
        if not any(want in s for s in said): fails.append(f"{name}: the check says {said or 'nothing'}, wanted “{want}”")
        if any(" → " not in s for s in said): fails.append(f"{name}: a message without its fix: {said}")
    for name, (spec, _) in specs.items():
        said = diagrams.measured(spec).validate(spec)
        if said: fails.append(f"{name}: the check refuses it: {said[0]}")
    return n


PAGES = {"limit": "Two sites pass our limit", "limit, columns": "Two sites pass our limit", "plan": "Audits run three days over plan", "line, plan and limit": "Costs are close to our limit", "levels, three criteria": "Two controls are missing", "measure, three parts": "Depot is best on cost", "span": "Three pieces of work are not ready", "running total": "Two sites make most delays"}


def pages(fails, specs, shown, sheets=None):
    """the drawings where a reader meets them: every template that takes a figure, in its formats"""
    n = 0
    with tempfile.TemporaryDirectory() as tmp:
        for t, head in list(OPEN.items()) + [("proposition on slides", "")]:
            n += 1; slide = t in ("deck", "proposition on slides"); d = os.path.join(tmp, t.replace(" ", "-")); os.makedirs(os.path.join(d, "assets")); body = head
            for k, (name, title) in enumerate(shown.items()):
                yaml.safe_dump(specs[name][0], open(os.path.join(d, "assets", f"{k}.yaml"), "w", encoding="utf-8"), sort_keys=False)
                if t != "brief": body += f"```griffe figure\nvariant: single\ntitle: {title}\nimage: assets/{k}.yaml\nalt: {title}, by site\n" + ("source: Site reviews, 2026\n" if not slide and k % 2 else "") + "```\n\n"
                if not slide and (t != "brief" or k == 0): body += PARA + f"![{title}](assets/{k}.yaml)\n\n" + PARA
            path = os.path.join(d, "document.md"); open(path, "w", encoding="utf-8").write(FRONT.format(t=t.split()[0], f="s169" if slide else "a4, letter, pocket", b=BRAND) + body)
            for i in document.check(path):
                if "image" in i.msg or ".yaml" in i.msg: fails.append(f"a {t}: the check refuses it: {i.msg}")
            try: built = build.build(path, quiet=True, check=False)
            except SystemExit as e: fails.append(f"a {t}: the build refuses it: {e}"); continue
            for r in built:
                for s in r["stops"]: fails.append(f"a {t}, {r['fmt']}: {s}")
                for k, p in enumerate(pymupdf.open(r["pdf"]) if sheets else [], 1):
                    for grey, cs in (("", pymupdf.csRGB), ("-grey", pymupdf.csGRAY)): p.get_pixmap(dpi=144, colorspace=cs).save(os.path.join(sheets, f"{re.sub(r'[^a-z0-9]+', '-', t)}-{r['fmt']}-{k}{grey}.png"))
    return n


def main(specs, wrong, shown):
    """one suite over some drawings: core/paths.py has its own (tools/test_paths.py)"""
    fails = []; a = sys.argv[1:]; sheets = a[a.index("--sheets") + 1] if "--sheets" in a else None
    if sheets: os.makedirs(sheets, exist_ok=True)
    if "--only" in a:   # one drawing's cases while it is being made; the suite is the whole
        want = a[a.index("--only") + 1]; names = [n for n in specs if n.startswith(want)]
        with ProcessPoolExecutor(6) as pool: fails = [f for _, _, said in pool.map(draw, names, *zip(*(specs[n] for n in names))) for f in said]
        print("\n".join(fails) if fails else f"ok, but only {len(names)} cases of {len(specs)}, and no page built"); return 1 if fails else 0
    wrongs = check(fails, specs, wrong)
    with ProcessPoolExecutor(6) as pool:
        parts = pool.map(draw, specs, *zip(*specs.values())); docs = pages(fails, specs, shown, sheets); parts = list(parts)
    drawn, refused = (sum(p[k] for p in parts) for k in (0, 1)); fails += [f for p in parts for f in p[2]]
    print("\n".join(fails) if fails else f"ok: {wrongs} wrong files named, {drawn} places ({refused} refused with what to change, the others drawn without a finding), {docs} documents built")
    return 1 if fails else 0


def on_its_rule():
    """a limit at one point: its tick crosses its rule, wherever the lines pass (W1 to W9 see two marks, not that they belong together)"""
    fails, n = [], 0
    for name in [k for k in SPECS if "limit at a point" in k]:
        for fmt in ("a4", "letter", "pocket", "s169"):
            try: svg = diagrams.render(SPECS[name][0], "neutral", fmt, "full", room=scale.room(fmt))
            except Refused: continue   # (judged above)
            ls = [[float(v) for v in re.findall(r'(?:x1|y1|x2|y2)="([-\d.]+)"', l)] for l in re.findall(r"<line [^>]*>", svg)]; n += 1
            rule = next(l for l in ls if l[0] == l[2]); tick = min((l for l in ls if l[1] == l[3]), key=lambda l: l[2] - l[0])
            if not min(rule[1], rule[3]) < tick[1] < max(rule[1], rule[3]): fails.append(f"{name}, {fmt}: the limit's tick is off its rule")
    if not n: fails.append("no limit at a point was drawn: this check saw nothing")
    print("\n".join(fails) if fails else f"ok: {n} limits at a point, each tick on its rule"); return bool(fails)


def on_its_side():
    """a figure's words stand on the side of the limit where its dot is: read before the drawing, they already say the truth"""
    fails, n, refused = [], 0, 0; walk = lambda *v: [dict(label=f"Week {k + 1}", plan=q, **{"value" if k < len(v) - 2 else "expected": x}) for k, (x, q) in enumerate(zip(v, (9, 8.2, 7.6, 7.1, 6.8, 6.9, 7.4, 8)))]
    falls = [("falls to its limit", (9, 8.4, 7.3, 6.1, 5.3, 4.8, 4.3, 3.8), 4.2), ("close over it", (9, 8.4, 7.3, 6.1, 5.3, 4.4, 4, 3.7), 4.2), ("far over it", (9, 8.8, 8.1, 7.6, 7, 6.4, 5.4, 4), 4.2), ("under it, back over", (9, 7, 5.6, 4.4, 3.7, 3.4, 4.1, 4.9), 4.2), ("rises to its limit", (2, 2.6, 3.3, 4.2, 4.9, 5.6, 6.6, 7.4), 6.2)]
    for (name, values, limit), said, plan, fmt in itertools.product(falls, (None, "Spent", "In stock", "Counted sacks"), (True, False), ("a4", "letter", "pocket", "s169")):
        spec = {"type": "line", "unit": "tons", "assumes": "at this pace", "limit": {"value": limit, "label": "Reserve"}, "items": walk(*values), **({"names": {"value": said}} if said else {})}; spec = spec if plan else plain(spec)
        try: svg = diagrams.render(spec, "neutral", fmt, "full", room=scale.room(fmt))
        except Refused as e: refused += 1; fails += [] if " → " in str(e) else [f"{name}, {said}, {fmt}: refused without its fix: {e}"]; continue
        rule = next(float(l[0]) for l in re.findall(r'<line x1="[-\d.]+" y1="([-\d.]+)" x2="[-\d.]+" y2="([-\d.]+)" stroke="#28282D"', svg) if l[0] == l[1]); n += 1
        words = [(float(y), t) for y, t in re.findall(r'<text x="[-\d.]+" y="([-\d.]+)"[^>]*font-weight="500" fill="#28282D"[^>]*>([^<]*)</text>', svg) if "Reserve" not in t and str(limit) not in t]
        if not words: fails.append(f"{name}, {said}, {fmt}: the figure of the last point that happened is not there"); continue
        if any((y < rule) != (values[5] > limit) for y, _ in words): fails.append(f"{name}, {said}, plan {plan}, {fmt}: “{' '.join(t for _, t in words)}” stands on the wrong side of the limit")
        if said and said.lower().split()[-1] not in " ".join(t for _, t in words).replace("\u00a0", " "): fails.append(f"{name}, {said}, {fmt}: its name is gone, and nothing says so")
    for v, q, fmt in itertools.product((3.2, 4.4, 4.8, 5.6), (5.4, 6.4, 8.8), ("a4", "pocket", "s169")):
        spec = copy.deepcopy(LOSS); spec["items"][2].update(value=v, plan=q)
        try: svg = diagrams.render(spec, "neutral", fmt, "full", room=scale.room(fmt))
        except Refused as e: refused += 1; fails += [] if "as a table" in str(e) else [f"a limit at a point, {v}% and {q}%, {fmt}: refused without a way out that always works: {e}"]; continue
        ls = [[float(x) for x in re.findall(r'(?:x1|y1|x2|y2)="([-\d.]+)"', l)] for l in re.findall(r"<line [^>]*>", svg)]; tick = min((l for l in ls if l[1] == l[3]), key=lambda l: l[2] - l[0])[1]; n += 1
        for x in (v, q):
            y = next(float(y) - 0.36 * float(size) for y, size, t in re.findall(r'<text x="[-\d.]+" y="([-\d.]+)"[^>]*font-size="([\d.]+)"[^>]*>([^<]*)</text>', svg) if t.startswith(f"{x}%"))
            if (y < tick + 0.02) != (x > 5) and abs(y - tick) > 0.02: fails.append(f"a limit at a point, {v}% and {q}%, {fmt}: “{x}%” stands on the wrong side of the limit")
    if n < 100: fails.append(f"only {n} drawings were read, {refused} refused: this check saw too little")
    print("\n".join(fails) if fails else f"ok: {n} drawings, each figure on its own side of the limit; {refused} refused, with what to change"); return bool(fails)


if __name__ == "__main__":
    sys.exit(main(SPECS, wrong, PAGES) or on_its_rule() or on_its_side())
