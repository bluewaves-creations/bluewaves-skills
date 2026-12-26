"""Bluewaves — Griffe Studio · the words a page prints of its own (labels, column heads, "cont."), by language.

Copy is the author's; these are the few words the templates add around it. One table for every build.
"""
import re, unicodedata

WORDS = {
    "en": dict(shown="{} of {} shown", continued="cont.", brief="Brief", letter="Letter", memo="Memo", handout="Handout", to="To", from_="From", cc="Copy", subject="Subject", for_="For", phase="Phase", fee="Fee", total="Total", valid_until="Valid until", answer="Your answer", client="Client", date="Date", version="Version", confidentiality="Confidentiality",
               authors="Authors", distribution="Distribution", 
               next="Next steps",
               action="Action", owner="Owner", due="Due", appendix="Appendix", recommended="Recommended",
               context="Context", action_taken="Action", result="Result",
               in_this={"report": "In this report", "proposition": "In this proposal"}, in_this_any="In this document", source="Source", colophon="Set in Newsreader and Inter. Composed with Bluewaves — Griffe Studio."),
    "fr": dict(shown="Ici, {} sur {}", continued="suite", brief="Note", letter="Lettre", memo="Mémo", handout="Support", to="À", from_="De", cc="Copie", subject="Objet", for_="Pour", phase="Phase", fee="Honoraires", total="Total", valid_until="Valable jusqu’au", answer="Votre réponse", client="Client", date="Date", version="Version", confidentiality="Confidentialité",
               authors="Auteurs", distribution="Diffusion", 
               next="Prochaines étapes",
               action="Action", owner="Responsable", due="Échéance", appendix="Annexe", recommended="Recommandé",
               context="Contexte", action_taken="Action", result="Résultat",
               in_this={"report": "Dans ce rapport", "proposition": "Dans cette proposition"}, in_this_any="Dans ce document", source="Source", colophon="Composé en Newsreader et Inter avec Bluewaves — Griffe Studio."),
    "pt": dict(shown="Aqui, {} de {}", continued="cont.", brief="Nota", letter="Carta", memo="Memorando", handout="Material", to="Para", from_="De", cc="Cópia", subject="Assunto", for_="Para", phase="Fase", fee="Honorários", total="Total", valid_until="Válido até", answer="A sua resposta", client="Cliente", date="Data", version="Versão", confidentiality="Confidencialidade",
               authors="Autores", distribution="Distribuição", 
               next="Próximos passos",
               action="Ação", owner="Responsável", due="Prazo", appendix="Anexo", recommended="Recomendado",
               context="Contexto", action_taken="Ação", result="Resultado",
               in_this={"report": "Neste relatório", "proposition": "Nesta proposta"}, in_this_any="Neste documento", source="Fonte", colophon="Composto em Newsreader e Inter com Bluewaves — Griffe Studio."),
}


