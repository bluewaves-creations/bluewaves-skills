"""Bluewaves — Griffe Studio · a name is measured, not counted, and a refusal says what fits.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_names.py

In every drawing that holds names, in every format: a name of five words is drawn where it has room; a name far too long
is refused, with about how many letters it may have; and the same name cut to that many letters is drawn. A refusal
whose advice does not work sends its reader round in circles.
"""
import copy, os, re, sys
from concurrent.futures import ProcessPoolExecutor
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_risk import BRAND, DRIFT, LEDGER, MAP, MOVES, RANKS, TEN
import test_answers as answers, test_moves as moves, test_paths as paths
import diagrams, scale

FIVE = "Late boats at the quay"   # five short words
LONG = "The deliveries that arrive late at every site because one supplier alone has been approved for the part that everything else in the plan waits for this year"
FLOW = {"diagram": "flow", "steps": [{"label": "Listen"}, {"label": "Name the owner"}, {"label": "Decide"}]}
TREE = {"diagram": "tree", "root": "One owner", "branches": [{"label": "Rule", "leaves": ["One name"]}, {"label": "Proof", "leaves": ["A log"]}, {"label": "Habit", "leaves": ["Each week"]}]}


def first(spec, *path):
    """how to put a name in a drawing: a function that gives the drawing with it"""
    def put(name):
        s = copy.deepcopy(spec); at = s
        for k in path[:-1]: at = at[k]
        at[path[-1]] = name; return s
    return put


def cases():
    yield "terrain", first(dict(MAP, risks=TEN[:6]), "risks", 1, "label")
    yield "drift", first(dict(DRIFT, risks=MOVES[:4]), "risks", 1, "label")
    yield "ledger", first(dict(LEDGER, areas=LEDGER["areas"][:2], risks=RANKS[:4]), "risks", 1, "label")
    two = {"diagram": "owners", "names": [{"name": "Holding"}, {"name": "Services", "owner": "Holding", "share": 100}, {"name": "Transport", "owner": "Holding", "share": 60}]}
    for name, spec, path in (("levels", answers.THREE, ("rows", 0, "label")), ("measure", answers.SCORES, ("rows", 0, "label")), ("span lane", answers.SPAN, ("lanes", 0, "label")),
                             ("range", moves.RANGE, ("rows", 0, "label")), ("profile", moves.PROFILE, ("rows", 0, "label")), ("strata", moves.STRATA, ("themes", 0, "label")), ("stair", moves.STAIR, ("steps", 0, "label")), ("signs", moves.SIGNS, ("rows", 0, "label")),
                             ("calls", paths.CALLS, ("calls", 0, "role")), ("owners", two, ("names", 1, "name")), ("causes", paths.CAUSES, ("from", 0, "cause"))):
        yield name, first(spec, *path)
    yield "flow", first(FLOW, "steps", 1, "label")
    yield "cycle", first(dict(FLOW, diagram="cycle"), "steps", 1, "label")
    yield "tree", first(TREE, "branches", 1, "label")


def one(name):
    put = dict(cases())[name]; fails = []; n = refused = 0
    for fmt in scale.FORMATS:
        for slot in ("full", "column") if fmt != "s169" else ("full",):
            where = f"{name}, {fmt} {slot}"; room = scale.room(fmt) if slot == "full" else None; n += 1
            def draw(label):
                spec = put(label); said = diagrams.validate(spec)
                if said: return "the check: " + said[0]
                try: diagrams.render(spec, BRAND, fmt, slot, room=room); return None
                except diagrams.Refused as e: return str(e)
            said = draw(FIVE)
            if said and (slot == "full" and fmt in ("a4", "letter") or "letters" not in said): fails.append(f"{where}: “{FIVE}” is refused: {said}")
            said = draw(LONG)
            if said is None: continue   # (its place takes even this)
            refused += 1; most = re.search(r"to about (\d+) letters", said)
            if not most: fails.append(f"{where}: a long name is refused without how long it may be: {said}"); continue
            cut = LONG[: int(int(most[1]) * 0.92)].rsplit(" ", 1)[0]; again = draw(cut)
            if again: fails.append(f"{where}: told {most[1]} letters, and “{cut}” ({len(cut)}) is refused still: {again}")
    return n, refused, fails


def main():
    names = [n for n, _ in cases()]
    with ProcessPoolExecutor(4) as pool: got = list(pool.map(one, names))
    fails = [f for g in got for f in g[2]]
    print("\n".join(fails) if fails else f"ok: {len(names)} drawings in {sum(g[0] for g in got)} places, five words drawn, {sum(g[1] for g in got)} long names refused with a length that fits")
    return 1 if fails else 0


if __name__ == "__main__": sys.exit(main())
