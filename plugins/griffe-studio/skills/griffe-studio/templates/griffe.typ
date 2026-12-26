// Bluewaves — Griffe Studio · the page model
//
// Two kinds of pages (docs/toolchain.md). A design page places every element at a grid coordinate: a column, and a distance
// from the page's top or from the hang line. A flow page hands running text to Typst. Every size is a role of the
// scale, every left edge a column, every width a span of columns: the file holds no other number for type or grid.

#let D = json(sys.inputs.data)
#let S = D.scale
#let B = D.brand
#let T = D.words   // the few words the templates print of their own, in the document's language (core/words.py)
#let slide = S.fmt == "s169"
#let pocket = S.fmt == "pocket"
#let paper = not slide and not pocket

// ---------------------------------------------------------------- tokens

#let c = (
  bg: rgb(B.colors.bg), fg: rgb(B.colors.fg), muted: rgb(B.colors.muted), accent: rgb(B.colors.accent),
  accent-text: rgb(B.colors.at("accent-text")), accent-fill: rgb(B.colors.at("accent-fill")), on-accent: rgb(B.colors.at("on-accent")),
  accent-dark: rgb(B.colors.at("accent-on-dark")), muted-dark: rgb(B.colors.at("color-muted-on-graphite")),
  // what a brand may set apart from its accent: its labels, its numerals, its short heavy rule
  label: rgb(B.colors.label), numeral: rgb(B.colors.numeral), rule-accent: rgb(B.colors.at("rule-accent")),
)
// What the brand allows (brand.yaml, capabilities). A brand with no dark pages sets a section's opening on paper; one
// that never fills a page with its accent sets a thesis on paper. The page is the same page, on another ground
#let dark = if B.can.graphite_pages { (fill: c.fg, ink: c.bg, muted: c.muted-dark, numeral: c.accent-dark) } else { (fill: c.bg, ink: c.fg, muted: c.muted, numeral: c.numeral) }
#let loud = if B.can.accent_fill { (fill: c.accent-fill, ink: c.on-accent) } else { (fill: c.bg, ink: c.fg) }
// the document's main headline may end on the brand's one mark: its final point in the accent (brand.yaml, gestures)
#let point = if B.gestures.at("headline_point", default: false) { c.accent-text } else { none }
// a brand's band (gestures, top_band: its height on paper in mm): a bar in the ink colour across the head of every
// page whose top edge no photograph touches; in the accent on a dark page. A slide's is half as tall again
#let band-h = B.gestures.at("top_band", default: 0) * (if S.fmt == "s169" { 1.5 } else { 1 }) * 1mm
#let band(on: true, dark: false) = if on and band-h > 0mm { place(top + left, rect(width: S.width * 1mm, height: band-h, fill: if dark { c.accent } else { c.fg })) }
// a section's lead as the brand's accent line (gestures, section_accent): the display voice's italic, in the accent
#let accent-line = B.gestures.at("section_accent", default: false)
// a photograph's caption in tracked capitals, muted (gestures, caption_caps)
#let caption-caps = B.gestures.at("caption_caps", default: false)
#let hair = (if slide { 1pt } else { 0.5pt }) + c.fg.transparentize(70%)
#let strong-rule = (if slide { 1pt } else { 0.5pt }) + c.fg
#let accent-rule = (if slide { 2pt } else { 1.5pt }) + c.rule-accent

// ---------------------------------------------------------------- grid

#let W = S.width * 1mm
#let H = S.height * 1mm
#let margin = S.margin * 1mm
#let colw = S.col * 1mm
#let gut = S.gutter * 1mm
#let col(n) = margin + n * (colw + gut)          // the left edge of column n, from the page's left edge
#let span(n) = n * colw + (n - 1) * gut          // the width of n columns
#let m-top = S.top * 1mm
#let m-bot = S.bottom * 1mm
#let hang = S.hang * 1mm                         // where every page under a head starts its ink
#let field = H - hang - m-bot                   // the height a page has under its head
#let u = S.unit * 1pt                            // one reading line
#let at(n, y, body) = place(top + left, dx: col(n), dy: y, body)

// ---------------------------------------------------------------- type

// The brand's two voices, each in two cuts by size: `serif` asks for the display voice (a serif in the neutral brand,
// whatever the brand names elsewhere). A face is (family, weight, cap, italic): the page asks for no typeface by name
#let F = B.faces
#let strong = B.strong                           // the weight of the text voice's strong cut
// the voice long prose is read in (an editorial, a letter), on paper and on a phone, when the brand has one: set one
// step above the body size so its x-height meets the text face's, on the body's own line pitch
#let reading = if "reading" in F and S.fmt != "s169" { F.reading } else { none }
#let face(size, serif) = if serif { if size >= 24 { F.display } else { F.heading } } else { if size >= 20 { F.text_large } else { F.text } }
#let pitch(role, lh: none) = S.sizes.at(role) * (if lh != none { lh } else { S.lh.at(role, default: S.lh.heading) }) * 1pt
#let cap(role, serif: false) = face(S.sizes.at(role), serif).cap * S.sizes.at(role) * 1pt

// a text in a role of the scale: its size, its face, its line pitch. Lines are set from cap height to baseline, so a
// block's top edge is its first ink and the distance between baselines is the role's pitch
#let ty(role, body, serif: false, fill: c.fg, weight: auto, caps: false, italic: false, lh: none, tabular: false, voice: none) = {
  let s = S.sizes.at(role)
  let f = if voice != none { voice } else { face(s, serif) }
  let lead = pitch(role, lh: lh) - f.cap * s * 1pt
  // (a line's top edge is the face's measured cap height: what the font declares of itself is not always so)
  set text(font: (f.family, ..if serif { ("Griffe Signs Display",) }, "Griffe Signs"), top-edge: f.cap * 1em, size: s * 1pt, fill: fill, weight: if weight == auto { f.weight } else { weight }, style: if italic and f.italic { "italic" } else { "normal" },
           tracking: if caps { B.tracking * 1em } else if serif and s >= 24 { B.tracking_display * 1em } else { 0pt },
           number-width: if tabular { "tabular" } else { auto })
  set par(leading: lead, spacing: 0pt)
  if caps { upper(body) } else { body }
}

// the side bearings of the cut in use: {letter: ems}, by family and weight. Typst names families in lower case
#let bearings(font, weight) = {
  let family = if type(font) == array { font.first() } else { font }
  let name = lower(if type(family) == dictionary { family.name } else { family })
  let found = B.lsb.at(name + "/" + str(weight), default: none)
  if found != none { found } else {   // a weight the brand has no table for: the family's first
    let near = B.lsb.pairs().find(p => p.at(0).starts-with(name + "/"))
    if near == none { (:) } else { near.at(1) }
  }
}
// one line of display text whose ink, not its origin, starts on the left edge it is placed at
#let optical(s) = context { h(-bearings(text.font, text.weight).at(s.clusters().first(), default: 0) * 1em); s }

