"""Bluewaves — Griffe Studio · line breaks measured before any layout.

The page's text is broken by the layout engine itself (templates/griffe.typ, `setlines`). Two things are still
measured here, with the brand's fonts as the page sets them (advances and pair kerning, core/metrics.py):

- a drawn label, a chart's or a diagram's (`wrap`): the fewest lines that fit, chosen in a strict order (no word
  alone on the last line, no line ending on an article, a short preposition or a figure, no hole, then the evenest);
- how many lines a page title will take in its head (`heading_lines`), so the validator can refuse a title the head
  cannot hold before anything is built.
"""
import os, re
import metrics



def _width(text, size, m, ls):
    """a run's width as the page sets it: advances, the font's pair kerning, and the tracking after every character"""
    return m.width(text, size, ls)




def _lines(widths, space, limit):
    n, w = 1, 0.0
    for i, x in enumerate(widths):
        if i and w + space + x > limit: n += 1; w = x
        else: w = w + (space if i else 0) + x
    return n


PUNCT = re.compile(r"[,.;:!?\u2014\u2013)]\W*$")


HOLE, THIRD, FIFTHS = 0.7, 1 / 3, 0.4   # the design standard's numbers (T5b; measured criteria): a hole, a short last line, the preferred floor
STRONG_END = 2.0                          # a unit whose badness reaches this ends a line only when nothing else can (tier 1)


def breaks(widths, space, W, n, ends=None, pretty=False, even=False, bad=None, one=None, short=None, lead=False, faults=False):
    """the best way to set the units in exactly n lines no wider than W (see _breaks for the order). The holes and
    the short last line are judged on the page against the longest line, which the search cannot know before it
    has chosen: so it searches against a reference (the measure, or the mean line), reads the chosen lines exactly,
    and searches again against their longest line until the choice holds (four rounds at most). The exact tiers
    decide between the rounds."""
    mean = (sum(widths) + space * (len(widths) - n)) / max(n, 1)
    refs, tried, seen, best = [None] + ([mean] if pretty else []), set(), set(), None   # a block that fills first is also searched against its mean line: its longest may stand well inside the measure
    while refs and len(tried) < 4:
        R = refs.pop(0)
        if R in tried: continue
        tried.add(R)
        got = _breaks(widths, space, W, n, ends, pretty, even, bad, one, short, lead, R)
        if got is None: break
        st, t4 = got
        exact = tiers_of(widths, space, st, ends, bad, one, short, pretty, even, lead)
        if best is None or (exact, t4) < best[:2]: best = (exact, t4, st)
        if tuple(st) not in seen: refs.append(max(_line_widths(widths, space, st)))
        seen.add(tuple(st))
    if best is None: return (None, None) if faults else None
    return (best[2], best[0]) if faults else best[2]


def _line_widths(widths, space, starts):
    cut = [0] + list(starts) + [len(widths)]
    return [sum(widths[a:b]) + space * (b - a - 1) for a, b in zip(cut, cut[1:])]


def tiers_of(widths, space, starts, ends=None, bad=None, one=None, short=None, pretty=False, even=False, lead=False):
    """the faults of tiers 0 to 3 a set of lines shows on the page, the holes and the short last line read against
    its longest line, as the measured criteria read them (Q3, Q4)"""
    u = len(widths); ends = ends or [0] * u; bad = bad or [0.0] * u
    cut = [0] + list(starts) + [u]; L = _line_widths(widths, space, starts); top = max(L); n = len(L)
    t = [0, 0, 0, 0]
    if n > 1 and cut[-1] - cut[-2] == 1 and one and one[cut[-2]] and not (ends[cut[-2] - 1] == 1 and not pretty): t[0] += 1
    for x, b in enumerate(cut[1:-1]):
        if not pretty and b >= 2 and ends[b - 2] == 2 and (short is None or short[b - 1]): t[0] += 1
        if bad[b - 1] >= STRONG_END: t[1] += 1
        if L[x] < HOLE * top and (ends[b - 1] != 2 or (lead and L[x] < 0.6 * top)): t[2] += 1
    if n > 1 and ends[cut[-2] - 1] != 2:
        if L[-1] < THIRD * top: t[3] += 1
        if not pretty and not even and L[-1] > L[-2] + 1: t[3] += 1
    return tuple(t)


