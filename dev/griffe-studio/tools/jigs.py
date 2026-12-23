"""Bluewaves — Griffe Studio · the workshop's fixtures.

    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/jigs.py [ladder] [lines] [flow] [--formats=a4,pocket] [--list] [--sheets]

A fixture holds one kind of work in place, so the same check is made the same way every time. Each one here was
built from a fault that came back across the review rounds. Together they ask of the templates what an example
cannot: does this hold for whatever content the validator lets through?

  ladder  every page kind, from the least content the validator accepts to the most, in five rungs and in every
          format. It says on which rung a page first breaks, and how.
  lines   every place a short text is set in (a size, a column width), against a body of texts. It says how often a
          text cannot set there without a hole or a stub. A rate near zero is copy to reword; a high rate is a
          place too narrow for its type.
  flow    running text meeting each thing that goes wrong at a page's foot (a figure, a subhead, a table, a list,
          a note), at every position down the page.

Every fault is read from the printed PDF by the audit and the measure tool, never by the engine that set the page;
what the pages say about themselves (content taller than its place, copy that cannot set clean) is shown beside it.
Where a fault is then fixed is a choice of three: the template, the validator's limit, or the copy.

--list prints every fault; --sheets writes a contact sheet of each fixture's pages (tests/jigs/build/*.png).
"""
import json, os, random, re, shutil, subprocess, sys, time, zlib
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import where
from where import SKILL, WORKSHOP
sys.path.insert(0, os.path.join(SKILL, "core"))
import pymupdf, typst
import document as D, build, audit, measure, scale, balance

# the brand the fixtures run under: GRIFFE_BRAND names it (and GRIFFE_BRANDS the folder it is in). The neutral brand's
# results are Griffe's own baseline; another brand's are kept beside that brand
BRAND = os.environ.get("GRIFFE_BRAND", "neutral"); B = build.brands.load(BRAND)
OUT = os.path.join(WORKSHOP, "tests", "jigs", "build" if BRAND == "neutral" else f"build-{BRAND}")
build.set_root(B.dir, OUT)   # the fixtures, their data and the templates they import compile under one root, in every part
LIB = os.path.join(WORKSHOP, "tests", "library", "assets")
RUNGS = 5
SEED = next((int(a.split("=")[1]) for a in sys.argv[1:] if a.startswith("--seed=")), 0)   # another draw of the ladder's words (--seed=1, 2 …): the baseline is draw 0
ORIENT = {"a4": "P", "letter": "P", "pocket": "P", "s169": "L"}
FORMATS = ["a4", "letter", "pocket", "s169"]

# ---------------------------------------------------------------- words

# a body of words with the lengths business copy has: short words that must not end a line, plain nouns, and the long
# compounds that break a narrow column
SHORT = "a the of to and in for on is by with as at its one each that from".split()
MID = ("owner decision meeting team note record site report review plan board week risk cost time work rule result change "
       "value people budget project client market answer reason weeks month figure harbour").split()
LONG = ("accountability organisation responsibility governance programmes infrastructure internationalisation implementation "
        "decision-making stakeholders performance recommendation").split()
SIGNS = "37% 2.25× €4.2m 1,200 9 days".split(" ", 4)


def say(rng, n, end=""):
    """n words that read like copy: never two short words in a row, never a short word last"""
    out = []
    while len(out) < n:
        r = rng.random()
        pool = SHORT if r < 0.36 and out and out[-1] not in SHORT and len(out) < n - 1 else LONG if r > 0.88 else SIGNS if r > 0.85 and n > 6 else MID
        w = rng.choice(pool)
        if len(w.split()) + len(out) > n: continue
        out += w.split()
    s = " ".join(out)
    return s[0].upper() + s[1:] + end


def amount(lo, hi, t): return round(lo + t * (hi - lo))


# ---------------------------------------------------------------- what a PDF shows

def findings(b):
    """every fault of one built PDF, as (id, page, message): the audit, the measured criteria (both run by the build
    on the PDF it made), and what the pages said
    of themselves (`over`: content taller than its place; `copy`: a text that cannot set clean in its column)"""
    out = []
    for cid, msg in b["audit"]:
        m = re.search(r"page (\d+)", msg); out.append((cid, int(m.group(1)) if m else 0, msg))
    out += list(b["measured"])
    for kind in ("over", "copy"):
        for msg in b[kind]: out.append((kind, int(re.search(r"page (\d+)", msg).group(1)), msg))
    for msg in b.get("stops", []):   # a drawing or a photograph that failed its own gate: the build stops on it and names it
        if not msg.startswith(("page ", "L1 ", "L2 ")) and not re.match(r"[A-Z]\d ", msg): out.append(("gate", 0, msg))
    return out


