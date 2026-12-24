"""Bluewaves — Griffe Studio · the docs are tests: what an agent copies from them must work.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_docs.py

- Every document and block in docs/authoring.md passes the validator as written (template order aside, since
  the guide shows fragments).
- Every chart and diagram YAML in the guide passes its own validator; every other YAML snippet parses.
- docs/pages.md is exactly what tools/gen_reference.py generates from the registry today.
- Every repository path the README and the guide mention exists.
- SKILL.md, the first thing an agent reads, says what the code does: its example document passes the validator whole,
  its table of templates and formats is the registry's, its pinned packages are uv.lock's, its version pyproject's.
- One licence, said the same everywhere: LICENSE is the Apache License 2.0, NOTICE is there, and the README,
  pyproject.toml and SKILL.md all name Apache 2.0.
"""
import os, re, sys, glob, shutil, subprocess, tempfile, filecmp
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL, WORKSHOP, path as find   # (`where` names a snippet's line below)
sys.path.insert(0, os.path.join(SKILL, "core"))
import document as D, charts, diagrams
from test_validator import FRONT, ORDER, assets

GUIDE = os.path.join(SKILL, "docs", "authoring.md")


def fences(text):
    """fenced blocks as (info, body, line), outer fences first; nested ``` inside ```` stay in the body"""
    out, lines, i = [], text.split("\n"), 0
    while i < len(lines):
        m = re.match(r"^(\s*)(`{3,})(.*)$", lines[i])
        if m:
            ind, fence, info = m.group(1), m.group(2), m.group(3).strip()
            j = i + 1
            while j < len(lines) and not re.match(rf"^{ind}{fence}\s*$", lines[j]): j += 1
            body = "\n".join(l[len(ind):] if l.startswith(ind) else l for l in lines[i + 1:j])
            out.append((info, body, i + 1)); i = j + 1; continue
        i += 1
    return out


def skill():
    """SKILL.md against the code it describes"""
    fails, text = [], open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
    blocks = fences(text)
    doc = next((b for i, b, _ in blocks if i == "markdown" and b.lstrip().startswith("---")), None)
    chart = next((b for i, b, _ in blocks if i == "yaml" and "type: bar" in b), None)
    if not doc or not chart: return ["SKILL.md: the example document or its chart is missing"]
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "assets"))
        for name in re.findall(r"\(assets/([\w.-]+\.yaml)", doc): open(os.path.join(d, "assets", name), "w", encoding="utf-8").write(chart + "\n")
        p = os.path.join(d, "document.md"); open(p, "w", encoding="utf-8").write(doc + "\n")
        fails += [f"SKILL.md: its example document fails: {i.msg}" for i in D.check(p)]
    # the table of templates: every template, with the formats the registry gives it
    said = {m.group(1): [f.strip() for f in m.group(2).replace(" or ", " ").split(",")] for m in re.finditer(r"(?m)^\| `(\w+)` \| [^|]+ \| ([a-z0-9, ]+?) \|$", text) if m.group(1) in D.TEMPLATES}
    for name, t in D.TEMPLATES.items():
        real = [f for f, o in D.FORMATS.items() if o in t]
        if said.get(name) != real: fails.append(f"SKILL.md: template `{name}` is listed with formats {said.get(name)}, the registry gives {real}")
    lock = open(os.path.join(SKILL, "uv.lock"), encoding="utf-8").read()
    for name, ver in re.findall(r"([\w-]+)==([\w.]+)", text):
        m = re.search(rf'name = "{re.escape(name)}"\nversion = "([^"]+)"', lock)
        if not m or m.group(1) != ver: fails.append(f"SKILL.md: pins {name}=={ver}, uv.lock has {m.group(1) if m else 'no such package'}")
    v = re.search(r'(?m)^\s*version: "([^"]+)"', text); pv = re.search(r'(?m)^version = "([^"]+)"', open(os.path.join(SKILL, "pyproject.toml"), encoding="utf-8").read())
    if not v or not pv or v.group(1) != pv.group(1): fails.append(f"SKILL.md: version {v.group(1) if v else None}, pyproject.toml {pv.group(1) if pv else None}")
    return fails


