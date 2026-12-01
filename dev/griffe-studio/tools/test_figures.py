"""Bluewaves — Griffe Studio · charts and diagrams at their limits, in every format and slot.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.14 python dev/griffe-studio/tools/test_figures.py

Every chart type and diagram form is drawn at its smallest and largest accepted size, with the longest labels
the validators allow, in every format and every slot (column, full, half, exhibit). No label may be clipped by
its drawing or sit on another label (gate 13), and every size must be a step of the format's type scale.
"""
import os, re, sys, itertools
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import charts, diagrams, scale

W = "each responsible owner writes one short note before the meeting then records the decision".split()
def words(n): return " ".join(itertools.islice(itertools.cycle(W), n)).capitalize()

SPECS = {
    "bar-max": {"type": "bar", "unit": "days", "items": [{"label": words(8), "value": 3 + i, **({"highlight": True} if i == 2 else {})} for i in range(12)]},
    "bar-6": {"type": "bar", "unit": "days", "items": [{"label": words(8), "value": 3 + i} for i in range(6)]},
    "column-max": {"type": "column", "unit": "%", "items": [{"label": words(2), "value": 10 + 7 * i} for i in range(12)]},
    "column-6": {"type": "column", "unit": "%", "items": [{"label": words(2), "value": 10 + 7 * i, **({"highlight": True} if i == 3 else {})} for i in range(6)]},   # two-line labels at slide size
    "column-min": {"type": "column", "items": [{"label": "Shared", "value": 9}, {"label": "Single", "value": 4, "highlight": True}]},
    "line-max": {"type": "line", "unit": "%", "series": {"label": words(6)}, "items": [{"label": f"W{i}", "value": 30 + i} for i in range(1, 25)]},
    "line-min": {"type": "line", "items": [{"label": "Q1", "value": 1}, {"label": "Q2", "value": 3}, {"label": "Q3", "value": 2}]},
    "flow-max": {"diagram": "flow", "steps": [{"label": words(4), "note": words(8)} for _ in range(7)]},
    "flow-min": {"diagram": "flow", "steps": [{"label": "Before"}, {"label": "After", "highlight": True}]},
    "cycle-max": {"diagram": "cycle", "centre": words(4), "steps": [{"label": words(4), "note": words(8)} for _ in range(6)]},
    "cycle-min": {"diagram": "cycle", "steps": [{"label": "Try"}, {"label": "Measure"}, {"label": "Adjust"}]},
    "tree-max": {"diagram": "tree", "root": words(4), "branches": [{"label": words(4), "leaves": [words(8)] * 2} for _ in range(6)]},
    "tree-deep": {"diagram": "tree", "root": words(4), "branches": [{"label": words(4), "leaves": [words(8)] * 5} for _ in range(2)]},
    "tree-min": {"diagram": "tree", "root": "Practice", "branches": [{"label": "Rule"}, {"label": "Log"}]},
}


def main():
    fails, n = [], 0
    for name, spec in SPECS.items():
        errs = diagrams.validate(spec) if "diagram" in spec else charts.validate(spec)
        if errs: fails.append(f"{name}: the validator refuses the test spec: {errs[0]}"); continue
        for fmt in scale.FORMATS:
            ok = set(scale.FORMATS[fmt]["scale"].values()) | set(scale.roles(fmt).values())
            for slot in ("column", "full", "half", "exhibit"):
                svg = diagrams.render(spec, "neutral", fmt, slot) if "diagram" in spec else charts.chart(spec, "neutral", fmt, slot)
                n += 1
                for txt in charts.frame_issues(svg): fails.append(f"{name} {fmt} {slot}: {txt}")
                for size in set(re.findall(r'font-size="([\d.]+)"', svg)):
                    if not any(abs(float(size) - o) < 0.06 for o in ok): fails.append(f"{name} {fmt} {slot}: {size} pt is off the type scale")
    print("\n".join(fails) if fails else f"ok: {n} drawings, every label inside its frame and on the scale")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
