"""Bluewaves — Griffe Studio · validator corpus: every common mistake gets a precise message, a line and a fix.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_validator.py [-v]

Cases live in tests/validator/cases.yaml. For each, the first issue must contain the expected message and fix,
every issue must point at a line and carry a fix, and a case marked ok must pass. The validator is the agent's
only teacher, so a vague message is a failure here.
"""
import os, sys, shutil, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import document as D

FRONT = {"griffe": 1, "template": "report", "brand": "neutral", "formats": ["a4"], "lang": "en",
         "title": "Validator case", "date": "2026-11-20"}
ORDER = ("cannot come", "ends too early", "pages in a row", "in one section", "only as", "starts with", "must start", "must end")


def assets(d):
    a = os.path.join(d, "assets"); os.makedirs(a, exist_ok=True)
    lib = os.path.join(WORKSHOP, "tests", "library", "assets")
    shutil.copy(os.path.join(lib, "harbour.jpg"), os.path.join(a, "harbour.jpg"))
    shutil.copy(os.path.join(lib, "lea.jpg"), os.path.join(a, "portrait.jpg"))
    shutil.copy(os.path.join(WORKSHOP, "examples", "broken", "assets", "odd.jpg"), os.path.join(a, "odd.jpg"))
    shutil.copy(os.path.join(lib, "closing-time.yaml"), os.path.join(a, "chart.yaml"))
    w = lambda n, s: open(os.path.join(a, n), "w", encoding="utf-8").write(s)
    w("bad-chart.yaml", "type: bar\nitems:\n  - { label: Harbour, value: 4 days }\n  - { label: Field, value: 9 days }\n")
    w("two-highlights.yaml", "type: bar\nitems:\n  - { label: Harbour, value: 4, highlight: true }\n  - { label: Field, value: 9, highlight: true }\n")
    w("lit-a.yaml", "type: bar\nitems:\n  - { label: Harbour, value: 4, highlight: true }\n  - { label: Field, value: 9 }\n")
    w("lit-b.yaml", "type: bar\nitems:\n  - { label: Depot, value: 11, highlight: true }\n  - { label: Office, value: 8 }\n")
    w("cycle-notes.yaml", "diagram: cycle\nsteps:\n  - { label: Try, note: Two weeks }\n  - { label: Measure }\n  - { label: Adjust }\n")
    w("tall.yaml", "type: bar\nitems:\n" + "".join(f"  - {{ label: Each responsible owner writes one short note, value: {i + 3} }}\n" for i in range(12)))
    w("drawing.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10"><rect width="9" height="10" fill="#28282D"/></svg>')
    w("no-value.yaml", "type: bar\nitems:\n  - { label: Harbour, value: 4 }\n  - { label: Field }\n")
    w("broken.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 10"><rect')
    w("sizeless.svg", '<svg xmlns="http://www.w3.org/2000/svg"><rect width="9" height="10" fill="#28282D"/></svg>')
    w("bad-diagram.yaml", "diagram: flow\nsteps:\n" + "".join(f"  - {{ label: Step {i} }}\n" for i in range(1, 10)))


def run(verbose=False):
    cases = yaml.safe_load(open(os.path.join(WORKSHOP, "tests", "validator", "cases.yaml"), encoding="utf-8"))
    fails = []
    with tempfile.TemporaryDirectory() as d:
        assets(d)
        for c in cases:
            fm = dict(FRONT); fm.update(c.get("front") or {})
            path = os.path.join(d, "document.md")
            open(path, "w", encoding="utf-8").write("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True) + "---\n\n" + c["doc"])
            issues = [i for i in D.check(path) if not any(s in i.msg for s in ORDER)]
            name = c["name"]
            if c.get("ok"):
                if issues: fails.append(f"{name}: expected no issues, got: {issues[0].msg}")
                continue
            if not issues:
                fails.append(f"{name}: the validator accepted it"); continue
            first = issues[0]
            if c.get("message") and c["message"] not in first.msg:
                fails.append(f"{name}: message `{first.msg}` lacks `{c['message']}`")
            if c.get("fix") and c["fix"] not in (first.fix or ""):
                fails.append(f"{name}: fix `{first.fix}` lacks `{c['fix']}`")
            for i in issues:
                if not isinstance(i.line, int) or i.line < 1: fails.append(f"{name}: an issue has no line: {i.msg}")
                if not i.fix: fails.append(f"{name}: an issue has no fix: {i.msg}")
            if verbose: print(f"{name}:\n   " + "\n   ".join(i.text("document.md") for i in issues))
    return cases, fails


if __name__ == "__main__":
    cases, fails = run("-v" in sys.argv)
    print("\n".join(fails) if fails else f"ok: {len(cases)} cases, each with its message, line and fix")
    sys.exit(1 if fails else 0)
