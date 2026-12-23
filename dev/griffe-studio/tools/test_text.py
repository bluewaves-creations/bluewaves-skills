"""Bluewaves — Griffe Studio · one text: a document's plain words, and what two texts say differently (core/text.py).

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_text.py

Every example says the same as its own plain words; the same words laid out another way are no difference; one word
changed, taken out or added anywhere is named with its line in both files, and nothing else is.
"""
import contextlib, io, os, re, subprocess, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import text

PLAIN = """# One owner

A decision with **two owners** waits for both -- it "stays" open. Three of
ten are late, see [the log](x.md).

| Site | Days |
|---|---|
| Harbour | 4 |
| Field | −9 |
"""
OTHER = """---
author: someone else
---
## One owner

A decision with two owners waits for both — it “stays” open.
Three of ten are late, see the log.

- Site: Days
- Harbour: 4
- Field: -9
"""


def run():
    fails = []; n = 0
    with tempfile.TemporaryDirectory() as d:
        put = lambda name, s: (open(os.path.join(d, name), "w", encoding="utf-8").write(s), os.path.join(d, name))[1]
        def say(a, b): return text.differences(text.read(a), text.read(b))
        root = os.path.join(SKILL, "examples")
        for name in sorted(os.listdir(root)):
            src = os.path.join(root, name, "document.md"); out = os.path.join(d, name + ".txt"); n += 1
            with contextlib.redirect_stdout(io.StringIO()): text.main([src, "--out", out])
            if say(src, out): fails.append(f"{name}: its own words differ: {say(src, out)[0]}")
            body = open(src, encoding="utf-8").read().split("\n"); at = [k for k, l in enumerate(body) if len(re.findall(r"[a-z]{5,}", l)) > 6 and not re.match(r"\s*(- )?alt:", l)]
            for k in at[:: max(1, len(at) // 4)]:   # a word changed, here and there
                w = re.findall(r"(?<=[ ])[a-z]{5,}(?= )", body[k])
                if not w: continue
                n += 1; got = say(src, put("changed.md", "\n".join(body[:k] + [body[k].replace(" " + w[-1] + " ", " zebra ", 1)] + body[k + 1:])))
                if len(got) != 1 or got[0][3] != "zebra" or got[0][0] != k + 1 or got[0][2] != k + 1: fails.append(f"{name}:{k + 1}: “{w[-1]}” changed, and the comparison says {got[:2]}")
        a, b = put("a.md", PLAIN), put("b.md", OTHER); n += 1
        if say(a, b): fails.append(f"the same words in another layout: {say(a, b)}")
        for what, s, want in (("a word out", PLAIN.replace(" late", ""), ("late", "")), ("a word in", PLAIN.replace("late,", "late now,"), ("", "now,")), ("a figure", PLAIN.replace("−9", "9"), ("-9", "9"))):
            n += 1; got = [(x[1].strip(","), x[3]) for x in say(a, put("c.md", s))]
            if len(got) != 1 or got[0] != want: fails.append(f"{what}: {got}")
        cli = lambda *f: subprocess.run([sys.executable, os.path.join(SKILL, "core", "text.py"), *f], capture_output=True, text=True)
        put("bytes.md", ""); open(os.path.join(d, "bytes.md"), "wb").write(b"\xff\xfe\x00")
        for args, code in (((a, b), 0), ((a, put("c.md", PLAIN + "\nMore.\n")), 1), ((a, os.path.join(d, "none.md")), 2), ((os.path.join(d, "bytes.md"),), 2), ((), 2)):
            n += 1; r = cli(*args)
            if r.returncode != code or "Traceback" in r.stderr: fails.append(f"text.py {[os.path.basename(x) for x in args]}: exit {r.returncode}, expected {code}: {r.stderr[-200:]}")
    print("\n".join(fails) if fails else f"ok: {n} comparisons, each naming what differs and nothing else")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
