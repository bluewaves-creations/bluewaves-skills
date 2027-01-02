"""Bluewaves — Griffe Studio · lines that lead somewhere, as SVG: a decision, an alert, an ownership, a chain of causes.

    diagram: path                 # what do I do: questions with two answers each, 3 deep on a slide, 4 on paper
    question: Is anyone hurt?
    answers:
      - answer: yes
        question: Is the site safe?
        answers:
          - { answer: yes, act: "Call 112, then stay", note: at once }
          - { answer: no, act: "Leave, call 112", note: at once, highlight: true }
      - { answer: no, act: Log it }

    diagram: calls                # who alerts whom: 2 to 12 roles
    role: Site manager
    calls:
      - { role: Crisis lead, within: 15 min, by: phone, highlight: true, calls: [ { role: Board, within: 2 hours } ] }
      - { role: Safety officer, by: phone }          # no `within`: “delay not set” is printed
      - { role: Families’ line, if: someone is hurt, or: Duty nurse }   # reached by a broken line, “if someone is hurt”; `or` is who stands in
                                  # `first: true` on a role: it calls first, not the one the drawing starts from

    diagram: owners               # who owns whom: 2 to 12 names
    names:
      - { name: Holding }
      - { name: Services, owner: Holding, share: 100 }
      - { name: Port company, owners: { Holding: 60, Partner: 40 }, highlight: true }
      - { name: Partner }

    diagram: causes               # what leads to it, and where an action cuts the chain
    effect: We miss orders
    from:
      - { cause: The line stops, from: [ { cause: One supplier, cut: a second supplier }, { cause: No spare stock } ] }
      - { cause: Late payments }

An act written on two neighbouring branches is drawn once, where they meet. On Pocket and in narrow places a path is
numbered steps that say where to go next, and the three others are read from top to bottom.
"""
import itertools, os, re, sys
CORE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, CORE)
from words import count
import charts
from pen import CAP, FOOT, Pen, Refused, number

KINDS = ("path", "calls", "owners", "causes")
WORDS = {"question": 8, "act": 6, "note": 6, "cut": 5, "within": 4, "by": 4, "if": 6, "or": 4, "answer": 3}


# ---- the check

def _said(e, at, item, *keys):
    for k in keys:
        if k in WORDS and item.get(k) is not None and count(item[k]) > WORDS[k]: e.append(f"{at}: `{k}` has more than {WORDS[k]} words → shorten it")


def _walk(item, key):
    yield item
    for c in item.get(key) or []:
        if isinstance(c, dict): yield from _walk(c, key)


def _deep(item, key): return 1 + max((_deep(c, key) for c in item.get(key) or [] if isinstance(c, dict)), default=0)


