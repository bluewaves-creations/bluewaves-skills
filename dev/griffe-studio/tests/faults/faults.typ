// Bluewaves — Griffe Studio · planted faults
// Two pages built on the page model: a design page and running text. With no fault they are clean. Each fault breaks
// one rule by a known amount, so the tools can be asked: do you see it? (tools/test_faults.py)
#import "../../../../plugins/griffe-studio/skills/griffe-studio/templates/griffe.typ": *
#let T = json(bytes(sys.inputs.texts))
#let f = sys.inputs.at("fault", default: "none")

#set document(title: T.title)
#set text(lang: "en", hyphenate: false, top-edge: F.text.cap * 1em, bottom-edge: "baseline", fill: c.fg, font: F.text.family, weight: F.text.weight)
#set par(justify: false, spacing: 0pt)
#set block(spacing: 0pt)
#show heading: it => it.body

#let y0 = hang + if f == "q1" { 2mm } else { 0mm }                    // Q1: everything under the head starts 2 mm low
#design(lab: "Test", title: T.title, {
  at(0, y0, block(width: span(7), ty("small",
    if f == "q3" { T.hole.join(linebreak()) }                            // Q3: a line of one word in the middle of a short block
    else if f == "q4" { T.runt.join(linebreak()) }                       // Q4: a last line of one word
    else { filled(T.hole.join(" ")) })))
  if f != "q5" {                                                         // Q5: nothing else on the page
    place(top + left, dx: col(7) + if f == "q2" { 2pt } else { 0pt }, dy: y0, ty("display", serif: true, optical(T.figure)))   // Q2: a display line 2 pt off its column
    at(0, hang + field * 0.3, block(width: span(8), ty("body", par(T.note))))
  }
  if f == "t1" { at(0, hang + field * 0.5, text(size: 9.5pt, T.odd)) }   // T1: a size that is no role of the scale
  if f == "l1" { at(0, hang + field * 0.3 + 2pt, ty("small", T.odd)) }   // L1: a text set into the first line of another
  if f == "l2" { place(top + right, dx: -margin + 6pt, dy: hang + field * 0.6, ty("small", T.odd)) }   // L2: a text that passes the right margin by 6 pt
})

#flowing(title: T.flow, x0: 3, n: 8, {
  set par(linebreaks: "optimized")
  for i in range(9) {
    if i > 0 { v(2 * pitch("body") - cap("body"), weak: true) }
    ty("body", par(T.para))
    if f == "q6" and i == 2 { pagebreak() }                              // Q6: the text stops a third of the way down and goes on overleaf
    if f == "q7" and i == 2 { v(1fr); ty("lead", serif: true, T.sub); v(pitch("body")); pagebreak() }   // Q7: a heading on the page's last line, its text overleaf
    if f == "q8" and i == 2 {                                            // Q8: the first line of a paragraph alone at the foot, the rest overleaf
      v(1fr); ty("body", T.first); v(pitch("body")); pagebreak(); ty("body", par(T.rest))
    }
  }
})
