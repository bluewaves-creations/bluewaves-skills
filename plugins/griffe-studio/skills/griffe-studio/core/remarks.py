"""Bluewaves — Griffe Studio · what the build says of a document's words and never stops for: `of` lists the remarks,
each with its line. A remark asks the author to read once more; it is right most times, not every time.
"""
import re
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


def of(front, items, base):
    out = []
    for it in items:
        d = getattr(it, "data", None)
        if not isinstance(d, dict): continue
        if d.get("label"):
            w = label(str(d["label"]), str(d.get("title") or front.get("title", "")))
            if w: out.append(f"line {it.keys.get('label', it.line)}: {w}")
    return out