def _breaks(widths, space, W, n, ends=None, pretty=False, even=False, bad=None, one=None, short=None, lead=False, R=None):
    """one search: the start index of every line after the first, and the evenness cost (tier 4), or None.

    The choice is a strict order, never a trade between unlike things: each candidate scores a tuple, compared tier
    by tier, so no amount of evenness buys a fault of a higher tier (design standard T5, T5b).
      0  never: one word alone on the last line (a comma may set it apart in display text); in display text, a line
         that ends on the short first word of a new sentence ("today. Write /")
      1  a line that ends on an article, a short preposition, a pronoun subject, a figure or a quantity in words
      2  a hole: a line before the last under seven tenths of the reference (the measure in a block that fills first,
         the mean line in display text) or of the line above it (the first line: of the one below); counted once per
         line, and a line that ends a sentence may stop short
      3  a last line under a third of the reference or of the line above (unless it is a sentence of its own); in
         display text, a last line that outgrows the one above it (unless a sentence ends above it)
      4  evenness: in display text every line near the mean, none longer than the one above; in a block that fills
         first (pretty) every line but the last toward the full measure, the slack going down the block, the last line
         at two fifths or more; then a full stop or a comma ends a line best, a conjunction, a long preposition or a
         compound modifier a little worse
    """
    u = len(widths)
    pre = [0.0]
    for x in widths: pre.append(pre[-1] + x)
    lw = lambda i, j: pre[j] - pre[i] + space * (j - i - 1)
    mean = (pre[u] + space * (u - n)) / n
    R = R or (W if pretty else mean)                # the reference a hole and a short last line are read against
    ends = ends or [0] * u
    bad = bad or [0.0] * u
    T = (W if pretty else mean) ** 2                # tier 4 in units of the reference squared: comparable across sizes
    def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2], a[3] + b[3], a[4] + b[4])
    best, back = {}, {}
    def own(k, i, j):
        """the faults of the line units[i:j], the k-th of n, read on its own"""
        w = lw(i, j); last = k == n
        t0 = t1 = t2 = t3 = 0; t4 = 0.0
        if last and n > 1 and j - i == 1 and one and one[i] and not (ends[i - 1] == 1 and not pretty): t0 += 1
        if not last and bad[j - 1] >= STRONG_END: t1 += 1
        if not last and w < HOLE * R and (ends[j - 1] != 2 or (lead and w < 0.6 * W)): t2 += 1   # a sentence may stop short; in a lead, at three fifths
        if last and n > 1 and w < THIRD * R and ends[i - 1] != 2: t3 += 1
        if pretty:
            if not last: t4 += 2.0 ** (n - k) * (w - W) ** 2 + (14 * (HOLE * W - w) ** 2 if w < HOLE * W else 0)   # fill first: the slack goes down the block
            elif n > 1 and w < FIFTHS * W: t4 += 60 * (FIFTHS * W - w) ** 2
        else:
            if last and w < mean: t4 += 0.5 * (mean - w) ** 2 + (4 * (0.5 * mean - w) ** 2 if w < 0.5 * mean else 0)   # a short last line costs half as much as a long one
            else: t4 += (w - mean) ** 2
        if not last and 0 < bad[j - 1] < STRONG_END: t4 += bad[j - 1] * (0.9 * R) ** 2
        return (t0, t1, t2, t3, t4 / T)
    def pair(k, h, i, j):
        """the faults the line units[i:j] makes with the line above it, units[h:i]"""
        w, pw = lw(i, j), lw(h, i); last = k == n; sentence = ends[i - 1] == 2
        t0 = t2 = t3 = 0; t4 = 0.0
        # a hole is a line, counted once: against the reference (own), else against the line above; the first line also against the one below
        if not last and w < HOLE * pw and w >= HOLE * R and (ends[j - 1] != 2 or (lead and w < 0.6 * W)): t2 += 1
        if h == 0 and pw < HOLE * w and pw >= HOLE * R and not sentence: t2 += 1
        if last and w < THIRD * pw and not sentence: t3 += 1
        if last and not pretty and not even and not sentence and w > pw + 1: t3 += 1          # T5b: the last line never outgrows the one above
        if w > pw and not (pretty and not last) and not sentence: t4 += (0.3 if even else 6.0 if last else 0.5) * (w - pw) ** 2
        if ends[i - 1] > 0 and pretty: t4 -= (0.15 * W) ** 2 if sentence else 0               # running text fills its lines: a full stop ends one only when it costs little
        elif ends[i - 1] > 0 and not (lead and sentence and pw < 0.6 * W): t4 -= ((0.7 if sentence else 0.3) * mean) ** 2   # a full stop, then a comma, ends a line best; in a lead, only a line of three fifths ends on its full stop
        if i >= 2 and ends[i - 2] == 2 and (short is None or short[i - 1]):
            if pretty: t4 += (0.3 * R) ** 2                                                   # running text may end a line on a sentence's short opener
            else: t0 += 1                                                                     # display text never does
        return (t0, 0, t2, t3, t4 / T)
    for j in range(1, u + 1):
        if lw(0, j) > W: break
        if n == 1 and j < u: continue
        best[(1, j, 0)] = own(1, 0, j); back[(1, j, 0)] = None
    for k in range(2, n + 1):
        for j in range(k, u + 1):
            if k == n and j != u: continue
            for i in range(j - 1, k - 2, -1):
                if lw(i, j) > W: break
                o = own(k, i, j); c0, arg = None, None
                for h in range(i - 1, k - 3, -1):
                    prev = best.get((k - 1, i, h))
                    if prev is None: continue
                    c = add(add(prev, o), pair(k, h, i, j))
                    if c0 is None or c < c0: c0, arg = c, h
                if arg is not None: best[(k, j, i)] = c0; back[(k, j, i)] = arg
    cands = [(c, i) for (k, j, i), c in best.items() if k == n and j == u]
    if not cands: return None
    c, i = min(cands)
    starts, k, j = [], n, u
    while k > 1:
        starts.append(i); h = back[(k, j, i)]; j, i, k = i, h, k - 1
    return sorted(starts), c[4]