def validate(spec):
    e = []; kind = spec["diagram"]
    if kind == "path":
        def ask(q, at):
            if not str(q.get("question") or "").strip(): e.append(f"{at} needs a question or an act → write `question: Is anyone hurt?`, or `act: Log it`"); return
            _said(e, f"“{q['question']}”", q, "question"); a = q.get("answers")
            if not isinstance(a, list) or len(a) != 2 or not all(isinstance(x, dict) for x in a): e.append(f"“{q['question']}” has {len(a) if isinstance(a, list) else 'no'} answers → give two; a third answer is one more question"); return
            for x in a:
                if x.get("answer") is None: e.append(f"an answer to “{q['question']}” has no words → write `answer: yes`"); continue
                w = f"“{q['question']}”, {_answer(x, EN)}"; _said(e, w, x, "answer", "act", "note")
                if x.get("act") is not None and x.get("question") is not None: e.append(f"{w}: an act and a question → keep one; an act ends its branch")
                elif x.get("act") is None: ask(x, w)
            if len(a) == 2 and a[0].get("answer") is not None and a[0].get("answer") == a[1].get("answer"): e.append(f"“{q['question']}” has the same answer twice → name the other one")
        ask(spec, "the path")
        if not e and _deep(spec, "answers") - 1 > 4: e.append("more than 4 questions in a row → split the path in two, each on its page")
        return e or _one(spec, "answers", "act")
    if kind == "calls":
        for r in _walk(spec, "calls"):
            if not str(r.get("role") or "").strip(): e.append("a role has no name → write `role: Site manager`"); continue
            _said(e, r["role"], r, "role", "within", "by", "if", "or")
            if str(r.get("within") or "").strip(" .").lower() == "first": e.append(f"{r['role']}: `within: first` does not say whether they call or are called → write `first: true` for the one who makes the first call, or `within: first alert` for the one alerted first")
            for k in ("if", "or"):
                if r.get(k) is None: continue
                if not isinstance(r[k], str) or not r[k].strip(): e.append(f"{r['role']}: `{k}` needs its words → write `{'if: someone is hurt' if k == 'if' else 'or: First mate'}`, in quotes when they are yes, no or a number")
                elif r[k].lower().startswith(("if ", "si ", "se ", "s’il", "s'il") if k == "if" else ("or ", "ou ")): e.append(f"{r['role']}: `{k}: {r[k]}` says “{r[k].split()[0]}” twice on the page → leave the word out, it is printed")
            if r.get("calls") is not None and (not isinstance(r["calls"], list) or not all(isinstance(c, dict) for c in r["calls"])): e.append(f"{r['role']}: `calls` is not a list of roles → write `calls: [ {{ role: Board, within: 2 hours }} ]`")
        if spec.get("if") is not None: e.append(f"{spec.get('role')}: the one who starts has nobody to be called by → put `if` on a role under `calls`")
        if sum(map(_first, _walk(spec, "calls"))) > 1: e.append("more than one role calls first → keep `first: true` on the one who makes the first call")
        n = len(list(_walk(spec, "calls")))
        if not e and not 2 <= n <= 12: e.append(f"{n} role{'s' * (n > 1)}, expected 2 to 12 → " + ("keep the ones who must act, or split the drawing" if n > 12 else "say it in a sentence"))
        return e or _one(spec, "calls", "role")
    if kind == "causes":
        if not str(spec.get("effect") or "").strip(): return ["the chain has no effect → write what happens at its end: `effect: We miss orders`"]
        _said(e, spec["effect"], spec, "effect")
        for c in _walk(spec, "from"):
            if c is not spec and not str(c.get("cause") or "").strip(): e.append("a cause has no words → write `cause: One supplier`"); continue
            _said(e, c.get("cause") or spec["effect"], c, "cause", "cut")
            if c.get("from") is not None and (not isinstance(c["from"], list) or not all(isinstance(x, dict) for x in c["from"])): e.append(f"{c.get('cause') or spec['effect']}: `from` is not a list of causes → write `from: [ {{ cause: One supplier }} ]`")
        if e: return e
        every = list(_walk(spec, "from")); cuts = [c for c in every if c.get("cut")]
        if spec.get("cut"): e.append("the effect itself is cut → put `cut` on the cause the action stops")
        if len(cuts) > 1: e.append(f"{len(cuts)} cuts → keep the one action the page is about")
        if not 2 <= len(every) - 1 <= 9: e.append(f"{len(every) - 1} cause{'s' * (len(every) != 2)}, expected 2 to 9 → keep the ones that lead to the effect")
        return e
    names = spec.get("names")
    if not isinstance(names, list) or not 2 <= len(names) <= 12 or not all(isinstance(n, dict) and n.get("name") for n in names): return ["`names` needs 2 to 12 names → write `- { name: Services, owner: Holding, share: 100 }`, one per line"]
    known = [str(n["name"]) for n in names]
    for n in names:
        _said(e, n["name"], n, "name"); o = _owners(n)
        if o is None: e.append(f"{n['name']}: `owners` is not a name and its share → write `owners: {{ Holding: 60, Partner: 40 }}`"); continue
        if len(o) > 2: e.append(f"{n['name']} has {len(o)} owners → draw two at most, and say the others in the text")
        for x in o:
            if x not in known: e.append(f"{n['name']}: its owner “{x}” is not in `names` → add `- {{ name: {x} }}`")
        shares = [s for s in o.values() if s is not None]
        if any(not number(s) or not 0 < s <= 100 for s in shares): e.append(f"{n['name']}: a share is not a number from 0 to 100 → write it without its %")
        elif sum(shares) > 100.0001: e.append(f"{n['name']}: its shares add up to {sum(shares):g}% → correct them")
    for k in known:
        if known.count(k) > 1: e.append(f"“{k}” is named twice → name it once, with its two owners: `owners: {{ Holding: 60, Partner: 40 }}`"); break
    if e: return e
    up = {str(n["name"]): list(_owners(n)) for n in names}
    def loops(k, seen): return k in seen or any(loops(o, seen + [k]) for o in up[k])
    if any(loops(k, []) for k in known): return ["a name owns itself through the others → correct the owners"]
    if not any(up.values()): return ["nobody owns anybody → give the names their `owner`"]
    if sum(bool(n.get("highlight")) for n in names) > 1: e.append("more than one highlighted name → keep `highlight: true` on the one that matters")
    return e


def _one(spec, key, word):
    hot = [i[word] for i in _walk(spec, key) if i.get("highlight") and i.get(word)]
    return [f"more than one highlighted {word} → keep `highlight: true` on the one that matters"] if len(hot) > 1 and len(set(hot)) > 1 else []


def _owners(n):
    """{owner: share or None}, or None when it is written wrong"""
    if n.get("owners") is not None: return {str(k): v for k, v in n["owners"].items()} if isinstance(n["owners"], dict) else None
    return {str(n["owner"]): n.get("share")} if n.get("owner") else {}


# ---- the drawing

