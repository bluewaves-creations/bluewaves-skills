"""Bluewaves — Griffe Studio · every test, in order, with one verdict.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_all.py [--quick]

--quick skips the two slow suites (building every example, and the limits test).
Exit status 0 only when every suite passes.
"""
import os, subprocess, sys, time
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import WORKSHOP
PY = [sys.executable]

SUITES = [
    ("registry and examples", PY + ["tools/test_registry.py"], False),
    ("validator messages", PY + ["tools/test_validator.py"], False),
    ("docs as tests", PY + ["tools/test_docs.py"], False),
    ("brand contract", PY + ["tools/test_brand.py"], False),
    ("a brand of one's own", PY + ["tools/test_brands.py"], False),
    ("label line breaks", PY + ["tools/test_balance.py"], False),
    ("charts and diagrams", PY + ["tools/test_figures.py"], False),
    ("white space in drawings, never worse", PY + ["tools/test_drawings.py"], False),
    ("the three drawings of risk, in every place", PY + ["tools/test_risk.py"], False),
    ("the other measured drawings, in every place", PY + ["tools/test_answers.py"], False),
    ("paths, calls, owners and causes, in every place", PY + ["tools/test_paths.py"], False),
    ("stairs, strata, ranges, profiles and signs, in every place", PY + ["tools/test_moves.py"], False),
    ("names measured, and refusals whose advice works", PY + ["tools/test_names.py"], False),
    ("an opening prints what its author wrote, true messages", PY + ["tools/test_openings.py"], False),
    ("one text: plain words, and what differs", PY + ["tools/test_text.py"], False),
    ("a page's label, and the build's remarks", PY + ["tools/test_remarks.py"], False),
    ("margin notes, each beside its call", PY + ["tools/test_notes.py"], False),
    ("a book of 200 pages", PY + ["tools/test_book.py"], False),
    ("the tools see planted faults", PY + ["tools/test_faults.py"], False),
    ("tables and ready-made drawings, built", PY + ["tools/test_documents.py"], False),
    ("the package, the neutral brand alone", PY + ["tools/test_package.py"], False),
    ("every example, built strictly", ["bash", "tools/build_all.sh"], True),
    ("measured criteria, never worse", PY + ["tools/test_measures.py"], True),
    ("the fixtures, never worse", PY + ["tools/jigs.py"], True),
]


def main():
    quick = "--quick" in sys.argv
    failed = []
    for name, cmd, slow in SUITES:
        if quick and slow: print(f"–  {name}: skipped (--quick)"); continue
        t = time.time()
        r = subprocess.run(cmd, cwd=WORKSHOP, capture_output=True, text=True)
        out = (r.stdout + r.stderr).strip().splitlines()
        out = [l for l in out if "UV_NATIVE" not in l]
        mark = "✓" if r.returncode == 0 else "✗"
        print(f"{mark}  {name} ({time.time() - t:.0f}s)")
        if r.returncode:
            failed.append(name)
            for l in out[-25:]: print("     " + l)
    print("all suites pass" if not failed else f"{len(failed)} suite(s) failed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
