"""Bluewaves — Griffe Studio · one command, one scoreboard.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/check.py ["what changed"] [--jigs] [--accept]
    GRIFFE_BRANDS=/path/to/brands GRIFFE_BRAND=name uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/check.py ["what changed"] [--jigs] [--accept]

Builds every example and both page libraries in every format, runs the audit and the measured criteria on each PDF, reads back what
the pages themselves reported (content taller than its place), and prints one line per PDF. Every run is appended to
`tests/log.jsonl` with its note, so the number of tries a fix took and what else it moved are counted, not remembered: a
line that got worse since the last run is marked. --jigs runs the fixtures after it (tools/jigs.py, about four minutes):
the examples say whether these documents are right, the fixtures whether the templates are. Each run also says which
pages moved since the accepted layout (tests/accepted.json); --accept takes the current one.

Under another brand (GRIFFE_BRAND), the same documents are built in that brand, from copies in tests/brands/<name>/,
with the brand's own examples after them. A document the brand cannot set (a
photograph, in a brand that sets none) is listed as not the brand's, and is no fault. The brand's log, its accepted
layout and its fixtures' baseline are kept with the brand, not in Griffe (docs/brands.md says where).
"""
import json, os, re, shutil, sys, time
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import where
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import build, audit, measure
import pymupdf

DOCS = ["examples/proposition/document.md", "examples/proposition-l/document.md", "examples/report/document.md", "examples/brief/document.md",
        "examples/letter/document.md", "examples/handout/document.md", "examples/editorial/document.md", "examples/deck/document.md",
        "examples/northwind/document.md", "tests/library/document.md", "tests/library-l/document.md", "tests/stress/document.md"]
BRAND = os.environ.get("GRIFFE_BRAND", "neutral"); B = build.brands.load(BRAND)
KEPT = os.path.join(WORKSHOP, "tests") if BRAND == "neutral" else B.record()[1]   # where this brand's record is kept
LOG = os.path.join(KEPT, "log.jsonl")
CRIT = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"]


ACCEPTED = os.path.join(KEPT, "accepted.json")


def docs():
    """the documents of a run: Griffe's own; under another brand, copies of them set in that brand, then the brand's own"""
    if BRAND == "neutral": return [where.path(d) for d in DOCS]
    out = []
    for d in DOCS:
        src = os.path.dirname(where.path(d)); dst = os.path.join(WORKSHOP, "tests", "brands", BRAND, os.path.basename(src))
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("build"), dirs_exist_ok=True)
        p = os.path.join(dst, "document.md"); s = open(p, encoding="utf-8").read()
        open(p, "w", encoding="utf-8").write(re.sub(r"(?m)^brand:.*$", f"brand: {BRAND}", s, count=1))
        out.append(p)
    own = B.record()[0]
    return out + sorted(os.path.join(own, n, "document.md") for n in (os.listdir(own) if os.path.isdir(own) else []) if os.path.isfile(os.path.join(own, n, "document.md")))


def signature(pdf):
    """one line a page: where every line of text stands (to half a millimetre), its size and how it starts. Two builds
    with the same signature set the same pages"""
    import hashlib
    out = []
    for page in pymupdf.open(pdf):
        marks = sorted((round(l["spans"][0]["origin"][0] / 1.4), round(l["spans"][0]["origin"][1] / 1.4), round(l["spans"][0]["size"], 1), "".join(s["text"] for s in l["spans"])[:16])
                       for b in page.get_text("dict")["blocks"] for l in b.get("lines", []) if l["spans"])
        out.append(hashlib.sha1(repr(marks).encode()).hexdigest()[:10])
    return out


def moved(rows_sig, accept=False):
    """the pages whose layout differs from the accepted one (tests/accepted.json); --accept takes the current layout
    as the accepted one. A change of template or of line setter shows here before any eye is asked"""
    old = json.load(open(ACCEPTED)) if os.path.isfile(ACCEPTED) else {}
    out = {}
    for k, sig in rows_sig.items():
        was = old.get(k)
        if was is None: continue
        pages = [i + 1 for i in range(max(len(sig), len(was))) if i >= len(sig) or i >= len(was) or sig[i] != was[i]]
        if pages: out[k] = pages
    if accept or not old: json.dump(rows_sig, open(ACCEPTED, "w"), indent=0)
    return out, (accept or not old)