def owner(b, page):
    """the page of the data a page of the PDF was laid out from (the pages say where each starts)"""
    best = None
    for dp, start in sorted(b["starts"].items(), key=lambda x: x[1]):
        if start <= page: best = dp
    return best


def sheet(pdf, name, per=8, height=420):
    png = os.path.join(OUT, name + ".png")
    import preview; preview.render(pdf, png, per=per, height=height)
    return png


# ---------------------------------------------------------------- ladder

CHARS = {"value": ["4", "37%", "€4.2m", "1,200", "€42.5bn"], "fee": ["€900", "€9,000", "€48,000", "€250,000", "€12,500,000"],
         "total": ["€900", "€27,000", "€190,000", "€1,250,000", "€125,000,000"], "date": ["2027", "Mar 2027", "Q2 2027", "Week 1 to 4", "Weeks 12 to 16"]}


def limit(f, orient, opt):
    if orient != "L": return f.get("words")
    if opt.get("exhibit") and "words_L_exhibit" in f: return f["words_L_exhibit"]
    if opt.get("crowded") and "words_L_portraits" in f: return f["words_L_portraits"]
    return f.get("words_L", f.get("words"))


def value(f, t, key, orient, rng, opt):
    if isinstance(f, str): f = {"type": f}
    ty = f.get("type")
    if ty in ("text", "prose"):
        hi = limit(f, orient, opt) or 12; n = amount(min(2, hi), hi, t)
        return say(rng, n, "." if ty == "prose" and n > 3 else "")
    if ty == "string":
        if "chars" in f: return CHARS.get(key, ["x" * f["chars"]] * RUNGS)[round(t * (RUNGS - 1))][: f["chars"]]
        return say(rng, amount(1, limit(f, orient, opt) or 3, t))
    if ty == "date": return "2026-12-31"
    if ty == "alt": return "A photograph of the harbour at dawn"
    if ty == "bool": return key != "records" or bool(opt.get("records"))
    if ty == "int": return amount(f["min"], f["max"], t) if isinstance(f.get("min"), int) and isinstance(f.get("max"), int) else 1
    raise ValueError(f"{key}: {ty}")


