"""Bluewaves — Griffe Studio · one text: a document's plain words, and what two texts say differently.

    uv run --frozen python core/text.py document.md [--out words.txt]
    uv run --frozen python core/text.py document.md report.md

One file: its words in reading order, a paragraph a line, without fields, marks or layout. Two files: the words of each
are compared, whatever holds them (a Griffe document, any Markdown, plain text), and each difference is named with its
line in both. Capitals, punctuation, quotation marks, dashes and line breaks are layout, not words. The words inside
chart and diagram files are left out: a report rarely writes them in its text.

Exit codes: 0 written, or the two say the same; 1 they differ; 2 a file is missing or cannot be read.
"""
import difflib, os, re, sys
import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build, document

FRONT = ("title", "subtitle", "client", "authors")
SAME = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "«": '"', "»": '"', "–": "-", "—": "-", "−": "-", "‑": "-", "\u00a0": " ", "\u202f": " ", "\u00ad": None, "\u2060": None, "\u200b": None})


def said(s):
    """a text without its Markdown: links by their words, no note calls"""
    return build.plain(re.sub(r"\[\^[^\]]+\]", "", s)).strip()


def _fields(src, first, keep):
    """[(line, words)] of a YAML mapping, in the order written"""
    out = []; lines = src.split("\n")
    def scalar(n):
        v = str(n.value); a = n.start_mark.line; raw = [re.sub(r"^\s*[|>][+-]?\d?\s*$", "", l) for l in lines[a:n.end_mark.line + 1]]
        raw[0] = raw[0][n.start_mark.column:] if raw[0] else ""
        if len(raw) > 1 and " ".join(" ".join(raw).split()).strip("\"' ") == " ".join(v.split()): out.extend((first + a + k, said(l.strip().strip("\"'"))) for k, l in enumerate(raw) if l.strip())   # a text over several lines keeps each one's own
        else: out.append((first + a, said(" ".join(v.split()))))
    def walk(n, key=None):
        if isinstance(n, yaml.MappingNode):
            for k, v in n.value:
                if keep(k.value, v): walk(v, k.value)
        elif isinstance(n, yaml.SequenceNode): [walk(v, key) for v in n.value]
        elif str(n.value).strip(): scalar(n)
    try: root = yaml.compose(src, Loader=yaml.BaseLoader)
    except yaml.YAMLError as e: raise SystemExit(f"line {first + getattr(getattr(e, 'problem_mark', None), 'line', 0)}: YAML error → check the document first (core/document.py)")
    if root is not None: walk(root)
    return out


def _markdown(text, first):
    """[(line, words, starts a paragraph)] of Markdown"""
    out = []
    for t in build.MD.parse(text):
        a = first + (t.map[0] if t.map else 0)
        if t.type == "fence" or t.type == "code_block": out += [(a + (t.type == "fence") + k, l.strip(), True) for k, l in enumerate(t.content.split("\n")) if l.strip()]
        if t.type != "inline": continue
        pics = [c for c in t.children or [] if c.type == "image"]
        if pics: out += [(a, said(x), True) for c in pics for x in (c.content, c.attrs.get("title") or "") if x]; continue
        out += [(a + k, said(l), k == 0) for k, l in enumerate(t.content.split("\n")) if said(l)]
    return out


def read(path):
    """[(line, words, starts a paragraph)] of a Griffe document, any other Markdown, or a plain text"""
    if not os.path.isfile(path): print(f"{path}: no such file", file=sys.stderr); raise SystemExit(2)
    try: src = open(path, encoding="utf-8").read().replace("\r\n", "\n")
    except UnicodeDecodeError: print(f"{path}: not a text file → give a document.md, any other Markdown or a .txt", file=sys.stderr); raise SystemExit(2)
    if not path.lower().endswith((".md", ".markdown")): return [(k, l.strip(), True) for k, l in enumerate(src.split("\n"), 1) if l.strip()]
    head = re.match(r"---\n(.*?)\n---\n", src, re.S)
    if not head: return _markdown(src, 1)
    if not re.search(r"^griffe\s*:", head[1], re.M): return _markdown(src[head.end():], src[:head.end()].count("\n") + 1)   # (another tool's front matter is no text)
    front, items, issues = document.parse(path)
    if front is None or any(getattr(i, "broken", False) for i in items): print(f"{path}: " + issues[0].text(os.path.basename(path)), file=sys.stderr); raise SystemExit(2)
    out = [(l, w, True) for l, w in _fields(head[1], 2, lambda k, v: k in FRONT)]
    for it in items:
        if isinstance(it, document.Block): out += [(l, w, True) for l, w in _fields(it.src, it.line + 1, lambda k, v: k not in document.UNPRINTED | {"date"} or isinstance(v, yaml.MappingNode))]
        else: out += _markdown(it.text, it.line)
    return out


def tokens(rows):
    """[(what is compared, what is written, its line)]"""
    out = []
    for line, words, _ in rows:
        for w in re.sub(r"\s-{1,3}\s", " ", " " + words.translate(SAME) + " ").split():
            key = re.sub(r"^(?!-\d)[^\w%€$£+]+|[^\w%€$£]+$", "", w).casefold()
            if key: out.append((key, w, line))
    return out


def differences(a, b):
    """[(line in a, its words, line in b, its words)]; a run missing on one side has no words there"""
    x, y = tokens(a), tokens(b); out = []
    at = lambda t, i: t[min(i, len(t) - 1)][2] if t else 1
    for op, i, j, k, l in difflib.SequenceMatcher(None, [t[0] for t in x], [t[0] for t in y]).get_opcodes():
        if op != "equal": out.append((at(x, i), " ".join(t[1] for t in x[i:j]), at(y, k), " ".join(t[1] for t in y[k:l])))
    return out


def main(argv):
    if not argv or "--help" in argv or "-h" in argv: print(__doc__.strip()); return 0 if argv else 2
    out = argv[argv.index("--out") + 1] if "--out" in argv and argv.index("--out") + 1 < len(argv) else None
    files = [a for a in argv if not a.startswith("--") and a != out]; odd = [a for a in argv if a.startswith("--") and a != "--out"]
    if odd or not 1 <= len(files) <= 2 or "--out" in argv and (not out or len(files) == 2): print("usage: text.py document.md [--out words.txt] | text.py document.md report.md", file=sys.stderr); return 2
    if len(files) == 1:
        text = "".join(("\n" if start and n else " " if n else "") + w for n, (_, w, start) in enumerate(read(files[0]))) + "\n"
        if out: open(out, "w", encoding="utf-8").write(text); print(f"{out}: {len(text.split())} words")
        else: print(text, end="")
        return 0
    a, b = map(read, files); found = differences(a, b); na, nb = files if os.path.basename(files[0]) == os.path.basename(files[1]) else map(os.path.basename, files); cut = lambda s: s if len(s) < 160 else s[:100].rsplit(" ", 1)[0] + f" … ({len(s.split())} words)"
    for la, wa, lb, wb in found:
        print(f"{na}:{la}  “{cut(wa)}”\n    {nb}:{lb}  “{cut(wb)}”" if wa and wb else f"{na}:{la}  “{cut(wa)}”\n    {nb}:{lb}  is missing it" if wa else f"{na}:{la}  is missing\n    {nb}:{lb}  “{cut(wb)}”")
    print(f"{len(found)} difference{'s' * (len(found) != 1)}" if found else f"ok: the same {len(tokens(a))} words")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
