"""Bluewaves — Griffe Studio · the package: what leaves the house holds the neutral brand alone.

    uv run python tools/test_package.py

A house's own brand is kept outside Griffe (docs/brands.md) and never shipped: the package an agent installs, and the
archive published beside a release, carry `brands/neutral/` and no other brand, whatever else sits in brands/.
"""
import os, sys, tempfile, zipfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import package


def main():
    with tempfile.TemporaryDirectory() as tmp:
        dst = package.assemble(os.path.join(tmp, package.NAME))
        out = os.path.join(tmp, "griffe-studio.zip")
        package.archive(dst, out)
        brands = sorted({name.split("/")[2] for name in zipfile.ZipFile(out).namelist() if name.startswith(f"{package.NAME}/brands/")})
    if brands != ["neutral"]:
        print(f"the package ships the brands {brands}: the neutral brand alone leaves the house")
        return 1
    print("the package holds the neutral brand alone")
    return 0


if __name__ == "__main__":
    sys.exit(main())
