"""Bluewaves — Griffe Studio · brand contract: every brand found keeps it (core/brand.py says what the contract is).

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_brand.py [brand ...]      (all brands when none is named)
"""
import os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import brand as brands

check = brands.contract

if __name__ == "__main__":
    sys.exit(brands.main(sys.argv[1:]))
