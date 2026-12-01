"""Bluewaves — Griffe Studio · docs/pages.md, generated from core/pages.yaml and core/templates.yaml.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/gen_reference.py              # writes the skill's docs/pages.md
    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/gen_reference.py other.md     # writes elsewhere (the docs test compares the two)

The reference is never edited by hand, so it cannot drift from the validator."""
import os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import document as d
import yaml
EXAMPLES = yaml.safe_load(open(os.path.join(os.path.dirname(d.CORE), "core", "examples.yaml"), encoding="utf-8"))

def limit(f):
    out = []
    if "words" in f: out.append(f"≤ {f['words']} words" + (f" (≤ {f['words_L']} landscape" + (f", {f['words_L_exhibit']} beside an exhibit" if "words_L_exhibit" in f else "") + (f", {f['words_L_portraits']} with three or more portraits or five or six people" if "words_L_portraits" in f else "") + ")" if "words_L" in f else ""))
    if "chars" in f: out.append(f"≤ {f['chars']} chars")
    it = f.get("items")
    if it:
        lo, hi = it.get("min"), it.get("max")
        rng = f"{lo}–{hi}" if lo and hi else (f"≤ {hi}" if hi else f"≥ {lo}")
        out.append(rng + " items" + (f" (≤ {it['max_L']} landscape)" if "max_L" in it else "") + (f" (≤ {it['max_with_image']} with portraits)" if "max_with_image" in it else ""))
    of = f.get("of")
    if f.get("type") == "list" and isinstance(of, dict) and "type" in of and limit(of):
        inner = limit(of)
        out.append(("cells " + inner.split("each ", 1)[1]) if inner.startswith("each ") else "each " + inner)
    if f.get("type") == "int": out.append(f"{f.get('min')}–{f.get('max') if f.get('max') != 'variant_size' else 'size'}")
    return ", ".join(out)

def rows(fields, prefix=""):
    for k, f in fields.items():
        if isinstance(f, str): f = {"type": f}
        t = f.get("type", "mapping")
        yield f"| `{prefix}{k}` | {t} | {limit(f)} | {'yes' if f.get('required') else ''} |"
        of = f.get("of")
        if t == "list" and isinstance(of, dict) and "type" not in of:
            yield from rows(of, f"{prefix}{k}[].")
        if t == "mapping":
            yield from rows(f.get("fields", {}), f"{prefix}{k}.")

def notes(fields, prefix=""):
    for k, f in fields.items():
        if isinstance(f, str): continue
        if f.get("help"): yield f"- `{prefix}{k}`: {f['help']}"
        of = f.get("of")
        if isinstance(of, dict) and "type" not in of: yield from notes(of, f"{prefix}{k}[].")
        if f.get("type") == "mapping": yield from notes(f.get("fields", {}), f"{prefix}{k}.")

def table(fields):
    n = list(notes(fields))
    return ["| Field | Type | Limit | Required |", "|---|---|---|---|", *rows(fields)] + ([""] + n if n else [])

out = ["# Griffe Studio — Page reference", "",
       f"> Generated from `core/pages.yaml` and `core/templates.yaml` (syntax version {d.SYNTAX}). Do not edit by hand.", "", "---", "",
       "## Contents", "", "- Templates: " + ", ".join(d.TEMPLATES), "- Pages: " + ", ".join(d.PAGES), "",
       "## Templates", ""]
for name, t in d.TEMPLATES.items():
    out += [f"### {name}", "", t["purpose"], ""]
    for o in ("portrait", "landscape"):
        if o in t:
            fm = ", ".join(f"`{k}`" for k, v in d.FORMATS.items() if v == o)
            out.append(f"- **{o.capitalize()}** ({fm}): `{t[o]['recipe']}`")
            if t[o].get("content"): out.append(f"- **Content pages:** " + ", ".join(f"`{c}`" for c in t[o]["content"]))
    for k, v in t.get("variants", {}).items(): out.append(f"- **`{k}` variants:** " + ", ".join(f"`{x}`" for x in v))
    for k, v in t.get("limits", {}).items(): out.append(f"- **At most** {v} `{k}` per document")
    for k, v in t.get("per_section", {}).items(): out.append(f"- **At most** {v} `{k}` page per section (other pages with images do not count)")
    out.append("")
out += ["## Pages", "", "Every block also accepts `id`, an anchor for links such as `[see the plan](#plan)`. Every example below passes the validator.", ""]
for name, p in d.PAGES.items():
    fm = " and ".join({"P": "portrait", "L": "landscape"}[x] for x in p["formats"])
    out += [f"### {name}", "", p["purpose"], "", f"- **Formats:** {fm}"]
    if p.get("flow"): out.append("- **Flow:** markdown written after the block continues on this page")
    if p.get("may_repeat"): out.append("- **May repeat:** two in a row are allowed")
    out.append("")
    if p.get("fields"):
        out += table(p["fields"]) + [""]
    for v, spec in p.get("variants", {}).items():
        only = {"P": " (paper and Pocket only)", "L": " (slides only)"}.get("".join(spec.get("formats", [])), "")
        out += [f"**variant: {v}** — {spec['use']}{only}", ""]
        if spec.get("fields"): out += table(spec["fields"]) + [""]
    if not p.get("fields") and not any(s.get("fields") for s in p.get("variants", {}).values()):
        out += ["No fields.", ""]
    for ex in EXAMPLES.get(name, []):
        out += ["````markdown", f"```griffe {name}", ex.rstrip("\n") if ex else "", "```", "````", ""] if ex else ["````markdown", f"```griffe {name}", "```", "````", ""]
dst = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(d.CORE), "docs", "pages.md")
open(dst, "w", encoding="utf-8").write("\n".join(out))
print(f"{len(d.PAGES)} pages, {len(d.TEMPLATES)} templates → {dst}")