// A short text set in lines chosen here, measured by the engine that sets them. `balance`: the fewest lines, as even
// as they can be (a heading). `fill`: the fewest lines, each full, the last a third of the measure or more (a short
// block); when full lines would leave a hole or a stub (design standard Q3, Q4), the same number of even lines
// instead; when neither sets clean, the page says so and the build writes a copy note. Words the data tied together
// (an article and its noun, the last two words) are one word here. Each line then starts its ink, not its origin,
// on the left edge: it moves left by its first letter's side bearing
#let setlines(s, width, mode: "balance", optical: true, say: true, point: none) = context {
  let room = width - 0.5pt
  // words tied together are one word, unless the line cannot hold them: then the tie gives way
  let words = s.split(" ").filter(x => x != "").map(x => if measure([#x]).width > room { x.split("\u{a0}") } else { (x,) }).flatten()
  let n = words.len()
  if n == 0 { return }
  let w = words.map(x => measure([#x]).width)
  let sp = measure([x x]).width - 2 * measure([x]).width
  let pre = (0pt,)
  for x in w { pre.push(pre.last() + x) }
  let len(i, j) = pre.at(j) - pre.at(i) + (j - i - 1) * sp          // words i to j - 1 on one line
  // the fewest lines: fill each in turn
  let count = 1
  let start = 0
  for j in range(1, n + 1) { if len(start, j) > room and j - 1 > start { count += 1; start = j - 1 } }
  // the best way to cut n words into `count` lines under one aim: best.at(k).at(j) = (cost, where the last line starts)
  let big = 1e9
  let cut(aim) = {
    let cost(i, j, last) = {
      let l = len(i, j)
      if l > room and j - i > 1 { big }
      else if aim == "balance" { l / 1pt }
      else if last { if l < width / 3 { 1e4 * (width / 3 - l) / 1pt } else { 0 } }
      else { calc.pow((room - l) / 1pt, 2) }
    }
    let best = (("0": (0, 0)),)
    for k in range(1, count + 1) {
      let row = (:)
      for j in range(k, n + 1) {
        let pick = (big * 2, 0)
        for i in range(k - 1, j) {
          let before = best.at(k - 1).at(str(i), default: none)
          if before == none { continue }
          let here = cost(i, j, k == count and j == n)
          let total = if aim == "balance" { calc.max(before.at(0), here) } else { before.at(0) + here }
          if total < pick.at(0) { pick = (total, i) }
        }
        row.insert(str(j), pick)
      }
      best.push(row)
    }
    let cuts = (n,)
    for k in range(count, 0, step: -1) { cuts.push(best.at(k).at(str(cuts.last())).at(1)) }
    cuts.rev()
  }
  // what the eye calls a fault in these lines, as the measure tool will read it from the page: a line before the last
  // under seven tenths of the longest (a sentence may end short; in a lead, only at three fifths), a last line under
  // a third (unless it is a sentence of its own). A little stricter than the tool, so the two never disagree at the edge
  let lead = calc.abs(text.size.to-absolute() / 1pt - S.sizes.lead) < 0.05
  let faults(cuts) = {
    let ws = range(count).map(k => len(cuts.at(k), cuts.at(k + 1)))
    let top = calc.max(..ws)
    let closes(k, marks) = marks.any(m => words.at(cuts.at(k + 1) - 1).ends-with(m))
    let f = 0
    for k in range(count - 1) {
      if ws.at(k) < 0.72 * top and ((lead and ws.at(k) < 0.62 * top) or not closes(k, (".", ":", "?", "!"))) { f += 1 }
    }
    if count > 1 and ws.last() < 0.36 * top and not closes(count - 2, (".", "?", "!")) { f += 1 }
    f
  }
  let cuts = cut(mode)
  let left = 0
  if mode == "fill" and count > 1 {
    left = faults(cuts)
    if left > 0 { let even = cut("balance"); let g = faults(even); if g < left { cuts = even; left = g } }
  }
  // a heading set under the heading size (a letter's subject, a title that had to step down to hold) is read by the
  // tool as a short block: its even lines are the best there are, so a hole left in them is said here too
  if mode == "balance" and count > 1 and text.size.to-absolute() / 1pt < S.sizes.heading - 0.1 { left = faults(cuts) }
  let wide = w.any(x => x > room)
  let shown = s.clusters().slice(0, calc.min(48, s.clusters().len())).join()
  // what the build reads back: a word wider than its column, a text that cannot set clean (copy), and where every
  // short text stands (the fixtures set a body of texts in each such place: tools/jigs.py)
  if not say {} else if wide [#metadata((page: here().page(), text: shown, why: "a word is wider than its column")) <copy>]
  else if left > 0 [#metadata((page: here().page(), text: shown, why: "no clean break in this column: a line stays short")) <copy>]
  if say or mode == "fill" [#metadata((mode: mode, width: calc.round(width / 1pt, digits: 1), size: text.size.to-absolute() / 1pt, font: text.font, weight: text.weight,
              lead: calc.round(par.leading.to-absolute() / 1pt, digits: 2), tracking: calc.round(text.tracking.to-absolute() / 1pt, digits: 3),
              optical: optical, lines: count, text: s, page: here().page())) <slot>]
  let table = bearings(text.font, text.weight)
  for k in range(count) {
    let line = words.slice(cuts.at(k), cuts.at(k + 1)).join(" ")
    if k > 0 { linebreak() }
    let first = line.clusters().first()
    // one line is one box: nothing breaks inside it, whatever its width. Its ink is moved, not pushed by a space
    // before it: a space would take a line of its own when the words are wider than the column
    let shift = if first in ("“", "‘") { measure([#first]).width }   // an opening quote mark hangs outside the edge
      else if optical { table.at(first, default: 0) * 1em } else { 0pt }
    if cuts.at(k + 1) - cuts.at(k) == 1 and w.at(cuts.at(k)) > room { h(-shift); text(hyphenate: true, line) }   // a word wider than the column breaks at a syllable (and the page says so) rather than leave it
    else {
      let end = line.clusters().last()
      // the headline's final point in the brand's mark: set apart, at the distance the face kerns it
      if point != none and k == count - 1 and end in (".", "?", "!") and line.clusters().len() > 1 {
        let stem = line.clusters().slice(0, -1).join()
        box(move(dx: -shift, [#stem#h(measure(line).width - measure(stem).width - measure(end).width)#text(fill: point, end)]))
      } else { box(move(dx: -shift, line)) }
    }
  }
}
// a short block: its lines chosen in the width it is given
#let filled(s, say: true) = layout(size => setlines(s, size.width, mode: "fill", optical: false, say: say))

// a heading: a text in a serif role that the reader's software can name. The element holds the plain words (so its
// title can be read); its size and its lines are given where it is shown, so the element's own default (a multiple
// of the surrounding size) never applies
#let hd(role, s, level: 1, fill: c.fg, width: none, point: none) = if s != "" { ty(role, serif: true, fill: fill, {
  show heading: it => text(size: S.sizes.at(role) * 1pt, weight: face(S.sizes.at(role), true).weight, if width == none { it.body } else { setlines(s, width, point: point) })
  heading(level: level, s)
}) }   // no words, no heading
#let label(body, fill: c.label) = ty("caption", caps: true, fill: fill, body)
// a short text in a role, set by the line setter in the width it stands in: every text of a design page that may
// take more than one line goes through here, so none is left to break as it falls
#let tx(role, s, ..style) = ty(role, filled(s), ..style)
// (a label wraps where its words fall and says nothing of it: two words over a column of figures break as they must)
#let wlabel(s, fill: c.label) = ty("caption", caps: true, fill: fill, filled(upper(s), say: false))
#let rule(n, stroke: hair) = line(length: span(n), stroke: stroke)
// A note. On paper it stands in the margin, its first baseline on the baseline of its call: the call asks where it
// is on the page and places the note from there, on the page's first column. On a phone it is a footnote
#let note-foot = state("note-foot", (page: 0, y: 0pt))   // where the last margin note ends: its page, and how far down
#let note(body) = if paper {
  counter("note").step()
  super(context counter("note").display("a"))
  sym.wj   // the anchor stays on its call's line: parted from it, it opened the next line and the note left the page
  // the anchor asks where it stands itself, so the note is placed from the point it is drawn at
  box(width: 0pt, height: 0pt, context {
    let mark = counter("note").display("a")
    let pos = here().position()
    let it = block(width: span(3) - gut, ty("caption", fill: c.muted, mark + h(0.5em) + body))
    let y0 = pos.y - cap("caption")
    let (width: w, height: h) = measure(it)
    let last = note-foot.get()
    let floor = if last.page == pos.page { last.y + pitch("caption") } else { 0pt }      // under the note before it
    // on its call's baseline; lower when the note before it is still running; higher when it, or the notes that follow
    // it on the page, would pass the foot, though never into the note before it. When all cannot hold, the page says so
    let after = query(selector(<note-height>).after(here())).filter(m => m.location().page() == pos.page).map(m => m.value * 1mm + pitch("caption"))
    if after.len() > 0 { after = after.slice(1) }   // the first is this note's own
    [#metadata(h.mm()) <note-height>]
    let y = calc.max(calc.min(calc.max(y0, floor), H - m-bot - h - after.sum(default: 0pt)), floor)
    place(top + left, dx: col(0) - pos.x, dy: -cap("caption") + y - y0, {
      place(top + left, context [#metadata((page: pos.page, mark: mark, at: here().position().page, x: here().position().x.mm(), y: here().position().y.mm(), w: w.mm(), h: h.mm())) <note>])   // where it was drawn, for the build to check
      it
    })
    if y + h > H - m-bot + 0.5pt [#metadata((page: pos.page, text: "note " + mark, why: "the notes on this page are taller than the room beside their calls: shorten one, or move its call")) <copy>]
    note-foot.update((page: pos.page, y: y + h))
  })
} else { footnote(body) }
#let runs(rs) = for r in rs {
  if "note" in r { note(runs(r.note)) } else if r.strong { text(weight: strong, r.s) } else if r.em { if F.text.italic { emph(r.s) } else { text(weight: strong, r.s) } } else { r.s }
}
// `hung`: the drawing opens a page, so its ink (not its frame) stands on the hang line: it moves up by the room it
// keeps over its first mark, which it was measured for when drawn
#let picture(pic, alt, width: auto, hung: false) = {
  if hung { v(-pic.at("top", default: 0) * 1mm) }
  image(pic.src, width: if width == auto { pic.w * 1mm } else { width }, alt: if alt == "" { none } else { alt })
}
// a drawing beside text fills its place, which it was drawn for; a ready-made one keeps the size it was given
#let exhibit-picture(pic, alt) = picture(pic, alt, width: if "ready" in pic { auto } else { 100% })
// the brand's logo at the width its rules give it (brand.yaml, logo): the supplied file, never redrawn
#let logo(pic) = image(pic.src, width: calc.max(pic.w * 1mm, if pic.cols != none { span(pic.cols) } else { 0mm }), alt: B.name)
#let photo(p, alt, w, h) = box(width: w, height: h, clip: true, image(p.src, width: w, height: h, fit: "cover", alt: if alt == "" { none } else { alt }))
// a figure: a photograph in the frame made for it, or a drawing
#let show-pic(f, hung: false) = if "ratio" in f.pic { photo(f.pic, f.alt, f.pic.w * 1mm, f.pic.h * 1mm) } else { picture(f.pic, f.alt, hung: hung) }

// ---------------------------------------------------------------- pages

// the foot line: the document's name and the folio. On a page that continues the one before it, the name of what it
// continues: the page asks where the last head stands and, when that is another page, says so
#let foot-y = H - (if pocket { 9mm } else if slide { 12mm } else { 15mm })
// one line of text no wider than `width`: words leave from its end, and an ellipsis says so
#let one-line(s, width, tail: "") = context {
  if measure(s + tail).width <= width { s + tail } else {
    let words = s.split(regex("[ \u{a0}]"))
    let n = words.len()
    while n > 1 and measure(words.slice(0, n).join(" ") + "…" + tail).width > width { n -= 1 }
    words.slice(0, n).join(" ") + "…" + tail
  }
}
// `fill`: the colour of the foot line on this page's ground (a divider is dark)
#let footer(folio: true, name: true, fill: c.muted, ink: c.fg) = {
  if name and not slide {
    at(0, foot-y, ty("caption", fill: fill, context {
      let heads = query(selector(<head>).before(here()))
      let room = span(S.cols - 1) - gut      // clear of the folio, whatever the document is called
      if heads.len() > 0 and heads.last().location().page() != here().page() and heads.last().value != "" { one-line(heads.last().value, room, tail: ", " + T.continued) } else { one-line(D.title, room) }
    }))
  }
  if folio { place(top + right, dx: -margin, dy: foot-y, ty(if slide { "small" } else { "caption" }, fill: if slide { ink } else { fill }, tabular: true, context counter(page).display())) }
}

// a stack placed on a design page says when it is taller than its room: the build reads it back and fails
#let fits(body, room: field) = context {
  let h = measure(body).height
  if h > room + 0.5pt [#metadata((page: here().page(), over: calc.round((h - room) / 1mm, digits: 1))) <overflow>]
  body
}
// the first of `tries` that fits `room`: a text steps down a size, or takes a wider column, before anything overflows.
// Each try is (ok, body): `ok` is false when the try is ruled out before it is measured (a word wider than its column)
#let first-fit(tries, room) = context {
  let pick = tries.last().at(1)
  for (ok, body) in tries { if ok and measure(body).height <= room + 0.5pt { pick = body; break } }
  fits(room: room, pick)
}
// whether a display text sets well in a width at a role (asked inside `context`): everything the data tied together
// (an article and its noun, "of the work") fits it whole, and no short word is left a line to itself because it fits
// beside neither neighbour. A text that does not hold takes the next try: a wider column, or a size down. (When no
// try holds, the last is set and the line setter parts the tie)
#let holds(role, s, width) = {
  let w(x) = measure(ty(role, serif: true, x)).width
  let units = s.split(" ").filter(x => x != "")
  if not units.all(x => w(x) <= width) { return false }
  let n = units.len()
  for i in range(n) {
    if n > 1 and units.at(i).clusters().len() <= 3 {
      let before = i > 0 and w(units.at(i - 1) + " " + units.at(i)) <= width
      let after = i < n - 1 and w(units.at(i) + " " + units.at(i + 1)) <= width
      if not before and not after { return false }
    }
  }
  true
}

// the head: a label and a heading, from the page's first column. (ox, oy): the origin of the area it is placed in
#let title-y = m-top + pitch("caption") + u / 2
#let head-cols = if paper { 8 } else if pocket { 4 } else { 10 }
#let head(lab, title, ox: 0mm, oy: 0mm) = {
  [#metadata(title) <head>]
  if lab != "" { place(top + left, dx: col(0) - ox, dy: m-top - oy, label(context one-line(lab, span(head-cols)))) }
  // the head holds so many heading lines (the validator holds every title to it); a title that takes more says so
  if title != "" { place(top + left, dx: col(0) - ox, dy: title-y - oy,   // with a label or without: a title never moves
    fits(room: cap("heading", serif: true) + (S.head_lines - 1) * pitch("heading"), hd("heading", title, width: span(head-cols)))) }
}

// a design page: a head, and a body placed on the grid. Nothing flows: what is placed must fit, and `fits` says so
#let here-i-am = context [#metadata(here().page()) <at>]   // where a page of the data starts in the PDF
#let design(lab: "", title: "", fill: c.bg, folio: true, name: true, banded: true, body) = page(
  width: W, height: H, margin: 0mm, fill: fill, background: band(on: banded and fill == c.bg), {
    here-i-am
    head(lab, title)
    body
    footer(folio: folio, name: name)
  })

// a flowing page: the same head, then content that Typst breaks over as many pages as it takes. The margins are the
// grid's: the content starts on column x0 and is n columns wide; the head keeps its height, so the content starts on
// the hang line
#let flowing(lab: "", title: "", x0: 0, n: S.cols, body) = page(
  width: W, height: H, fill: c.bg, foreground: footer(), background: band(),
  margin: (top: m-top, bottom: m-bot, left: col(x0), right: W - col(x0) - span(n)), {
    block(height: hang - m-top, width: 100%, below: 0pt, breakable: false, { here-i-am; head(lab, title, ox: col(x0), oy: m-top) })
    body
  })

// one item of a list that never breaks across pages
#let item(body) = block(width: 100%, breakable: false, body)
// items down their pages, the breaks chosen here: each item is measured, the pages are filled in turn, and a last
// page never holds fewer than `tail` items when the page before it can spare them (it keeps more than it gives)
#let paged(items, gap: 0pt, width: span(4), tail: 2) = context {
  let hs = items.map(x => measure(block(width: width, x)).height)
  let pages = ((),)
  let (used, room) = (0pt, field)
  for (i, h) in hs.enumerate() {
    let need = h + if pages.last().len() > 0 { gap } else { 0pt }
    if used + need > room and pages.last().len() > 0 { pages.push(()); used = 0pt; room = H - m-top - m-bot; need = h }
    pages.last().push(i)
    used += need
  }
  while pages.len() > 1 and pages.last().len() < tail and pages.at(-2).len() > pages.last().len() + 1 {
    let moved = pages.at(-2).pop()
    pages.last().insert(0, moved)
  }
  for (k, pg) in pages.enumerate() {
    if k > 0 { pagebreak() }
    for (j, i) in pg.enumerate() { if j > 0 { v(gap) }; items.at(i) }
  }
}
// a page of items: on a phone they flow down as many pages as they take; elsewhere they are placed on the grid
#let listing(p, lab: none, gap: 0pt, tail: 2, phone, grid-body) = {
  let lab = if lab == none { p.label } else { lab }
  if pocket { flowing(lab: lab, title: p.title, paged(phone, gap: gap, tail: tail)) } else { design(lab: lab, title: p.title, grid-body) }
}

// ---------------------------------------------------------------- design pages

#let cover(p) = design(folio: false, name: false, banded: p.photo == none, context {
  let meta = if slide { "small" } else { "caption" }
  // the title at the largest size that holds its longest word and lets the whole stack fit: (title, subtitle, columns)
  let stack-of(title-role, sub-role, n) = (holds(title-role, p.title, span(n)), block(width: span(n), {
    line(length: span(if pocket { 1 } else { 2 }), stroke: accent-rule)
    v(u)
    if p.client != "" { wlabel(p.client); v(u) }
    hd(title-role, p.title, width: span(n), point: point)
    if p.subtitle != "" { v(1.25 * u); ty(sub-role, filled(p.subtitle)) }
    v(1.25 * u)
    ty(meta, fill: c.muted, p.date)
    if p.authors.len() > 0 { v(pitch(meta) - cap(meta)); ty(meta, fill: c.muted, p.authors.join(", ")) }
  }))
  // the logo signs the cover on its foot, at the left edge; the stack keeps two lines clear of it
  let sign = if p.logo != none { measure(logo(p.logo)).height + 2 * u } else { 0pt }
  if p.logo != none { place(bottom + left, dx: col(0), dy: -m-bot, logo(p.logo)) }
  if slide {
    let x = col(7) - gut
    if p.photo != none { place(top + left, dx: x, photo(p.photo, p.alt, W - x, H)) }
    at(0, m-top, first-fit((stack-of("display-s", "body", 6), stack-of("heading", "body", 6), stack-of("lead", "small", 6)), H - m-top - m-bot - sign))
  } else {
    let ph = W * 2 / 3      // a 3:2 photograph across the page
    let tries = if pocket { (stack-of("display", "lead", 4), stack-of("heading", "lead", 4), stack-of("heading", "body", 4), stack-of("lead", "body", 4), stack-of("lead", "small", 4)) }
      else { (stack-of("display", "lead", 7), stack-of("display", "lead", 9), stack-of("numeral", "lead", 9), stack-of("heading", "lead", 9), stack-of("heading", "body", 10)) }
    let low = H - ph - 2 * u - m-bot - sign      // the room under the photograph
    if p.photo != none { place(top + left, photo(p.photo, p.alt, W, ph)); at(0, ph + 2 * u, first-fit(tries, low)) }
    else {
      // no photograph: the stack keeps that place while it fits there; a taller one stands on the foot (over the
      // logo) and rises into the page, at the largest size the page holds
      let held = tries.find(t => t.at(0) and measure(t.at(1)).height <= low + 0.5pt)
      if held != none { at(0, ph + 2 * u, held.at(1)) }
      else { place(bottom + left, dx: col(0), dy: -m-bot - sign, first-fit(tries, H - m-top - m-bot - sign)) }
    }
  }
})

