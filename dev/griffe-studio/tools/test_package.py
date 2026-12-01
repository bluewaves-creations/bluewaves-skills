"""Bluewaves — Griffe Studio · the package: what leaves the house holds the neutral brand alone.

    uv run python tools/test_package.py

A house's own brand is kept outside Griffe (docs/brands.md) and never shipped: the package an agent installs, and the
archive published beside a release, carry `brands/neutral/` and no other brand, whatever else sits in brands/;
and they carry LICENSE and NOTICE, as Apache 2.0 asks of every redistribution. The repository itself holds no
other brand either.
"""
import os, shutil, subprocess, sys, tempfile, zipfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import package


def tracked():
    """the brands git holds: a house's brand forced past .gitignore would be published with the repository"""
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "brands"], capture_output=True, text=True, check=True).stdout
    return sorted({line.split("/")[1] for line in out.splitlines() if line.count("/") >= 2})


def main():
    held = tracked()
    if held != ["neutral"]:
        print(f"the repository holds the brands {held}: the neutral brand alone is committed")
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        # a copy of the tree with a house's brand planted where a careless copy would leave it
        tree = os.path.join(tmp, "tree")
        for rel in package.KEEP:
            src, to = os.path.join(ROOT, rel), os.path.join(tree, rel)
            os.makedirs(os.path.dirname(to), exist_ok=True)
            shutil.copytree(src, to) if os.path.isdir(src) else shutil.copy(src, to)
        shutil.copytree(os.path.join(ROOT, "brands", "neutral"), os.path.join(tree, "brands", "acme"))
        dst = package.assemble(os.path.join(tmp, package.NAME), root=tree)
        out = os.path.join(tmp, "griffe-studio.zip")
        package.archive(dst, out)
        names = zipfile.ZipFile(out).namelist()
        brands = sorted({name.split("/")[2] for name in names if name.startswith(f"{package.NAME}/brands/")})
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
