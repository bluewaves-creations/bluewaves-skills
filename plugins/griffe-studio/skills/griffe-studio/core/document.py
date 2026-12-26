"""Bluewaves — Griffe Studio · document parser and validator, syntax version 1.

A document is one markdown file:
  * YAML front matter describes the document (template, brand, formats, title...);
  * fenced code blocks whose info string is `griffe <page>` are pages, written as YAML;
  * markdown outside the blocks is body text.

`check(path)` returns every issue with its line, the page concerned and the fix. No warnings:
anything worth saying is an error, so an agent never has to judge whether to act on it.
"""
import difflib, json, os, re, sys
from xml.etree import ElementTree
import yaml
from markdown_it import MarkdownIt
from mdit_py_plugins.footnote import footnote_plugin

CORE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(CORE)
if CORE not in sys.path: sys.path.insert(0, CORE)
from words import count
import signs
SYNTAX = "1"
PAGES = yaml.safe_load(open(os.path.join(CORE, "pages.yaml"), encoding="utf-8"))
# the pages whose title stands in a head that ends on the hang line (the others compose themselves, or carry no title)
HEADED = {"actions", "appendix", "case", "exercise", "figure", "investment", "list", "matrix", "numbers", "options", "profiles", "steps", "summary",
          "table", "text", "timeline"}
LABELLED = HEADED | {"contents", "title"}   # the pages with a small line over their title
COMMON = PAGES.pop("_common")
TEMPLATES = yaml.safe_load(open(os.path.join(CORE, "templates.yaml"), encoding="utf-8"))
FORMATS = {"a4": "portrait", "letter": "portrait", "pocket": "portrait", "s169": "landscape"}
RATIOS = {"3:2": 3 / 2, "4:5": 4 / 5, "1:1": 1.0, "16:9": 16 / 9, "3:4": 3 / 4}
PHOTO_PAGES = {"cover", "divider", "image", "feature", "profiles"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".svg"}
# the fields set in the display voice, besides every page's title: a character is looked for in the face that prints it
DISPLAY = {"numbers": {"value"}, "statement": {"text"}, "steps": {"title"}, "list": {"title"}, "options": {"name"}, "profiles": {"name"},
           "back": {"closing"}, "first": {"subject"}, "divider": {"lead"}}
# where a field of the front matter is printed: by a page, or by a variant of the first one. One no page of the document prints is refused
PRINTED = {"cover": {"subtitle", "client", "version", "confidentiality", "authors"}, "title": {"client", "version", "confidentiality", "authors"}, "feature": {"client"},
           "first brief": {"client", "confidentiality"}, "first memo": {"client", "confidentiality"}, "first handout": {"client", "confidentiality"}, "first letter": {"confidentiality"}}
INSTEAD = {"authors": "name who signs it in `from`", "subtitle": "say it in `lead`", "version": "tell versions apart by `date`", "client": "name them in `to`"}
UNPRINTED = {"id", "variant", "image", "alt", "highlight", "recommended", "x", "y", "lines", "thin", "records"}   # (a matrix's x and y: a place in an item, a mapping of words on the page)
DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")

FRONT = {
    "griffe":          {"type": "string", "required": True, "help": f'syntax version, "{SYNTAX}"'},
    "template":        {"type": "enum", "required": True, "values": list(TEMPLATES)},
    "brand":           {"type": "string", "required": True, "help": "a brand's name: a folder under brands/, or under a folder named in GRIFFE_BRANDS"},
    "formats":         {"type": "list", "required": True, "items": {"min": 1, "max": 4}, "of": {"type": "enum", "values": list(FORMATS)}},
    "lang":            {"type": "string", "required": True, "help": "language tag: en, fr, pt-PT"},
    "title":           {"type": "text", "required": True, "words": 14, "words_L": 8},
    "subtitle":        {"type": "text", "words": 25, "words_L": 8},
    "client":          {"type": "string", "words": 6, "words_L": 3},
    "date":            {"type": "date", "required": True},
    "version":         {"type": "string"},
    "confidentiality": {"type": "string"},
    "authors":         {"type": "list", "items": {"max": 8}, "of": "string", "help": "one name each: Tomás Reis, or Tomás Reis, Bluewaves"},
}


class Issue:
    def __init__(self, line, page, msg, fix=None):
        self.line, self.page, self.msg, self.fix = line, page, msg, fix
    def text(self, name):
        s = f"{name}:{self.line}  {self.page}  {self.msg}"
        return s + (f"\n    → {self.fix}" if self.fix else "")
    def dict(self):
        return dict(line=self.line, page=self.page, message=self.msg, fix=self.fix)


def words(s):
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)        # links count by their text
    return count(re.sub(r"[*_`]", "", s))