#let statement(p) = if p.variant == "quote" {
  // a voice: the words from the hang line, their opening mark hung outside the column, who said them under them.
  // The words step down a size when they would run past the page
  let n = if slide { 9 } else if pocket { 4 } else { 10 }
  let voice(role) = (holds(role, p.text, span(n)), block(width: span(n), {
    hd(role, p.text, width: span(n))
    if p.name != "" { v(2 * u); tx(if slide { "small" } else { "body" }, p.name, weight: strong) }
    if p.role != "" { v(pitch("small") - cap("small")); tx("small", p.role, fill: c.muted) }
  }))
  design(context at(0, hang, first-fit((voice("statement"), voice("heading"), voice("lead")), field)))
} else {
  // a thesis: the words on the accent, standing on the foot; they step down a size before they pass the head of the page
  let n = if slide { 9 } else if pocket { 4 } else { 10 }
  let say(role) = (holds(role, p.text, span(n)), block(width: span(n), hd(role, fill: loud.ink, p.text, width: span(n))))
  design(fill: loud.fill, folio: false, name: false,
    context place(bottom + left, dx: col(0), dy: -m-bot - u, first-fit((say("statement"), say("heading"), say("lead")), H - m-top - m-bot - u)))
}

#let summary(p) = {
  let row(i, s) = item({
    line(length: 100%, stroke: hair)
    v(0.75 * u)
    grid(columns: (colw + gut, 1fr),
      ty("small", fill: c.numeral, tabular: true, if i < 9 { "0" } + str(i + 1)),
      ty(if paper { "lead" } else { "body" }, filled(s)))
    v(0.75 * u)
  })
  let rows = p.items.enumerate().map(((i, s)) => row(i, s))
  // on paper the findings keep to eight columns while they fit the field, then take the page's width, then the body size
  let small-row(i, s) = item({
    line(length: 100%, stroke: hair); v(0.75 * u)
    grid(columns: (colw + gut, 1fr), ty("small", fill: c.numeral, tabular: true, if i < 9 { "0" } + str(i + 1)), ty("body", filled(s)))
    v(0.75 * u)
  })
  listing(p, rows, at(0, hang, if paper {
    first-fit(((true, block(width: span(8), rows.join())), (true, block(width: span(12), rows.join())),
               (true, block(width: span(12), p.items.enumerate().map(((i, s)) => small-row(i, s)).join()))), field)
  } else { fits(block(width: span(10), rows.join())) }))
}