# The words a line may end on, the same for every text the engine sets: display text, short blocks, key-figure
# labels, and the labels drawn in charts and diagrams (core/charts.py wrap). A line never ends on an article, a
# possessive or a preposition when another break fits (tier 1); a conjunction or a relative ("and", "so", "where")
# at a line end is weaker, a fifth of that in short blocks and labels, where it may beat a hole, and whole in display
# text
STRONG = {"a", "an", "the", "of", "to", "in", "on", "at", "by", "for", "per", "with", "from", "into", "onto", "its", "our", "your", "their", "my",
          "about", "over", "under", "every", "each",
          "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",   # a number word stays with what it counts
          "they", "we", "i", "he", "she",   # a subject stays with its verb ("before they / meet" never)
          "last", "next",   # and a time word with what it qualifies ("last / month" never)
          "le", "la", "les", "un", "une", "de", "des", "du", "o", "os", "um", "uma", "do", "da", "dos", "das", "em", "no", "na"}
WEAK = {"and", "or", "so", "but", "nor", "as", "than", "whose", "which", "who", "where", "when", "if", "this", "these", "those", "before", "after", "since", "until"}   # (before, after: often a clause follows)
EITHER = {"you", "it"}   # a pronoun that is a subject or an object by its place
CLAUSE = {"and", "or", "but", "so", "if", "when", "why", "what", "that", "because", "before", "after", "until", "while", "once", "unless", "where", "whether", "as", "than", "since", "how", "though", "although", "then"}
LONG = {"between", "through", "without", "within", "during", "towards", "against", "across", "beyond"}   # a long preposition carries its own weight at a line end ("end without / a recorded decision"): a fifth, in every mode


