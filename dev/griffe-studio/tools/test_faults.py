"""Bluewaves — Griffe Studio · do the tools see a fault that is there?

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.14 python dev/griffe-studio/tools/test_faults.py

A measuring tool that passes a page it cannot read is worse than no tool (the measure tool once read a display face
it could not resolve as faultless). This test plants one known fault at a time in two clean pages
(tests/faults/faults.typ) and asks each tool for it by name: the control must be clean, and every fault must be
reported under its own criterion. Run it whenever a tool, a font or the engine changes.
"""
import json, os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import typst
import audit, measure, build

T = {"title": "A page under a head", "flow": "Text that runs on",
     "hole": ["One owner for each decision is named", "before", "the meeting and the reasoning is written"],
     "runt": ["The reasoning is written down a day ahead", "of the meeting by the one who owns it and", "decides"],
     "note": "Harbour names one owner before the meeting, writes a one-page note a day ahead and records the call the same "
             "day. Nothing in that practice is specific to the harbour; it is a habit, and a habit can be taught to any team.",
     "figure": "46%", "odd": "A line at a size the scale does not hold",
     "para": "Where one person owns a decision, it closes in half the time. The difference is not effort or skill. It is who "
             "holds the final word, and whether the reasoning is written down before the meeting starts. Shared ownership "
             "feels safer to the people who share it, and in practice each owner waits for the other while the question "
             "returns to the next meeting and the one after it."}
T.update(sub="A heading left behind", first="When the owner is named before the meeting starts, the", rest="question is settled in "
         "the room and the note that records it is short, because the reasoning was written the day before by the one "
         "person who answers for the call and for what follows from it.")
FAULTS = {"q1": "Q1", "q2": "Q2", "q3": "Q3", "q4": "Q4", "q5": "Q5", "q6": "Q6", "q7": "Q7", "q8": "Q8", "t1": "T1", "l1": "L1", "l2": "L2"}


def run():
    out = os.path.join(WORKSHOP, "tests", "faults", "build"); os.makedirs(out, exist_ok=True)
    built = build.build(os.path.join(SKILL, "examples", "proposition", "document.md"), formats=["a4"], out=os.path.join(out, "proposition"), quiet=True)   # the scale and the brand, as data, built beside the fixture: one root holds both
    data = build.rooted(built[0]["pdf"][:-4] + ".json")
    fonts = build.brands.load("neutral").fonts_dir
    fails = []
    for fault in ["none"] + list(FAULTS):
        pdf = os.path.join(out, f"{fault}.pdf")
        typst.compile(os.path.join(WORKSHOP, "tests", "faults", "faults.typ"), output=pdf, root=build._root[0], font_paths=[fonts], ignore_system_fonts=True,
                      sys_inputs={"data": data, "fault": fault, "texts": json.dumps(T)})
        short = " ".join(T["runt"] if fault == "q4" else T["hole"])
        blocks = [[T["title"], False, 1], [short, False, 1], [T["figure"], False, 1], [T["note"], True, 1], [T["odd"], False, 1],
                  [T["flow"], False, 2], [T["sub"], False, 2], [T["first"] + " " + T["rest"], True, 2]] + [[T["para"], True, 2]] * 9
        json.dump({"blocks": blocks, "heads": [T["title"], T["flow"]], "subs": [T["sub"]]}, open(pdf[:-4] + ".structure.json", "w"))
        found = sorted({cid for cid, _, _ in measure.measure(pdf)} | {cid for cid, _ in audit.audit(pdf)[0]})
        want = [] if fault == "none" else [FAULTS[fault]]
        ok = found == want
        print(f"  {'ok' if ok else '✗ '}  {fault:5} planted {want or 'nothing'}, the tools report {found or 'nothing'}")
        if not ok: fails.append(fault)
    print("faults: every planted fault is seen, and only it" if not fails else f"faults: {len(fails)} not seen as planted: {', '.join(fails)}")
    return not fails


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