#let numbers(p) = {
  let n = p.items.len()
  let short = p.items.all(x => x.value.clusters().len() <= 4)
  let what(x) = {
    tx(if slide { "small" } else if pocket { "body" } else { "lead" }, x.label)
    if x.source != "" { v(u / 2); tx("caption", x.source, fill: c.muted) }
  }
  // the figures at the largest size at which the widest of them fits its cell (asked inside `context`)
  let role-for(room) = {
    let tries = (if short { ("section",) } else { () }) + (if paper { ("display",) } else { ("display-s",) }) + ("numeral", "heading", "lead")
    let pick = tries.last()
    for r in tries { if p.items.all(x => measure(ty(r, serif: true, x.value)).width <= room) { pick = r; break } }
    pick
  }
  if pocket {
    // on a phone the figures run down as many pages as they take, a rule over each
    flowing(lab: p.label, title: p.title, context {
      let role = role-for(span(4))
      paged(gap: 1.25 * u, p.items.map(x => item({
        line(length: 100%, stroke: strong-rule)
        v(u)
        ty(role, serif: true, optical(x.value))
        v(u)
        what(x)
      })))
    })
  } else {
    design(lab: p.label, title: p.title, context {
      // each figure in a cell of the grid: a rule, the figure one line under it, what it counts beside or under it
      let cell(x, role, cx, y, w, beside, room) = {
        place(top + left, dx: col(cx), dy: y, line(length: w, stroke: strong-rule))
        at(cx, y + u, ty(role, serif: true, optical(x.value)))
        if beside { at(cx + 7, y + u, fits(room: room - u, block(width: span(5), what(x)))) }
        else { at(cx, y + u + cap(role, serif: true) + u, fits(room: room - 2 * u - cap(role, serif: true), block(width: w, what(x)))) }
      }
      if slide {
        let k = calc.floor(12 / n)
        let role = role-for(span(k) - gut)
        for (i, x) in p.items.enumerate() { cell(x, role, i * k, hang, span(k) - if i < n - 1 { gut } else { 0mm }, false, field) }
      } else if n > 3 {
        let rows = calc.ceil(n / 2)
        let role = role-for(span(6) - gut)
        for (i, x) in p.items.enumerate() { cell(x, role, calc.rem(i, 2) * 6, hang + calc.floor(i / 2) * field / rows, span(6) - if calc.rem(i, 2) == 0 { gut } else { 0mm }, false, field / rows) }
      } else {
        let role = role-for(span(7) - gut)
        for (i, x) in p.items.enumerate() { cell(x, role, 0, hang + i * field / n, span(S.cols), true, field / n) }
      }
    })
  }
}

#let steps(p) = {
  let n = p.items.len()
  let cell(i, x) = item({
    line(length: 100%, stroke: strong-rule)
    v(u)
    ty(if pocket { "lead" } else { "heading" }, serif: true, fill: c.numeral, optical("0" + str(i + 1)))
    v(u)
    tx(if slide { "body" } else { "lead" }, x.title, serif: true)
    v(0.75 * u)
    tx(if pocket { "body" } else { "small" }, x.text)
  })
  listing(p, gap: 1.25 * u, p.items.enumerate().map(((i, x)) => cell(i, x)), {
    if slide {
      let k = calc.floor(12 / n)
      for (i, x) in p.items.enumerate() { at(i * k, hang, fits(block(width: span(k) - if i < n - 1 { gut } else { 0mm }, cell(i, x)))) }
    } else {
      let rows = calc.ceil(n / 2)
      for (i, x) in p.items.enumerate() { at(calc.rem(i, 2) * 6, hang + calc.floor(i / 2) * field / rows, fits(room: field / rows, block(width: span(6) - if calc.rem(i, 2) == 0 { gut } else { 0mm }, cell(i, x)))) }
    }
  })
}

#let timeline(p) = {
  let n = p.items.len()
  let row(x) = item({
    line(length: 100%, stroke: hair)
    v(0.75 * u)
    let what = { tx("body", x.title, weight: strong); if x.text != "" { v(0.5 * u); tx("small", x.text, fill: c.muted) } }
    // on paper the date stands in the first two columns; a phone's column cannot hold a date, so it stands over its entry
    if paper { grid(columns: (2 * (colw + gut), 1fr), ty("small", weight: strong, x.date), what) }
    else { ty("small", fill: c.numeral, weight: strong, x.date); v(0.6 * u); what }
    v(0.75 * u)
  })
  let rows = p.items.map(row)
  listing(p, rows, if slide {
    // a line, a station every k columns, each station's date and name under it
    let k = calc.floor(12 / n)
    at(0, hang + 3pt, line(length: (n - 1) * k * (colw + gut), stroke: strong-rule))
    for (i, x) in p.items.enumerate() {
      place(top + left, dx: col(i * k) - 4pt, dy: hang - 1pt, circle(radius: 4pt, fill: c.fg))
      at(i * k, hang + 1.25 * u, fits(room: field - 1.25 * u, block(width: span(k) - gut, {
        ty("small", fill: c.muted, x.date)
        v(0.6 * u)
        tx("small", x.title, weight: strong)
        if x.text != "" { v(0.5 * u); tx("small", x.text) }
      })))
    }
  } else { at(0, hang, fits(block(width: span(8), rows.join()))) })
}

#let options(p) = {
  let n = p.items.len()
  let card(x) = item({
    line(length: 100%, stroke: if x.recommended { accent-rule } else { strong-rule })
    v(0.75 * u)
    if x.recommended { label(T.recommended); v(0.6 * u) }
    tx("lead", x.name, serif: true)
    v(0.5 * u)
    tx("small", x.summary, fill: c.muted)
    v(0.75 * u)
    for (crit, val) in p.criteria.zip(x.values) {
      wlabel(crit, fill: c.muted)
      v(0.4 * u)
      tx("small", val, weight: if x.recommended { strong } else { auto })
      v(0.6 * u)
    }
    v(0.5 * u)
  })
  listing(p, p.items.map(card), {
    // a table on the grid: the criteria in the first three columns, an option every three columns after them. Every
    // cell wraps in its column, and a row is as tall as its tallest cell
    let unit = 3 * (colw + gut)
    let any-rec = p.items.any(x => x.recommended)
    let mark = 0.5 * u + cap("caption") + 0.6 * u            // the line a recommendation takes over its option's name
    let cell(i, body, y: 0.6 * u) = pad(right: if i < n { gut } else { 0mm }, top: y, bottom: y, body)
    at(0, hang, fits(block(width: span(3 * n + 3), grid(
      columns: (unit,) * n + (span(3),),
      [], ..p.items.enumerate().map(((i, x)) => cell(i + 1, y: 0pt, {
        if x.recommended { line(length: 100%, stroke: accent-rule); v(0.5 * u); label(T.recommended); v(0.6 * u) } else if any-rec { v(mark) }
        tx(if slide { "body" } else { "lead" }, x.name, serif: true)
        v(0.5 * u)
        tx(if slide { "small" } else { "caption" }, x.summary, fill: c.muted)
        v(u)
      })),
      ..p.criteria.enumerate().map(((j, crit)) => (
        grid.hline(stroke: if j == 0 { strong-rule } else { hair }),
        cell(0, wlabel(crit, fill: c.muted)),
        ..p.items.enumerate().map(((i, x)) => cell(i + 1, tx("small", x.values.at(j), weight: if x.recommended { strong } else { auto }, tabular: true))),
      )).flatten(),
      grid.hline(stroke: hair),
    ))))
  })
}

#let investment(p) = {
  let role = if slide { "small" } else { "body" }
  let table = {
    grid(columns: (1fr, auto), label(fill: c.muted, T.phase), label(fill: c.muted, T.fee))
    v(0.5 * u)
    line(length: 100%, stroke: strong-rule)
    for x in p.phases {
      item({
        v(0.6 * u)
        grid(columns: (1fr, auto), column-gutter: gut,
          if slide { ty(role, text(weight: strong, x.name) + h(0.6em) + x.text) }
          else { tx(role, x.name, weight: strong); if x.text != "" { v(0.4 * u); tx("caption", x.text, fill: c.muted) } },
          ty(role, tabular: true, x.fee))
        v(0.6 * u)
        line(length: 100%, stroke: hair)
      })
    }
    if p.total != "" {
      v(0.6 * u)
      grid(columns: (1fr, auto), ty(role, weight: strong, T.total), ty(role, weight: strong, tabular: true, p.total))
    }
  }
  let terms = {
    if p.terms != "" { tx("small", p.terms, fill: if slide { c.fg } else { c.muted }) }
    if p.valid_until != "" { v(u); label(fill: c.muted, T.valid_until); v(0.5 * u); ty("small", p.valid_until) }
  }
  listing(p, gap: 2 * u, (table, item(terms)), {
    if slide {
      at(0, hang, fits(block(width: span(8), table)))
      at(9, hang, fits(block(width: span(3), terms)))
    } else { at(0, hang, fits(block(width: span(8), { table; v(2 * u); terms }))) }
  })
}