def badness(texts, i, soft=False):
    """the cost of ending a line after texts[i] (a unit: a word, or words held together): STRONG_END for tier 1,
    a fraction of a line's evenness below it. soft: a short block or a label, where a conjunction ends a line sooner
    than a hole opens"""
    ws_ = texts[i].split()
    w_ = re.sub(r"\W+$", "", ws_[-1]).lower() if ws_ else ""
    open_ = not re.search(r"[.,;:!?]\W*$", texts[i])   # nothing after it on its own line: it leans on the next word
    if w_ in EITHER and open_:   # "you", "it": a subject after a conjunction or at a clause's start ("and why it / never"), an object after a verb or a preposition ("Thank you / for")
        before = ws_[-2] if len(ws_) > 1 else (texts[i - 1].split() or [""])[-1] if i else ""
        if not before or re.search(r"[.,;:!?]$", before) or re.sub(r"\W+$", "", before).lower() in CLAUSE: return STRONG_END
    if re.fullmatch(r"\d{1,3}", w_) and open_: return STRONG_END   # a figure stays with what it counts ("46 / staff" never)
    if w_ in ("third", "half", "quarter", "almost", "nearly", "twice", "thirds") and open_: return STRONG_END   # a quantity in words stays with what it measures ("a third / of its rework", "almost / twice" never)
    if w_ in STRONG and open_: return STRONG_END   # tier 1: only when every break without it has a fault of its own tier
    if re.fullmatch(r"[a-z]+-[a-z]+", w_) and open_: return 0.5   # a compound modifier stays with its noun ("single-owner / practice")
    return (0.2 if soft else 1.0) if w_ in WEAK else (0.2 if w_ in LONG else 0.0)