# what the drawings made from data print of their own (core/pen.py)
DRAWN = {
    "en": dict(unreported="no report", stop="stop", alert="alert", safer="safer", since="a week ago", open="open dot: {}", tens="each mark is ten times the last", when="if {}", orelse="or {}", due="due", late=("{} day late", "{} days late", "{} months late", "{} years late"), slip=("or {} day later", "or {} days later", "or {} months later", "or a year later", "or {} years later"), likelihood="Likelihood", impact="Impact", before="last year", now="today", target="target", same="same", new="new", reached="on target", score="Score", act="We act from {}", up="up {}", down="down {}", part="{} of {}", weak="weak control", unassessed="not assessed", partial="partial control", good="good control", proven="proven control", others="Other controls not assessed", without="{} controls not assessed", actual="Actual", plan="Plan", running="Running total", yes="yes", no="no", goto="go to {}", starts="calls first", undelayed="delay not set", cutby="cut by {}", stems="comes from", part_of="{} of {}", co="co-owner of {}", low="low", likely="likely", high="high", unseen="not yet seen", gone="no longer seen", seenfrom="first seen {}", seenlast="last seen {}", pts="{} pts", planned="planned", none="no data", unscored="not scored", total="Total", of="of {}", done="done", ready="ready", unready="not ready"),
    "fr": dict(unreported="sans rapport", stop="arrêt", alert="alerte", safer="plus sûr", since="il y a une semaine", open="point ouvert : {}", tens="chaque repère vaut dix fois le précédent", when="si {}", orelse="ou {}", due="échéance", late=("{} jour de retard", "{} jours de retard", "{} mois de retard", "{} ans de retard"), slip=("ou {} jour plus tard", "ou {} jours plus tard", "ou {} mois plus tard", "ou un an plus tard", "ou {} ans plus tard"), likelihood="Probabilité", impact="Impact", before="avant", now="aujourd’hui", target="cible", same="stable", new="nouveau", reached="à la cible", score="Score", act="Nous agissons dès {}", up="+{}", down="−{}", part="{} sur {}", weak="maîtrise faible", unassessed="non évaluée", partial="maîtrise partielle", good="bonne maîtrise", proven="maîtrise prouvée", others="Autres maîtrises non évaluées", without="{} maîtrises non évaluées", actual="Réel", plan="Prévu", running="Cumul", yes="oui", no="non", goto="passer à {}", starts="appelle en premier", undelayed="délai non fixé", cutby="coupure : {}", stems="vient de", part_of="{} : {}", co="copropriétaire : {}", low="bas", likely="probable", high="haut", unseen="pas encore là", gone="plus là", seenfrom="depuis {}", seenlast="jusqu’en {}", pts="{} pts", planned="prévu", none="inconnu", unscored="non noté", total="Total", of="sur {}", done="fait", ready="prêt", unready="pas prêt"),
    "pt": dict(unreported="sem relatório", stop="paragem", alert="alerta", safer="mais seguro", since="há uma semana", open="ponto aberto: {}", tens="cada marca vale dez vezes a anterior", when="se {}", orelse="ou {}", due="prazo", late=("{} dia de atraso", "{} dias de atraso", "{} meses de atraso", "{} anos de atraso"), slip=("ou {} dia depois", "ou {} dias depois", "ou {} meses depois", "ou um ano depois", "ou {} anos depois"), likelihood="Probabilidade", impact="Impacto", before="ano passado", now="hoje", target="meta", same="igual", new="novo", reached="na meta", score="Pontuação", act="Agimos a partir de {}", up="sobe {}", down="desce {}", part="{} de {}", weak="controlo fraco", unassessed="por avaliar", partial="controlo parcial", good="bom controlo", proven="controlo provado", others="Outros controlos por avaliar", without="{} controlos por avaliar", actual="Real", plan="Previsto", running="Acumulado", yes="sim", no="não", goto="ir para {}", starts="liga primeiro", undelayed="prazo por definir", cutby="corte: {}", stems="vem de", part_of="{}: {}", co="coproprietário: {}", low="baixo", likely="provável", high="alto", unseen="ainda ausente", gone="já ausente", seenfrom="desde {}", seenlast="até {}", pts="{} p.p.", planned="previsto", none="sem dados", unscored="sem nota", total="Total", of="de {}", done="feito", ready="pronto", unready="não pronto"),
}


MONTHS = {"en": "January February March April May June July August September October November December",
          "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
          "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro"}


def count(s):
    """how many words a text has: a sign or a punctuation mark standing alone, as French sets “:” and “?”, is none"""
    return sum(any(c.isalnum() for c in w) for w in str(s).split())


def words(lang):
    return WORDS.get(str(lang).split("-")[0], WORDS["en"])


def drawn(lang):
    return DRAWN.get(str(lang).split("-")[0], DRAWN["en"])


def figure(v, lang="en", group=True, digits=None):
    """a number as its language prints it: 1,250.5 in English, 1 250,5 in French and Portuguese; `digits`:
    exactly so many decimals, for figures a reader adds up"""
    s = f"{v:,.6f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"
    if digits is not None: s = f"{v:,.{digits}f}"
    if not group: s = s.replace(",", "")
    s = s.replace("-", "−")
    return s if str(lang).split("-")[0] not in ("fr", "pt") else s.replace(",", "\u00a0").replace(".", ",")


def human_date(iso, lang="en"):
    """a date written out, its parts held together: 20 November 2026"""
    names = MONTHS.get(str(lang).split("-")[0], MONTHS["en"]).split()
    p = str(iso).split("-")
    return f"{int(p[2])}\u00a0{names[int(p[1]) - 1]}\u00a0{p[0]}" if len(p) == 3 else str(iso)


SMALL = set("a an and at by for from in into its it of on or our the their to with is are was we le la les l un une des du de d et en au aux ou dans sur par pour nos notre leur leurs o os as um uma do da dos das e em no na nos nas ao por para seu sua".split())


def plain_words(s):
    """the words of a text that carry its meaning, without case or accents: what two texts are compared by"""
    flat = "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if not unicodedata.combining(c))
    return [w for w in re.findall(r"[^\W_]+", flat) if w not in SMALL]