#let case(p) = {
  let part(name, text, accent: false) = item({
    line(length: 100%, stroke: if accent { accent-rule } else { strong-rule })
    v(0.6 * u)
    label(fill: if accent { c.label } else { c.muted }, name)
    v(0.6 * u)
    tx(if pocket { "body" } else { "small" }, text)
  })
  let exhibit = if p.pic != none {
    item({
      exhibit-picture(p.pic, p.alt)
      if p.caption != "" { v(0.75 * u); tx("small", p.caption) }
      if p.source != "" { v(0.4 * u); tx("caption", p.source, fill: c.muted) }
    })
  }
  let parts = p.parts.enumerate().map(((i, (name, text))) => part(name, text, accent: i == 2))
  listing(p, lab: (p.label, p.client).filter(x => x != "").join(" · ", default: ""), gap: u, parts + if p.pic != none { (exhibit,) } else { () }, {
    if slide and p.pic != none {
      at(0, hang, fits(block(width: span(5), for x in parts { x; v(0.75 * u) })))
      at(6, hang, fits(block(width: span(5), exhibit)))
    } else {
      // the three parts side by side, as tall as the longest; the exhibit two lines under them
      at(0, hang, fits(block(width: span(12), {
        grid(columns: (4 * (colw + gut), 4 * (colw + gut), span(4)), ..parts.enumerate().map(((i, x)) => pad(right: if i < 2 { gut } else { 0mm }, x)))
        if p.pic != none { v(2 * u); exhibit }
      })))
    }
  })
}

#let profiles(p) = {
  let n = p.people.len()
  let photos = p.people.first().photo != none
  let who(x) = {
    tx(if slide { "body" } else { "lead" }, x.name, serif: true)
    v(0.5 * u)
    tx(if slide { "small" } else { "caption" }, x.role, fill: if slide { c.fg } else { c.muted })
  }
  let bio(x, role) = if x.bio != "" { tx(role, x.bio) }
  // on a phone: the portrait beside the name, the words under them in the page's width
  let phone = p.people.map(x => item({
    if photos { grid(columns: (colw + gut, 1fr), photo(x.photo, x.alt, colw, colw * 5 / 4), who(x)) } else { who(x) }
    if x.bio != "" { v(0.75 * u); bio(x, "body") }
  }))
  listing(p, gap: 2 * u, phone, {
    if photos and slide {
      // portraits on a slide: two people a row, the words beside each portrait; a second row for three or four, the
      // portraits then square so both rows fit the field
      let rows = calc.ceil(n / 2)
      let pw = span(2)
      let ph = if rows == 1 { pw * 5 / 4 } else { pw }
      for (i, x) in p.people.enumerate() {
        let y = hang + calc.floor(i / 2) * field / rows
        at(calc.rem(i, 2) * 6, y, photo(x.photo, x.alt, pw, ph))
        at(calc.rem(i, 2) * 6 + 2, y, fits(room: field / rows, block(width: span(4) - gut, { who(x); v(0.6 * u); bio(x, "small") })))
      }
    } else if photos {
      // portraits on paper: two people take half the page each, three or four a quarter
      let k = if n <= 2 { 6 } else { 3 }
      let pw = span(3)
      for (i, x) in p.people.enumerate() {
        at(i * k, hang, photo(x.photo, x.alt, pw, pw * 5 / 4))
        at(i * k, hang + pw * 5 / 4 + u, fits(room: field - pw * 5 / 4 - u, block(width: span(if n <= 2 { 5 } else { k }) - gut, { who(x); v(0.75 * u); bio(x, "small") })))
      }
    } else if slide {
      // no portraits on a slide: one row of up to four, two rows of three for five or six
      let per = if n <= 4 { n } else { 3 }
      let k = calc.floor(12 / per)
      let rows = calc.ceil(n / per)
      for (i, x) in p.people.enumerate() {
        at(calc.rem(i, per) * k, hang + calc.floor(i / per) * field / rows, fits(room: field / rows, block(width: span(k) - gut, { who(x); v(0.6 * u); bio(x, "small") })))
      }
    } else {
      // no portraits on paper: a roster, one row a person, the name in the first columns and the words beside it
      let roster(role) = (true, block(width: span(12), p.people.map(x => item({
        line(length: 100%, stroke: hair)
        v(0.75 * u)
        grid(columns: (4 * (colw + gut), 1fr), pad(right: gut, who(x)), bio(x, role))
        v(0.75 * u)
      })).join()))
      at(0, hang, first-fit((roster("body"), roster("small")), field))
    }
  })
}

#let actions(p) = listing(p, p.items.map(x => item({
    line(length: 100%, stroke: hair)
    v(0.75 * u)
    tx("body", x.action)
    v(0.5 * u)
    tx("small", x.owner + " · " + x.date, fill: c.muted)
    v(0.75 * u)
  })), {
  // a table on the grid: what is done in the first seven columns, by whom in the next three, by when in the last two
  let r = "small"
  let cell(body, right: gut) = pad(right: right, top: 0.6 * u, bottom: 0.6 * u, body)
  at(0, hang, fits(block(width: span(12), grid(
    columns: (7 * (colw + gut), 3 * (colw + gut), span(2)), align: (x, y) => if x == 2 { right } else { left },
    pad(bottom: 0.5 * u, label(fill: c.muted, T.action)), pad(bottom: 0.5 * u, label(fill: c.muted, T.owner)), pad(bottom: 0.5 * u, label(fill: c.muted, T.due)),
    ..p.items.enumerate().map(((i, x)) => (
      grid.hline(stroke: if i == 0 { strong-rule } else { hair }),
      cell(tx(r, x.action)), cell(tx(r, x.owner)), cell(right: 0mm, ty(r, x.date)),
    )).flatten(),
    grid.hline(stroke: hair),
  ))))
})

#let back(p) = design(folio: not slide, name: false, {
  let closing = hd("heading", p.closing, width: span(if paper { 6 } else if pocket { 4 } else { 8 }))
  let contact = block(width: span(if pocket { 4 } else { 6 }), {
    if p.logo != none { logo(p.logo); v(2 * u) }
    for (i, l) in p.contact.enumerate() { if i > 0 { v(pitch("small") - cap("small")) }; tx("small", l, weight: if i == 0 { strong } else { auto }) }
    if p.legal != "" and not slide { v(1.5 * u); tx("caption", p.legal, fill: c.muted) }
  })
  let foot = m-bot + if slide { 0mm } else { 2 * u }
  // a phone's closing words start at the top margin when a long address leaves them no room under the hang line
  context at(0, if slide or pocket and hang + measure(block(width: span(4), closing)).height + 2 * u + measure(contact).height > H - foot { m-top } else { hang }, closing)
  place(bottom + left, dx: col(0), dy: -foot, contact)
})

// a slide's point: its text on the left, its exhibit on the right; without an exhibit the text takes eight columns
#let text-page(p) = design(lab: p.label, title: p.title, {
  at(0, hang, fits(block(width: span(if p.pic != none { 6 } else { 8 }) - gut, ty("body", runs(p.text)))))
  if p.pic != none { at(7, hang, fits(block(width: span(5), { exhibit-picture(p.pic, p.alt); if p.caption != "" { v(0.75 * u); tx("small", p.caption, fill: c.muted) } }))) }
})

// ---------------------------------------------------------------- flow pages

// a table's columns, on its own page or in running text: the text columns share the room the figures leave. A column of
// figures is as wide as its widest figure, or as the longest word of its name: the name wraps over it. `lead`: in a
// table of figures alone, the first column takes what is left, so the table still fills its measure.
// Equal shares are the rule. A text column whose longest word would leave its share takes that word's width, and the
// others share what remains. `parts`: where a cell's words may break besides its spaces (running text breaks after a
// hyphen or a slash). A table too wide even so is refused by the validator (core/balance.py, table_need)
#let table-columns(cols, rows, numeric, role, width, gutter, lead: false, parts: none) = {
  let wide(i) = calc.max(..rows.map(r => measure(ty(role, tabular: true, r.at(i, default: ""))).width),
                         ..upper(cols.at(i)).split(" ").map(x => measure(ty("caption", caps: true, x)).width)) + 0.05pt
  let n = cols.len()
  let figures(i) = numeric.at(i) and not (lead and i == 0 and numeric.all(x => x))
  let cut(s) = s.split(" ").map(x => if parts == none { (x,) } else { x.matches(parts).map(m => m.text) }).flatten()
  let longest(i) = calc.max(0pt, ..rows.map(r => cut(r.at(i, default: ""))).flatten().map(x => measure(ty(role, x)).width),
                            ..upper(cols.at(i)).split(" ").map(x => measure(ty("caption", caps: true, x)).width)) + 0.6pt
  let out = range(n).map(i => if figures(i) { wide(i) } else { none })
  let room = width - (n - 1) * gutter - out.filter(x => x != none).sum(default: 0pt)
  let need = range(n).map(i => if out.at(i) == none { longest(i) } else { 0pt })
  if need.sum(default: 0pt) <= room {
    for _ in range(n) {   // each column held leaves the others less to share, so another may need holding in turn
      let free = range(n).filter(i => out.at(i) == none)
      let over = free.filter(i => need.at(i) > room / free.len())
      if over.len() == 0 { break }
      for i in over { out.at(i) = need.at(i); room -= need.at(i) }
    }
  }
  out.map(x => if x == none { 1fr } else { x })
}
// a table's rows, and its source under them. The last row and the source are one block, laid on the same columns, so the
// source never opens a page alone; from six rows on the last three go with it, so a page never opens for one row. `cell`: how a value is set, from its column and its words; `form`: the grid's own settings
#let with-source(rows, source, n, cell, form) = {
  let line-of(r) = (..r.enumerate().map(((i, x)) => cell(i, x)), grid.hline(stroke: hair))
  let keep = if rows.len() >= 6 { 3 } else { 1 }
  if source == "" { rows.map(line-of).flatten() } else {
    (..rows.slice(0, -keep).map(line-of).flatten(),
      grid.cell(colspan: n, align: left, inset: 0pt, item({ grid(..form, ..rows.slice(-keep).map(line-of).flatten()); v(u); tx("caption", source, fill: c.muted) })))
  }
}
// after a hyphen between letters, a dash or a slash: where the layout engine breaks a word of running text
#let word-parts = regex("[^-–—/]*(?:[-–—/]+|$)")