def run(note="", jigs=False, accept=False):
    t0 = time.time(); rows = {}; sigs = {}
    import io, contextlib, test_faults
    with contextlib.redirect_stdout(io.StringIO()) as buf: seen = test_faults.run()   # first, the tools themselves: do they see a planted fault?
    print("tools: " + buf.getvalue().strip().split("\n")[-1])
    if not seen: print(buf.getvalue())
    os.makedirs(KEPT, exist_ok=True); skipped = []
    for d in docs():
        name = os.path.basename(os.path.dirname(d)); lib = name.startswith("library")
        if BRAND != "neutral" and not d.startswith(WORKSHOP): name += " (own)"   # the brand's own example, beside Griffe's of the same name
        refused = [i.msg for i in build.document.check(d)]
        if any("sets no photographs" in m for m in refused): skipped.append(name); continue   # not this brand's document
        try: built = build.build(d, quiet=True, check=not lib)   # the page libraries set every kind side by side, against the order rules
        except SystemExit: rows[name] = {"error": "validator: " + "; ".join(refused[:2])[:200]}; continue
        except Exception as e: rows[name] = {"error": str(e)[:300]}; continue
        for b in built:
            errs = b["audit"]
            q = {c: 0 for c in CRIT}
            for cid, _, _ in b["measured"]: q[cid] = q.get(cid, 0) + 1
            sigs[f"{name} {b['fmt']}"] = signature(b["pdf"])
            rows[f"{name} {b['fmt']}"] = dict(pages=len(pymupdf.open(b["pdf"])), audit=len(errs), over=len(b["over"]), copy=len(b["copy"]), **q, typst=round(b["typst_s"], 2))
    prev = None
    if os.path.isfile(LOG):
        lines = open(LOG, encoding="utf-8").read().strip().split("\n")
        prev = json.loads(lines[-1])["rows"] if lines and lines[-1] else None
    n = (len(open(LOG).read().strip().split("\n")) if os.path.isfile(LOG) else 0) + 1
    print(f"run {n}" + (f" [{BRAND}]" if BRAND != "neutral" else "") + (f": {note}" if note else "") + f"   ({time.time() - t0:.1f} s)")
    print(f"  {'':24}{'pages':>6}{'audit':>6}{'over':>5}{'copy':>5}" + "".join(f"{c:>4}" for c in CRIT))
    worse = 0
    for k, r in rows.items():
        if "error" in r: print(f"  {k:24} ✗ {r['error']}"); worse += 1; continue
        mark = ""
        if prev and k in prev and "error" not in prev[k]:
            up = [c for c in ["audit", "over", "copy"] + CRIT if r.get(c, 0) > prev[k].get(c, 0)]
            down = [c for c in ["audit", "over", "copy"] + CRIT if r.get(c, 0) < prev[k].get(c, 0)]
            mark = ("  worse: " + " ".join(up) if up else "") + ("  better: " + " ".join(down) if down else "")
            worse += bool(up)
        print(f"  {k:24}{r['pages']:>6}{r['audit']:>6}{r['over']:>5}{r.get('copy', 0):>5}" + "".join(f"{r.get(c, 0):>4}" for c in CRIT) + mark)
    # a thin page (Q5) is shown and not counted: content hangs from the top, and space under it is allowed
    total = sum(r.get("audit", 0) + r.get("over", 0) + sum(r.get(c, 0) for c in CRIT if c != "Q5") for r in rows.values() if "error" not in r)
    thin = sum(r.get("Q5", 0) for r in rows.values() if "error" not in r); notes = sum(r.get("copy", 0) for r in rows.values() if "error" not in r)
    print(f"  total faults {total}; {thin} thin pages (Q5, allowed); {notes} copy notes" + (f"; {worse} line(s) worse than the last run" if worse else ""))
    if skipped: print(f"  not this brand's (they set photographs, the {B.cfg.get('name', BRAND)} brand sets none): " + ", ".join(skipped))
    shifted, taken = moved(sigs, accept)
    if shifted: print("  moved since the accepted layout: " + "; ".join(f"{k} p. {', '.join(map(str, v[:8]))}{'…' if len(v) > 8 else ''}" for k, v in shifted.items()) + ("" if taken else "   (look, then --accept)"))
    if taken: print(f"  this layout is now the accepted one ({os.path.relpath(ACCEPTED, WORKSHOP)})")
    entry = {"n": n, "note": note, "total": total, "worse": worse, "rows": rows, "moved": {k: len(v) for k, v in shifted.items()}}
    if jigs:   # the fixtures: every page kind at every size of content, every place a short text stands, running text at a page's foot
        import jigs as J
        entry["jigs"], rose = J.run(); worse += len(rose)
    open(LOG, "a", encoding="utf-8").write(json.dumps(entry) + "\n")
    return rows


if __name__ == "__main__":
    run(" ".join(a for a in sys.argv[1:] if not a.startswith("--")), jigs="--jigs" in sys.argv, accept="--accept" in sys.argv)