EN = {"yes": "yes", "no": "no"}
def _answer(a, w):
    """an answer's words; YAML reads an unquoted yes or no as true or false"""
    return {True: w["yes"], False: w["no"]}.get(a["answer"], str(a["answer"])) if isinstance(a["answer"], bool) else str(a["answer"])


def render(spec, brand="neutral", fmt="a4", slot="full", room=None, lang="en"):
    if fmt == "s169" and slot != "full": raise Refused("a path beside other content on a slide → give it a `figure` page of its own")
    kind = spec["diagram"]; why = None; first = Pen(brand, fmt, slot, room, lang)
    across = {"path": path, "calls": calls, "owners": owners, "causes": causes}[kind]; down = steps if kind == "path" else outline
    forms = [across] if first.slide else [down] if fmt == "pocket" else [across, down]
    for form in forms:
        for z in dict.fromkeys([first.z] if first.slide else [first.z, first.zs]):
            for air in (1.15, 1.35, 1.6, 1.9, 2.3) + (2.8, 3.4) * (fmt == "pocket") + (1.0,):   # as it likes to stand, then opened until its words leave it air, then tight
                p = Pen(brand, fmt, slot, room, lang); p.z = z
                try: return form(spec, p, air)
                except Refused as x: why = why or x
    raise why


def _lines(p, text, width, strong=False, most=2):
    ls = charts.wrap(str(text), width, p.z, p.mb if strong else p.m)
    if len(ls) > most or any(p.width(l, strong=strong) > width for l in ls): raise Refused(f"“{text}” does not fit its column on {p.fmt} → shorten it to about {p.letters(text, width * (1 if most == 1 else most * 0.88))} letters, or make the drawing less deep")
    return ls


def _set(p, x, y, name, note=(), hot=False, fill=None, strong=True):
    """a name on its line (its first line level with y), and its note under it"""
    for k, l in enumerate(name): p.text(x, y + 0.36 * p.z + 1.2 * k * p.z, l, fill, strong=strong)
    for k, l in enumerate(note): p.text(x, y + (0.36 + 1.2 * (len(name) + k)) * p.z, l, p.muted)
    return y + (0.36 + 1.2 * (len(name) + len(note) - 1) + FOOT) * p.z


def _marked(spec):
    """the act that matters, wherever it is written: the same act is marked the same way on every branch"""
    return {(a["act"], a.get("note")) for a in _walk(spec, "answers") if a.get("highlight") and a.get("act")}