// a record: one row of a wide table under its rule, its name at the left or over its values, each value under its
// column's name. No page cuts it, and the last one keeps the table's source with it. `form`: core/balance.py, record_form
#let record(head, row, form, source: none, opens: false) = {   // `opens`: the first entry, under a title or an introduction
  let (first, each, across) = form
  let role = if slide { "small" } else { "body" }
  let name = ty(role, weight: strong, layout(size => setlines(row.at(0), size.width, optical: false, say: false)))
  let line-of(cells) = grid(columns: (span(each),) * across, column-gutter: gut,
    ..cells.map(((h, x)) => { tx("small", h, fill: c.muted); v(if slide { 0.35 * u } else { 0.45 * u }); tx(role, x) }))
  let lines = head.slice(1).zip(row.slice(1)).chunks(across).map(line-of); let step = v(if slide { 0.95 * u } else { 1.1 * u })
  let top = { line(length: 100%, stroke: strong-rule); v(if slide { 0.55 * u } else { 0.7 * u }) }
  let foot = if source != none { v(if slide { 1.2 * u } else { 1.6 * u }); source } else { v(if slide { 0.9 * u } else { 1.3 * u }) }
  let whole = item({
    top
    if first == 0 { name; v(0.8 * u); lines.join(step) } else { grid(columns: (span(first), 1fr), column-gutter: gut, pad(right: -0.5 * gut, name), lines.join(step)) }
    foot
  })
  // an entry longer than a phone's page breaks between its values, never inside one
  if not pocket { whole } else { context if measure(block(width: span(S.cols), whole)).height <= (if opens { field } else { H - m-top - m-bot }) { whole } else {
    item({ top; name; v(0.8 * u); lines.first() })
    let last = lines.slice(-2).join(step)   // two lines of values at least on the page that ends the entry, when a page holds them
    let pair = lines.len() > 2 and measure(block(width: span(S.cols), { last; foot })).height <= H - m-top - m-bot
    for l in lines.slice(1, lines.len() - if pair { 2 } else { 1 }) { step; item(l) }
    step
    item({ if pair { last } else { lines.last() }; foot })
  } }
}
#let records(head, rows, form, source: none) = for (i, r) in rows.enumerate() { record(head, r, form, opens: i == 0, source: if i == rows.len() - 1 { source }) }

// Running text: Typst sets it, on a flowing page whose column starts on a column line. Every gap between two blocks
// is a number of reading lines, so the baselines keep one pitch down the page
#let flow-x0 = if paper { 3 } else { 0 }
#let flow-n = if paper { 8 } else { 4 }
#let body-of(blocks, prose: false) = {
  let line-h = pitch("body")
  let cap-b = cap("body")
  // prose: the document reads as prose (T10). Its paragraphs and lists take the reading voice; an editorial's
  // paragraphs run on, each after the first opening on an indent of one em
  let read = prose and reading != none
  let cap-p = if read { reading.cap * S.sizes.serif * 1pt } else { cap-b }
  let say(body) = if read { ty("serif", body, voice: reading, lh: line-h / (S.sizes.serif * 1pt)) } else { ty("body", body) }
  let runs-on = read and D.at("indent", default: false)
  set par(justify: false, linebreaks: "optimized")
  set text(costs: (widow: 100%, orphan: 100%))
  let prev = "head"
  for b in blocks {
    if b.t == "p" {
      let on = runs-on and prev == "p"
      if prev != "head" { v(if prev == "h" or on { line-h - cap-p } else { 2 * line-h - cap-p }, weak: true) }
      let it = say(par({ if on { h(1em) }; runs(b.runs) }))
      // a short paragraph that calls a footnote stays whole: the note must stand on its call's page, and would
      // otherwise pull the paragraph's last line overleaf alone
      if pocket and b.runs.any(r => "note" in r) {
        layout(size => if measure(block(width: size.width, it)).height <= 5 * line-h { block(breakable: false, it) } else { it })
      } else { it }
    } else if b.t == "h" {
      if prev != "head" { v(3 * line-h - cap("lead", serif: true), weak: true) }
      block(sticky: true, hd("lead", level: 2, b.text, width: span(flow-n)))   // under the page's head (level 1): PDF/UA refuses a skipped level
    } else if b.t == "list" {
      if prev != "head" { v(if prev == "h" { line-h - cap-p } else { 2 * line-h - cap-p }, weak: true) }
      for (i, it) in b.items.enumerate() {
        if i > 0 { v(line-h - cap-p) }
        item(grid(columns: (1.5em, 1fr), say(if b.ordered { text(number-width: "tabular", str(i + 1) + ".") } else { "–" }), say(runs(it))))
      }
    } else if b.t == "table" {
      if prev != "head" { v(2 * line-h - cap("caption"), weak: true) }
      let n = b.head.len()
      // a table runs over as many pages as it takes: it breaks between rows, and its head stands again on each page
      context {
        let form = (columns: table-columns(b.head, b.rows, b.numeric, "body", span(flow-n), 2 * gut, lead: true, parts: word-parts), column-gutter: 2 * gut, align: (x, y) => if b.numeric.at(x) { right } else { left }, inset: (x: 0pt, y: (line-h - cap-b) / 2))
        grid(..form,
        grid.header(..b.head.map(x => wlabel(fill: c.muted, x)), grid.hline(stroke: strong-rule)),
        ..with-source(b.rows, b.source, b.head.len(), (i, x) => block(breakable: false, ty("body", tabular: b.numeric.at(i), x)), form)) }
    } else if b.t == "records" {
      if prev != "head" { v(2 * line-h - cap-b, weak: true) }
      block(width: span(flow-n), records(b.head, b.rows, b.form, source: if b.source != "" { tx("caption", b.source, fill: c.muted) }))
      if b.source == "" { v(-0.8 * u) }
    } else if b.t == "terms" {
      // a glossary: a row a term, its meaning beside it on paper and under it on a phone
      if prev != "head" { v(2 * line-h - cap-b, weak: true) }
      for x in b.items {
        item({
          line(length: 100%, stroke: hair)
          v(0.6 * u)
          if paper { grid(columns: (3 * (colw + gut), 1fr), pad(right: gut, tx("body", x.term, weight: strong)), tx("body", x.definition)) }
          else { tx("body", x.term, weight: strong); v(0.5 * u); tx("body", x.definition) }
          v(0.6 * u)
        })
      }
    } else if b.t == "figure" {
      // a figure stands where it is written when the page has room for it. When it has not, it goes to the top of
      // the next page and the text after it comes up to fill this one: the figure asks where it stands on the page
      // and measures itself
      let fig = item({
        show-pic(b)
        v(0.75 * u)
        ty("small", filled(b.caption))
        if b.source != "" { v(pitch("caption") - cap("caption")); ty("caption", fill: c.muted, filled(b.source)) }
      })
      // where the text before it ends: a mark of no height, which stays where it is whichever way the figure goes
      // (asking the figure itself would hold two answers: once it has moved overleaf, it has room)
      block(height: 0pt, [#metadata(none) <before-figure>])
      context {
        let room = H - m-bot - query(selector(<before-figure>).before(here())).last().location().position().y
        if prev != "head" and measure(block(width: span(flow-n), fig)).height + 2 * line-h > room { place(top, float: true, clearance: 2 * line-h, fig) }
        else { if prev != "head" { v(2 * line-h, weak: true) }; fig; v(line-h, weak: true) }
      }
    }
    prev = b.t
  }
}
#let flow(p) = {
  let headed = p.blocks.at(0).t == "h"
  flowing(title: if headed { p.blocks.at(0).text } else { "" }, x0: flow-x0, n: flow-n, body-of(if headed { p.blocks.slice(1) } else { p.blocks }, prose: D.at("reading", default: false)))
}
#let appendix(p) = flowing(lab: p.label, title: p.title, x0: flow-x0, n: flow-n, body-of(p.blocks))

// ---------------------------------------------------------------- the report's design pages