def wrap(text, width, size, font, soft=True, grow=False):
    """a drawn label (a chart's, a diagram's) in the fewest lines that fit `width` at `size` with `font` (a
    metrics.Font), broken by the same strict order as the page's text: never "The / decision / habit" when "The /
    decision habit" fits, never a line ending on "in" above "the pilot." The fewest lines always: a drawing's height
    is laid out from them. A word wider than the width
    sets its lines where they fall as they fit."""
    words = re.findall(r"(?:\S|\u00a0)+", str(text))   # a no-break space holds a figure to its unit
    if len(words) < 2: return words or [""]
    widths = [font.width(w, size) for w in words]; space = font.width(" ", size)
    n = _lines(widths, space, width)
    ends = [2 if re.search(r"[.!?]\W*$", w) else 1 if PUNCT.search(w) else 0 for w in words]
    bad = [badness(words, i, soft) for i in range(len(words))]
    one = [True] * len(words)
    best = None
    for n_ in ((n, n + 1) if grow else (n,)):   # one line more (grow) only when it clears a fault of tier 0 or 1 that n lines cannot: a drawing keeps its height
        if n_ > len(words): break
        st, t = breaks(widths, space, width, n_, ends, bad=bad, one=one, faults=True)
        if st is None: continue
        if best is None or t[:2] < best[1][:2]: best = (st, t)
        if t[:2] == (0, 0): break
    if not best:   # a word wider than the width: the lines fall where they fit, as the old greedy fill set them
        out, cur = [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if font.width(t, size) <= width or not cur: cur = t
            else: out.append(cur); cur = w
        return out + [cur]
    cut = [0] + list(best[0]) + [len(words)]
    return [" ".join(words[a:b]) for a, b in zip(cut, cut[1:])]


def faults_of(widths, space, starts, ends=None, bad=None, one=None, pretty=False, sense=False, lead=False):
    """the faults a set of lines shows on the page, read as the measured criteria read them: holes and a short last
    line against the longest line. [(tier, line index, what)] for tiers 0 to 3, the ones a copy note reports. With sense (display
    text at heading size and up), a hole is the sense break T5b allows ("Notes / from the harbour"), not a fault"""
    ends = ends or [0] * len(widths); bad = bad or [0.0] * len(widths)
    cut = [0] + list(starts) + [len(widths)]
    L = [sum(widths[a:b]) + space * (b - a - 1) for a, b in zip(cut, cut[1:])]
    top = max(L); out = []
    if len(L) > 1 and cut[-1] - cut[-2] == 1 and one and one[cut[-2]] and not (ends[cut[-2] - 1] == 1 and not pretty): out.append((0, len(L) - 1, "one word alone on the last line"))
    for x, (a, b) in enumerate(zip(cut, cut[1:-1])):
        if bad[b - 1] >= STRONG_END: out.append((1, x, "a line that ends on a short word"))
        if L[x] < HOLE * top and (ends[b - 1] != 2 or (lead and L[x] < 0.6 * top)) and not sense: out.append((2, x, f"a hole (line {x + 1} fills {L[x] / top:.0%} of the longest)"))
    if len(L) > 1 and L[-1] < THIRD * top and ends[cut[-2] - 1] != 2 and not sense: out.append((3, len(L) - 1, f"a short last line ({L[-1] / top:.0%} of the longest)"))
    return out



def record_form(head, rows, fmt, brand="neutral", inline=False):
    """how a table set as records stands on its columns: (its name's columns, or 0 when the name stands over its values;
    each value's; how many values side by side). Four values fall two and two. On paper a name with a word wider than its columns stands over its values, as it always does on a phone"""
    if fmt == "pocket": return 0, 2, 2
    form = (2, 3, 2) if inline else (3, 4, 2) if len(head) == 5 else (3, 3, 3)
    if fmt != "s169" and any(w > room for w, room, _ in _record_words(head, rows, fmt, brand, form, True)): return (0, 4, 2) if inline else (0, 4, 3)
    return form


def _record(fmt, brand):
    import scale, brand as brands
    b = brands.load(brand); s = scale.FORMATS[fmt]["scale"]; g = scale.geometry(fmt); col, gut = g["col"] * scale.MM, g["gutter"] * scale.MM
    return metrics.font(b.file("text_large" if fmt == "s169" else "text")), metrics.font(b.file("text", "strong")), s["small" if fmt == "s169" else "body"], s["small"], lambda n: n * col + (n - 1) * gut


def _record_words(head, rows, fmt, brand, form, names=False):
    """(points needed, points given, the word), for each word of a record that cannot break; `names`: of the entries' names alone"""
    m, strong, body, small, span = _record(fmt, brand); first, each, _ = form
    parts = lambda c: [p for w in c.split(" ") for p in re.findall(r"[^-–—/]+[-–—/]*|[-–—/]+", w)]
    gut = span(2) - 2 * span(1)
    out = [(strong.width(x, body), span(first) + 0.5 * gut if first else span(4 if fmt == "pocket" else 8), x) for r in rows for x in parts(r[0])]
    return out if names else out + [(m.width(x, body), span(each), x) for r in rows for c in r[1:] for x in parts(c)] + [(m.width(x, small), span(each), x) for c in head[1:] for x in c.split(" ")]


def record_need(head, rows, fmt, brand="neutral", inline=False):
    """the word of a table set as records that passes its place by the most: (points needed, points given, the word)"""
    return max(_record_words(head, rows, fmt, brand, record_form(head, rows, fmt, brand, inline)), key=lambda x: x[0] - x[1], default=(0, 1, ""))


def record_over(head, rows, fmt, brand="neutral", source=False):
    """on a slide, whose page does not grow: None when these records fit under the head, else (the name, column name or
    value that takes the most lines, those lines). The heights are the template's (`record`, templates/griffe.typ)"""
    import scale
    m, strong, body, small, span = _record(fmt, brand); first, each, across = record_form(head, rows, fmt, brand); f = scale.FORMATS[fmt]
    u = scale.SLIDE_LINE; pitch = small * scale.LINE_HEIGHT_SLIDE["small"]; gut = f["gutter"] * scale.MM; most = ("", 1)
    def tall(text, width, font):
        nonlocal most
        n = len(wrap(text, width, small, font))
        if n > most[1]: most = (text, n)
        return m.cap * small + (n - 1) * pitch
    used = 0
    for k, r in enumerate(rows):
        cells = [tall(h, span(each), m) + 0.35 * u + tall(c, span(each), m) for h, c in zip(head[1:], r[1:])]
        values = sum(max(cells[i:i + across]) for i in range(0, len(cells), across)) + 0.95 * u * ((len(cells) - 1) // across)
        used += 0.55 * u + max(tall(r[0], span(first) + 0.5 * gut, strong), values) + (1.2 * u + m.cap * f["scale"]["caption"] if source and k == len(rows) - 1 else 0.9 * u)
    room = (f["size"][1] - scale.HANG[fmt] - scale.SLIDE_HEAD - scale.MARGIN_BOTTOM[fmt]) * scale.MM
    return None if used <= room + 0.5 else most


def contents_over(titles, brand="neutral"):
    """whether a deck's sections pass the foot of its contents slide, set two across at the smaller size, the last the
    template tries (`contents`, templates/griffe.typ)"""
    import scale, brand as brands
    b = brands.load(brand); f = scale.FORMATS["s169"]; s = f["scale"]; g = scale.geometry("s169"); MM = scale.MM; col, gut, u = g["col"] * MM, g["gutter"] * MM, scale.SLIDE_LINE
    m = metrics.font(b.file("display" if s["small"] >= 24 else "heading")); t = metrics.font(b.file("text_large"))
    width = 6 * col + 5 * gut - col - 2 * gut - t.width("00", s["small"]); pitch = s["small"] * scale.LINE_HEIGHT_SLIDE["small"]; half = -(-len(titles) // 2)
    tall = lambda part: sum(1.5 * u + m.cap * s["small"] + (len(wrap(x, width, s["small"], m)) - 1) * pitch for x in part)
    return max(tall(titles[:half]), tall(titles[half:])) > (f["size"][1] - scale.HANG["s169"] - scale.SLIDE_HEAD - scale.MARGIN_BOTTOM["s169"]) * MM + 0.5


def table_need(head, rows, numeric, fmt, brand="neutral", page=False):
    """what a table in running text needs across on a format, against what its column gives: (points needed, points
    given, the longest word of each column, widest first). The page lays its columns out by the same rule
    (templates/griffe.typ, table-columns): under this width no layout keeps two columns apart"""
    import scale, brand as brands
    b = brands.load(brand); s = scale.FORMATS[fmt]["scale"]; g = scale.geometry(fmt)
    m = metrics.font(b.file("text")); tr = b.tracking("tracking-label") * s["caption"]
    cols = 4 if fmt == "pocket" else 12 if page else 8; gut = g["gutter"] * scale.MM; between = gut if page else 2 * gut
    size = s["caption" if len(head) >= 6 and fmt != "s169" else "small"] if page else s["body"]
    digits = lambda t: re.sub(r"\d", "0", t)   # figures are set tabular: each as wide as a nought
    need, longest = [], []
    for i, name in enumerate(head):
        cells = [r[i] for r in rows if i < len(r)]
        runs = cells if numeric[i] and not (i == 0 and all(numeric)) else [p for c in cells for w in c.split(" ") for p in re.findall(r"[^-–—/]+[-–—/]*|[-–—/]+", w)]
        got = [(m.width(digits(x) if numeric[i] else x, size), x) for x in runs] + [(m.width(x.upper(), s["caption"], tr), x) for x in name.split(" ")]
        w, x = max(got, default=(0, "")); need.append(w + 0.6); longest.append((w, x))
    return sum(need) + between * (len(head) - 1), (cols * g["col"] * scale.MM + (cols - 1) * gut), [x for _, x in sorted(longest, reverse=True)]


def label_over(text, fmt, brand="neutral"):
    """None when a page's label stands on one line over its title, else about how many letters would"""
    import scale, brand as brands
    b = brands.load(brand); g = scale.geometry(fmt); size = scale.FORMATS[fmt]["scale"]["caption"]; cols = {"pocket": g["cols"], "s169": 10}.get(fmt, 8)
    wide = metrics.font(b.file("text")).width(text.upper(), size, b.tracking("tracking-label") * size); most = (cols * g["col"] + (cols - 1) * g["gutter"]) * scale.MM - 1
    return None if wide <= most else int(len(text) * most / wide * 0.95)


def heading_lines(text, fmt, brand="neutral"):
    """how many lines a page heading sets in on a format, before any layout: the brand's display face at the format's
    heading size, kerned and tracked, on the head's measure, with the ties the build gives display text (build.tie)"""
    import scale, build, brand as brands
    b = brands.load(brand)
    g = scale.geometry(fmt); size = scale.FORMATS[fmt]["scale"]["heading"]
    mt = metrics.font(b.file("display" if size >= 24 else "heading"))   # the face the page sets a heading in, at its size
    tr = (b.tracking("tracking-display") if size >= 24 else 0) * size
    cols = {"pocket": g["cols"], "s169": 10}.get(fmt, 8)   # the head's measure: eight columns on paper, ten on a slide, a phone's page
    W = (cols * g["col"] + (cols - 1) * g["gutter"]) * scale.MM
    txt = [u.replace("\u00a0", " ").replace("\u2060", "") for u in build.tie(build.plain(str(text))).split(" ") if u]
    if not txt: return 0
    ws = [_width(x, size, mt, tr) for x in txt]
    return _lines(ws, _width(" ", size, mt, tr), W - 1)