def path(spec, p, air):
    z = p.z; w = 1.5 if p.slide else 0.8; R = 0.3 * z; depth = _deep(spec, "answers") - 1; lead = 1.2 * z
    if p.slide and depth > 3: raise Refused("4 questions in a row on a slide → keep 3; the rest belongs in a report")
    share = {1: 6, 2: 4, 3: 3, 4: 2.4}[depth]; X = lambda d: d * share * p.pitch + (w / 2 if d == 0 else 0); end = X(depth); pad = 0.75 * z
    leaves, asks = [], []; marked = _marked(spec)
    def lay(q, d):
        q = dict(q=q, d=d, says=_lines(p, q["question"], X(d + 1) - X(d) - pad - 0.5 * z, True, 3), kids=[]); asks.append(q)
        for a in q["q"]["answers"]:
            if a.get("act") is not None:
                leaf = dict(a=a, d=d, name=_lines(p, a["act"], p.W - end - 1.0 * z, (a["act"], a.get("note")) in marked), note=_lines(p, a["note"], p.W - end - 1.0 * z) if a.get("note") else [], met=False)
                leaves.append(leaf); q["kids"].append((a, leaf))
            else: q["kids"].append((a, lay(a, d + 1)))
        return q
    root = lay(spec, 0)
    for a, b in zip(leaves, leaves[1:]): b["met"] = str(a["a"]["act"]) == str(b["a"]["act"]) and a["a"].get("note") == b["a"].get("note")
    # rows: under an act its other lines, and between two questions the answers that stand outside their lines
    gap = []
    for a, b in zip(leaves, leaves[1:]):
        same = any(q["kids"][0][1] is a and q["kids"][1][1] is b for q in asks)
        gap.append(max(2.0 * z if b["met"] else ((len(a["name"]) + len(a["note"]) - 1) * 1.2 + 1.75) * z, 0 if same else (3.65 if air > 1 else 3.2) * z) * air)
    def place():
        y = 0
        for k, l in enumerate(leaves): l["y"] = y; y += gap[k] if k < len(gap) else 0
        for q in reversed(asks): q["y"] = sum(c["y"] for _, c in q["kids"]) / 2
    ends = lambda q, k: ends(q["kids"][-k][1], k) if "kids" in q else q   # k 1: its last act, 0: its first
    for _ in range(6):   # a question needs its lines' height between its two answers
        place()
        for q in asks:
            short = ((len(q["says"]) - 1) * 1.2 + (1.9 if len(asks) > 1 else 3.2)) * z * min(air, 1.15) - (q["kids"][1][1]["y"] - q["kids"][0][1]["y"])
            if short > 0.01: gap[next(k for k, l in enumerate(leaves) if l is ends(q["kids"][0][1], 1))] += short * 2 if "kids" in q["kids"][0][1] or "kids" in q["kids"][1][1] else short
    place()
    for q in asks:   # between two questions the rows step as they do inside one, or clearly not: never almost
        u, v = (c for _, c in q["kids"]); step = (v["y"] - u["y"]) / 2 + 0.81 * z
        for k in range(len(gap)):
            off = step - (gap[k] - (0.9 + CAP) * z)
            if (leaves[k] is v or leaves[k + 1] is u) and abs(off) < 0.15 * z: gap[k] += off
    place(); top = 1.35 * z
    for l in leaves: l["y"] += top
    for q in asks: q["y"] += top
    low = 0; join = end - 1.5 * z
    for q in asks:
        x = X(q["d"]); (a, u), (b, v) = q["kids"]
        p.line(x, u["y"] - w / 2, x, v["y"] + w / 2, w)
        for s, l in enumerate(q["says"]): p.text(x + pad, q["y"] + 0.36 * z + (s - (len(q["says"]) - 1) / 2) * lead, l, strong=True)
        for (ans, c), y in (((a, u), u["y"] - 0.45 * z), ((b, v), v["y"] + (0.45 + CAP) * z)):
            p.text(x + pad, y, _lines(p, _answer(ans, p.w), X(q["d"] + 1) - x - pad - 0.3 * z, most=1)[0], p.muted); low = max(low, y + FOOT * z)
    met = [list(g) for _, g in itertools.groupby(leaves, key=(lambda c: lambda l: c.__setitem__(0, c[0] + (not l["met"])) or c[0])([0]))]
    for g in met:   # each act once, where its branches meet
        y = (g[0]["y"] + g[-1]["y"]) / 2; hot = (g[0]["a"]["act"], g[0]["a"].get("note")) in marked; one = g[0]
        if len(g) > 1: p.line(join, g[0]["y"] - w / 2, join, g[-1]["y"] + w / 2, w); p.line(join, y, end, y, w)
        for l in g: p.line(X(l["d"]), l["y"], join if len(g) > 1 else end, l["y"], w)
        p.dot(end, y, 1.2 * R if hot else R, p.accent if hot else p.fg); low = max(low, _set(p, end + 1.0 * z, y, one["name"], one["note"], strong=hot))
    for q in asks[1:]: p.line(X(q["d"] - 1), q["y"], X(q["d"]), q["y"], w)
    if low > p.room: raise Refused(f"the path is {low / 2.835:.0f} mm tall on {p.fmt}, and its place holds {p.room / 2.835:.0f} mm → shorten the questions and the acts that take several lines, or ask fewer questions")
    return p.svg(low)


def steps(spec, p, air):
    """a path for a narrow place: each question a numbered step, each answer an act or the step to go to"""
    z = p.z; x = 1.7 * z; asks = [q for q in _walk(spec, "answers") if q.get("question")]; top = _marked(spec); no = {id(q): k for k, q in enumerate(asks, 1)}
    wide = max(p.width(_answer(a, p.w)) for q in asks for a in q["answers"]); x2 = x + wide + (1.7 if top else 1.0) * z; y = None
    if x2 > p.W * 0.45: raise Refused(f"the answers leave the acts no room on {p.fmt} → shorten the longest answer")
    for k, q in enumerate(asks, 1):
        ls = _lines(p, q["question"], p.W - x, True, 3); y = p.head(*ls) if y is None else y + 2.35 * z * air
        p.text(0, y, str(k), p.muted)
        for j, l in enumerate(ls): p.text(x, y + 1.2 * j * z, l, strong=True)
        y += 1.2 * (len(ls) - 1) * z
        for a in q["answers"]:
            y += 1.5 * z * min(air, 1.6); p.text(x, y, _answer(a, p.w), p.muted)
            if a.get("act") is None: p.text(x2, y, p.w["goto"].format(no[id(a)])); continue
            hot = (a["act"], a.get("note")) in top
            if hot: p.dot(x2 - 0.6 * z, y - 0.36 * z, 0.3 * z, p.accent)   # the accent's dot, as in the wide path: ink alone would pale in grey print
            for j, l in enumerate(_lines(p, a["act"], p.W - x2, hot, 3)): y += 1.2 * z * (j > 0); p.text(x2, y, l, strong=hot)
            for l in _lines(p, a["note"], p.W - x2) if a.get("note") else []: y += 1.2 * z; p.text(x2, y, l, p.muted)
    return p.svg(y + FOOT * z, text=True)


def _first(r): return r.get("first") is True


