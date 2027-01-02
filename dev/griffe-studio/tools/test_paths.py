"""Bluewaves — Griffe Studio · lines that lead somewhere: path, calls, owners and causes (core/paths.py).

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_paths.py [--sheets DIR] [--only NAME]

The same suite as tools/test_answers.py, over its own drawings: what the check refuses, each drawing at its least, its
most and its longest in every format, place and language, and the pages of every template, built and audited.
"""
import copy, os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_answers import ALL, PAPER, main

def ask(question, yes, no, **k): return dict(k, question=question, answers=[dict(yes, answer=True), dict(no, answer=False)])
def act(act, note=None, **k): return dict(act=act, **({} if note is None else {"note": note}), **k)
def role(role, within=None, by=None, calls=(), **k): return dict(role=role, **({} if within is None else {"within": within}), **({} if by is None else {"by": by}), **({"calls": list(calls)} if calls else {}), **k)
def cause(cause, *why, **k): return dict(cause=cause, **({"from": list(why)} if why else {}), **k)
def own(name, *o, **k): return dict(name=name, **({} if not o else {"owner": o[0], "share": o[1]} if len(o) == 2 else {"owners": dict(zip(o[::2], o[1::2]))}), **k)
def of(spec, **k): return dict(copy.deepcopy(spec), **k)

PATH = dict(diagram="path", **ask("Is anyone hurt?", ask("Is the site safe?", act("Call 112, then stay", "at once"), act("Leave, call 112", "at once", highlight=True)), ask("Can it stop supply?", act("Warn the crisis team", "within 1 hour"), act("Log it", "no deadline"))))
MEET = dict(diagram="path", **ask("Is anyone hurt?", ask("Is the site safe?", act("Call 112, then stay", "at once"), act("Warn the crisis team", "within 1 hour", highlight=True)), ask("Can it stop supply?", act("Warn the crisis team", "within 1 hour"), act("Log it", "no deadline"))))
def chain(n, k=1): return ask(f"Is stage {k} complete?", chain(n, k + 1) if k < n else act("Send the order"), act(f"Stop at stage {k}", "same day"))
def full(n, k="A"): return ask(f"Is {k} ready?", *(full(n - 1, k + x) if n > 1 else act(f"Act on {k}{x}") for x in "12"))
CALLS = dict(diagram="calls", **role("Site manager", calls=[role("Crisis lead", "15 min", "phone", [role("Board", "2 hours", "phone"), role("Customers", "after the board")], highlight=True), role("Buyer", "1 hour", "email"), role("Safety officer")]))
OWNERS = dict(diagram="owners", names=[own("Holding"), own("Services", "Holding", 100), own("Port company", "Holding", 60, "Partner", 40, highlight=True), own("Partner")])
GROUP = dict(diagram="owners", names=[own("Holding"), own("Services", "Holding", 100), own("Logistics", "Services", 80), own("Repairs", "Services", 100), own("Port company", "Holding", 60, "Harbour city", 40, highlight=True), own("Harbour city"), own("Ferry line", "Harbour city", 100)])
CAUSES = {"diagram": "causes", "effect": "We miss orders", "from": [cause("The line stops", cause("One supplier", cut="a second supplier"), cause("No spare stock")), cause("Late payments")]}

MAYBE = dict(diagram="calls", **{"or": "First mate"}, **role("Ship’s master", calls=[role("Coastguard", "at once", "radio"), dict(role("Shore desk", "5 min", "phone", highlight=True, calls=[role("Ramp crew", None, "radio"),
    dict(role("Chief engineer", None, "phone"), **{"if": "she cannot steer"}), dict(role("Director on call", "15 min", "phone", calls=[dict(role("Families’ line", "30 min", "phone"), **{"if": "someone is hurt"}), role("Insurer", None, "mail")]), **{"or": "Head of crews"})]), **{"or": "gatehouse"})]))
