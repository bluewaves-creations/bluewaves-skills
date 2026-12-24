"""Bluewaves — Griffe Studio · what an author writes of a document is on its opening, and what a reader trips on is not.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_openings.py

Every kind of opening, in every format it takes, prints the client, the version and the confidentiality its front matter holds, or
the validator refuses the field by name. A fault in a block's YAML is said alone. A brief says by how many lines it runs on. A
figure stays with its unit, and a mark that stands alone is no word (R-2026-12-24-3).
"""
import os, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import SKILL
sys.path.insert(0, os.path.join(SKILL, "core"))
import pymupdf
import build, document

FACTS = {"client": "Harbour Trust", "version": "2.4", "confidentiality": "Board only"}
OPENS = {("brief", "brief"): "from: Tomás Reis\nlead: One owner for each decision.", ("letter", "memo"): "to: [Maria Santos]\nfrom: Tomás Reis\nsubject: The pilot",
         ("handout", "handout"): "session: Workshop 1\nlead: We follow one decision.", ("letter", "letter"): "to: [Maria Santos]\nsubject: The pilot\nsignature: { name: Tomás Reis }"}
PARA = "A decision with two owners waits for both of them, and a decision with one owner closes the same day.\n\n"
UNITS = {"It takes 2 to 6 months.": "It takes 2~to~6~months.", "Entre 2 et 6 mois": "Entre 2~et~6~mois", "12 % of 1,250 parts": "12~% of 1,250~parts", "€ 4 million a year": "€ 4~million a year",
         "in 2026 the board met": "in 2026 the board met", "Article 7 The owner": "Article 7 The owner", "there are 3 in all": "there are 3 in all"}


def write(tmp, template, body, formats="[a4]", **front):
    d = tempfile.mkdtemp(dir=tmp); path = os.path.join(d, "document.md")
    head = dict(griffe=1, template=template, brand="neutral", formats=formats, lang="en", title="One owner for each decision", date="2026-11-20", **front)
    open(path, "w", encoding="utf-8").write("---\n" + "".join(f"{k}: {v}\n" for k, v in head.items()) + "---\n\n" + body)
    return path


def run():
    fails, n = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        for (template, variant), fields in OPENS.items():
            body = f"```griffe first\nvariant: {variant}\n{fields}\n```\n\n" + PARA + ("```griffe back\nclosing: Thank you\n```\n" if template == "handout" else "")
            kept = {k: v for k, v in FACTS.items() if k in document.PRINTED[f"first {variant}"]}
            for k in FACTS.keys() - kept.keys():
                if not any(f"prints `{k}`" in i.msg for i in document.check(write(tmp, template, body, **{k: FACTS[k]}))): fails.append(f"{variant}: `{k}` is neither printed nor refused")
            for r in build.build(write(tmp, template, body, "[a4, letter, pocket]", **kept), quiet=True):
                n += 1; first = pymupdf.open(r["pdf"])[0].get_text().lower()
                if r["stops"]: fails.append(f"{variant} {r['fmt']}: {r['stops'][0]}")
                for k, v in kept.items():
                    if first.count(v.lower()) != 1: fails.append(f"{variant} {r['fmt']}: `{k}` is on its opening {first.count(v.lower())} times, not once")
        for template, formats in (("proposition", "[a4, pocket]"), ("deck", "[s169]")):   # no title page: the cover says it
            for r in build.build(write(tmp, template, "```griffe cover\nvariant: type\n```\n", formats, **FACTS), check=False, quiet=True):
                n += 1; first = pymupdf.open(r["pdf"])[0].get_text().lower()
                for k, v in FACTS.items():
                    if first.count(v.lower()) != 1: fails.append(f"{template} cover {r['fmt']}: `{k}` is there {first.count(v.lower())} times, not once")
        lead = "```griffe first\nvariant: brief\nlead: {}\n```\n\n"
        found = document.check(write(tmp, "brief", lead.format("One rule: one owner.") + PARA))
        if len(found) != 1 or "YAML" not in found[0].msg: fails.append(f"a colon in `lead`: {[i.msg for i in found]}, wanted its YAML fault alone")
        for paras, runs_on in ((3, False), (24, True)):
            r = build.build(write(tmp, "brief", lead.format("One owner.") + PARA * paras), quiet=True)[0]; d = pymupdf.open(r["pdf"])
            shown = sum(1 for p in list(d)[1:] for l in p.get_text().splitlines() if "decision with" in l or "owner closes" in l or "same day" in l)
            if bool(r["carried"]) != runs_on or r["carried"] != shown: fails.append(f"a brief of {paras} paragraphs: {r['carried']} lines said past page 1, {shown} are there")
    for text, want in UNITS.items():
        got = build.units(text).replace("\u00a0", "~")
        if got != want: fails.append(f"“{text}” is held as “{got}”, wanted “{want}”")
    for column, want in ((["9", "8", "new", "4", "12", "6"], True), (["9", "new", "gone"], False), (["9", "8", "7", "6", "5", "4 or 5"], False)):
        if build.figures(column, build.NUMERIC) != want: fails.append(f"the column {column} is {'not ' * want}held as figures")
    if document.words("Qui décide ? Une personne : elle") != 5: fails.append("a mark standing alone is counted as a word")
    print("\n".join(fails) if fails else f"ok: {n} openings, each field on its page or refused; one fault said once; lines run on counted; units held")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