def _note(p, r, root, marked=False):
    """who calls first: the role the author marked, else the one everything starts from. The start has no delay to miss, and what is written of it is printed"""
    starts = _first(r) or root and not marked; within = str(r.get("within") or "")
    how = ", ".join(x for x in (p.w["starts"] if starts else "", within or ("" if starts or root else p.w["undelayed"]), str(r.get("by") or "")) if x)
    cond = str(r.get("if") or ""); cond = f"s’{cond}" if p.w["when"] == "si {}" and cond.startswith(("il ", "ils ")) else p.w["when"].format(cond) if cond else ""
    return "\n".join(x for x in (cond, how, p.w["orelse"].format(r["or"]) if r.get("or") else "") if x)


def _notes(p, t, width, most):
    """a note's lines: each thing it says starts one"""
    def lines(part):   # a proper name stays on one line where it fits one
        tied = re.sub(r"^(\w{1,3}) (?=[A-ZÀ-Ý])|\b([A-ZÀ-Ý][\w’'-]*) (?=[A-ZÀ-Ý])", lambda m: m[0][:-1] + "\u00a0", part)
        try: return _lines(p, tied, width, most=most)
        except Refused: return _lines(p, part, width, most=most)
    return [l for part in t.split("\n") if part for l in lines(part)]


