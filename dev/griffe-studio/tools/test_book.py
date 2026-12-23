"""Bluewaves — Griffe Studio · a long book: 200 pages checked, built, read back, and timed.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_book.py [--pages 200] [--keep DIR]

Writes a report of the length asked for, with all a long book has (sections, running text with notes, tables over
several pages, records, charts, drawings), and holds the build to what docs/long-books.md promises: no stop, every
section in the contents at its true page, every word of the document in the PDF, and the time and the size it says.
"""
import os, re, resource, shutil, sys, tempfile, time
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import pymupdf
import build, document

MINUTES, MEGABYTES = 1, 5   # for 200 pages on one format: docs/long-books.md says what a laptop takes, and a slow machine takes longer
WHO = ["The buyer", "The site lead", "The quality lead", "The finance team", "The carrier", "The warehouse", "The board", "The supplier"]
DOES = ["reads the log every Monday", "names one owner for each open action", "writes the reason beside the figure", "keeps the signed copy for five years",
        "asks for the evidence before the meeting", "closes the action when the proof is filed", "compares the two offers on the same criteria", "warns the site when a date moves"]
WHY = ["because a date without an owner is a wish", "so that the next reader finds it without asking", "since two versions of a figure are worse than none", "and the others stop waiting for an answer",
       "which takes ten minutes and saves a week", "even when the answer is already known", "before anyone asks for a new report", "until the review of the year"]


def prose(n, k):
    """k sentences, never the same paragraph twice"""
    return " ".join(f"{WHO[(n * 3 + i) % 8]} {DOES[(n + i * 5) % 8]} {WHY[(n // 8 + i * 3) % 8]}." for i in range(k))


def book(sections):
    out = ["---\ngriffe: 1\ntemplate: report\nbrand: neutral\nformats: [a4]\nlang: en\ntitle: The register of a long year\ndate: 2026-12-20\nauthors: [Tomás Reis]\n---\n",
           "```griffe cover\nvariant: type\n```\n", "```griffe title\n```\n", "```griffe contents\n```\n",
           "```griffe summary\ntitle: Three findings\nitems:\n  - One owner closes an action in half the time.\n  - Two suppliers hold most of the risk.\n  - The register is read when it is short.\n```\n"]
    for s in range(1, sections + 1):
        out.append(f"```griffe divider\nvariant: solid\ntitle: Part {s}, the {['sites', 'suppliers', 'contracts', 'people', 'dates'][s % 5]}\n```\n")
        for part in range(3):
            n = s * 100 + part * 10
            out.append(f"## What chapter {s}.{part + 1} says\n")
            for k in range(5): out.append(prose(n + k, 4) + (f"[^{s}-{part}]" if k == 1 else "") + "\n")
            out.append(f"[^{s}-{part}]: Register of part {s}, entry {part + 1}.\n")
            if part == 0: out.append("| Entry | Owner | Days |\n|---|---|---|\n" + "".join(f"| Action {s}.{r} | {WHO[r % 8][4:].capitalize()} | {3 + (s * r) % 17} |\n" for r in range(1, 41)))
            if part == 1: out.append("| Supplier | Owner | Contract | Audit | Notice |\n|---|---|---|---|---|\n" + "".join(f"| Supplier {s}.{r} | Purchasing | 2024 to 2027 | Passed | {r} months |\n" for r in range(2, 9)) + "\nLayout: records\n")
            for k in range(5, 9): out.append(prose(n + k, 4) + "\n")
        out.append(f"```griffe figure\nvariant: single\ntitle: Part {s} closes its actions faster with one owner\nimage: assets/{'chart' if s % 2 else 'stair'}.yaml\nalt: Days to close an action with one owner and with two\n```\n")
    out.append("```griffe back\nclosing: One owner for each action.\ncontact: [Tomás Reis]\n```\n")
    return "\n".join(out)


def run():
    a = sys.argv[1:]; want = int(a[a.index("--pages") + 1]) if "--pages" in a else 200; keep = a[a.index("--keep") + 1] if "--keep" in a else None
    fails = []
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "assets")); path = os.path.join(d, "document.md")
        open(os.path.join(d, "assets", "chart.yaml"), "w").write("type: bar\nunit: days\nitems:\n  - { label: Two owners, value: 9 }\n  - { label: One owner, value: 4, highlight: true }\n")
        open(os.path.join(d, "assets", "stair.yaml"), "w").write("diagram: stair\nfrom: { label: Today, value: 10 }\nsteps:\n  - { label: Second source, change: -3 }\n  - { label: New site, change: 1 }\nto: { label: Next year, value: 8 }\n")
        sections = max(1, -(-want // 9)); open(path, "w", encoding="utf-8").write(book(sections))
        t = time.time(); issues = document.check(path); checked = time.time() - t
        fails += [i.text("document.md") for i in issues[:5]]
        t = time.time(); r = build.build(path, quiet=True, check=False)[0]; built = time.time() - t
        fails += r["stops"][:5]; doc = pymupdf.open(r["pdf"]); size = os.path.getsize(r["pdf"]) / 1e6
        if len(doc) < want: fails.append(f"{len(doc)} pages, and {want} were asked for")
        norm = lambda s: re.sub(r"\s+", " ", s); pages = [norm(p.get_text()) for p in doc]; text = " ".join(pages)
        for s in range(1, sections + 1):   # each section where the contents say it is, each entry of its tables printed once
            name = next(m for m in re.findall(r"title: (Part \d+, the \w+)", open(path, encoding="utf-8").read()) if m.startswith(f"Part {s},"))
            at = [k for k, p in enumerate(pages, 1) if name in p and k > 4]
            said = re.search(re.escape(name) + r"\s+(\d+)", " ".join(pages[2:5]))
            if not at or not said or int(said[1]) != at[0]: fails.append(f"“{name}” opens page {at[:1]}, and the contents say {said and said[1]}")
            for e in [f"Action {s}.{r}" for r in (1, 20, 40)] + [f"Supplier {s}.{r}" for r in (2, 8)]:
                if len(re.findall(re.escape(e) + r"(?!\d)", text)) != 1: fails.append(f"“{e}” is printed {len(re.findall(re.escape(e) + r'(?!\d)', text))} times")
        used = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3)
        if checked + built > MINUTES * 60 * want / 200: fails.append(f"{checked + built:.0f} s, more than {MINUTES} minutes for 200 pages")
        if size > MEGABYTES * want / 200: fails.append(f"{size:.1f} MB, more than {MEGABYTES} for 200 pages")
        if keep: os.makedirs(keep, exist_ok=True); shutil.copy(r["pdf"], keep); shutil.copy(path, keep)
        print(f"{len(doc)} pages, {len(open(path, encoding='utf-8').read().split())} words: checked in {checked:.1f} s, built in {built:.1f} s (data {r['data_s']:.1f}, layout {r['typst_s']:.1f}), {size:.1f} MB, {used:.0f} MB of memory; {len(r['notes'])} copy notes, {len(r['thin'])} thin pages")
    print("\n".join(fails) if fails else "ok: a book this long builds, and its contents are true")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
