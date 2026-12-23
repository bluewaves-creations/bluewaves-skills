"""Bluewaves — Griffe Studio · the skill, packaged: what an agent needs, and nothing of the workshop.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/package.py
                                              # dev/griffe-studio/dist/griffe-studio/ and its .zip, <version> named

The plugin's skill folder is the skill's source: SKILL.md at its root, the engine in core/ and templates/, the neutral
brand alone (a house's own brand is kept outside and never shipped, whatever sits in brands/), the guides an
agent reads, one example a template. The workshop (tools/, tests/, the design standard and the engine notes, the
examples that are not a template's own) lives in dev/griffe-studio/, outside it; the package also leaves out what a
run leaves in the folder (build output, previews) and any brand but the neutral one.

Before it writes the archive it checks that every path the shipped guides mention is in the package: a guide that
points an agent at a file it does not have is a fault. The archive is reproducible: same input, same bytes.
Exit codes: 0 written, 1 a shipped guide points at a missing file, 2 usage.
"""
import os, re, shutil, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL, WORKSHOP
NAME = "griffe-studio"
KEEP = ["SKILL.md", "LICENSE", "NOTICE", "pyproject.toml", "uv.lock", "scripts/ensure-uv.sh", "core", "templates", "brands/neutral",
        "docs/authoring.md", "docs/pages.md", "docs/catalogue.md", "docs/brands.md", "docs/moving-a-report.md", "docs/long-books.md",
        "examples/report", "examples/proposition", "examples/brief", "examples/letter", "examples/deck", "examples/handout", "examples/editorial"]
SKIP = shutil.ignore_patterns("build", "preview", "__pycache__", ".DS_Store", "*.pyc")


def version():
    return re.search(r'(?m)^\s*version:\s*"([^"]+)"', open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()).group(1)


def assemble(dst, root=SKILL):
    if os.path.isdir(dst): shutil.rmtree(dst)
    for rel in KEEP:
        src, to = os.path.join(root, rel), os.path.join(dst, rel)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        shutil.copytree(src, to, ignore=SKIP) if os.path.isdir(src) else shutil.copy(src, to)
    return dst


def dangling(dst):
    """paths a shipped guide names that the package does not hold (the workshop's tools are named as such, and allowed)"""
    out = []
    for r, _, fs in os.walk(dst):
        for f in fs:
            if not f.endswith(".md") or os.sep + "examples" + os.sep in r + os.sep: continue
            text = open(os.path.join(r, f), encoding="utf-8").read()
            for path in sorted(set(re.findall(r"`((?:core|docs|examples|templates|brands|tests)/[\w./-]+)`", text))):
                if not os.path.exists(os.path.join(dst, path.rstrip("/"))): out.append(f"{os.path.relpath(os.path.join(r, f), dst)}: `{path}` is not in the package")
    return out


def archive(dst, out):
    files = sorted(os.path.relpath(os.path.join(r, f), os.path.dirname(dst)) for r, _, fs in os.walk(dst) for f in fs)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for rel in files:
            info = zipfile.ZipInfo(rel.replace(os.sep, "/"), date_time=(2026, 1, 1, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o644 << 16
            z.writestr(info, open(os.path.join(os.path.dirname(dst), rel), "rb").read())
    return len(files), os.path.getsize(out)


if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__.strip()); sys.exit(0)
    if len(sys.argv) > 1: print("usage: package.py (no arguments)", file=sys.stderr); sys.exit(2)
    dist = os.path.join(WORKSHOP, "dist"); dst = assemble(os.path.join(dist, NAME))
    lost = dangling(dst)
    if lost: print("\n".join(lost)); sys.exit(1)
    out = os.path.join(dist, f"{NAME}-{version()}.zip"); n, size = archive(dst, out)
    print(f"{os.path.relpath(out, WORKSHOP)}: {n} files, {size / 1e6:.1f} MB")
