"""Bluewaves — Griffe Studio · what the build says of a document's words and never stops for: `of` lists the remarks,
each with its line. A remark asks the author to read once more; it is right most times, not every time.
"""
import os, re
import yaml
from words import plain_words

# words that name a page or a drawing, never what it says (the three languages Griffe sets); and words that do so only
# when they stand alone: "People" says nothing, "The people we lose" does
KINDS = set("""exhibit figure figures table chart charts graph graphs diagram diagrams matrix timeline summary overview insight insights dashboard takeaway takeaways
    illustration tableau graphique graphiques diagramme matrice calendrier synthese apercu
    figura figuras tabela grafico graficos diagrama matriz calendario sintese""".split())
ALONE = KINDS | set("""method options list entries people case contents analysis findings data details information key main results tables plan fees
    methode liste sommaire analyse donnees chiffres cles constats equipe resultats tableaux
    metodo opcoes lista indice resumo dados numeros chave equipa resultados tabelas""".split())


def label(text, title):
    """what a page's label lacks, or None: it says the title again, or only what kind of page this is"""
    a, b = plain_words(text), set(plain_words(title))
    if a and set(a) <= b: return f"the label “{text}” says what the title says → say where, when or for whom, or leave it out"
    if a and set(a) <= ALONE or len(a) <= 3 and KINDS & set(a): return f"the label “{text}” names a kind of page → say what the reader finds on this one, or leave it out"


NUMBERS = {w: n for ws in ("two three four five six seven eight nine ten", "deux trois quatre cinq six sept huit neuf dix", "dois três quatro cinco seis sete oito nove dez") for n, w in enumerate(ws.split(), 2)} | {"duas": 2}
PASSING = {w[:5] for w in "with from this that than have more most before after every first next year month week avec pour dans plus avant après chaque année mois para mais antes depois cada mês".split()}


def stems(text): return {w[:5] for w in re.findall(r"[^\W\d_]{4,}", str(text).lower())} - PASSING


def red(title, spec):
    """where a title and the red of its drawing speak of two things, or None: it names another row than the red one, or
    counts more cells than are red on a table of levels, the one drawing where several may be"""
    named = [(str(r["label"]), r.get("highlight")) for v in spec.values() if isinstance(v, list) for r in v if isinstance(r, dict) and r.get("label")]
    hot = [l for l, h in named if h]; said = stems(title)
    if not hot: return None
    if not any(stems(l) & said for l in hot):
        shared = {s for l in hot for s in stems(l)}; other = [l for l, h in named if not h and (stems(l) - shared) & said]
        if len(other) == 1: return f"the title speaks of “{other[0]}” and the red stands on “{hot[0]}” → make both say the same thing"
    if spec.get("diagram") == "levels":
        cells = sum(len(h) if isinstance(h, list) else 1 for _, h in named if h); told = [NUMBERS[w] for w in re.findall(r"\w+", title.lower()) if w in NUMBERS]
        if told and min(told) > cells: return f"the title counts {min(told)} and {cells} {'is' if cells == 1 else 'are'} red → highlight each cell it counts, or count what is red"
    return None


def drawing(d, base):
    """the drawing a page's title speaks of: its own, or the one beside its text"""
    rel = d.get("image") or (d.get("exhibit") or {}).get("image") if isinstance(d.get("exhibit") or {}, dict) else d.get("image")
    if not str(rel or "").lower().endswith((".yaml", ".yml")): return None
    try: spec = yaml.safe_load(open(os.path.join(base, rel), encoding="utf-8"))
    except (OSError, yaml.YAMLError): return None
    return spec if isinstance(spec, dict) else None


def of(front, items, base):
    out = []
    for it in items:
        d = getattr(it, "data", None)
        if not isinstance(d, dict): continue
        if d.get("label"):
            w = label(str(d["label"]), str(d.get("title") or front.get("title", "")))
            if w: out.append(f"line {it.keys.get('label', it.line)}: {w}")
        spec = drawing(d, base) if d.get("title") else None; w = red(str(d["title"]), spec) if spec else None
        if w: out.append(f"line {it.keys.get('title', it.line)}: {w}")
    return out
