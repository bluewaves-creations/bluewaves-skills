"""Bluewaves — Griffe Studio · the package: what leaves the house holds the neutral brand alone.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.14 python dev/griffe-studio/tools/test_package.py

The plugin's skill folder ships whole (Claude Code and the Vercel CLI install it as committed), so every file git holds
in it is one package.KEEP names: nothing of the workshop lands there. A house's own brand is kept outside Griffe
(docs/brands.md) and never shipped: the package an agent installs, and the archive published beside a release, carry
`brands/neutral/` and no other brand, whatever else sits in brands/; and they carry LICENSE and NOTICE, as Apache 2.0
asks of every redistribution. The repository itself holds no other brand either.
"""
import os, shutil, subprocess, sys, tempfile, zipfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
import package


def files():
    """the files git holds in the skill's folder, from its root: what an install copies"""
    return subprocess.run(["git", "-C", SKILL, "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()


def tracked(held):
    """the brands git holds: a house's brand forced past .gitignore would be published with the repository"""
    return sorted({p.split("/")[1] for p in held if p.startswith("brands/") and p.count("/") >= 2})


def main():
    held = files()
    stray = [p for p in held if not any(p == k or p.startswith(k + "/") for k in package.KEEP)]
    if stray:
        print(f"the skill's folder holds {len(stray)} file(s) the package does not name, and an install would copy: " + ", ".join(stray[:12]))
        return 1
    held = tracked(held)
    if held != ["neutral"]:
        print(f"the repository holds the brands {held}: the neutral brand alone is committed")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        # a copy of the tree with a house's brand planted where a careless copy would leave it
        tree = os.path.join(tmp, "tree")
        for rel in package.KEEP:
            src, to = os.path.join(SKILL, rel), os.path.join(tree, rel)
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copytree(src, to) if os.path.isdir(src) else shutil.copy(src, to)
        shutil.copytree(os.path.join(SKILL, "brands", "neutral"), os.path.join(tree, "brands", "acme"))
        dst = package.assemble(os.path.join(tmp, package.NAME), root=tree)
        # a shipped guide naming a file the package lacks (a workshop tool, a test) misleads an agent
        lost = package.dangling(dst)
        out = os.path.join(tmp, "griffe-studio.zip")
        package.archive(dst, out)
        names = zipfile.ZipFile(out).namelist()
        brands = sorted({name.split("/")[2] for name in names if name.startswith(f"{package.NAME}/brands/")})
    if lost:
        print("\n".join(lost))
        return 1
    missing = [f for f in ("LICENSE", "NOTICE") if f"{package.NAME}/{f}" not in names]
    if missing:
        print(f"the package lacks {', '.join(missing)}: Apache 2.0 travels with its licence and its notice")
        return 1
    if brands != ["neutral"]:
        print(f"the package ships the brands {brands}: the neutral brand alone leaves the house")
        return 1
    print("the package holds the neutral brand alone")
    return 0


if __name__ == "__main__":
    sys.exit(main())
