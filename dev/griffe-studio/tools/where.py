"""Bluewaves — Griffe Studio · where things are: the skill that installs, and the workshop that proves it.

The skill's folder is exactly what an agent installs (the plugin ships it whole), so nothing of the workshop may sit
in it; the workshop lives beside the plugin, in dev/. A path the tools and the docs name (`examples/report`,
`tests/library`, `docs/engine.md`) is written as it always was, from the root of one or the other.
"""
import os, sys
if __name__ == "__main__" and ("--help" in sys.argv[1:] or "-h" in sys.argv[1:]): print(__doc__.strip()); sys.exit(0)

WORKSHOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(WORKSHOP))
SKILL = os.path.join(REPO, "plugins", "griffe-studio", "skills", "griffe-studio")
ROOTS = (SKILL, WORKSHOP)
SHARED = os.path.join(WORKSHOP, "shared-images.txt")


def _pairs():
    """(copy, source) per line: the two paths apart by two spaces or more, or a tab, so a path may hold a space"""
    import re
    pairs = []
    with open(SHARED, encoding="utf-8") as f:
        for n, ln in enumerate(f, 1):
            if not ln.strip() or ln.startswith("#"):
                continue
            fields = re.split(r"\s{2,}|\t", ln.strip())
            if len(fields) != 2: sys.exit(f"shared-images.txt:{n}: want a copy and its source, apart by two spaces")
            pairs.append(tuple(fields))
    return pairs


def _ignored_block():
    """the copies the root .gitignore lists under its shared-images.txt comment, up to the next blank line"""
    lines, inside = [], False
    with open(os.path.join(REPO, ".gitignore"), encoding="utf-8") as f:
        for ln in f:
            if "shared-images.txt" in ln and ln.startswith("#"):
                inside = True
            elif inside and not ln.strip():
                break
            elif inside:
                lines.append(ln.strip())
    return lines


def stock():
    """copy in the workshop's images that are stored once (shared-images.txt), so a public archive carries each
    photograph a single time; a copy already identical is left alone, and a missing source stops every tool. The
    list and the .gitignore block must agree both ways: an unignored copy would be committed again, and an ignored
    copy the list no longer names is a stale file only this machine has, so a fresh clone would fail where it passes"""
    import filecmp, shutil
    pairs = _pairs()
    listed = {f"dev/griffe-studio/{copy}" for copy, _ in pairs}
    ignored = set(_ignored_block())
    if listed - ignored: sys.exit(f"shared-images.txt: add to .gitignore: {', '.join(sorted(listed - ignored))}")
    if ignored - listed:
        sys.exit(f".gitignore names copies shared-images.txt no longer lists; delete them and their lines: "
                 f"{', '.join(sorted(ignored - listed))}")
    for copy, source in pairs:
        src, dst = os.path.join(REPO, source), os.path.join(WORKSHOP, copy)
        if not os.path.isfile(src): sys.exit(f"shared-images.txt: {source} is missing; {copy} cannot be made")
        if not (os.path.isfile(dst) and filecmp.cmp(src, dst, shallow=False)):
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst)


stock()   # every workshop tool imports this module first, so the images are in place before any of them reads one


def path(rel):
    """the file a root-relative path names, in whichever root holds it (the skill's when neither does, so a missing
    file is reported where an agent would look for it)"""
    return next((os.path.join(r, rel) for r in ROOTS if os.path.exists(os.path.join(r, rel))), os.path.join(SKILL, rel))


def rel(p):
    """a file's path from the root that holds it: the names the records (measures.json) were keyed by"""
    p = os.path.abspath(p)
    return next((os.path.relpath(p, r) for r in ROOTS if p.startswith(r + os.sep)), os.path.relpath(p, REPO))


def examples():
    """every example folder, the shipped ones and the workshop's, by name"""
    return sorted((os.path.join(r, "examples", n) for r in ROOTS if os.path.isdir(os.path.join(r, "examples"))
                   for n in os.listdir(os.path.join(r, "examples")) if os.path.isfile(os.path.join(r, "examples", n, "document.md"))),
                  key=os.path.basename)