def over(s, cap):
    """the words past a limit, quoted: what to cut"""
    w = re.sub(r"[*_`]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)).split(); real = [i for i, x in enumerate(w) if count(x)]; w = w[real[cap]:] if len(real) > cap else []
    return f": “{' '.join(w[:8])}{' …' * (len(w) > 8)}” is over" if w else ""


MISSING = "write – where there is no value, or say it in a word: none, not known"


def suggest(name, options):
    m = difflib.get_close_matches(name, options, n=1, cutoff=.6)
    return f"did you mean `{m[0]}`?" if m else "use one of: " + ", ".join(f"`{o}`" for o in options)


# ---------------------------------------------------------------- recipe grammar (derivatives)

EMPTY, EPS = ("empty",), ("eps",)

def _seq(a, b):
    if a == EMPTY or b == EMPTY: return EMPTY
    if a == EPS: return b
    if b == EPS: return a
    return ("seq", a, b)

def _alt(a, b):
    if a == EMPTY: return b
    if b == EMPTY: return a
    return a if a == b else ("alt", a, b)

def _star(a):
    return EPS if a in (EMPTY, EPS) else ("star", a)

def compile_recipe(recipe, content):
    toks = re.findall(r"\(|\)|\||\?|\*|\+|[A-Za-z_]+", recipe); pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def take(): pos[0] += 1; return toks[pos[0] - 1]
    def alt():
        n = seq()
        while peek() == "|": take(); n = _alt(n, seq())
        return n
    def seq():
        n = EPS
        while peek() not in (None, "|", ")"): n = _seq(n, item())
        return n
    def item():
        t = take()
        if t == "(":
            n = alt(); take()
        elif t == "CONTENT":
            n = EMPTY
            for c in content: n = _alt(n, ("sym", c))
        else:
            n = ("sym", t)
        q = peek()
        if q == "?": take(); return _alt(n, EPS)
        if q == "*": take(); return _star(n)
        if q == "+": take(); return _seq(n, _star(n))
        return n
    return alt()

def nullable(n):
    k = n[0]
    if k in ("eps", "star"): return True
    if k in ("empty", "sym"): return False
    if k == "seq": return nullable(n[1]) and nullable(n[2])
    return nullable(n[1]) or nullable(n[2])

def derive(n, t):
    k = n[0]
    if k in ("empty", "eps"): return EMPTY
    if k == "sym": return EPS if n[1] == t else EMPTY
    if k == "alt": return _alt(derive(n[1], t), derive(n[2], t))
    if k == "star": return _seq(derive(n[1], t), n)
    d = _seq(derive(n[1], t), n[2])
    return _alt(d, derive(n[2], t)) if nullable(n[1]) else d

def first(n):
    k = n[0]
    if k in ("empty", "eps"): return set()
    if k == "sym": return {n[1]}
    if k == "star": return first(n[1])
    if k == "alt": return first(n[1]) | first(n[2])
    return first(n[1]) | (first(n[2]) if nullable(n[1]) else set())


def _expected(names, content):
    """name the expected pages; a full content set reads as 'a content page'"""
    names = set(names)
    if content and set(content) <= names:
        return sorted(names - set(content)) + ["a content page (" + ", ".join(content) + ")"]
    return sorted(names)


# ---------------------------------------------------------------- parsing

def keylines(src, first_line):
    """line of each top-level `key:` in a YAML mapping, so issues point at the field"""
    out = {}
    for i, l in enumerate(src.split("\n")):
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:", l)
        if m: out.setdefault(m.group(1), first_line + i)
    return out


class Block:
    def __init__(self, type, line, data, end):
        self.type, self.line, self.data, self.end = type, line, data, end
        self.keys = {}
        self.variant = None; self.flow = []          # markdown that flows on this page

class Flow:
    def __init__(self, text, line):
        self.text, self.line = text, line


def _comment_lines(src, line, page, issues):
    """YAML drops everything after ` #` as a comment: silent content loss, so it is an error"""
    for i, l in enumerate(src.split("\n")):
        bare = re.sub(r'"(?:[^"\\]|\\.)*"|\'[^\']*\'', '""', l)      # ignore quoted text
        if re.search(r"(^|\s)#", bare):
            issues.append(Issue(line + i, page, "text after `#` would be dropped as a YAML comment",
                                'quote the value: title: "Item #3 is fine"'))


def _load_yaml(src, line, page, issues):
    _comment_lines(src, line, page, issues)
    try:
        data = yaml.load(src, Loader=yaml.BaseLoader)    # every scalar stays a string: no yes/no surprises
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        issues.append(Issue(line + (mark.line if mark else 0), page, f"YAML error: {getattr(e, 'problem', e)}",
                            'quote any value that contains ": " or starts with a symbol, e.g. title: "Risk: what changed"'))
        return None
    return data if data is not None else {}


def parse(path):
    issues = []
    src = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    if not src.startswith("---\n"):
        return None, [], [Issue(1, "front matter", "the file must start with front matter between two `---` lines")]
    end = src.find("\n---\n", 4)
    if end < 0:
        return None, [], [Issue(1, "front matter", "front matter is not closed: add a line `---` after it")]
    front = _load_yaml(src[4:end], 2, "front matter", issues)
    if isinstance(front, dict): front["_keys"] = keylines(src[4:end], 2); front["_src"] = src[4:end]
    offset = src[:end + 5].count("\n")                    # body line 0 is this file line + 1
    body = src[end + 5:]; lines = body.split("\n")

    md = MarkdownIt("commonmark").enable("table").use(footnote_plugin)
    items, cursor = [], 0
    def flush(upto):
        chunk = lines[cursor:upto]
        if any(l.strip() for l in chunk):
            k = next(i for i, l in enumerate(chunk) if l.strip())
            items.append(Flow("\n".join(chunk[k:]), offset + cursor + k + 1))
    for tok in md.parse(body):
        info = tok.info.strip().split() if tok.type == "fence" else []
        if not info or info[0] != "griffe":
            continue
        a, b = tok.map; line = offset + a + 1
        if tok.level != 0:
            issues.append(Issue(line, "block", "a griffe block must start at the beginning of a line, outside lists and quotes")); continue
        flush(a); cursor = b
        closing = lines[b - 1].strip() if b - 1 < len(lines) else ""
        if b - a < 2 or not (closing.startswith(tok.markup[0] * 3) and set(closing) <= {tok.markup[0]}):
            issues.append(Issue(line, info[1] if len(info) > 1 else "block", "this block is never closed, so everything after it is read as its fields",
                                "add a line with ``` after the block's last field"))
            continue
        if len(info) != 2:
            issues.append(Issue(line, "block", f"the info string must be `griffe <page>`, got `{tok.info.strip()}`",
                                "write the variant inside the block: variant: <name>" if len(info) > 2 else "name the page: ```griffe summary"))
            continue
        data = _load_yaml(tok.content, line + 1, info[1], issues)
        broken = data is None
        if not broken and not isinstance(data, dict):
            issues.append(Issue(line + 1, info[1], "a block holds fields as `name: value` lines", "write one field per line, like `title: Ownership comes first`")); broken = True
        blk = Block(info[1], line, {} if broken else data, offset + b); blk.src = tok.content
        blk.keys, blk.broken = keylines(tok.content, line + 1), broken     # a broken block still counts in the recipe
        items.append(blk)
    flush(len(lines))
    return front, items, issues


# ---------------------------------------------------------------- field validation

def locate(ctx, v, line):
    """the line where a scalar value is written, so issues inside lists point at the item"""
    first_line, lines = ctx.get("src", (None, []))
    if first_line is None or not isinstance(v, str) or len(v.strip()) < 2: return line
    for i, l in enumerate(lines):
        if first_line + i >= line and v.strip() in l: return first_line + i
    return line


def check_value(v, f, where, ctx, issues, line, page):
    line = locate(ctx, v, line)
    t = f.get("type") if isinstance(f, dict) else f
    if isinstance(f, str): f = {"type": f}
    if t in ("text", "prose", "string", "alt", "date", "image", "enum", "bool", "int"):
        if not isinstance(v, str):
            issues.append(Issue(line, page, f"`{where}` must be a single value, not a {'list' if isinstance(v, list) else 'mapping'}", "write the value on the same line, after the colon")); return
        if not v.strip():
            issues.append(Issue(line, page, f"`{where}` is empty", MISSING if where.startswith("rows[") else "fill it or remove the line")); return
    if t in ("text", "prose", "string", "alt"):
        if t in ("text", "string", "alt") and "\n" in v.strip():
            issues.append(Issue(line, page, f"`{where}` must be one line"))
        n = words(v)
        cap = f.get("words_L", f.get("words")) if ctx.get("orientation") == "landscape" else f.get("words")
        beside = ctx.get("orientation") == "landscape" and f.get("words_L_exhibit") and isinstance(ctx.get("block"), dict) and ctx["block"].get("exhibit")
        if beside: cap = f["words_L_exhibit"]   # an exhibit beside the text halves its width on a slide
        blk = ctx.get("block") if isinstance(ctx.get("block"), dict) else {}
        people = blk.get("people") if isinstance(blk.get("people"), list) else []
        crowded = ctx.get("orientation") == "landscape" and f.get("words_L_portraits") and (len(people) > 4 or (len(people) > 2 and any(isinstance(p_, dict) and p_.get("image") for p_ in people)))
        if crowded: cap = f["words_L_portraits"]   # three or four portraits, or five or six people, share the slide
        if cap and n > cap:
            on = " beside an exhibit on a slide" if beside else " with three or more portraits, or five or six people, on a slide" if crowded else " on a slide" if cap != f.get("words") else ""
            issues.append(Issue(line, page, f"`{where}` has {n} words, at most {cap}{on}" + (over(v, cap) if n <= 3 * cap else ""), f.get("instead", "shorten it")))
        if "chars" in f and len(v) > f["chars"]:
            issues.append(Issue(line, page, f"`{where}` has {len(v)} characters, at most {f['chars']}", f.get("instead", "abbreviate it")))
        if t == "alt" and n < 3:
            issues.append(Issue(line, page, f"`{where}` is too short to describe the image", "describe what the image shows in a full phrase"))
        if where.split(".")[-1].split("[")[0] == "title" and v.rstrip().endswith((",", ";", ":")):   # a title cut at a clause reads as cut off
            issues.append(Issue(line, page, f"`{where}` ends on `{v.rstrip()[-1]}`: a title is a whole phrase", "end it without the mark, or finish the phrase"))
    elif t == "date":
        if not DATE.match(v): issues.append(Issue(line, page, f"`{where}` must be a date: YYYY-MM-DD, YYYY-MM or YYYY", "write it like 2026-12-31"))
    elif t == "enum":
        if v not in f["values"]: issues.append(Issue(line, page, f"`{where}` cannot be `{v}`", suggest(v, f["values"])))
    elif t == "bool":
        if v not in ("true", "false"): issues.append(Issue(line, page, f"`{where}` must be true or false"))
    elif t == "int":
        if not re.fullmatch(r"-?\d+", v): issues.append(Issue(line, page, f"`{where}` must be a whole number", "write digits only, like 8")); return
        hi = f.get("max"); hi = ctx.get(hi) if isinstance(hi, str) else hi
        if int(v) < f.get("min", -10**9) or (hi is not None and int(v) > hi):
            issues.append(Issue(line, page, f"`{where}` must be between {f.get('min')} and {hi}", f"use a number from {f.get('min')} to {hi}"))
    elif t == "image":
        check_image(v, where, ctx, issues, line, page)
    elif t == "list":
        if not isinstance(v, list):
            issues.append(Issue(line, page, f"`{where}` must be a list, one `- ` line per item", "put each item on its own line, indented, starting with `- `")); return
        lim = f.get("items", {}); hi = lim.get("max_L", lim.get("max")) if ctx["orientation"] == "landscape" else lim.get("max")
        if lim.get("max_records") and isinstance(ctx.get("block"), dict) and ctx["block"].get("records") == "true": hi = lim["max_records_L" if ctx["orientation"] == "landscape" else "max_records"]
        if len(v) < lim.get("min", 0):
            issues.append(Issue(line, page, f"`{where}` has {len(v)} items, at least {lim['min']}", lim.get("instead_min") or f"add {lim['min'] - len(v)} more, or choose another page"))
        if hi is not None and len(v) > hi:
            issues.append(Issue(line, page, f"`{where}` has {len(v)} items, at most {hi}", lim.get("instead") or f"keep {hi}, and move the rest to another page"))
        of = f.get("of", "string")
        for i, x in enumerate(v, 1):
            if isinstance(of, dict) and "type" not in of:
                check_mapping(x, of, f"{where}[{i}]", ctx, issues, line, page)
            else:
                check_value(x, of, f"{where}[{i}]", ctx, issues, line, page)
        cap = lim.get("max_with_image")
        if cap and len(v) > cap and all(isinstance(x, dict) and x.get("image") for x in v):
            issues.append(Issue(line, page, f"`{where}` has {len(v)} people with portraits, at most {cap}",
                                f"keep {cap} portraits, or remove the portraits to list up to {lim.get('max')} people"))
        if f.get("one_true"):   # one highlight, one recommendation: the accent points at one thing (design standard D2)
            k = f["one_true"]; on = [i for i, x in enumerate(v, 1) if isinstance(x, dict) and str(x.get(k, "")).lower() in ("true", "yes")]
            if len(on) > 1:
                issues.append(Issue(line, page, f"`{where}`: {len(on)} items have `{k}: true`, at most one",
                                    f"keep `{k}: true` on the one that matters (items {', '.join(map(str, on))}), remove it from the others"))
        if f.get("all_or_none"):
            k = f["all_or_none"][0]; have = [isinstance(x, dict) and k in x for x in v]
            if any(have) and not all(have):
                issues.append(Issue(line, page, f"`{where}`: some items have `{k}` and some do not", f"give `{k}` (and `alt`) to every item, or to none"))
    elif t == "mapping":
        check_mapping(v, f["fields"], where, ctx, issues, line, page)


def check_mapping(v, fields, where, ctx, issues, line, page, extra=(), keys=None):
    keys = keys or {}
    if not isinstance(v, dict):
        issues.append(Issue(line, page, f"`{where}` must be a mapping of `name: value` lines", "indent its fields under it, one `name: value` per line")); return
    for k in v:
        if k not in fields and k not in extra:
            free = [x for x in fields if not x.startswith("_") and x not in v]
            if " " in k.strip():   # a sentence where a field name should be: a comma split a value inside { … }
                issues.append(Issue(keys.get(k, line), page, f"a comma split a value in `{where}`: “{k.strip()}” was read as a field name",
                                    'quote the value that contains the comma, or write the item in block style, one field per line'))
            else:
                issues.append(Issue(keys.get(k, line), page, f"unknown field `{where + '.' if where else ''}{k}`", suggest(k, free) if free else "remove it"))
    for k, f in fields.items():
        full = f"{where}.{k}" if where else k
        if k not in v:
            if f.get("required"):
                issues.append(Issue(line, page, f"missing `{full}`", f.get("help") or f"add `{full.split('.')[-1]}:` with its value"))
            continue
        if f.get("same_length_as") and isinstance(v[k], list):
            n = len(ctx["block"].get(f["same_length_as"], []))
            if len(v[k]) != n:
                vals = [str(x) for x in v[k]]
                split = next((f"{a},{b}" for a, b in zip(vals, vals[1:]) if re.search(r"\d$", a) and re.match(r"\d{3}\b", b)), None)
                if split and len(v[k]) > n:   # an unquoted thousands separator split a number in an inline list
                    issues.append(Issue(keys.get(k, line), page, f"a comma split a number in `{full}`: “{split}” became two values",
                                        f'quote it: "{split}"'))
                else:
                    issues.append(Issue(keys.get(k, line), page, f"`{full}` has {len(v[k])} values for {n} {f['same_length_as']}", "give one value per criterion, in the same order"))
        check_value(v[k], f, full, ctx, issues, keys.get(k, line), page)


def held(spec, ctx, where, page):
    """a measured drawing (core/pen.py) is drawn here in each format of the document, in the place it will have: what one
    of them cannot hold to the standard is said now, never at the build"""
    import diagrams, scale
    said = []; source = bool((ctx.get("block") or {}).get("source") or spec.get("of")); pair = where.startswith("figures[")
    for f in ctx.get("formats", []):
        slot = ("half" if pair and f == "s169" else "full") if page == "figure" else "exhibit" if where.startswith("exhibit") else "column"
        room = scale.room(f, source, pair) if page == "figure" else None
        try: diagrams.render(spec, ctx.get("brand", "neutral"), f, slot, room=room, lang=ctx.get("lang", "en"))
        except diagrams.Refused as e: said.append(str(e))
    return list(dict.fromkeys(said))


def check_image(v, where, ctx, issues, line, page):
    p = os.path.normpath(os.path.join(ctx["dir"], v))
    if os.path.isabs(v) or not p.startswith(ctx["dir"]):
        issues.append(Issue(line, page, f"`{where}` must be a path inside the document folder", "copy the file into assets/ and write assets/<name>")); return
    ext = os.path.splitext(v)[1].lower()
    if ext in (".yaml", ".yml"):
        if page in PHOTO_PAGES:
            issues.append(Issue(line, page, f"`{where}`: a chart cannot go on a `{page}` page", "place charts on figure pages or in body text")); return
        if not os.path.isfile(p):
            issues.append(Issue(line, page, f"`{where}`: file not found: {v}", "check the path from the document's folder, or copy the file there")); return
        import charts, diagrams
        try:
            spec = yaml.safe_load(open(p, encoding="utf-8"))
        except yaml.YAMLError as e:
            issues.append(Issue(line, page, f"`{where}`: the chart file is not valid YAML: {getattr(e, 'problem', e)}", "follow the YAML rules in authoring.md")); return
        spec = spec if isinstance(spec, dict) else {}
        if "diagram" in spec:
            errs = diagrams.validate(spec)
        else:
            errs = (diagrams.measured(spec) or charts).validate(spec)
            n_items = len(spec.get("items") or [])
        errs = errs + diagrams.of(spec)
        if "diagram" in spec and page == "figure" and ctx.get("orientation") == "landscape":
            # a slide's figure area is about 100 mm tall: the largest diagrams that fit it, labels at 20 pt
            kind = spec.get("diagram"); st = spec.get("steps") or []; br = spec.get("branches") or []
            if kind == "flow" and len(st) > 4: errs.append(f"{len(st)} steps on a slide, at most 4 → merge steps; the full process belongs in a report")
            if kind == "cycle" and any(isinstance(x, dict) and x.get("note") for x in st):
                errs.append("notes on a slide cycle: a slide shows the steps only → remove the notes, or say them aloud")
            if kind == "tree" and len(br) > 3: errs.append(f"{len(br)} branches on a slide, at most 3 → group branches, or use a table")
            leaves = [lf for b in br if isinstance(b, dict) for lf in ((b.get("leaves") or []))]
            if kind == "tree" and any(len((b or {}).get("leaves") or []) > 2 for b in br if isinstance(b, dict)):
                errs.append("more than 2 leaves on a slide branch → keep the 2 that matter")
            if kind == "tree" and any(count(lf) > 4 for lf in leaves):
                errs.append("a leaf of more than 4 words on a slide → keep leaves to a short phrase")
        if "diagram" in spec and page in ("case", "text") and ctx.get("orientation") == "landscape":
            n = len(spec.get("steps") or spec.get("branches") or [])
            if n > 3: errs.append(f"{n} steps in a slide exhibit, at most 3 → merge steps, or give the diagram a figure page")
            if any(isinstance(x, dict) and x.get("note") for x in (spec.get("steps") or [])):
                errs.append("notes on a slide exhibit: beside text, a slide shows the steps only → remove the notes, or give the diagram a figure page")
        if "diagram" not in spec:
            n_items = len(spec.get("items") or [])
            ex_cap = 4 if ctx.get("orientation") == "landscape" else 6   # beside text; on a slide, labels are 20 pt
            if page in ("case", "text") and spec.get("type") in ("bar", "column") and n_items > ex_cap:
                errs.append(f"{n_items} items in an exhibit, at most {ex_cap} → keep {ex_cap}, or put the chart on a figure page")
            elif ctx.get("orientation") == "landscape" and spec.get("type") in ("bar", "column"):
                cap = 5 if where.startswith("figures[") else 6   # a slide is read across a room: labels at 20 pt
                if n_items > cap: errs.append(f"{n_items} items on a slide, at most {cap} → keep the {cap} that matter; the full series belongs in a report")
            elif ctx.get("orientation") == "landscape" and spec.get("type") == "line" and n_items > 12:
                errs.append(f"{n_items} points on a slide, at most 12 → show quarters or months, not weeks")
        # a drawing with a figure page to itself fits the field under the page's head on every format the document
        # builds in (core/scale.py field): drawn here as the build draws it, so a chart or a diagram the page cannot
        # hold is shortened before any build, never left to push the page's content overleaf
        if ("diagram" in spec or diagrams.measured(spec)) and not errs: errs += held(spec, ctx, where, page)
        if not diagrams.measured(spec) and page == "figure" and where == "image" and ctx.get("orientation") == "portrait" and not errs:
            import scale
            for f in ctx.get("formats", []):
                if f not in charts.FIELD: continue
                try:
                    room = scale.field(f, bool((ctx.get("block") or {}).get("source") or spec.get("of")))
                    svg = (diagrams.render(spec, ctx.get("brand", "neutral"), f, "full", room=room) if "diagram" in spec else charts.chart(spec, ctx.get("brand", "neutral"), f, "full", lang=ctx.get("lang", "en")))
                    h = float(re.search(r'height="([\d.]+)mm"', svg).group(1))
                except Exception:
                    continue
                clipped = next((t for t in charts.frame_issues(svg, ctx.get("brand", "neutral")) if t.endswith("the drawing")), None)
                if clipped: errs.append(f"on {f}, {clipped[1:]} → shorten it"); break
                if h > room + 0.5:
                    many = spec.get("items") or spec.get("steps") or spec.get("branches") or []
                    keep = max(1, int(len(many) * room / h))
                    what = "bars" if "diagram" not in spec else "steps" if spec.get("steps") else "branches"
                    errs.append(f"the drawing is {h:.0f} mm tall on {f}, and a figure page there holds {room:.0f} mm → keep about {keep} {what}, or shorten the labels and notes; the full series belongs in a table")
                    break
        for err in errs:
            msg, _, fix = err.partition(" → ")   # chart and diagram rules state their own fix after an arrow
            issues.append(Issue(line, page, f"`{where}` ({v}): {msg}", fix or "see charts and diagrams in authoring.md"))
        return
    if ext not in IMAGE_EXT:
        issues.append(Issue(line, page, f"`{where}`: {ext or 'no extension'} is not supported", "use jpg or png for photographs, a chart .yaml for charts, svg for diagrams")); return
    if not os.path.isfile(p):
        issues.append(Issue(line, page, f"`{where}`: file not found: {v}", "check the path from the document's folder, or copy the file there")); return
    if ext in (".jpg", ".jpeg", ".png"):
        import brand as brands
        b = brands.load(ctx.get("brand", "neutral"))
        if not b.can["photography"]:   # the brand's own rule, said before anything is built
            issues.append(Issue(line, page, f"`{where}`: the {b.cfg.get('name', b.name)} brand sets no photographs",
                                "remove the photograph" + (", or use another page kind" if page in ("image", "feature") else "") + "; a chart or a diagram says it in this brand")); return
    if ext == ".svg":
        if page in PHOTO_PAGES:
            issues.append(Issue(line, page, f"`{where}`: {v} is a drawing, and this page sets a photograph", "put the drawing on a figure page, or give a jpg or a png here")); return
        try: svg_size(p)
        except ValueError as e: issues.append(Issue(line, page, f"`{where}`: {v} {e}", "export it again as a plain SVG with a viewBox"))
        return
    # wherever it stands: the audit holds every photograph to the five ratios
    from PIL import Image
    w, h = Image.open(p).size; r = w / h
    name, best = min(RATIOS.items(), key=lambda kv: abs(kv[1] - r) / kv[1])
    if abs(best - r) / best > .01:
        issues.append(Issue(line, page, f"`{where}` is {w}×{h} ({r:.3f}); photographs use 3:2, 4:5, 1:1, 16:9 or 3:4",
                            f"crop it to {name}"))


SVG_MM = {"mm": 1, "cm": 10, "in": 25.4, "pt": 25.4 / 72}

def svg_size(path):
    """(width, height, printed) of a ready-made SVG: in mm, printed True, when it gives its size in mm, cm, in or pt;
    else the two sides of its viewBox, printed False. ValueError says what the file lacks"""
    try: root = ElementTree.parse(path).getroot()
    except (ElementTree.ParseError, UnicodeDecodeError, LookupError) as e: raise ValueError(f"is not an SVG that can be placed ({e})")
    if root.tag != "{http://www.w3.org/2000/svg}svg": raise ValueError("is not an SVG that can be placed (its root is not an <svg> in the SVG namespace)")
    sides = [re.fullmatch(r"\s*([\d.]+)\s*([a-z]*)\s*", root.get(k, "")) for k in ("width", "height")]
    if all(m and m[2] in SVG_MM and float(m[1]) > 0 for m in sides): return *(float(m[1]) * SVG_MM[m[2]] for m in sides), True
    try: w, h = (float(x) for x in re.split(r"[\s,]+", root.get("viewBox", "").strip())[2:])
    except ValueError: w = h = 0
    if w > 0 and h > 0: return w, h, False
    if all(m and m[2] in ("", "px") and float(m[1]) > 0 for m in sides): return float(sides[0][1]), float(sides[1][1]), False
    raise ValueError("has no viewBox and no size, so its shape is not known")


# ---------------------------------------------------------------- body text

def check_flow(text, line, ctx, issues, template, owner):
    md = MarkdownIt("commonmark").enable("table").use(footnote_plugin)
    toks = md.parse(text); images = []
    for i, t in enumerate(toks):
        ln = line + (t.map[0] if t.map else 0)
        if t.type == "heading_open":
            lvl = int(t.tag[1])
            if lvl == 1:
                issues.append(Issue(ln, owner, "`#` headings are not used in body text",
                                    "open the section with a divider block, then use ## and ###" if "divider" in ctx["recipe"] else "use ## and ###"))
            elif lvl > 3:
                issues.append(Issue(ln, owner, f"`{'#' * lvl}` is too deep", "use ## and ### only"))
        elif t.type in ("html_block", "html_inline") or (t.type == "inline" and any(c.type == "html_inline" for c in t.children or [])):
            issues.append(Issue(ln, owner, "raw HTML is not allowed", "use markdown, or a griffe block"))
        elif t.type == "fence":
            if t.info.strip().split()[:1] == ["mermaid"]:
                issues.append(Issue(ln, owner, "diagrams are placed as image files", "render the diagram to SVG and place it with ![Caption](assets/diagram.svg)"))
        elif t.type == "inline":
            kids = [c for c in t.children or [] if not (c.type == "text" and not c.content.strip()) and c.type != "softbreak"]
            for c in t.children or []:
                if c.type == "image":
                    images.append(ln)
                    alt = "".join(x.content for x in c.children or [])
                    if len(kids) > 1:
                        issues.append(Issue(ln, owner, "an image must stand on its own line", "put a blank line before and after ![Caption](path)"))
                    if words(alt) < 3:
                        issues.append(Issue(ln, owner, "an inline figure needs its caption as the image text", "![Revenue doubled after the 2025 launch](assets/revenue.svg)"))
                    check_image(c.attrs.get("src", ""), "image", ctx, issues, ln, owner)
        elif t.type == "td_open" or t.type == "th_open":
            cell = toks[i + 1].content if i + 1 < len(toks) else ""
            if t.type == "td_open" and not cell.strip():
                issues.append(Issue(ln, owner, "a table cell is empty", MISSING))
            if words(cell) > 12:
                issues.append(Issue(ln, owner, f"a table cell has {words(cell)} words, at most 12" + over(cell, 12), "keep cells short; entries with prose belong on a list page"))
    return images


def check_tables(it, ctx, issues, owner):
    """a table in running text whose words are too wide to stand side by side, on any format the document builds in"""
    import balance, build
    toks = build.MD.parse(it.text); placed = set()
    for i, t in enumerate(toks):
        if t.type == "inline" and t.content.startswith("Layout:") and i not in placed: issues.append(Issue(it.line + t.map[0], owner, "`Layout:` does not stand under a table", "put `Layout: records` right after the table, a blank line between them, and its `Source:` line after it"))
        if t.type != "table_open": continue
        head, rows, numeric, j = build.table_at(toks, i); asked = build.layout_of(toks, j)
        if asked is not None: placed.add(j + 2)
        if asked and len(head) > 10: issues.append(Issue(it.line + t.map[0], owner, f"records of {len(head) - 1} values, at most 9", "split the table into two")); continue
        if asked not in (None, "records"): issues.append(Issue(it.line + toks[j + 1].map[0], owner, f"a table has no layout `{asked}`", "write `Layout: records`, or remove the line")); continue
        for f in ctx["formats"]:
            if FORMATS.get(f) != "portrait": continue
            if asked:
                need, room, word = balance.record_need(head, rows, f, ctx["brand"], inline=True)
                if need > room: issues.append(Issue(it.line + t.map[0], owner, f"“{word}” is wider than its place in a record on {f}: {need / 72 * 25.4:.0f} mm for {room / 72 * 25.4:.0f}", f"shorten “{word}”")); break
                continue
            need, room, longest = balance.table_need(head, rows, numeric, f, ctx["brand"])
            if need > room:
                issues.append(Issue(it.line + t.map[0], owner, f"the columns of this table would run into each other on {f}: its longest words need {need / 72 * 25.4:.0f} mm side by side, and the text is {room / 72 * 25.4:.0f} mm wide",
                                    "shorten " + " or ".join(f"“{x}”" for x in longest[:2]) + (", take out a column, put the table on a `table` page" if ctx.get("table_page") else ", take out a column") + ", or set it as records: a line `Layout: records` under it"))
                break


def check_table_page(it, ctx, issues):
    """a table with a page to itself: its columns stand apart on every format, or it is set as records"""
    import balance, build
    cols, rows = it.data.get("columns"), it.data.get("rows"); records = it.data.get("records") == "true"; at = it.keys.get("columns", it.line)
    if not isinstance(cols, list) or not isinstance(rows, list) or not all(isinstance(r, list) and all(isinstance(c, str) for c in r) for r in rows) or not all(isinstance(c, str) for c in cols): return   # (said by the fields)
    odd = next((n for n, r in enumerate(rows, 1) if len(r) != len(cols)), None)
    if odd: issues.append(Issue(it.keys.get("rows", it.line), it.type, f"`rows[{odd}]` has {len(rows[odd - 1])} cells for {len(cols)} columns", "give one cell per column, – where there is no value; quote a value that contains a comma")); return
    cols = [build.plain(c) for c in cols]; rows = [[build.plain(c) for c in r] for r in rows]; slide = ctx["orientation"] == "landscape"
    if records and slide and len(rows) > (most := {1: 3, 2: 2}.get(-(-(len(cols) - 1) // 3), 1)):
        issues.append(Issue(it.keys.get("rows", it.line), it.type, f"{len(rows)} records of {len(cols) - 1} values on a slide, which holds three records of three values, or two of six", f"keep {most} records a slide")); return
    if records and slide and (over := balance.record_over(cols, rows, "s169", ctx["brand"], bool(it.data.get("source")))):
        long, n = over; fix = f"keep {len(rows) - 1} record{'s' * (len(rows) > 2)}" if len(rows) > 1 else "put some of its values on a second slide"
        issues.append(Issue(it.keys.get("rows", it.line), it.type, f"“{long}” takes {n} lines, and these records pass the slide's foot" if n > 1 else "these records pass the slide's foot", (f"shorten “{long}”, or " if n > 1 else "") + fix)); return
    for f in ctx.get("formats", []):
        if f not in FORMATS or (FORMATS[f] == "landscape") != slide: continue
        if records:
            need, room, word = balance.record_need(cols, rows, f, ctx["brand"])
            if need > room: issues.append(Issue(at, it.type, f"“{word}” is wider than its place in a record on {f}: {need / 72 * 25.4:.0f} mm for {room / 72 * 25.4:.0f}", f"shorten “{word}”")); break
        elif not (f == "pocket" and build.as_cards(rows, len(cols))):
            need, room, longest = balance.table_need(cols, rows, [build.figures([r[c].strip() or "0" for r in rows], build.NUMERIC) for c in range(len(cols))], f, ctx["brand"], page=True)
            if need > room: issues.append(Issue(at, it.type, f"the columns of this table would run into each other on {f}: its longest words need {need / 72 * 25.4:.0f} mm side by side, and the page is {room / 72 * 25.4:.0f} mm wide", "set it as records: `records: true`; or shorten " + " or ".join(f"“{x}”" for x in longest[:2]) + ", or take out a column")); break


def check_characters(front, front_src, items, ctx, issues):
    """every character the brand's typefaces lack, where it is written. The page would set it in a fallback font, and the
    audit would stop the build on it (T4), one page at a time"""
    import brand as brands, build, unicodedata
    b = brands.load(ctx["brand"]); slide = ctx["orientation"] == "landscape"
    text = ["text_large" if slide else "text"]; display = ["display", "heading"]
    prose = ["reading"] if front.get("template") in ("editorial", "letter") and "reading" in b.faces and not slide else text
    shown = set(); found = {}   # (line, page, file) -> characters
    def look(s, faces, lines, first, page, file=None):
        """`lines`: the source the text was written in, `first` the line it starts on"""
        for ch in dict.fromkeys(s):
            if ch.isspace() or unicodedata.category(ch) in ("Cf", "Cc") or all(b.has(ch, f) for f in faces): continue
            at = [first + k for k, l in enumerate(lines) if ch in l and not re.match(r"\s*(- )?alt:", l)]
            for ln in at or [first]:
                got = found.setdefault((ln, page, file), [])
                if ch not in got: got.append(ch)
    def drawing(rel, line, page):
        """a chart's or a diagram's labels, or the words of a ready-made SVG"""
        p = os.path.join(ctx["dir"], str(rel)); ext = os.path.splitext(p)[1].lower()
        if ext not in (".yaml", ".yml", ".svg") or not os.path.isfile(p): return
        try:
            if ext == ".svg":
                said = ["".join(e.itertext()) for e in ElementTree.parse(p).iter() if str(e.tag).endswith("}text")]
                for s in said: look("".join(c for c in s if not b.has(c, "display")), text, [], line, page, rel)   # (a drawing names its own face: only what no face holds is a fault)
            else:
                def each(v):
                    if isinstance(v, dict): [each(x) for k, x in v.items() if k not in ("type", "diagram")]
                    elif isinstance(v, list): [each(x) for x in v]
                    elif isinstance(v, str): look(v, text, [], line, page, rel)
                each(yaml.safe_load(open(p, encoding="utf-8")))
        except (yaml.YAMLError, ElementTree.ParseError, UnicodeDecodeError): return   # (said by check_image)
    def walk(v, page, key, top, lines, first):
        if isinstance(v, dict):
            for k, x in v.items():
                if k == "image": drawing(x, first, page)
                elif k not in UNPRINTED or isinstance(x, dict): walk(x, page, k, False, lines, first)
        elif isinstance(v, list):
            for x in v: walk(x, page, key, top, lines, first)
        elif isinstance(v, str):
            head = (top and key == "title") or key in shown
            look(build.plain(v), display if head else text, lines, first, page)
    def fields(data, keys, src, start, page):
        """each top-level field with the lines it is written on"""
        nonlocal shown
        lines = src.split("\n"); order = sorted(keys.values())
        shown = set(DISPLAY.get(page, ()))
        if page == "divider" and not (b.cfg.get("gestures") or {}).get("section_accent"): shown = set()   # its lead takes the display voice in a brand that asks for it
        if page == "first" and data.get("variant") != "letter": shown = set()                             # a memo's subject is a line among its facts
        for k, v in data.items():
            if k in UNPRINTED and not isinstance(v, dict) and k != "image" or slide and page == "back" and k == "legal": continue   # (a slide's last page prints no legal text)
            a = keys.get(k, start); z = next((x for x in order if x > a), start + len(lines))
            if k == "image": drawing(v, a, page)
            else: walk(v, page, k, True, lines[a - start:z - start], a)
    fields({k: v for k, v in front.items() if k in ("title", "subtitle", "client", "version", "confidentiality", "authors")}, front_src[0], front_src[1], 2, "front matter")
    for it in items:
        if isinstance(it, Block):
            if not getattr(it, "broken", False): fields(it.data, it.keys, it.src, it.line + 1, it.type)
            continue
        if slide: continue
        toks = build.MD.parse(it.text); lines = it.text.split("\n"); table = False
        for i, t in enumerate(toks):
            if t.type in ("table_open", "table_close"): table = t.type == "table_open"
            if t.type != "inline": continue
            a, z = t.map or (0, len(lines))
            faces = display if toks[i - 1].type == "heading_open" else text if table else prose
            for c in t.children or []:
                if c.type in ("text", "code_inline"): look(c.content, faces, lines[a:z], it.line + a, "body")
                elif c.type == "image":
                    look(build.plain(c.content) + build.plain(c.attrs.get("title") or ""), text, lines[a:z], it.line + a, "body")
                    drawing(c.attrs.get("src", ""), it.line + a, "body")
    for (ln, page, file), chars in found.items():
        said = ", ".join(f"“{c}”" for c in chars)
        issues.append(Issue(ln, page, (f"`{file}`: " if file else "") + f"{said}: the typefaces of the {b.cfg.get('name', b.name)} brand have no such character", "say it in words"))


def check_block(it, tpl, tname, orient, ctx, issues):
    """validate one block; returns False when the page type is unknown"""
    letter = "P" if orient == "portrait" else "L"
    spec = PAGES.get(it.type)
    if not spec:
        issues.append(Issue(it.line, it.type, f"unknown page `{it.type}`", suggest(it.type, list(PAGES)))); return False
    if letter not in spec["formats"]:
        issues.append(Issue(it.line, it.type, f"`{it.type}` has no {orient} version",
                            {"body": "use text pages", "text": "write body text as markdown"}.get(it.type)))
    fields = dict(COMMON); fields.update(spec.get("fields", {})); extra = ()
    if "variants" in spec:
        names = list(spec["variants"]); v = it.data.get("variant")
        allowed = tpl.get("variants", {}).get(it.type, names)
        if v is None and getattr(it, "broken", False): pass   # its YAML fault is said, and nothing was read of it
        elif v is None:
            issues.append(Issue(it.line, it.type, "missing `variant`",
                                "; ".join(f"`{n}` for {spec['variants'][n]['use']}" for n in names if n in allowed)))
        elif v not in names:
            issues.append(Issue(it.keys.get("variant", it.line), it.type, f"unknown variant `{v}`", suggest(v, names)))
        elif v not in allowed:
            issues.append(Issue(it.keys.get("variant", it.line), it.type, f"the {tname} template uses `{it.type}` only as " + ", ".join(f"`{a}`" for a in allowed)))
        else:
            it.variant = v; fields.update(spec["variants"][v].get("fields", {}))
            vf = spec["variants"][v].get("formats")
            if vf and letter not in vf:
                ok = [n for n in names if letter in spec["variants"][n].get("formats", ["P", "L"])]
                issues.append(Issue(it.keys.get("variant", it.line), it.type, f"`{it.type}` has no `{v}` variant in {orient}",
                                    "use " + " or ".join(f"`{n}`" for n in ok)))
        extra = ("variant",)
    elif "variant" in it.data:
        issues.append(Issue(it.keys.get("variant", it.line), it.type, f"`{it.type}` has no variants", "remove the variant line"))
        extra = ("variant",)
    if getattr(it, "broken", False): return True
    ctx["block"] = it.data
    ctx["src"] = (it.line + 1, getattr(it, "src", "").split("\n"))
    ctx["variant_size"] = int(it.variant[0]) if it.type == "matrix" and it.variant else None
    check_mapping(it.data, fields, "", ctx, issues, it.line, it.type, extra, keys=it.keys)
    if it.type == "table" and isinstance(it.data.get("rows"), list) and str(it.data.get("of", "")).isdigit() and int(it.data["of"]) < len(it.data["rows"]):
        issues.append(Issue(it.keys.get("of", it.line), it.type, f"`of: {it.data['of']}`, and the table shows {len(it.data['rows'])} rows", f"give how many there are in all, {len(it.data['rows'])} or more, or leave it out"))
    if it.type == "table": check_table_page(it, ctx, issues)
    if it.type == "image" and ctx.get("orientation") == "landscape" and it.data.get("caption") and isinstance(it.data.get("image"), str):
        src = os.path.join(ctx["dir"], it.data["image"])
        if os.path.isfile(src) and os.path.splitext(src)[1].lower() in IMAGE_EXT:
            from PIL import Image
            with Image.open(src) as im: wide = im.width / im.height > 1.01
            if wide:
                issues.append(Issue(it.keys.get("caption", it.line), it.type, "a landscape photograph fills the slide, and type never sits on a photograph: this slide has no caption",
                                    "remove `caption` and say it aloud or put it in the next slide's heading, or use a portrait photograph, which keeps its caption beside it"))
    if it.type == "figure" and isinstance(it.data.get("figures"), list):   # one accent per page: a pair shares one highlight
        lit = 0
        for f in it.data["figures"]:
            src = isinstance(f, dict) and os.path.join(ctx["dir"], str(f.get("image", "")))
            if src and src.endswith((".yaml", ".yml")) and os.path.isfile(src):
                try: spec = yaml.load(open(src, encoding="utf-8"), Loader=yaml.SafeLoader) or {}
                except Exception: continue
                marks = (spec.get("items") or spec.get("steps") or spec.get("branches") or []) if isinstance(spec, dict) else []
                lit += isinstance(spec, dict) and (spec.get("type") == "line" or any(isinstance(x, dict) and x.get("highlight") for x in marks))   # a line ends on an accent point
        if lit > 1:
            issues.append(Issue(it.keys.get("figures", it.line), it.type, "both figures of the pair carry a highlight; the accent points at one thing per page",
                                "keep `highlight: true` in the figure that makes the point and remove it from the other; a line chart always ends on an accent point, so pair it with a chart that has no highlight"))
    return True


# ---------------------------------------------------------------- document

def check(path):
    path = os.path.abspath(path); front, items, issues = parse(path)
    if front is None: return issues
    ctx = {"dir": os.path.dirname(path), "orientation": "portrait", "recipe": ""}

    # front matter
    if not isinstance(front, dict):
        return issues + [Issue(2, "front matter", "front matter holds fields as `name: value` lines")]
    fk = front.pop("_keys", {}); fsrc = front.pop("_src", ""); ctx["src"] = (2, fsrc.split("\n"))
    check_mapping(front, FRONT, "", ctx, issues, 2, "front matter", keys=fk)
    if front.get("griffe") not in (None, SYNTAX):
        issues.append(Issue(fk.get("griffe", 2), "front matter", f"syntax version {front.get('griffe')} is not supported by this Griffe (version {SYNTAX})"))
    if isinstance(front.get("lang"), str) and not re.fullmatch(r"[a-z]{2,3}(-[A-Z]{2})?", front["lang"]):
        issues.append(Issue(fk.get("lang", 2), "front matter", f"`lang: {front['lang']}` is not a language tag", "a language, or a language and a country: en, fr, pt-PT"))
    tname = front.get("template"); tpl = TEMPLATES.get(tname)
    if not tpl: return issues
    fmts = front.get("formats") if isinstance(front.get("formats"), list) else []
    orients = [FORMATS[f] for f in fmts if f in FORMATS]
    if len(set(orients)) > 1:
        issues.append(Issue(fk.get("formats", 2), "front matter", "portrait and landscape formats cannot share one document",
                              "landscape pages differ; write a second document for s169 (checked here as " + orients[0] + ")"))
    orient = orients[0] if orients else "portrait"
    if orient not in tpl:
        issues.append(Issue(fk.get("formats", 2), "front matter", f"the {tname} template has no {orient} version",
                              "use " + " or ".join(k for k, v in FORMATS.items() if v in tpl))); return issues
    brand = front.get("brand")
    import brand as brands
    known = bool(brand) and bool(brands.find(brand))
    if brand and not known:
        near = suggest(brand, brands.names())   # a misspelt name is corrected; a brand kept elsewhere needs its folder named, not another brand
        issues.append(Issue(fk.get("brand", 2), "front matter", f"brand `{brand}` not found (looked in: {', '.join(brands.search())})",
                              near if near.startswith("did you mean") else "add --brands DIR to this command, DIR being the folder the brand is kept in or the brand's own skill folder (or set GRIFFE_BRANDS); found now: " + ", ".join(f"`{n}`" for n in brands.names())))
    recipe = tpl[orient]; ctx["table_page"] = "table" in recipe["recipe"].split() or "CONTENT" in recipe["recipe"] and "table" in recipe.get("content", [])
    ctx.update(orientation=orient, recipe=recipe["recipe"], formats=fmts, lang=front.get("lang", "en"), brand=brand if known else "neutral")
    letter = "P" if orient == "portrait" else "L"

    # blocks
    tokens = []; prev = None
    for it in items:
        if isinstance(it, Flow):
            if orient == "landscape":
                issues.append(Issue(it.line, "body", "landscape documents have no flowing text",
                                    "put each idea on a text page, at most 80 words")); continue
            if isinstance(prev, Block) and PAGES.get(prev.type, {}).get("flow"):
                prev.flow.append(it); owner = prev.type
            else:
                tokens.append(("body", it.line)); owner = "body"
            it.images = check_flow(it.text, it.line, ctx, issues, tname, owner)
            if known or not brand: check_tables(it, ctx, issues, owner)
            continue
        prev = it
        if check_block(it, tpl, tname, orient, ctx, issues): tokens.append((it.type, it.line))

    opens = [f"first {it.data.get('variant')}" if it.type == "first" else it.type for it in items if isinstance(it, Block) and not it.broken]
    if any(o in PRINTED for o in opens):
        for k, instead in INSTEAD.items():
            if front.get(k) and not any(k in PRINTED.get(o, ()) for o in opens):
                if opens[0] == "first letter": instead = {"authors": "name who signs it in `signature`", "subtitle": "say it in `subject`"}.get(k, instead)
                issues.append(Issue(fk.get(k, 2), "front matter", f"no page of this {tname} prints `{k}`", f"remove it, or {instead}"))

    if known or not brand: check_characters(front, (fk, fsrc), items, ctx, issues)

    # a contents page lists the sections (its dividers): with fewer than three it would hold two lines on a page or a
    # slide of its own (P4, measured Q5), and a reader needs no map of two rooms
    import balance, build
    sections = sum(1 for it in items if isinstance(it, Block) and it.type == "divider")
    for it in items:
        if isinstance(it, Block) and it.type == "contents" and sections < 3:
            issues.append(Issue(it.line, it.type, f"a contents page lists the sections, and this document has {sections}",
                                "remove the contents block; a document of three sections or more takes one"))
        elif isinstance(it, Block) and it.type == "contents" and "s169" in ctx.get("formats", []) and (known or not brand) and balance.contents_over([build.plain(str(x.data.get("title", ""))) for x in items if isinstance(x, Block) and x.type == "divider"], brand or "neutral"):
            issues.append(Issue(it.line, it.type, f"the titles of {sections} sections pass the foot of the contents slide", "join sections (eight fit, ten with short titles), or remove the contents block"))
    # a label stands on one line over a title: a page without a head has no place for one, and one too long would run on
    for it in items:
        label = it.data.get("label") if isinstance(it, Block) and it.type in PAGES and isinstance(it.data, dict) else None
        if not isinstance(label, str) or not label.strip(): continue
        at = it.keys.get("label", it.line)
        if it.type not in LABELLED: issues.append(Issue(at, it.type, f"`{it.type}` has no title at its head, so no place for a `label`", "remove the label")); continue
        for f in fmts if known or not brand else ():
            wide = balance.label_over(build.plain(label), f, brand or "neutral") if f in FORMATS else None
            if wide: issues.append(Issue(at, it.type, f"`label` is wider than the page's head on {f}", f"shorten it to about {wide} letters")); break
    # a page head holds a label and as many heading lines as its height allows on each format (core/scale.py,
    # head_lines): a longer title pushes the page's content off the hang line, so it is shortened here, before any build
    if orient == "portrait" and (known or not brand):   # (an unknown brand is reported above)
        import scale
        for it in items:
            title = it.data.get("title") if isinstance(it, Block) and it.type in HEADED and isinstance(it.data, dict) else None
            if not isinstance(title, str) or not title.strip(): continue
            for f in fmts:
                if f not in scale.FORMATS: continue
                n, most = balance.heading_lines(title, f, brand or "neutral"), 2 if f == "s169" else scale.head_lines(f)   # a slide's head holds two lines: its title is a sentence
                if n > most:
                    keep = int(len(title) * most / n * 0.95)
                    issues.append(Issue(it.keys.get("title", it.line), it.type, f"`title` sets in {n} lines on {f}; a page head holds {most}",
                                        f"shorten it to about {keep} characters; the detail goes in the page's text"))

    # recipe
    node = compile_recipe(recipe["recipe"], recipe.get("content", []))
    last = None
    for name, line in tokens:
        if name not in PAGES and name != "body": continue
        d = derive(node, name)
        if d == EMPTY:
            exp = _expected(first(node), recipe.get("content", []))
            where = f"after `{last}`" if last else "at the start"
            if name == "matrix" and tname in ("brief", "letter", "handout", "editorial"):
                issues.append(Issue(line, name, f"a {tname} has no matrix page", "a letter carries no figures: attach a brief or a report" if tname == "letter" else "draw it as a file and place it as a figure: `diagram: terrain` for risks on two axes, `diagram: levels` for things rated by criteria; the matrix page belongs to a report or a deck")); break
            issues.append(Issue(line, name, f"`{name}` cannot come {where} in a {tname}",
                                ("expected " + " or ".join(e if e.startswith("a content") else f"`{e}`" for e in exp)) if exp else "the document should end here"))
            break
        node, last = d, name
    else:
        if not nullable(node) and not any(i.msg.startswith("unknown page") for i in issues):
            exp = _expected(first(node), recipe.get("content", []))
            issues.append(Issue(items[-1].line if items else 2, tname, "the document ends too early",
                                "add " + " or ".join(e if e.startswith("a content") else f"`{e}`" for e in exp) + "; the recipe is: " + recipe["recipe"]))

    # one system per document: every section opens with the same divider design (design standard P3)
    divs = [it for it in items if isinstance(it, Block) and it.type == "divider" and it.data.get("variant")]
    kinds = list(dict.fromkeys(it.data["variant"] for it in divs))
    if len(kinds) > 1:
        odd = next(it for it in divs if it.data["variant"] != divs[0].data["variant"])
        issues.append(Issue(odd.keys.get("variant", odd.line), "divider", f"dividers in one document share one design: the first is `{kinds[0]}`, this one `{odd.data['variant']}`",
                            f"use `variant: {kinds[0]}` for every divider, or `{odd.data['variant']}` for every one"))

    # rhythm: fixed pages never repeat; pages marked may_repeat (body, table, appendix) may run on
    for (a, la), (b, lb) in zip(tokens, tokens[1:]):
        if a == b and a != "body" and not PAGES.get(a, {}).get("may_repeat"):
            issues.append(Issue(lb, b, f"two `{b}` pages in a row", "merge them, or put another page between them"))
    for page, cap in tpl.get("limits", {}).items():
        n = [l for t, l in tokens if t == page]
        if len(n) > cap:
            issues.append(Issue(n[cap], page, f"{len(n)} `{page}` pages, at most {cap} in a {tname}"))
    if tpl.get("per_section"):
        section = []
        for t, l in tokens + [("divider", None)]:
            if t == "divider":
                for page, cap in tpl["per_section"].items():
                    n = [x for p, x in section if p == page]
                    if len(n) > cap:
                        issues.append(Issue(n[cap], page, f"{len(n)} `{page}` pages in one section, at most {cap}",
                                            "keep the strongest; scarcity is what gives it weight"))
                section = []
            else:
                section.append((t, l))
    rules = tpl.get("flow", {})
    if "max_inline_images" in rules:
        found = [ln for it in items if isinstance(it, Flow) for ln in getattr(it, "images", [])]   # each Flow once
        cap = rules["max_inline_images"]
        if len(found) > cap:
            issues.append(Issue(found[cap], tname, f"{len(found)} inline images, at most {cap} in a {tname}", rules.get("instead_images")))
    return sorted(issues, key=lambda i: i.line)


USAGE = """Check a Griffe document without building it: every issue with its line, the page concerned and the fix.

    uv run --frozen python core/document.py report/document.md [more.md ...] [--brands DIR] [--json]

There are no warnings: whatever is printed must be fixed, and each line says how. --json prints the issues as data.
Exit codes: 0 the document is ready to build, 1 it has issues, 2 usage or a file that cannot be read."""


def main(argv):
    if not argv or "--help" in argv or "-h" in argv: print(USAGE); return 0 if argv else 2
    argv = list(argv)
    for i, a in enumerate(argv):   # --brands DIR: a folder that holds brands of your own
        if a == "--brands" and i + 1 < len(argv):
            import brand as brands
            brands.also(argv[i + 1]); argv[i + 1] = "--"
    as_json = "--json" in argv; files = [a for a in argv if not a.startswith("--")]
    missing = [f for f in files if not os.path.isfile(f)]
    if not files or missing:
        print((f"{missing[0]}: no such file" if missing else "name a document.md") + f"\n\n{USAGE}", file=sys.stderr); return 2
    status = 0; out = {}
    for f in files:
        issues = check(f); status |= bool(issues)
        if as_json:
            out[f] = [i.dict() for i in issues]
        else:
            name = os.path.relpath(f)
            print("\n".join(i.text(name) for i in issues) if issues else f"{name}: ok")
            if issues: print(f"{len(issues)} issue{'s' * (len(issues) > 1)}")
    if as_json: print(json.dumps(out, indent=1, ensure_ascii=False))
    return 1 if status else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