// who the document is for: its title, then a row a fact, the name of the fact in the first columns. On paper the head
// holds the document's title (up to fourteen words) and the rows hang under it. A phone's head holds two lines, so
// there the page composes itself: the rows start under the title wherever it ends
#let title-rows(p) = for (name, value) in p.rows {
  line(length: 100%, stroke: hair)
  v(0.75 * u)
  grid(columns: (if paper { 3 * (colw + gut) } else { 2 * (colw + gut) }, 1fr), label(fill: c.muted, name), tx("body", value))
  v(0.75 * u)
}
#let title-page(p) = if paper { design(lab: p.label, title: p.title, at(0, hang, fits(block(width: span(8), title-rows(p))))) } else { design({
  let n = 4
  let page-of(role) = (true, block(width: span(n), {
    if p.label != "" { label(p.label) } else { v(cap("caption")) }
    v(u / 2 + pitch("caption") - cap("caption"))
    hd(role, p.title, width: span(n))
    v(2 * u)
    title-rows(p)
  }))
  at(0, m-top, first-fit((page-of("heading"), page-of("lead")), H - m-top - m-bot))
}) }

// a section opens: its number and its name on a graphite page, under a photograph when it has one (across the top of
// a page, down the right of a slide). The name steps down a size before it leaves the page
#let divider(p) = page(width: W, height: H, margin: 0mm, fill: dark.fill, background: band(on: p.photo == none, dark: B.can.graphite_pages), {
  here-i-am
  [#metadata("") <head>]
  [#metadata(p.numeral) <section>]
  let pic = p.photo != none
  let num = if pocket { "display-s" } else { "display" }
  let n = if pic and slide { 6 } else if paper { 8 } else if pocket { 4 } else { 9 }
  let y0 = if pic and not slide { p.photo.h * 1mm + 2 * u } else if pic { m-top } else { hang }
  if pic and slide { place(top + right, photo(p.photo, p.alt, p.photo.w * 1mm, H)) }
  else if pic { place(top + left, photo(p.photo, p.alt, W, p.photo.h * 1mm)) }
  at(0, y0, ty(num, serif: true, fill: dark.numeral, optical(p.numeral)))
  let name(role, lead-role) = (holds(role, p.title, span(n)), block(width: span(n), {
    hd(role, p.title, fill: dark.ink, width: span(n))
    if p.lead != "" { v(1.5 * u); if accent-line { tx(lead-role, p.lead, voice: F.heading, italic: true, fill: dark.numeral) } else { tx(lead-role, p.lead, fill: dark.muted) } }
  }))
  let big = if pocket { "heading" } else { "numeral" }
  let small = if slide { "body" } else { "lead" }
  context at(0, y0 + cap(num, serif: true) + 2 * u, first-fit((name(big, small), name("heading", small), name("lead", if slide { "small" } else { "body" })),
    H - y0 - cap(num, serif: true) - 2 * u - m-bot))
  footer(fill: dark.muted, ink: dark.ink, folio: not (pic and slide))
})

// ---------------------------------------------------------------- the pages that open or carry a document

// the contents: a row a section, its number, its name, the page it starts on. Each page number is asked of the section
// itself, in the same compile. The sections' leads go when the rows would pass the page with them
#let contents(p) = {
  let row(s, lead, role: if slide { "body" } else { "lead" }) = item(context {
    line(length: 100%, stroke: hair)
    v(0.75 * u)
    grid(columns: (colw + gut, 1fr, measure(ty("small", tabular: true, str(counter(page).final().first()))).width), align: (left, left, right),   // every title breaks at one measure, whatever its page number
      ty("small", fill: c.numeral, tabular: true, s.n),
      pad(right: gut, { tx(role, s.title, serif: true); if lead and s.lead != "" { v(0.5 * u); tx("small", s.lead, fill: c.muted) } }),
      ty("small", tabular: true, context {
        let found = query(<section>).filter(m => m.value == s.n)
        if found.len() > 0 { str(counter(page).at(found.first().location()).first()) }
      }))
    v(0.75 * u)
  })
  let rows(lead) = p.sections.map(s => row(s, lead))
  let n = if paper { 8 } else { 10 }
  let whole(lead) = block(width: span(n), rows(lead).join())
  context if paper and measure(whole(false)).height > field { flowing(lab: p.label, title: p.title, paged(p.sections.map(s => block(width: span(n), row(s, false))), width: span(n), tail: 5)) }   // a long book's contents run over as many pages as they take
  else if slide {   // from six sections a slide's list stands in two columns, read down the first and then the second (core/balance.py, contents_over)
    let two(role) = { let half = calc.ceil(p.sections.len() / 2); grid(columns: (span(6),) * 2, column-gutter: gut, ..(p.sections.slice(0, half), p.sections.slice(half)).map(ss => ss.map(s => row(s, false, role: role)).join())) }
    listing(p, rows(true), at(0, hang, first-fit(((p.sections.len() < 6, whole(false)), (true, block(width: span(S.cols), two("body"))), (true, block(width: span(S.cols), two("small")))), field)))
  } else { listing(p, rows(true), tail: 4, at(0, hang, first-fit(((true, whole(true)), (true, whole(false))), field))) }
}

// a page that opens a document under a masthead of its own, the text running on under it. The masthead takes the
// page's width from its first column; `before` and the text stand in the text column
#let opening(top, blocks, before: none, after: none, prose: false) = page(
  width: W, height: H, fill: c.bg, foreground: footer(), background: band(),
  margin: (top: m-top, bottom: m-bot, left: col(flow-x0), right: W - col(flow-x0) - span(flow-n)), {
    here-i-am
    [#metadata("") <head>]
    if flow-x0 == 0 { top } else { move(dx: col(0) - col(flow-x0), block(width: span(S.cols), top)) }   // (a phone's text column is its page: the masthead flows in it, over the page if it must)
    before
    if blocks.len() > 0 { v(2 * pitch("body")); body-of(blocks, prose: prose) }
    after
  })

// a brief, a memo, a handout: a rule, what the document is, its title, who it is for and from, and its opening words.
// A letter: the sender at the top, then the date, the recipient and the subject over the text, the signature under it
#let first(p) = if p.variant == "letter" {
  opening({
    line(length: span(if pocket { 1 } else { 2 }), stroke: accent-rule)
    v(u)
    grid(columns: (1fr, auto), if p.logo != none { logo(p.logo) },
      align(right, for (i, l) in p.sender.enumerate() { if i > 0 { v(pitch("caption") - cap("caption")) }; ty("caption", fill: c.muted, weight: if i == 0 { strong } else { auto }, l) }))
    v(3 * u)
  }, p.blocks, before: {
    ty("small", fill: c.muted, p.date)
    v(1.5 * u)
    for (i, l) in p.to.enumerate() { if i > 0 { v(pitch("body") - cap("body")) }; tx("body", l, weight: if i == 0 { strong } else { auto }) }
    if p.subject != "" { v(3 * u); hd("lead", p.subject, width: span(flow-n)) }
  }, after: {
    v(3 * pitch("body"))
    block(breakable: false, { tx("body", p.name, weight: strong); if p.role != "" { v(pitch("small") - cap("small")); tx("small", p.role, fill: c.muted) } })
  }, prose: true)   // a letter reads as prose in any document that holds it
} else {
  opening({
    let n = if paper { 8 } else { 4 }
    let band = { line(length: span(if pocket { 1 } else { 2 }), stroke: accent-rule); v(u); label(p.label) }
    // the logo signs the page at the top right, beside the rule and the label; the title starts under the taller of the two
    if p.logo != none { grid(columns: (1fr, auto), band, logo(p.logo)) } else { band }
    v(u / 2 + pitch("caption") - cap("caption"))
    hd("heading", p.title, width: span(n), point: point)
    v(1.5 * u)
    if p.variant == "memo" or pocket {
      // a row a fact
      block(width: span(n), for (name, value) in p.facts {
        line(length: 100%, stroke: hair)
        v(0.6 * u)
        grid(columns: (2 * (colw + gut), 1fr), label(fill: c.muted, name), tx("small", value))
        v(0.6 * u)
      })
    } else {
      // the facts side by side, three columns each
      grid(columns: (3 * (colw + gut),) * p.facts.len(), ..p.facts.map(((name, value)) => pad(right: gut, { label(fill: c.muted, name); v(0.6 * u); tx("small", value) })))
    }
    if p.lead != "" { v(1.5 * u); block(width: span(n), tx("lead", p.lead)) }
    v(u)
  }, p.blocks)
}

// a feature opens on its title, its lead and a photograph, the text running on under them; on a slide, the photograph
// takes the right of the page as a cover's does
#let feature(p) = if slide {
  design(folio: false, name: false, banded: false, context {
    let x = col(7) - gut
    place(top + left, dx: x, photo(p.photo, p.alt, W - x, H))
    let try(role, sub) = (holds(role, p.title, span(6)), block(width: span(6), {
      line(length: span(2), stroke: accent-rule)
      v(u)
      if p.client != "" { wlabel(p.client); v(u) }
      hd(role, p.title, width: span(6))
      v(1.25 * u)
      tx(sub, p.lead)
    }))
    at(0, m-top, first-fit((try("display-s", "small"), try("heading", "small"), try("lead", "small")), H - m-top - m-bot))   // the lead at a slide's small size: six columns hold forty characters of it a line
  })
} else {
  opening(context {
    let n = if paper { 10 } else { 4 }
    let try(role) = (holds(role, p.title, span(n)), block(width: span(S.cols), {
      line(length: span(if pocket { 1 } else { 2 }), stroke: accent-rule)
      v(u)
      if p.client != "" { wlabel(p.client); v(u) }
      hd(role, p.title, width: span(n))
      v(1.25 * u)
      block(width: span(if paper { 8 } else { 4 }), tx("lead", p.lead))
      v(2 * u)
      photo(p.photo, p.alt, p.photo.w * 1mm, p.photo.h * 1mm)
    }))
    first-fit((try("display"), try(if pocket { "heading" } else { "numeral" }), try("heading")), if pocket { 10 * H } else { H - m-top - m-bot - 6 * pitch("body") })   // a phone's masthead may run over its page: the text follows wherever it ends
  }, p.blocks, prose: true)   // an editorial's opener reads as prose in any document that holds it
}