def licence():
    """the licence an agent, an installer and a reader each see is the one in LICENSE"""
    read = lambda rel: open(find(rel), encoding="utf-8").read() if os.path.exists(find(rel)) else ""
    fails = []
    text = read("LICENSE")
    if not text.lstrip().startswith("Apache License\n                           Version 2.0") or "END OF TERMS AND CONDITIONS" not in text: fails.append("LICENSE: not the whole Apache License 2.0")
    if "Bluewaves" not in read("NOTICE"): fails.append("NOTICE: missing, or not naming Bluewaves; Apache 2.0 redistributions carry it")
    pyproject = read("pyproject.toml")
    if not re.search(r'(?m)^license = "Apache-2.0"$', pyproject): fails.append('pyproject.toml: license is not "Apache-2.0"')
    # no build backend reads these (a virtual project), so this is their only check
    m = re.search(r"(?m)^license-files = \[(.*)\]$", pyproject)
    globs = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    if not {"LICENSE", "NOTICE"} <= set(globs) or not all(glob.glob(os.path.join(SKILL, g)) for g in globs): fails.append("pyproject.toml: license-files must name LICENSE and NOTICE, and every pattern match a file")
    if not re.search(r"(?m)^license: Apache-2.0$", read("SKILL.md").split("\n---", 1)[0]): fails.append("SKILL.md: its frontmatter license is not Apache-2.0")
    section = re.search(r"(?ms)^## Licen[cs]e\n(.*?)(?=^## |\Z)", read("README.md"))
    # the workshop README sits beside the skill, not in it: its links must reach the skill's own LICENSE and NOTICE
    links = dict(re.findall(r"\[([^\]]+)\]\(([^)\s]+)\)", section.group(1))) if section else {}
    target = lambda label: os.path.normpath(os.path.join(WORKSHOP, links.get(label, "?")))
    if target("Apache 2.0") != os.path.join(SKILL, "LICENSE"): fails.append("README.md: its licence section does not name Apache 2.0, linked to the skill's LICENSE")
    if target("NOTICE") != os.path.join(SKILL, "NOTICE"): fails.append("README.md: its licence section does not link the skill's NOTICE")
    return fails


def main():
    fails, n = [], 0
    text = open(GUIDE, encoding="utf-8").read()
    with tempfile.TemporaryDirectory() as d:
        assets(d)
        for info, body, line in fences(text):
            where = f"docs/authoring.md:{line}"
            if info == "markdown" and ("```griffe" in body or body.lstrip().startswith("---")):
                doc = body if body.lstrip().startswith("---") else "---\n" + yaml.safe_dump(FRONT, sort_keys=False) + "---\n\n" + body
                doc = doc.replace("assets/owners.svg", "assets/chart.yaml").replace("assets/closing.yaml", "assets/chart.yaml")
                p = os.path.join(d, "document.md"); open(p, "w", encoding="utf-8").write(doc)
                issues = [i for i in D.check(p) if not any(s in i.msg for s in ORDER)]
                n += 1
                for i in issues: fails.append(f"{where}: the guide's example fails: {i.msg}")
            elif info == "markdown" and body.strip().startswith("!["):
                n += 1   # an inline figure: its syntax is exercised by the examples
            elif info == "yaml":
                n += 1
                try: spec = yaml.safe_load(body)
                except yaml.YAMLError as e: fails.append(f"{where}: YAML does not parse: {e}"); continue
                if isinstance(spec, dict) and "diagram" in spec: errs = diagrams.validate(spec)
                elif isinstance(spec, dict) and spec.get("type") in ("bar", "column", "line"): errs = (diagrams.measured(spec) or charts).validate(spec)
                else: errs = []
                fails += [f"{where}: {e}" for e in errs]
    # the generated reference is current
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "pages.md")
        subprocess.run([sys.executable, os.path.join(WORKSHOP, "tools", "gen_reference.py"), out], check=True, capture_output=True)
        if not filecmp.cmp(out, os.path.join(SKILL, "docs", "pages.md"), shallow=False):
            fails.append("docs/pages.md is out of date: run tools/gen_reference.py (it writes the skill's docs/pages.md)")
    fails += skill()
    fails += licence()
    # paths the README, the skill and the guides point at
    for doc in ("README.md", "SKILL.md", "docs/authoring.md", "docs/catalogue.md", "docs/design-standard.md", "docs/engine.md", "docs/toolchain.md", "docs/brands.md"):
        for path in set(re.findall(r"`((?:core|tools|docs|examples|templates|brands|tests)/[\w./-]+)`", open(find(doc), encoding="utf-8").read())):
            path = path.rstrip(".")
            if "<" in path or "*" in path: continue
            if not os.path.exists(find(path)): fails.append(f"{doc}: mentions `{path}`, which does not exist")
    print("\n".join(fails) if fails else f"ok: {n} snippets in the guide, the reference is current, the skill says what the code does, one licence, every path exists")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
