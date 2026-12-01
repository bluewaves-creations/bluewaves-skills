"""Bluewaves — Griffe Studio · the measured criteria never get worse.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_measures.py [--update]

Reads every example and library PDF already built (tools/build_all.sh), measures it (core/measure.py) and compares
each document's count of misses per criterion with tests/measures.json. A count that rises fails the test and lists
the new misses; a count that falls is reported, and --update writes the new, lower baseline. The baseline is a ratchet:
it only ever moves down, so a fix that moves one page onto the system can never quietly move another off it.
"""
import glob, json, os, sys
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import where
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import measure

BASE = os.path.join(WORKSHOP, "tests", "measures.json")


def pdfs():
    out = sorted((p for e in where.examples() for p in glob.glob(os.path.join(e, "build", "document-*.pdf"))), key=where.rel)
    out += sorted(glob.glob(os.path.join(WORKSHOP, "tests", "library", "build", "document-*.pdf")))
    out += sorted(glob.glob(os.path.join(WORKSHOP, "tests", "library-l", "build", "document-*.pdf")))
    fresh = max(os.path.getmtime(p) for p in out) - 3600   # what the last build made (a file an hour older is left over)
    return [p for p in out if "/broken/" not in p and os.path.getmtime(p) > fresh]


def main():
    base = json.load(open(BASE)) if os.path.isfile(BASE) else {}
    now, worse, better, detail = {}, [], [], {}
    for p in pdfs():
        key = where.rel(p)
        found = measure.measure(p); counts = {}
        for cid, _, _ in found: counts[cid] = counts.get(cid, 0) + 1
        now[key] = counts; detail[key] = found
        was = base.get(key, {})
        for cid in sorted(set(counts) | set(was)):
            a, b = was.get(cid, 0), counts.get(cid, 0)
            if b > a: worse.append((key, cid, a, b))
            elif b < a: better.append((key, cid, a, b))
    for key, cid, a, b in better: print(f"better  {key}: {cid} {a} → {b}")
    for key, cid, a, b in worse:
        print(f"worse   {key}: {cid} {a} → {b}")
        for c, pno, msg in detail[key]:
            if c == cid: print(f"          page {pno}: {msg}")
    if "--update" in sys.argv or not base:
        merged = {k: {c: min(v, base.get(k, {}).get(c, v)) if base else v for c, v in now[k].items()} for k in now}
        if "--update" in sys.argv and not worse: merged = now
        json.dump(merged, open(BASE, "w"), indent=1, sort_keys=True); print(f"baseline written: {os.path.relpath(BASE, WORKSHOP)}")
    total = sum(sum(c.values()) for c in now.values())
    print(f"{total} measured misses across {len(now)} documents" + ("" if not worse else f"; {len(worse)} criteria got worse"))
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main())
