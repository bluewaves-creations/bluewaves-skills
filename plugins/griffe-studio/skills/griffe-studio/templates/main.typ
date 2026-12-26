// Bluewaves — Griffe Studio · one document, one compile
#import "griffe.typ": *

#set document(title: D.title, author: D.authors, date: datetime(year: int(D.date.slice(0, 4)), month: int(D.date.slice(5, 7)), day: int(D.date.slice(8, 10))))
// no mark hangs past the measure at a line's end: the type area's right edge is an edge (ragged text has no use for it)
#let tongue = D.lang.split("-")   // pt-PT: a language, and where it is spoken
#set text(lang: tongue.at(0), region: tongue.at(1, default: none), hyphenate: false, overhang: false, top-edge: F.text.cap * 1em, bottom-edge: "baseline", fill: c.fg, font: F.text.family, weight: F.text.weight)
#set par(justify: false)
// every gap on a page is written where it is used, in reading lines: no default spacing anywhere
#set block(spacing: 0pt)
#set par(spacing: 0pt)
// a heading is a role of the scale like any text: the element only names it for the reader's software
#show heading: set text(size: 1em, weight: F.heading.weight)
#show heading: set block(above: 0pt, below: 0pt)
#show heading: it => it.body
#set heading(numbering: none)
// a footnote is a text in the caption role: its letter, then its words. Set for the whole document: Typst lays the
// notes out with the page, outside the text that calls them
#set footnote(numbering: "a")
#set footnote.entry(separator: line(length: span(2), stroke: hair), gap: 0.5 * u, clearance: u)
#show footnote.entry: it => ty("caption", fill: c.muted, numbering("a", ..counter(footnote).at(it.note.location())) + h(0.5em) + it.note.body)

#for (i, p) in D.pages.enumerate() { [#metadata(i) <dp>]; (kinds.at(p.kind))(p) }