SPECS = {
    "path": (PATH, ALL), "path that meets": (MEET, ALL),
    "path, one act on branches apart": (dict(diagram="path", **ask("Is anyone hurt?", ask("Is the site safe?", act("Warn the crisis team", highlight=True), act("Leave, call 112")), ask("Can it stop supply?", act("Warn the crisis team"), act("Log it")))), ALL),
    "path, one act three times in a row": (dict(diagram="path", **ask("Is anyone hurt?", act("Warn the crisis team", "within 1 hour", highlight=True), ask("Can it stop supply?", act("Warn the crisis team", "within 1 hour"), ask("Is it public?", act("Warn the crisis team", "within 1 hour"), act("Log it", "no deadline"))))), ALL),
    "path, three branches meet": (dict(diagram="path", **ask("Is anyone hurt?", ask("Is the site safe?", act("Call 112"), act("Warn the team")), ask("Can it stop supply?", act("Warn the team"), act("Warn the team")))), ALL),
    "path, one question": (dict(diagram="path", **ask("Is anyone hurt?", act("Call 112", highlight=True), act("Log it"))), ALL),
    "path, three in a row": (dict(diagram="path", **chain(3)), ALL),
    "path, four in a row": (dict(diagram="path", **chain(4)), PAPER),
    "path, every branch of three": (dict(diagram="path", **full(3)), "a4 letter"),
    "path, long words": (dict(diagram="path", **ask("Does the incident stop deliveries to customers today?", ask("Has the other warehouse enough stock?", act("Deliver from the other warehouse", "tell customers the same day"), act("Call every customer in person", "the sales director, before noon", highlight=True)), act("Record it in the register", "reviewed every Monday morning"))), PAPER),
    "path, long for a slide": (dict(diagram="path", **ask("Does it stop deliveries today?", ask("Has another warehouse the stock?", act("Deliver from there", "tell customers today"), act("Call every customer", "sales, before noon", highlight=True)), act("Record it in the register", "read every Monday"))), ALL),
    "path, its own answers": (dict(diagram="path", question="How long is the delay?", answers=[dict(answer="under a day", act="Log it"), dict(answer="longer", act="Warn the customer", highlight=True)]), ALL),
    "calls": (CALLS, ALL),
    "calls, two": (dict(diagram="calls", **role("Site manager", calls=[role("Crisis lead", "15 min")])), ALL),
    "calls, twelve": (dict(diagram="calls", **role("Site manager", calls=[role(f"Lead {k}", "15 min", "phone", [role(f"Team {k}{j}", "1 hour", "email") for j in (1, 2)]) for k in "ABC"] + [role("Safety officer"), role("Press office", "2 hours")])), "a4 letter"),
    "calls, a line of three": (dict(diagram="calls", **role("Site manager", calls=[role("Crisis lead", "15 min", calls=[role("Board", "2 hours", highlight=True)])])), ALL),
    "calls, a line of four": (dict(diagram="calls", **role("Site manager", calls=[role("Crisis lead", "15 min", calls=[role("Director", "1 hour", calls=[role("Board", "2 hours", highlight=True)])])])), PAPER),
    "calls, another first": (dict(diagram="calls", by="radio", **role("Site manager", calls=[dict(role("Crisis lead", None, "phone"), first=True), role("Safety officer", "1 hour")])), "a4 letter pocket s169"),
    "calls, on a condition": (MAYBE, "a4 letter pocket"),
    "calls, on a condition, short": (dict(diagram="calls", **{"or": "First mate"}, **role("Master", calls=[role("Coastguard", "at once", "radio"), dict(role("Engineer", None, "phone"), **{"if": "she cannot steer"}), role("Shore desk", "5 min", highlight=True)])), "a4 letter pocket s169"),
    "calls, one on a condition": (dict(diagram="calls", **role("Master", calls=[dict(role("Engineer", "5 min"), **{"if": "she cannot steer", "or": "Second engineer"})])), "a4 letter pocket s169"),
    "calls, a start with its delay": (dict(diagram="calls", within="5 min", by="radio", **role("Site manager", calls=[role("Crisis lead", "15 min")])), "a4 letter pocket s169"),
    "calls, long words": (dict(diagram="calls", **role("Night shift site manager", calls=[role("Head of crisis response", "within thirty minutes", "phone and message", highlight=True), role("Regional purchasing team lead", "before the next shift", "email")])), ALL),
    "owners": (OWNERS, ALL), "owners, a group": (GROUP, ALL),
    "owners, four levels": (of(GROUP, names=[own("Family trust"), own("Holding", "Family trust", 100)] + GROUP["names"][1:]), PAPER),
    "owners, a joint venture twice": (dict(diagram="owners", names=[own("Holding"), own("Ferry line", "Holding", 50, "Partner", 50), own("Port company", "Holding", 60, "Partner", 40, highlight=True), own("Partner")]), ALL),
    "owners, two": (dict(diagram="owners", names=[own("Holding"), own("Services", "Holding", 100)]), ALL),
    "owners, no shares": (dict(diagram="owners", names=[own("Holding"), own("Partner"), dict(name="Services", owners={"Holding": None, "Partner": None})]), ALL),
    "owners, two shared": (dict(diagram="owners", names=[own("North fund"), own("Port company", "North fund", 50, "Harbour city", 50), own("Harbour city"), own("Ferry line", "Harbour city", 70, "Island bank", 30, highlight=True), own("Island bank")]), ALL),
    "owners, two shared and others": (dict(diagram="owners", names=[own("Holding"), own("Services", "Holding", 100), own("Port company", "Holding", 60, "City", 40, highlight=True), own("Yard", "Holding", 50, "City", 50), own("City"), own("Ferry line", "City", 100)]), PAPER),
    "causes": (CAUSES, ALL),
    "causes, two": ({"diagram": "causes", "effect": "We miss orders", "from": [cause("One supplier"), cause("No spare stock", cut="a month of stock")]}, ALL),
    "causes, three meet": ({"diagram": "causes", "effect": "We miss orders", "from": [cause("One supplier"), cause("No spare stock"), cause("Late payments", cut="a monthly review")]}, ALL),
    "causes, a line": ({"diagram": "causes", "effect": "We miss orders", "from": [cause("The line stops", cause("Parts run out", cause("One supplier")), cut="spare stock")]}, PAPER),
    "causes, a middle one cut": ({"diagram": "causes", "effect": "We miss orders", "from": [cause("The line stops", cause("One supplier"), cause("No spare stock"), cut="a second line"), cause("Late payments")]}, ALL),
    "causes, uneven": ({"diagram": "causes", "effect": "We miss orders", "from": [cause("The line stops", cause("One supplier", cut="a second supplier"), cause("No spare stock"), cause("No warning")), cause("People leave", cause("Low pay"))]}, ALL),
    "causes, nine": ({"diagram": "causes", "effect": "We miss orders", "from": [cause(f"Site {k} stops", cause(f"Cause {k}1"), cause(f"Cause {k}2")) for k in "ABC"]}, PAPER),
    "causes, long words": ({"diagram": "causes", "effect": "Customers leave for a competitor", "from": [cause("Deliveries come two weeks late", cause("Only one supplier is approved", cut="a second supplier in May"), cause("Nobody watches the stock")), cause("Complaints wait for an answer")]}, ALL),
}
PAGES = {"path": "Two answers decide who gets the call", "path that meets": "Two branches lead to one team", "calls": "The site manager makes three calls", "owners, a group": "Two owners share the port company", "causes": "One action breaks the chain"}


