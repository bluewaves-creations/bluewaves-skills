"""Bluewaves — Griffe Studio · every margin note is on its page, whole, beside its call.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_notes.py

A note whose call ended a line was once drawn off the page, and the build said nothing (R-2026-12-24-2). Here the call
walks along the line, one letter at a time, until it has ended one: in each paper format every note stands on the
margin, on the baseline of its call; on a phone it is a footnote inside its page (or, where many crowd the foot, the
page beside its call's: the engine places footnotes, PLAN.md Gaps). Then the old fault is planted, and
the build must stop on it. Positions are read, never the text alone: a reader of text finds words no page shows.
"""
import os, shutil, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import pymupdf
import build, scale

FRONT = "---\ngriffe: 1\ntemplate: {t}\nbrand: neutral\nformats: [{f}]\nlang: en\ntitle: One owner for each decision\ndate: 2026-12-24\n---\n\n"
OPEN = {"brief": "```griffe first\nvariant: brief\nlead: Name one owner.\n```\n\n## The rule\n\n", "report": "", "editorial": ""}
MM = 72 / 25.4
name = lambda k: chr(97 + k // 26) + chr(97 + k % 26)


def text(calls, lead):
    """one paragraph a call: the word before the call (`callaa`) and the note's own (`noteaa`) are found by name"""
    said = "The harbour team reads every record before the meeting and signs "
    paras = [f"{lead}{said}{'i' * (k % 40)} call{name(k)}.[^{k}] Keep the answer with the contract, and write to the supplier again when nothing has come back." for k in range(calls)]
    return "\n\n".join(paras) + "\n\n" + "\n".join(f"[^{k}]: The note{name(k)} is printed." for k in range(calls)) + "\n"


def spans(pdf):
    """(page, word, left edge, baseline, inside its page, last on its line) for the words looked for"""
    for p in pymupdf.open(pdf):
        for b in p.get_text("rawdict", clip=pymupdf.INFINITE_RECT())["blocks"]:
            for l in b.get("lines", []):
                chars = [c for s in l["spans"] for c in s["chars"]]; line = "".join(c["c"] for c in chars)
                for what in ("call", "note"):
                    at = line.find(what)
                    if at < 0 or len(line) < at + 6: continue
                    yield p.number, what + line[at + 4:at + 6], chars[0]["bbox"][0], chars[at]["origin"][1], all(p.rect.contains(pymupdf.Rect(c["bbox"])) for c in chars), len(line.strip()) <= at + 8


def run():
    fails, n, ends = [], 0, {}
    with tempfile.TemporaryDirectory() as tmp:
        def made(family, fmt, body):
            path = os.path.join(tmp, "document.md"); open(path, "w", encoding="utf-8").write(FRONT.format(t=family, f=fmt) + OPEN[family] + body)
            return build.build(path, quiet=True, check=False)[0]
        for fmt in ("a4", "letter", "pocket"):
            for family, lead in (("brief", ""), ("brief", "- "), ("report", ""), ("editorial", "")):
                calls = 26 if fmt == "pocket" else 40; r = made(family, fmt, text(calls, lead)); where = f"{family}{', in a list' if lead else ''}, {fmt}"
                if r["stops"]: fails.append(f"{where}: {r['stops'][0]}")
                found = {}
                for page, word, x, y, inside, last in spans(r["pdf"]): found.setdefault(word, []).append((page, x, y, inside, last))
                for k in range(calls):
                    n += 1; call, note = found.get("call" + name(k), []), found.get("note" + name(k), [])
                    if len(call) != 1 or len(note) != 1: fails.append(f"{where}, note {name(k)}: {len(call)} calls and {len(note)} notes on the pages"); continue
                    (cp, _, cy, _, last), (np, x, y, inside, _) = call[0], note[0]; ends[fmt] = ends.get(fmt, 0) + last
                    if not inside or abs(np - cp) > (fmt == "pocket"): fails.append(f"{where}, note {name(k)}: not whole on its call's page (from {x:.0f} pt, page {np + 1})")
                    elif fmt != "pocket" and (abs(x - scale.geometry(fmt)["margin"] * MM) > 1 or abs(y - cy) > .5): fails.append(f"{where}, note {name(k)}: at {x:.1f} pt, {y - cy:+.1f} pt from its call's baseline")
        for fmt in ("a4", "letter", "pocket"):
            if not ends.get(fmt): fails.append(f"{fmt}: no call ended a line: the test tests nothing")
        # long notes whose calls crowd the foot of a page: each makes room for those after it, and none meets another
        long = "This note runs over several lines of the narrow margin, as a source with its dates and its reservations does. " * 2
        for fmt in ("a4", "letter"):
            for above in range(24, 40):
                n += 1; r = made("report", fmt, "One line of text.\n\n" * above + "The first call.[^0] The second call.[^1] The third call.[^2]\n\nOne line of text.\n\n" + "\n".join(f"[^{k}]: The note{name(k)}. {long}" for k in range(3)) + "\n")
                if r["stops"] or any("note" in c for c in r["copy"]): fails.append(f"three long notes under {above} lines, {fmt}: {(r['stops'] + r['copy'])[0]}")
                foot = (scale.FORMATS[fmt]["size"][1] - scale.MARGIN_BOTTOM[fmt]) * MM
                for p in pymupdf.open(r["pdf"]):   # moved up no further than it must: the last note ends at the foot, or stands on its call's baseline
                    lines = [(l["bbox"], "".join(s["text"] for s in l["spans"])) for b in p.get_text("dict")["blocks"] for l in b.get("lines", [])]
                    notes = [b for b, t in lines if b[2] < scale.geometry(fmt)["margin"] * MM + 3 * (scale.geometry(fmt)["col"] + scale.geometry(fmt)["gutter"]) * MM and b[3] < foot + 9]
                    if not any("noteac" in t for _, t in lines): continue
                    call = next(b for b, t in lines if "third call" in t or "third" in t); own = next(b for b, t in lines if "noteac" in t); low = max(b[3] for b in notes)
                    if own[1] < call[1] - 3 and foot - low > 9: fails.append(f"three long notes under {above} lines, {fmt}: they end {foot - low:.0f} pt above the foot, higher than they must")
        # the fault itself, planted in a copy of the templates: the build stops, and names the page and the note
        shutil.copytree(os.path.join(SKILL, "templates"), os.path.join(tmp, "templates")); page = os.path.join(tmp, "templates", "griffe.typ")
        good = open(page, encoding="utf-8").read(); spot = "dx: col(0) - pos.x,"; assert good.count(spot) == 1, "the note is placed another way: plant the fault there"
        whole, build.MAIN = build.MAIN, os.path.join(tmp, "templates", "main.typ")
        try:
            for what, dx in (("off the left edge", "dx: col(0) - pos.x - 150mm,"), ("off the right edge", "dx: 100mm,")):
                open(page, "w", encoding="utf-8").write(good.replace(spot, dx)); n += 1
                if not any("note a is not whole in the margin" in s for s in made("brief", "a4", text(1, ""))["stops"]): fails.append(f"a note drawn {what}: the build does not stop")
        finally: build.MAIN = whole
    print("\n".join(fails) if fails else f"ok: {n} notes, each whole beside its call; {', '.join(f'{v} calls ended a line on {k}' for k, v in ends.items())}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