def _flow(p, air, nodes, kids, second=(), maybe=()):
    """names on dots, from left to right: a name stands level with the first it leads to, its line drops to the others.
    nodes: {key: (name, note, hot)} · kids: {key: [keys]} · second: (owner, key) links that join the first · maybe: the keys reached on a
    condition, by a broken line"""
    z = p.z; w = 1.0 if p.slide else 0.6; R = 0.27 * z; up = {c: k for k, cs in kids.items() for c in cs}; roots = [k for k in nodes if k not in up]
    d = {}
    def level(k): return 0 if k not in up and not any(b == k for _, b in second) else 1 + max(level(o) for o in [up[k]] * (k in up) + [a for a, b in second if b == k])
    for k in nodes: d[k] = level(k)
    deep = max(d.values()) + 1
    if deep > (4 if not p.slide else 3): raise Refused(f"{deep} levels on {p.fmt} → keep {4 if not p.slide else 3}, or split the drawing")
    step = 12 // deep * p.pitch if p.slide else (p.W + p.gutter) / deep; X = lambda k: d[k] * step; tx = 1.0 * z
    leads = {k for k in nodes if kids.get(k)} | {a for a, _ in second}; most = lambda k: (p.W - X(k) if d[k] == deep - 1 else step) - tx - (3.1 * z if k in leads else 0.6 * z)
    name = {k: _lines(p, n, most(k), h) for k, (n, _, h) in nodes.items()}; note = {k: _notes(p, t, (p.W - X(k) if d[k] == deep - 1 else step) - tx - 1.8 * z, 2) for k, (_, t, _) in nodes.items()}
    y, at = {}, [0.36 * z + 0.3 + 0.28 * z]; last = [None]
    def put(k):
        for c in kids.get(k) or []: put(c)
        if kids.get(k): y[k] = y[kids[k][0]]; return
        y[k] = at[0]; at[0] += 0
        at[0] += ((len(name[k]) + len(note[k]) - 1) * 1.2 + 1.75) * z * air
    for r in roots:
        put(r)
        tall = y[r] + ((len(name[r]) + len(note[r]) - 1) * 1.2 + 1.75) * z * air; at[0] = max(at[0], tall)
    for k in nodes:   # a name of several lines that leads to one line only
        if kids.get(k):
            under = [o for o in nodes if d[o] == d[k] and y[o] > y[k]]
            if under and min(y[o] for o in under) - y[k] < ((len(name[k]) + len(note[k]) - 1) * 1.2 + 1.5) * z: raise Refused(f"“{nodes[k][0]}” has too many lines on {p.fmt} → shorten it")
    segs = []; tips = lambda k: X(k) + tx + p.width(name[k][0], strong=nodes[k][2]) + 0.7 * z; low = 0
    meet = {}   # a name whose two owners come from above and from below: their lines stand on one column and enter side by side, a gap between them, so neither seems to run on into the other
    for a, b in second:
        cs = kids.get(up.get(b)) or [None]; side = 1 if y[a] > y[b] else -1
        if len(cs) > 1 and side == 1 and y[up[b]] < y[b] == max(y[c] for c in cs) and min(X(c) for c in cs) == X(b) and {c for o, c in second if o == a} != set(cs): meet[b] = 0.17 * z
    for k in nodes:
        cs = kids.get(k) or []
        if cs:
            shared = any({c for o, c in second if o == a} == set(cs) for a, _ in second)
            s = min(X(c) for c in cs) - (2.5 if len(cs) > 1 and not shared and any(b in cs and b not in meet for _, b in second) else 1.5) * z   # clear of a second owner's line, or the two read as one
            segs.append((k, tips(k), y[k], s, y[k], None))
            if len(cs) > 1: segs.append((k, s, y[k], s, max(y[c] - meet.get(c, 0) for c in cs), None))
            segs += [(k, s, y[c] - meet.get(c, 0), X(c) - 0.65 * z, y[c] - meet.get(c, 0), c) for c in cs]
    for a, b in second:   # the second owner's line joins the first one's just before the name
        first, both = up.get(b), {c for o, c in second if o == a}
        s = X(b) - (1.5 if both == set(kids.get(first) or []) and len(both) > 1 and not kids.get(a) else 1.0) * z   # two who own the same names, and nothing else, share one line that splits
        if b in meet: s = X(b) - 1.5 * z; segs.append((a, s, y[b] + meet[b], X(b) - 0.65 * z, y[b] + meet[b], b))
        segs.append((a, tips(a), y[a], s, y[a], None)); segs.append((a, s, y[a], s, y[b] + meet.get(b, 0), None))
    for (a, x1, y1, x2, y2, c1), (b, u1, v1, u2, v2, c2) in itertools.combinations(segs, 2):   # no two lines cross
        if a == b or (b, c1) in second or (a, c2) in second or {c for o, c in second if o in (a, b)} == set(kids.get(a) or kids.get(b) or [0]): continue   # one owner, or two who meet on the name both own
        if (x1 == x2) == (u1 == u2):
            if x1 == x2 and abs(x1 - u1) < 0.4 * z and min(max(y1, y2), max(v1, v2)) - max(min(y1, y2), min(v1, v2)) > 0.1 or y1 == y2 == v1 == v2 and x1 != x2 and min(max(x1, x2), max(u1, u2)) - max(min(x1, x2), min(u1, u2)) > 0.1: raise Refused("lines cross")
            continue
        (h, v) = ((x1, x2, y1), (u1, v1, v2)) if y1 == y2 else ((u1, u2, v1), (x1, y1, y2))
        if h[0] + 0.1 < v[0] < h[1] - 0.1 and min(v[1:]) + 0.1 < h[2] < max(v[1:]) - 0.1: raise Refused("lines cross")
    for _, x1, y1, x2, y2, _c in segs:
        for k in nodes:   # nor runs through a name
            if y1 == y2 and k != _ and x1 < X(k) + tx + p.width(name[k][0], strong=nodes[k][2]) and x2 > X(k) and -0.6 * z < y1 - y[k] < (0.5 + 1.2 * (len(name[k]) + len(note[k]) - 1)) * z and not (abs(x2 - X(k)) < z): raise Refused("lines cross")
    ways = {}   # each line is drawn once: two that run on one another would print heavier than the rest
    for k, x1, y1, x2, y2, c in segs:
        if c in maybe: p.broken([(tips(k) if len(kids[k]) == 1 else x1, y1), (x2, y2)], 1.4 * w); continue
        if len(kids.get(k) or []) == 1 and kids[k][0] in maybe: continue
        ways.setdefault((x1 == x2, round(x1 if x1 == x2 else y1, 2)), []).append(sorted((y1, y2) if x1 == x2 else (x1, x2)))
    for (up_, at_), runs in ways.items():
        whole = []
        for a, b in sorted(runs):
            if whole and a <= whole[-1][1] + 0.01: whole[-1][1] = max(b, whole[-1][1])
            else: whole.append([a, b])
        for a, b in whole: p.line(*((at_, a - w / 2, at_, b + w / 2) if up_ else (a, at_, b, at_)), w)
    for k, (_, _, hot) in nodes.items():
        p.dot(X(k) + R, y[k], R, p.accent if hot else p.fg); low = max(low, _set(p, X(k) + tx, y[k], name[k], note[k], strong=hot))
    if p.slot == "full" and len(set(y.values())) < 3: low = max(low, min(p.room, p.inked / (0.157 * p.W)))   # one row of names is a line of text: the white under it is its own
    return p.svg(low)


def calls(spec, p, air):
    nodes, kids, maybe = {}, {}, set(); marked = any(map(_first, _walk(spec, "calls")))
    def add(r, root=False):
        k = len(nodes); nodes[k] = (str(r["role"]), _note(p, r, root, marked), bool(r.get("highlight"))); maybe.update([k] if r.get("if") else []); kids[k] = [add(c) for c in r.get("calls") or []]; return k
    add(spec, True); return _flow(p, air, nodes, kids, maybe=maybe)


def _shares(p, n):
    o = _owners(n); f = lambda v: p.value(v, "%")
    if len(o) == 1: return f(next(iter(o.values()))) if next(iter(o.values())) is not None else ""
    return ", ".join(f"{f(v)}\u00a0{k}" if v is not None else k for k, v in o.items())