// ---------------------------------------------------------------- exhibits

// an exhibit with a page to itself: one drawing or photograph, or a pair (side by side on a slide, one over the other
// on a page). Each was drawn or framed for the room it has here
#let figure-page(p) = {
  let src = if p.source != "" { v(0.75 * u); tx("caption", T.source + ": " + p.source, fill: c.muted) }
  // a pair on a phone: one drawing a page when both do not fit one
  if pocket and p.variant == "pair" {
    flowing(lab: p.label, title: p.title, paged(gap: 1.5 * u, p.figures.enumerate().map(((i, f)) => item({
      show-pic(f, hung: true)
      if f.caption != "" { v(0.75 * u); tx("small", f.caption) }
      if i == p.figures.len() - 1 { src }
    }))))
  } else { design(lab: p.label, title: p.title, {
  if p.variant == "pair" and slide {
    at(0, hang, fits(block(width: span(12), {
      grid(columns: (6 * (colw + gut), span(6)), ..p.figures.map(f => { show-pic(f); v(0.75 * u); block(width: span(6) - gut, tx("small", f.caption)) }))
      src
    })))
  } else {
    at(0, hang, fits(block(width: span(S.cols), {
      for (i, f) in p.figures.enumerate() { if i > 0 { v(1.5 * u) }; show-pic(f, hung: i == 0); if f.caption != "" { v(0.75 * u); tx("small", f.caption) } }
      src
    })))
  }
  }) }
}

// a photograph with a page to itself, in the frame made for it; its caption under it (beside it on a slide). A wide
// photograph fills a slide and carries no words
#let photo-caption(s) = if caption-caps { wlabel(s, fill: c.muted) } else { tx("small", s) }
#let image-page(p) = design(folio: not slide, name: false, banded: not slide, {
  if slide and p.wide { place(top + left, photo(p.photo, p.alt, W, H)) }
  else if slide {
    place(top + right, photo(p.photo, p.alt, p.photo.w * 1mm, H))
    if p.caption != "" { place(bottom + left, dx: col(0), dy: -m-bot, block(width: span(5), photo-caption(p.caption))) }
  } else {
    at(0, m-top, photo(p.photo, p.alt, p.photo.w * 1mm, p.photo.h * 1mm))
    if p.caption != "" { at(0, m-top + p.photo.h * 1mm + u, block(width: span(if paper { 8 } else { 4 }), photo-caption(p.caption))) }
  }
})

// a matrix: drawn for its page, its vertical axis named over it, the key of the items it could not name in place and
// its note under it (beside it on a slide)
#let matrix(p) = {
  let entry((k, name, hl)) = item({ grid(columns: (1.5em, 1fr), ty("small", tabular: true, weight: strong, fill: if hl { c.numeral } else { c.fg }, k), tx("small", name)); v(0.4 * u) })
  let key = if p.key.len() > 0 { if paper { grid(columns: (4 * (colw + gut), span(4)), ..p.key.map(x => pad(right: gut, entry(x)))) } else { p.key.map(entry).join() } }
  let note = if p.note != "" { tx("small", p.note, fill: c.muted) }
  if pocket {
    flowing(lab: p.label, title: p.title, {
      label(fill: c.muted, p.ylabel)
      v(4mm)
      picture(p.pic, p.alt)
      if p.key.len() > 0 { v(u); key }
      if p.note != "" { v(u); note }
    })
  } else { design(lab: p.label, title: p.title, {
  if slide {
    at(0, hang, fits(picture(p.pic, p.alt)))
    at(9, hang, fits(block(width: span(3), { key; if p.note != "" and p.key.len() > 0 { v(u) }; note })))
  } else {
    let n = if paper { 8 } else { 4 }
    at(0, hang, fits(block(width: span(S.cols), {
      label(fill: c.muted, p.ylabel)
      v(4mm)
      picture(p.pic, p.alt)
      if p.key.len() > 0 { v(u); block(width: span(n), key) }
      if p.note != "" { v(u); block(width: span(n), note) }
    })))
  }
  }) }
}

// a table: a text column takes the room the figures leave, a column of figures takes its own width and aligns right.
// It runs over as many pages as it has rows, its head on each. On a phone a table of many columns becomes cards
#let table-grid(cols, rows, numeric, role, source: "") = context {
  let form = (columns: table-columns(cols, rows, numeric, role, span(S.cols), gut), column-gutter: gut, align: (x, y) => if numeric.at(x) { right } else { left })
  grid(..form,
    grid.header(..cols.map(x => pad(bottom: 0.5 * u, wlabel(x, fill: c.muted))), grid.hline(stroke: strong-rule)),   // the head's first line on the hang line: no room over it
    ..with-source(rows, source, cols.len(), (i, x) => block(breakable: false, inset: (y: 0.6 * u), if numeric.at(i) { ty(role, tabular: true, x) } else { tx(role, x) }), form))
}
#let table-page(p) = {
  let role = if p.columns.len() >= 6 and not slide { "caption" } else { "small" }
  let said = if p.source != "" { T.source + ": " + p.source } else { "" }
  let src = if said != "" { tx("caption", said, fill: c.muted) }
  if p.at("records", default: false) {
    let all = records(p.columns, p.rows, p.form, source: src)
    if slide { design(lab: p.label, title: p.title, at(0, hang, fits(block(width: span(12), all)))) } else { flowing(lab: p.label, title: p.title, all) }
  } else if slide { design(lab: p.label, title: p.title, at(0, hang, fits(block(width: span(12), table-grid(p.columns, p.rows, p.numeric, role, source: said))))) }
  else if p.cards {
    flowing(lab: p.label, title: p.title, {
      for (k, r) in p.rows.enumerate() {
        item({
          line(length: 100%, stroke: strong-rule)
          v(0.6 * u)
          tx("body", r.at(0), weight: strong)
          v(0.6 * u)
          for (i, x) in r.enumerate() { if i > 0 { grid(columns: (2 * (colw + gut), 1fr), wlabel(p.columns.at(i), fill: c.muted), tx("small", x)); v(0.5 * u) } }
          v(0.6 * u)
          if k == p.rows.len() - 1 and src != none { v(u); src }
        })
      }
    })
  } else { flowing(lab: p.label, title: p.title, table-grid(p.columns, p.rows, p.numeric, role, source: said)) }
}

// entries: what each is filed under, its name, a few words on it. Down eight columns on paper and over as many pages
// as they take; side by side on a slide
#let entries(p) = {
  let entry(x) = item({
    line(length: 100%, stroke: hair)
    v(0.75 * u)
    if x.meta != "" { wlabel(x.meta, fill: c.muted); v(0.6 * u) }
    tx(if slide { "body" } else { "lead" }, x.title, serif: true)
    if x.text != "" { v(0.6 * u); tx(if pocket { "body" } else { "small" }, x.text) }
    v(0.75 * u)
  })
  let es = p.items.map(entry)
  if slide {
    design(lab: p.label, title: p.title, {
      let k = calc.floor(12 / calc.max(es.len(), 2))
      for (i, e) in es.enumerate() { at(i * k, hang, fits(block(width: span(k) - gut, e))) }
    })
  } else if pocket { flowing(lab: p.label, title: p.title, paged(es)) }
  else { flowing(lab: p.label, title: p.title, x0: 0, n: 8, es.join()) }
}

// an exercise: what is asked, how to go about it, and room to write: ruled lines down to the foot of a page, as many
// as asked on a phone, open room between two rules when no lines are asked for
#let exercise(p) = design(lab: p.label, title: p.title, context {
  let n = if paper { 8 } else { 4 }
  let ask = block(width: span(S.cols), {
    block(width: span(n), tx("lead", p.prompt))
    if p.instructions.len() > 0 {
      v(u)
      block(width: span(n), for (i, x) in p.instructions.enumerate() { if i > 0 { v(0.5 * u) }; grid(columns: (1.5em, 1fr), ty("body", tabular: true, str(i + 1) + "."), tx("body", x)) })
    }
    v(1.5 * u)
    label(fill: c.muted, T.answer)
  })
  at(0, hang, fits(ask))
  let y0 = hang + measure(ask).height + 0.5 * u
  let room = H - m-bot - y0
  if p.lines == 0 { at(0, y0, line(length: span(S.cols), stroke: hair)); at(0, y0 + (if paper { room } else { calc.min(room, 60mm) }), line(length: span(S.cols), stroke: hair)) }   // open room between two rules (no boxes)
  else { for i in range(if paper { calc.floor(room / 9mm) } else { calc.min(p.lines, calc.floor(room / 9mm)) }) { at(0, y0 + (i + 1) * 9mm, line(length: span(S.cols), stroke: hair)) } }
})

#let kinds = (cover: cover, statement: statement, summary: summary, numbers: numbers, steps: steps, timeline: timeline,
              options: options, investment: investment, case: case, profiles: profiles, actions: actions, back: back,
              text: text-page, flow: flow, appendix: appendix, title: title-page, divider: divider, contents: contents, first: first,
              feature: feature, figure: figure-page, image: image-page, matrix: matrix, table: table-page, list: entries, exercise: exercise)