def wrong():
    """(what is wrong, the spec, what the check must say)"""
    yield "three answers", of(PATH, answers=PATH["answers"] + [dict(act("Wait"), answer="maybe")]), "a third answer is one more question"
    yield "an answer that leads nowhere", of(PATH, answers=[dict(answer=True), dict(act("Wait"), answer=False)]), "needs a question or an act"
    yield "an act and a question", of(PATH, answers=[dict(PATH["answers"][0], act="Wait"), PATH["answers"][1]]), "an act and a question"
    yield "the same answer twice", of(PATH, answers=[PATH["answers"][0], PATH["answers"][0]]), "the same answer twice"
    yield "five questions deep", dict(diagram="path", **chain(5)), "more than 4 questions in a row"
    yield "two acts highlighted", dict(diagram="path", **ask("Is it safe?", act("Stay", highlight=True), act("Leave", highlight=True))), "more than one highlighted act"
    yield "a condition on the start", dict(diagram="calls", **{"if": "it rains"}, **role("A", calls=[role("B")])), "the one who starts"
    yield "a condition said twice", dict(diagram="calls", **role("A", calls=[dict(role("B"), **{"if": "if it rains"})])), "leave the word out"
    yield "a condition that is a yes", dict(diagram="calls", **role("A", calls=[dict(role("B"), **{"if": True})])), "needs its words"
    for said in ("first", "First", " first. "):   # read as "calls first" under the one who is called: the opposite (C110)
        yield f"alerted “{said}”", dict(diagram="calls", **role("Coordinator", calls=[role("Alert team", said), role("Board", "1 hour")])), "Alert team: `within: first` does not say whether they call or are called"
    yield "the one who starts, “first”", dict(diagram="calls", **role("Coordinator", "first", calls=[role("Alert team", "first alert")])), "write `first: true`"
    yield "two who call first", dict(diagram="calls", first=True, **role("A", calls=[dict(role("B"), first=True)])), "more than one role calls first"
    yield "a long question", of(PATH, question="Is there anyone on the site who may be hurt?"), "more than 8 words"
    yield "a role without a name", of(CALLS, calls=[{"within": "15 min"}]), "a role has no name"
    yield "one role", dict(diagram="calls", role="Site manager"), "1 role, expected 2 to 12"
    yield "calls in words", of(CALLS, calls="Board"), "is not a list of roles"
    yield "an unknown owner", of(OWNERS, names=OWNERS["names"][:3]), "“Partner” is not in `names`"
    yield "shares over a hundred", of(OWNERS, names=[own("A"), own("B"), own("C", "A", 60, "B", 50)]), "add up to 110%"
    yield "three owners", of(OWNERS, names=[own("A"), own("B"), own("D"), dict(name="C", owners={"A": 30, "B": 30, "D": 40})]), "draw two at most"
    yield "a name that owns itself", of(OWNERS, names=[own("A", "B", 100), own("B", "A", 100)]), "owns itself"
    yield "a name twice", of(OWNERS, names=OWNERS["names"] + [own("Services")]), "is named twice"
    yield "nobody owns", of(OWNERS, names=[own("A"), own("B")]), "nobody owns anybody"
    yield "no effect", {"diagram": "causes", "from": CAUSES["from"]}, "the chain has no effect"
    yield "two cuts", {"diagram": "causes", "effect": "We miss orders", "from": [cause("A", cut="x"), cause("B", cut="y")]}, "keep the one action"
    yield "one cause", {"diagram": "causes", "effect": "We miss orders", "from": [cause("A")]}, "1 cause, expected 2 to 9"


def one_column():
    """the lines of two owners who meet on a name stand on one column, a gap between them"""
    import re, diagrams
    out = []
    for fmt in ("s169", "a4", "letter"):
        svg = diagrams.render(GROUP, "neutral", fmt, "full", room=600)
        lines = [tuple(map(float, m)) for m in re.findall(r'<line x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)"', svg)]; up = sorted({round(a, 1) for a, _, b, _ in lines if a == b})
        twice = [(a, b) for a in lines for b in lines if a < b and a[1] == a[3] == b[1] == b[3] and min(a[2], b[2]) - max(a[0], b[0]) > 0.5]
        if twice: out.append(f"owners, a group, {fmt}: a line is drawn twice, {twice[0]}")
        if len(up) != 2: out.append(f"owners, a group, {fmt}: vertical lines at {up}, two columns expected")
    print("\n".join(out) or "ok: two owners' lines stand on one column")
    return bool(out)


if __name__ == "__main__":
    sys.exit(main(SPECS, wrong, PAGES) or one_column())