def owners(spec, p, air):
    names = spec["names"]; nodes = {str(n["name"]): (str(n["name"]), _shares(p, n), bool(n.get("highlight"))) for n in names}; why = None
    pairs = [(k, list(_owners(n))) for k, n in zip(nodes, names)]; two = [k for k, o in pairs if len(o) == 2]; out = p.out; tries = 0
    has = lambda o: {k for k, os_ in pairs if o in os_}; own = {k: o for k, o in pairs}
    if any(set(own[a]) == set(own[b]) and has(own[a][0]) != has(own[a][1]) for a, b in itertools.combinations(two, 2)):   # two who share several names, and own others besides, would have their lines run side by side
        raise Refused(f"the owners' lines would cross on {p.fmt} → draw the shared names on a figure of their own, or say the second owner in the text")
    for flip in itertools.product((0, 1), repeat=len(two)):   # which owner leads and in which order: the first drawing without a crossing
        lead = {k: (o if len(o) < 2 or not flip[two.index(k)] else o[::-1]) for k, o in pairs}; kids = {}
        for k in nodes:
            if lead[k]: kids.setdefault(lead[k][0], []).append(k)
        second = [(lead[k][1], k) for k in two]
        kids = {o: sorted(cs, key=lambda c: c in two) for o, cs in kids.items()}   # who has a second owner stands last, next to it
        tops = [k for k in nodes if not lead[k]]
        for order in itertools.islice(itertools.permutations(tops), 120):
            tries += 1; p.out, p.inked = [], 0
            try: return _flow(p, air, {k: nodes[k] for k in list(order) + [k for k in nodes if lead[k]]}, kids, second)
            except Refused as x: why = x if why is None or str(why) == "lines cross" else why
    if str(why) == "lines cross": why = Refused(f"the owners' lines would cross on {p.fmt} → draw the shared names on a figure of their own, or say the second owner in the text")
    raise why


def causes(spec, p, air):
    z = p.z; w = 1.5 if p.slide else 0.8; depth = _deep(spec, "from"); lead = 1.2 * z
    if p.slide and depth > 3: raise Refused("more than 2 causes in a row on a slide → keep the chain that matters")
    if depth > 4: raise Refused("more than 3 causes in a row → keep the chain that matters")
    cols = {2: (8,), 3: (9, 6), 4: (9, 6, 3)}[depth]; X = lambda d: cols[d] * p.pitch if d < len(cols) else 0   # where the lines of a level meet: 0 the effect's own
    drawn, y = [], [None]
    def lay(c, d):
        kids = [lay(k, d + 1) for k in c.get("from") or []]; x = X(d) if kids else 0; far = p.W if d == 0 else X(d - 1); pad = 0.75 * z if kids else 0
        hot = d == 0 or bool(kids); says = _lines(p, c.get("cause") or c.get("effect"), far - x - pad - 0.4 * z, hot, 3); cut = None
        if c.get("cut"):   # its words over the line it breaks, after the bar; else under it
            words = p.w["cutby"].format(c["cut"]); bar = x + pad + max(p.width(l, strong=hot) for l in says) + 1.1 * z; fits = lambda room, most: next((ls for ls in ([words], [p.w["cutby"].format("").strip()] + charts.wrap(str(c["cut"]), room, z, p.mb)) if len(ls) <= most and all(p.width(l, strong=True) <= room for l in ls)), None) if room > 2 * z else None   # on one line, else the action under its “cut by”
            if bar + 1.6 * z > far: raise Refused(f"“{words}” has no room on its line on {p.fmt} → shorten the cause it cuts, or put the cut on a first cause")
            ls = fits(far - bar - 1.7 * z, 2); under = ls is None
            if under: ls = fits(far - x - pad - 0.9 * z, 3)
            if ls is None: raise Refused(f"“{words}” does not fit its line on {p.fmt} → shorten `cut`, or put it on a first cause")
            cut = dict(says=ls, bar=bar, under=under, x=x + pad if under else bar + 0.8 * z)
        up = (max(len(says), len(cut["says"]) if cut and not cut["under"] else 0) - 1) * lead + (0.55 + CAP) * z
        if kids:
            at = (kids[0]["y"] + kids[-1]["y"]) / 2; near = min((k["y"] for k in kids), key=lambda v: abs(v - at))
            if len(kids) > 2 and abs(near - at) < 1.0 * z: at = near   # one straight line, never two that nearly meet
        else:
            at = up + 0.3 + 0.28 * z if y[0] is None else y[0] + up + (1.9 if p.slide else 1.6) * z * air
            y[0] = at + ((0.85 + CAP) * z + (len(cut["says"]) - 1) * lead if cut and cut["under"] else 0)
        n = dict(y=at, x=x, far=far, pad=pad, says=says, kids=kids, hot=hot, cut=cut, up=up); drawn.append(n); return n
    lay(spec, 0); low = 0
    for n in drawn:
        if n["y"] - n["up"] < 0: raise Refused(f"“{n['says'][0]}” has too many lines on {p.fmt} → shorten it")
        if n["cut"] and n["cut"]["under"]:   # the words under a line keep clear of the next one
            foot = n["y"] + (0.85 + CAP) * z + (len(n["cut"]["says"]) - 1) * lead + 0.5 * z
            if any(n["y"] < o["y"] < foot and o["x"] < n["far"] and o["far"] > n["x"] + 1 for o in drawn): raise Refused(f"the words of the cut have no room under their line on {p.fmt} → shorten `cut`, or put it on a first cause")
    for n in drawn:
        yy, x, far, cut = n["y"], n["x"], n["far"], n["cut"]
        for j, l in enumerate(n["says"]): p.text(x + n["pad"], yy - 0.55 * z - (len(n["says"]) - 1 - j) * lead, l, strong=n["hot"])
        if cut:
            c = cut["bar"]; k = len(cut["says"]); p.line(x, yy, c, yy, w); p.line(c, yy - 0.45 * z, c, yy + 0.45 * z, 2 * w, p.accent); p.line(c + 0.8 * z, yy, far, yy, w, p.muted)
            for j, l in enumerate(cut["says"]):
                ty = yy + (0.85 + CAP) * z + j * lead if cut["under"] else yy - 0.55 * z - (k - 1 - j) * lead; p.text(cut["x"], ty, l, p.accent_text, strong=True); low = max(low, ty + FOOT * z)
        else: p.line(x, yy, far, yy, w)
        if n["kids"]:
            if len(n["kids"]) > 1: p.line(x, n["kids"][0]["y"] - w / 2, x, n["kids"][-1]["y"] + w / 2, w)
            p.dot(x, yy, 0.25 * z)
        low = max(low, yy + 0.3 * z)
    return p.svg(low)

