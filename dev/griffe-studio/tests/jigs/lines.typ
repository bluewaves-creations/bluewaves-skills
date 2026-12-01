// Bluewaves — Griffe Studio · fixture: lines
// Every place a short text is set in (a size, a face, a column width), each on pages of its own, holding a body of
// texts set by the same routine the templates use (tools/jigs.py reads the result back from the PDF)
#import "../../../../plugins/griffe-studio/skills/griffe-studio/templates/griffe.typ": *
#let J = json(sys.inputs.jig)

#set document(title: "Fixture: lines")
#set text(lang: "en", hyphenate: false, overhang: false, top-edge: F.text.cap * 1em, bottom-edge: "baseline", fill: c.fg, font: F.text.family, weight: F.text.weight)
#set par(justify: false, spacing: 0pt)
#set block(spacing: 0pt)

#for (i, sl) in J.places.enumerate() {
  page(width: W, height: H, margin: (left: margin, right: margin, top: m-top, bottom: m-bot), {
    [#metadata(i) <place>]
    set text(font: sl.font, size: sl.size * 1pt, weight: sl.weight, tracking: sl.tracking * 1pt)
    set par(leading: sl.lead * 1pt)
    let w = sl.width * 1pt
    let gap = 3 * sl.size * 1pt
    let texts = sl.texts.map(k => J.texts.at(sl.mode).at(k))   // the texts no longer than what this place is given
    if sl.mode == "balance" or sl.size >= S.sizes.heading {
      // display lines stand on the page's first column, so their ink can be read against it
      for t in texts { block(width: w, breakable: false, below: gap, setlines(t, w, mode: sl.mode, optical: sl.optical)) }
    } else {
      let n = calc.max(1, calc.floor((W - 2 * margin + gut) / (w + gut)))
      grid(columns: (w,) * n, column-gutter: gut, row-gutter: gap,
        ..texts.map(t => block(width: w, breakable: false, setlines(t, w, mode: "fill", optical: false))))
    }
  })
}