def fill(fields, t, orient, page, rng, ctx, opt):
    out = {}
    for k, f in fields.items():
        if isinstance(f, str): f = {"type": f}
        ty = f.get("type")
        if k == "exhibit" and not opt.get("exhibit"): continue
        if not B.can["photography"] and page in D.PHOTO_PAGES and (ty == "image" or ty == "alt" or k == "alt"): continue
        if not f.get("required") and t == 0 and k not in ("image", "alt", "exhibit"): continue   # the least content: required fields only
        if ty == "mapping": out[k] = fill(f["fields"], t, orient, page, rng, ctx, opt)
        elif ty == "list":
            it = f.get("items", {}); lo = max(it.get("min", 1), 1); hi = it.get("max_L", it.get("max", 3)) if orient == "L" else it.get("max", 3)
            if page == "profiles" and opt.get("photos"): hi = min(hi, it.get("max_with_image", hi))
            n = ctx[f["same_length_as"]] if f.get("same_length_as") else amount(lo, hi, t)
            of = f.get("of"); items = []
            if page == "table" and k == "rows":   # rows of as many cells as the table has columns, the last half figures; forty rows at most here (a table runs to two hundred)
                cols = ctx["columns"]; n = amount(1, min(hi, 40), t)
                out[k] = [[value(of["of"], t, k, orient, rng, opt) if j < (cols + 1) // 2 else rng.choice(["4", "37%", "1,200", "€4.2m"]) for j in range(cols)] for _ in range(n)]
                continue
            o2 = dict(opt, crowded=page == "profiles" and orient == "L" and (n > 4 or (n > 2 and opt.get("photos"))))
            for i in range(n):
                if isinstance(of, dict) and "type" not in of:
                    item = fill({a: b for a, b in of.items() if page != "profiles" or a not in ("image", "alt") or opt.get("photos")}, t, orient, page, rng, ctx, o2)
                    if page == "options" and k == "items": item["recommended"] = i == min(1, n - 1)
                    if page == "profiles" and opt.get("photos"): item.update(image="assets/portrait.jpg", alt="Portrait of a team member")
                    if page == "matrix" and k == "items": item.update(x=1 + i % opt["size"], y=1 + (i // opt["size"]) % opt["size"], highlight=i == 0)
                    items.append(item)
                else: items.append(value(of, t, k, orient, rng, o2))
            out[k] = items; ctx[k] = n
        elif ty == "image": out[k] = "assets/harbour.jpg" if page in D.PHOTO_PAGES else "assets/case-closing.yaml" if page == "case" else "assets/closing-time.yaml"
        else: out[k] = value(f, t, k, orient, rng, opt)
    return out


def ladder_doc(rung, orient):
    """one document holding every page kind the Typst build lays out, each at this rung of its limits: (path, names,
    {a page's title: its name}). Every page draws its words from a stream of its own, seeded by what it is: a field
    added to one page moves that page's words and no other's, so a count in the baseline stays comparable"""
    t = rung / (RUNGS - 1); blocks, names, titles = [], [], {}
    draw = lambda *what: random.Random(zlib.crc32("/".join(str(w) for w in what + (rung, orient, SEED)).encode()))
    for page, spec in D.PAGES.items():
        if page not in build.KINDS or orient not in spec["formats"]: continue   # (a page that text flows under is set with its head alone)
        for vname, v in (spec.get("variants") or {None: {}}).items():
            if (build.KINDS[page] is not None and vname not in build.KINDS[page]) or orient not in v.get("formats", ["P", "L"]): continue
            fields = dict(spec.get("fields") or {}); fields.update(v.get("fields") or {})
            shapes = [("", {})]
            if "exhibit" in fields: shapes = [("", {}), (" + exhibit", {"exhibit": True})]
            if page == "table": shapes = [("", {}), (" as records", {"records": True})]
            if page == "profiles": shapes = [("", {}), (" + portraits", {"photos": True})] if B.can["photography"] else [("", {})]
            if not B.can["photography"] and page in D.PHOTO_PAGES and any(isinstance(f, dict) and f.get("type") == "image" and f.get("required") for f in fields.values()): continue
            for suffix, opt in shapes:
                data = {"variant": vname} if vname else {}; rng = draw(page, vname, suffix)
                if page == "matrix": opt = dict(opt, size=int(vname[0]))
                data.update(fill(fields, t, orient, page, rng, {}, opt))
                if page == "table" and not suffix:   # and a table the columns the validator says stand side by side: a wider one is set as records
                    wide = lambda: any(need > room for f in FORMATS if ORIENT[f] == orient and not (f == "pocket" and build.as_cards(data["rows"], len(data["columns"])))
                                       for need, room, _ in [balance.table_need(data["columns"], data["rows"], [build.figures([r[c] for r in data["rows"]], build.NUMERIC) for c in range(len(data["columns"]))], f, BRAND, page=True)])
                    while len(data["columns"]) > 2 and wide(): data["columns"].pop(1); [r.pop(1) for r in data["rows"]]
                if page == "table" and suffix and orient == "L":   # a slide holds the records the validator says it holds
                    while len(data["rows"]) > 1 and balance.record_over(data["columns"], data["rows"], "s169", BRAND, bool(data.get("source"))): data["rows"].pop()
                if page == "exercise": data["lines"] = (0, 4, 8, 12, 16)[rung]
                if page in D.HEADED and isinstance(data.get("title"), str):   # a page head holds so many lines: the validator's own rule
                    w = data["title"].split(); held = {"a4": scale.head_lines("a4"), "letter": scale.head_lines("letter"), "pocket": scale.head_lines("pocket")} if orient == "P" else {"s169": 2}
                    while len(w) > 1 and any(balance.heading_lines(" ".join(w), f, BRAND) > n for f, n in held.items()): w.pop()
                    data["title"] = " ".join(w)
                if page != "appendix": names.append(page + (f" ({vname})" if vname else "") + suffix)
                elif "appendix" not in names: names.append("appendix")   # appendices that follow each other run on under one head: one page of the data
                if isinstance(data.get("title"), str): titles[build.plain(data["title"])[:30]] = names[-1]
                blocks.append(f"```griffe {page}\n" + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10000) + "```\n")
    lim = lambda k: D.FRONT[k]["words_L"] if orient == "L" else D.FRONT[k]["words"]; rng = draw("front")
    fm = {"griffe": 1, "template": "report" if orient == "P" else "deck", "brand": BRAND, "formats": [f for f in FORMATS if ORIENT[f] == orient],
          "lang": "en", "title": say(rng, amount(1, lim("title"), t)), "date": "2026-11-20"}
    if rung: fm.update(subtitle=say(rng, amount(2, lim("subtitle"), t)), client=say(rng, amount(1, lim("client"), t)), version="1.0",
                       confidentiality="Confidential", authors=["Maria Santos", "Tomás Reis, Bluewaves"][: 1 + (rung > 2)])
    d = os.path.join(OUT, "ladder"); os.makedirs(os.path.join(d, "assets"), exist_ok=True)
    for src, dst in (("harbour.jpg", "harbour.jpg"), ("lea.jpg", "portrait.jpg"), ("case-closing.yaml", "case-closing.yaml"), ("closing-time.yaml", "closing-time.yaml")):
        shutil.copy(os.path.join(LIB, src), os.path.join(d, "assets", dst))
    path = os.path.join(d, f"rung{rung}-{orient.lower()}.md")
    open(path, "w", encoding="utf-8").write("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True, width=10000) + "---\n\n" + "\n".join(blocks))
    # the fixture writes what the validator accepts: a limit it breaks is the fixture's own fault, said at once
    bad = [i for i in D.check(path) if any(w in i.msg for w in (" words", " characters", " items", "people with", "is required", "unknown", "sets in"))]
    if bad: raise SystemExit(f"{os.path.relpath(path, WORKSHOP)}: the fixture wrote content the validator refuses:\n" + "\n".join("   " + i.text("") for i in bad[:12]))
    return path, names, titles


def ladder(formats, show=False, sheets=False):
    """{(kind, fmt): [faults per rung]}; a cell is clean when every rung is"""
    grid, slots, t0 = {}, [], time.time()
    for orient in ("P", "L"):
        fmts = [f for f in formats if ORIENT[f] == orient]
        if not fmts: continue
        for rung in range(RUNGS):
            path, names, titles = ladder_doc(rung, orient)
            for b in build.build(path, formats=fmts, out=os.path.join(OUT, "ladder", f"rung{rung}"), quiet=True, check=False):
                seen = {}
                # a finding is given to a page kind by its place in the data: the two lists must be the same length
                if len(b["starts"]) != len(names): raise SystemExit(f"the ladder names {len(names)} page kinds and the build laid out {len(b['starts'])} pages of data ({b['fmt']}, rung {rung}): its findings would be given to the wrong kinds")
                for cid, page, msg in findings(b):
                    dp = owner(b, page); kind = names[dp] if dp is not None and dp < len(names) else "?"
                    if cid == "gate":   # a gate names its drawing: a matrix by its title, a chart by its file
                        named = re.match(r"matrix “(.*?)”: ", msg); head = msg.split(":")[0]
                        kind = titles.get(named.group(1)) if named else next((k for k in names if k.split()[0] in head), "?")
                        kind = kind or "?"
                    seen.setdefault(kind, []).append((cid, msg))
                for kind in names: grid.setdefault((kind, b["fmt"]), []).append(seen.get(kind, []))
                slots += [dict(s, fmt=b["fmt"]) for s in b["slots"]]
                if sheets: sheet(b["pdf"], f"ladder-rung{rung}-{b['fmt']}")
    kinds = list(dict.fromkeys(k for k, _ in grid))
    # three kinds of finding, three levers. A break (the page does not hold its content: the template's, or the
    # limit's). Copy (a text that cannot set clean in its column, and the page said so: the author's). Thin (a page
    # that uses under a quarter of its field at its least content: allowed, content hangs from the top)
    def sort(fs):
        said = any(c == "copy" for c, _ in fs); wide = any(c == "copy" and "wider than" in m for c, m in fs); over = any(c == "over" for c, _ in fs)
        # what a page says of itself is the author's to mend: a text that cannot set clean (copy), a word wider than
        # its column, content taller than its place (the build stops on it, naming the page and the amount)
        gate = any(c == "gate" for c, _ in fs)
        mine = lambda c: c in ("copy", "over", "gate") or (c in ("Q3", "Q4") and said) or (c in ("L1", "L2") and (wide or over or gate))
        return [(c, m) for c, m in fs if c != "Q5" and not mine(c)], [(c, m) for c, m in fs if mine(c)], [(c, m) for c, m in fs if c == "Q5"]
    print(f"ladder: {len(kinds)} page kinds, {RUNGS} rungs from least to most content   ({time.time() - t0:.1f} s)")
    print(f"  {'':24}" + "".join(f"{f:>22}" for f in formats))
    broken = copy = thin = refused = 0
    for kind in kinds:
        cells = []
        for f in formats:
            rungs = grid.get((kind, f))
            if rungs is None: cells.append("–"); continue
            bad = [(r, sorted({c for c, _ in sort(fs)[0]})) for r, fs in enumerate(rungs) if sort(fs)[0]]
            copy += sum(1 for fs in rungs for c, _ in sort(fs)[1] if c == "copy"); thin += sum(len(sort(fs)[2]) for fs in rungs)
            over = [r for r, fs in enumerate(rungs) if any(c in ("over", "gate") for c, _ in fs)]; refused += bool(over)
            if over and not bad: cells.append(f"refused@{over[0]}"); continue
            cells.append("·" if not bad else " ".join(f"{'+'.join(ids)}@{r}" for r, ids in bad[:2]) + ("…" if len(bad) > 2 else "")); broken += bool(bad)
        print(f"  {kind:24}" + "".join(f"{c:>22}" for c in cells))
    print(f"  {broken} of {sum(1 for k in grid)} cells break unsaid" + ("" if broken else ": no page fails without saying so")
          + f"; {refused} refuse content the validator let through (the build stops and names the page); {copy} copy notes; {thin} thin pages at the lowest rungs")
    causes([(f"{kind} [{f}] rung {r}", cid, msg) for (kind, f), rungs in grid.items() for r, fs in enumerate(rungs) for cid, msg in sort(fs)[0]])
    if show:
        for (kind, f), rungs in grid.items():
            for r, fs in enumerate(rungs):
                for cid, msg in fs: print(f"    {kind} [{f}] rung {r}: {cid} {msg}")
    return {"ladder: cells that break": broken, "ladder: cells that refuse": refused, "ladder: copy notes": copy}, slots


def causes(found, top=12):
    """the findings of a fixture grouped by what they are, the most frequent first: one cause often shows on many pages"""
    groups = {}
    for where, cid, msg in found:
        pat = re.sub(r"[\d.,]+", "#", re.sub(r"'.*'|“.*”", "…", re.sub(r"^page \d+: ", "", msg)))[:64]
        g = groups.setdefault((cid, pat), [0, set(), f"{where}: {msg}"]); g[0] += 1; g[1].add(where.split(" [")[0])
    for (cid, pat), (n, kinds, ex) in sorted(groups.items(), key=lambda x: -x[1][0])[:top]:
        print(f"  {n:4} {cid:5} {pat:64}  {len(kinds)} kinds   e.g. {ex[:120]}")


# ---------------------------------------------------------------- lines

def role_of(fmt, size):
    sizes = dict(scale.FORMATS[fmt]["scale"]); sizes.update(scale.ROLES[fmt])
    return next((k for k, v in sizes.items() if abs(v - size) < .05), f"{size:g} pt")


def corpus(real):
    """the texts every place is tried with: the short texts of the examples (`real`, by mode), and written ones of
    every length a short block or a heading can have, in the textures copy has"""
    rng = random.Random(7)
    fill = [build.tie(say(rng, n, "." if n > 5 else "")) for n in (4, 5, 6, 7, 8, 9, 10, 12, 14, 16, 18, 20, 24, 28, 34, 40) for _ in range(6)]
    heads = [build.tie(say(rng, n)) for n in range(2, 13) for _ in range(4)]
    heads += [build.tie(f"{w} decisions close in half the time") for w in "All Board Clear Dated Every Five Good Half In Joint Key Late Most No One Plain Quick Real Six Two Up Vital When Yearly 12 “Whose €4.2m".split()]
    pick = lambda xs, n: rng.sample(xs, n) if len(xs) > n else xs   # a fixed sample of the examples' own texts: enough to speak for them
    return {"fill": pick(list(dict.fromkeys(real.get("fill", []))), 150) + fill, "balance": pick(list(dict.fromkeys(real.get("balance", []))), 60) + heads}


def lines(slots, real, formats, show=False, sheets=False):
    """slots: every place the pages set a short text in (from the builds); each is tried with the whole corpus"""
    t0 = time.time(); fonts = B.fonts_dir; texts = corpus(real); total = {}
    print(f"lines: {len(texts['fill'])} short texts and {len(texts['balance'])} headings in every place the pages set one")
    for fmt in formats:
        key = lambda s: (s["mode"], s["width"], s["size"], json.dumps(s["font"]), s["weight"], s["lead"], s["tracking"], s["optical"])
        places = {}
        for s in slots:
            if s["fmt"] != fmt: continue
            pl = places.setdefault(key(s), {k: s[k] for k in ("mode", "width", "size", "font", "weight", "lead", "tracking", "optical")} | {"most": 0})
            pl["most"] = max(pl["most"], len(s["text"].split()))   # the longest text the builds set here: the ladder's top rung is the validator's limit
        places = sorted(places.values(), key=lambda p: (p["mode"], p["size"], p["width"]))
        if not places: continue
        for pl in places: pl["texts"] = [k for k, t in enumerate(texts[pl["mode"]]) if len(t.split()) <= pl["most"]]   # each place is tried with texts of the length it is given, no longer
        data = os.path.join(OUT, "ladder", "rung2", f"document-{fmt}.json")   # the scale and the brand, as data
        jig = os.path.join(OUT, f"lines-{fmt}.json"); json.dump({"places": places, "texts": texts}, open(jig, "w"), ensure_ascii=False)
        pdf = os.path.join(OUT, f"lines-{fmt}.pdf")
        inputs = dict(root=build._root[0], font_paths=[fonts], ignore_system_fonts=True, sys_inputs={"data": build.rooted(data), "jig": build.rooted(jig)})
        src = os.path.join(WORKSHOP, "tests", "jigs", "lines.typ")
        typst.compile(src, output=pdf, **inputs)
        json.dump({"blocks": [[t, False, 1] for m in texts.values() for t in m], "heads": [], "brand": BRAND}, open(pdf[:-4] + ".structure.json", "w"), ensure_ascii=False)
        # what each page holds: the place it tries, its blocks and their line counts, and the copy notes the page wrote
        place, blocks, said = None, [], set()
        for m in json.loads(typst.query(src, "metadata", **inputs)):
            lab, v = m.get("label"), m.get("value")
            if lab == "<place>": place = v
            elif lab == "<slot>": blocks.append((place, v["page"], v["lines"], v["text"]))
            elif lab == "<copy>": said.add((v["page"], v["text"]))
        page_place = {pg: pl for pl, pg, _, _ in blocks}
        rows = {i: dict(n=0, bad=0, said=0, q2=0) for i in range(len(places))}
        for pl, pg, n, text in blocks:
            short = places[pl]["mode"] == "fill" and 2 <= n <= 4
            rows[pl]["n"] += short or places[pl]["mode"] == "balance"
            if short and (pg, "".join(list(text)[:48])) in said: rows[pl]["said"] += 1
        seen = measure.measure(pdf); wide = {pg for pg, _ in said}   # (a page with a copy note may hold a word wider than its column: the templates step down before that)
        for cid, pg, msg in seen:
            pl = page_place.get(pg)
            if pl is None: continue
            if cid in ("Q3", "Q4"): rows[pl]["bad"] += 1
            elif cid == "Q2" and pg not in wide: rows[pl]["q2"] += 1
        n = sum(r["n"] for i, r in rows.items() if places[i]["mode"] == "fill"); bad = sum(r["bad"] for r in rows.values())
        said_n = sum(r["said"] for r in rows.values()); q2 = sum(r["q2"] for r in rows.values())
        heads = sum(r["n"] for i, r in rows.items() if places[i]["mode"] == "balance")
        print(f"  {fmt:7} {len(places):3} places   short blocks {n:5}: {bad} set with a hole or a stub ({bad / max(n, 1):.1%}), the pages reported {said_n}"
              f"   headings {heads}: {q2} off their column line")
        worst = sorted(((r["bad"] / r["n"], i) for i, r in rows.items() if r["n"] and r["bad"]), reverse=True)
        for rate, i in worst[: (99 if show else 4)]:
            p = places[i]
            print(f"      {role_of(fmt, p['size']):9} {p['size']:g} pt in {p['width'] / measure.MMPT:.0f} mm, up to {p['most']} words: {rows[i]['bad']} of {rows[i]['n']} ({rate:.0%})")
        if show:
            for cid, pg, msg in seen: print(f"    [{fmt}] page {pg}: {cid} {msg}")
        if sheets: sheet(pdf, f"lines-{fmt}", per=6, height=600)
        hard = sum(1 for r in rows.values() if r["n"] >= 10 and r["bad"] / r["n"] > 0.10)
        print(f"      {hard} places where more than a tenth of the texts they are given cannot set clean")
        total[f"lines {fmt}: headings off their column"] = q2; total[f"lines {fmt}: places over a tenth"] = hard
        total[f"lines {fmt}: faults the page did not say"] = max(0, bad - said_n)
    print(f"  ({time.time() - t0:.1f} s)")
    return total


# ---------------------------------------------------------------- flow

def para(text): return {"t": "p", "runs": [{"s": text, "em": False, "strong": False}]}


def situations(rng, fig, wpl, fmt):
    """what running text can meet at a page's foot: name -> the blocks that follow the text leading up to it"""
    note = lambda n: {"note": [{"s": say(rng, n, "."), "em": False, "strong": False}]}
    run = lambda n, end=".": {"s": say(rng, n, end) + " ", "em": False, "strong": False}
    figure = lambda: {"t": "figure", "pic": fig, "alt": "A bar chart of closing times", "caption": build.tie(say(rng, 9, ".")), "source": say(rng, 6, ".")}
    table = lambda rows, source="": {"t": "table", "source": source, "head": ["Site", "Before", "After"], "numeric": [False, True, True],
                          "rows": [[say(rng, 2), str(9 + i % 5), str(4 + i % 3)] for i in range(rows)]}
    entries = lambda rows: (lambda b: dict(b, t="records", form=balance.record_form(b["head"], b["rows"], fmt, BRAND, inline=True)))(table(rows, "Source: " + say(rng, 4)))
    return {
        "paragraphs": lambda: [para(say(rng, 6 * wpl, ".")), para(say(rng, 2 * wpl, ".")), para(say(rng, 6 * wpl, "."))],
        "a subhead": lambda: [{"t": "h", "level": 2, "text": build.tie(say(rng, 5))}, para(say(rng, 5 * wpl, ".")), para(say(rng, 4 * wpl, "."))],
        "a figure": lambda: [figure(), para(say(rng, 5 * wpl, ".")), para(say(rng, 4 * wpl, "."))],
        "two figures": lambda: [figure(), para(say(rng, 2 * wpl, ".")), figure(), para(say(rng, 4 * wpl, "."))],
        "a table": lambda: [table(6), para(say(rng, 5 * wpl, "."))],
        "a list": lambda: [{"t": "list", "ordered": False, "items": [[run(wpl + 3)] for _ in range(5)]}, para(say(rng, 5 * wpl, "."))],
        "a note": lambda: [{"t": "p", "runs": [run(3 * wpl), note(14), run(wpl)]}, para(say(rng, 5 * wpl, "."))],
        "two notes close": lambda: [{"t": "p", "runs": [run(2 * wpl), note(18), run(4), note(18), run(2 * wpl)]}, para(say(rng, 5 * wpl, "."))],
        "a table and its source": lambda: [table(6, "Source: " + say(rng, 4)), para(say(rng, 5 * wpl, "."))],
        "records": lambda: [entries(4), para(say(rng, 5 * wpl, "."))],
    }, {"a table longer than a page": lambda: [table(70), para(say(rng, 3 * wpl, "."))]}


def flow(formats, show=False, sheets=False, steps=28):
    """each situation after a run of text from a little over half a page to a little over a whole one, in `steps`
    lengths: the situation meets the page's foot at every position"""
    t0 = time.time(); fonts = B.fonts_dir; out = os.path.join(OUT, "flow"); os.makedirs(out, exist_ok=True)
    brand = B.cfg; grid, names = {}, []
    fmts = [f for f in formats if f != "s169"]
    for fmt in fmts:
        rng = random.Random(11)
        g = scale.FORMATS[fmt]; body = g["scale"]["body"]; pitch = body * scale.LINE_HEIGHT["body"]
        page_lines = (g["size"][1] - scale.HANG[fmt] - scale.MARGIN_BOTTOM[fmt]) * measure.MMPT / pitch
        wpl = 12 if fmt != "pocket" else 7   # words a line of running text holds, about
        fig = build.Pictures(os.path.join(OUT, "ladder"), out, brand, BRAND, fmt).draw("assets/closing-time.yaml", "column")
        swept, single = situations(rng, fig, wpl, fmt)
        pages, names = [], []
        for name, make in list(swept.items()) + list(single.items()):
            for k in range(steps if name in swept else 1):
                words = round((0.55 + 0.62 * k / steps) * page_lines * wpl); lead = []
                while words > 0: n = min(words, rng.randint(3, 6) * wpl); lead.append(para(say(rng, n, "."))); words -= n
                pages.append({"kind": "flow", "blocks": [{"t": "h", "level": 1, "text": f"{name.capitalize()}, {k + 1}"}] + lead + make()})
                names.append((name, k))
        data = dict(json.load(open(os.path.join(OUT, "ladder", "rung2", f"document-{fmt}.json"), encoding="utf-8")), pages=pages, title="Fixture: flow")
        b = build.lay_out(data, os.path.join(out, f"flow-{fmt}"), fonts)
        found = findings(b); said = {page for cid, page, _ in found if cid == "copy"}
        for cid, page, msg in found:
            dp = owner(b, page)
            if cid == "Q5": continue   # a thin page is shown to an author, not counted; here every length of text is tried, and some leave a few lines overleaf
            if cid in ("L1", "L2", "Q3", "Q4") and page in said: cid = "copy"   # what the page said of itself is the author's to mend
            if dp is not None: grid.setdefault((names[dp][0], fmt), []).append((names[dp][1], cid, msg))
        if sheets: sheet(b["pdf"], f"flow-{fmt}", per=10, height=360)
    kinds = list(dict.fromkeys(n for n, _ in names))
    print(f"flow: {len(kinds)} things running text meets at a page's foot, each at {steps} positions   ({time.time() - t0:.1f} s)")
    print(f"  {'':30}" + "".join(f"{f:>22}" for f in fmts))
    for name in kinds:
        cells = []
        for f in fmts:
            fs = grid.get((name, f), []); ids = sorted({c for _, c, _ in fs})
            cells.append("·" if not fs else " ".join(f"{c}×{len({k for k, c2, _ in fs if c2 == c})}" for c in ids))
        print(f"  {name:30}" + "".join(f"{c:>22}" for c in cells))
    causes([(f"{name} [{f}] position {k + 1}", cid, msg) for (name, f), fs in grid.items() for k, cid, msg in fs])
    if show:
        for (name, f), fs in grid.items():
            for k, cid, msg in fs: print(f"    {name} [{f}] position {k + 1}: {cid} {msg}")
    out = {}
    for (name, f), fs in grid.items():
        for k, cid, msg in fs: out[f"flow {f}: {cid}"] = out.get(f"flow {f}: {cid}", 0) + 1
    return out


def examples(formats=None):
    """the documents the Typst build covers, built: their slots (with the real texts they set) feed the lines fixture"""
    import check
    slots, real = [], {"fill": [], "balance": []}
    for d in check.DOCS:
        for b in build.build(where.path(d), quiet=True, check=not d.startswith("tests/library")):
            slots += [dict(s, fmt=b["fmt"]) for s in b["slots"]]
            for s in b["slots"]: real[s["mode"]].append(s["text"])
    return slots, real


BASE = os.path.join(WORKSHOP, "tests", "jigs", "baseline.json") if BRAND == "neutral" else os.path.join(B.record()[1], "fixtures.json")


def part(which, formats, show=False, sheets=False):
    """one fixture, in this process; its counts are left in the build folder for `run` to gather. The ladder also
    builds the examples and leaves every place a short text is set in (its own and theirs) for the lines fixture"""
    os.makedirs(OUT, exist_ok=True); kept = os.path.join(OUT, "slots.json")
    if which == "ladder":
        c, slots = ladder(formats, show, sheets); more, real = examples()
        json.dump({"slots": slots + more, "real": real}, open(kept, "w"), ensure_ascii=False)
    elif which == "lines":
        k = json.load(open(kept)); c = lines(k["slots"], k["real"], formats, show, sheets)
    else: c = flow(formats, show, sheets)
    json.dump(c, open(os.path.join(OUT, f"counts-{which}-{'-'.join(formats)}.json"), "w"))
    return c


def run(which=("ladder", "lines", "flow"), formats=FORMATS, show=False, sheets=False, update=False):
    """the fixtures, and their counts against tests/jigs/baseline.json: a count may fall, never rise (a ratchet, as
    for the measured criteria). Each fixture runs in a process of its own, the lines one format at a time: the
    compiler keeps what it has set in memory, and thousands of pages add up. Returns (counts, the names that rose)"""
    os.makedirs(OUT, exist_ok=True); counts = {}
    jobs = ([("ladder", list(formats))] if "ladder" in which or ("lines" in which and not os.path.isfile(os.path.join(OUT, "slots.json")))
            or not os.path.isfile(os.path.join(OUT, "ladder", "rung2", "document-a4.json")) else [])
    jobs += [("lines", [f]) for f in formats] if "lines" in which else []
    jobs += [("flow", list(formats))] if "flow" in which else []
    for w, fm in jobs:
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "--part=" + w, "--formats=" + ",".join(fm), f"--seed={SEED}"] + (["--list"] if show else []) + (["--sheets"] if sheets else []))
        if r.returncode: print(f"the {w} fixture stopped ({r.returncode})"); return counts, [f"{w} did not finish"]
        if w in which: counts.update(json.load(open(os.path.join(OUT, f"counts-{w}-{'-'.join(fm)}.json"))))
    base = json.load(open(BASE)) if os.path.isfile(BASE) else {}
    whole = set(which) >= {"ladder", "lines", "flow"} and list(formats) == FORMATS
    rose = [k for k, v in counts.items() if v > base.get(k, 0)] if base else []
    fell = [k for k in base if counts.get(k, 0) < base[k] and (whole or k in counts)]
    for k in rose: print(f"worse   {k}: {base.get(k, 0)} → {counts[k]}")
    for k in fell: print(f"better  {k}: {base[k]} → {counts.get(k, 0)}")
    if whole and (update or not base) and not rose:
        os.makedirs(os.path.dirname(BASE), exist_ok=True)
        json.dump({k: v for k, v in sorted(counts.items()) if v}, open(BASE, "w"), indent=1); print(f"baseline written: {os.path.relpath(BASE, WORKSHOP)}")
    left = {k: v for k, v in counts.items() if v and "copy" not in k and "refuse" not in k}
    print("fixtures: " + ("nothing open" if not left else f"{sum(left.values())} open in {len(left)} counts") + (f"; {len(rose)} rose" if rose else ""))
    return counts, rose


if __name__ == "__main__":
    which = [a for a in sys.argv[1:] if not a.startswith("--")] or ["ladder", "lines", "flow"]
    fm = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--formats=")), FORMATS)
    one = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--part=")), None)
    if one: part(one, fm, "--list" in sys.argv, "--sheets" in sys.argv); sys.exit(0)
    sys.exit(1 if run(which, fm, "--list" in sys.argv, "--sheets" in sys.argv, "--update" in sys.argv)[1] else 0)