def outline(spec, p, air):
    """calls, owners and causes for a narrow place: read from top to bottom, each level one step in"""
    z = p.z; rows = []; kind = spec["diagram"]; maybe = set()
    if kind == "calls":
        marked = any(map(_first, _walk(spec, "calls")))
        def add(r, d): rows.append((d, str(r["role"]), _note(p, r, d == 0, marked), bool(r.get("highlight")), None)); maybe.update([len(rows) - 1] if r.get("if") else []); [add(c, d + 1) for c in r.get("calls") or []]
        add(spec, 0)
    elif kind == "causes":
        def add(c, d): rows.append((d, str(c.get("cause") or c.get("effect")), p.w["stems"] if d == 0 else "", d == 0, c.get("cut"))); [add(k, d + 1) for k in c.get("from") or []]
        add(spec, 0)
    else:
        by = {str(n["name"]): n for n in spec["names"]}
        def add(k, d):
            also = [p.w["part_of"].format(p.value(_owners(n)[k], "%"), c) if _owners(n)[k] is not None else p.w["co"].format(c) for c, n in by.items() if k in list(_owners(n))[1:]]   # a second owner says what it owns: its line is not drawn here
            rows.append((d, k, ", ".join([x for x in [_shares(p, by[k])] if x] + also), bool(by[k].get("highlight")), None))
            for c, n in by.items():
                if next(iter(_owners(n)), None) == k: add(c, d + 1)
        for k, n in by.items():
            if not _owners(n): add(k, 0)
    inn = 1.7 * z; tx = 1.0 * z; R = 0.27 * z; w = 0.6; y = None; at = {}; low = 0
    for n, (d, name, note, hot, cut) in enumerate(rows):
        x = d * inn; ls = _lines(p, name, p.W - x - tx, hot, 3); ns = _notes(p, note, p.W - x - tx, 3)
        y = p.head(*ls) - 0.36 * z if y is None else y + 2.0 * z * air
        if d:   # from the dot above it, down and in
            px = (d - 1) * inn + R; p.line(px, at[d - 1], px, y + w / 2, w); at[d - 1] = y
            if n in maybe: p.broken([(px, y), (x - 0.35 * z, y)], 1.4 * w)
            else: p.line(px, y, px + 0.5 * z if cut else x - 0.35 * z, y, w)
        for k in [k for k in at if k > d]: del at[k]
        mark = hot and kind != "causes"; p.dot(x + R, y, 1.2 * R if mark else R, p.accent if mark else p.fg); low = _set(p, x + tx, y, ls, ns, strong=hot)
        at[d] = y + 0.65 * z; bottom = y + 1.2 * (len(ls) + len(ns) - 1) * z
        if cut:
            for l in _lines(p, p.w["cutby"].format(cut), p.W - x - tx, True, 3): bottom += 1.2 * z; p.text(x + tx, bottom + 0.36 * z, l, p.accent_text, strong=True)
            if d: p.line((d - 1) * inn + R + 0.5 * z, y - 0.4 * z, (d - 1) * inn + R + 0.5 * z, y + 0.4 * z, 2 * w, p.accent)   # the line stops at the bar
            low = bottom + (0.36 + FOOT) * z
        y = bottom
    return p.svg(low)
