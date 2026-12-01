"""Bluewaves — Griffe Studio · registry tests.

1. Every page has at least one worked example in core/examples.yaml, and every variant is shown.
2. Every example passes the validator in each orientation its page supports.
3. Every example document passes; the broken example fails with exactly the expected issues.
Run: uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_registry.py
"""
import os, sys, yaml
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import where
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import document as d

EXAMPLES = yaml.safe_load(open(os.path.join(SKILL, "core/examples.yaml"), encoding="utf-8"))
fails = []

for page, spec in d.PAGES.items():
    shown = EXAMPLES.get(page)
    if not shown:
        fails.append(f"{page}: no example"); continue
    variants = set(spec.get("variants", {}))
    for i, src in enumerate(shown, 1):
        data = yaml.load(src, Loader=yaml.BaseLoader) or {}
        variants.discard(data.get("variant"))
        for fmt in spec["formats"]:
            orient = "portrait" if fmt == "P" else "landscape"
            blk = d.Block(page, 1, data, 1); blk.keys = {}
            ctx = {"dir": os.path.join(WORKSHOP, "tests"), "orientation": orient, "recipe": ""}
            issues = []; d.check_block(blk, {}, "test", orient, ctx, issues)
            fails += [f"{page} example {i} ({orient}): {x.msg}" for x in issues]
    trivial = {v for v, vs in spec.get("variants", {}).items() if len(vs.get("fields", {})) <= 1}   # nothing to show beyond one field
    if variants - trivial:
        fails.append(f"{page}: no example for variant " + ", ".join(sorted(variants - trivial)))
for page in EXAMPLES:
    if page not in d.PAGES: fails.append(f"examples.yaml: unknown page {page}")

DOCS = where.examples()   # the shipped examples and the workshop's
names = [os.path.basename(f) for f in DOCS]
# one name, one folder: `where.path("examples/<name>")` would find only the skill's twin
fails += [f"examples/{n}: in both the skill and the workshop" for n in sorted({n for n in names if names.count(n) > 1})]
for folder in DOCS:
    name = os.path.basename(folder); issues = d.check(os.path.join(folder, "document.md"))
    if name == "broken":
        if len(issues) != 19: fails.append(f"examples/broken: expected 19 issues, got {len(issues)}")
    elif issues:
        fails += [f"examples/{name}:{x.line} {x.msg}" for x in issues]

print("\n".join(fails) if fails else f"ok: {len(d.PAGES)} pages, {sum(len(v) for v in EXAMPLES.values())} examples, {len(DOCS)} documents")
sys.exit(1 if fails else 0)
