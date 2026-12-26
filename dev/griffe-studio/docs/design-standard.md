# Griffe Studio — Design standard

> The bar every Griffe document is held to, and how each part of it is checked.

---

## The bar

Design juries judge three things, in different words:

- **Red Dot** (Brands & Communication Design): *idea* (originality), *form* (design quality) and *impact* (comprehensibility and emotional significance).
- **D&AD** (crafts, including typography): *is it brilliantly crafted*, *does the craft elevate the idea*, *is it fit for purpose*.
- **The Most Beautiful Swiss Books**: *idea and concept*, *graphic design*, *typography*, *print quality* and *overall impression*.

The idea belongs to the author. Griffe owns the form, the craft and the fitness for purpose. Its bar follows from that: **a jury may disagree with the taste of a Griffe document, but must never find an error in its execution.** No clipped label, no stray size, no word alone on a line, no photograph off its ratio, no colour outside the palette, no text a screen reader cannot reach.

## Three instruments

Every criterion below names the instrument that checks it.

- **Gate.** The build checks it on every document and refuses to finish when it fails (`core/build.py`; what stops a build is listed in `docs/engine.md`).
- **Audit.** `core/audit.py` measures the finished PDF. Its errors fail the test suite; its warnings go to review.
- **Measure.** `core/measure.py` reads the finished PDF in points for what a jury judges by eye: hang lines, ink on the column lines, holes and short last lines in short blocks, how full a page is, how far running text ends above its foot. Its thresholds are pinned under *Measured criteria*; the test suite holds each document's count of misses to a baseline that only moves down.
- **Review.** A person, or a fresh agent that did not build the document, scores the rendered pages against the rubric at the end of this page.

The validator (`core/document.py`) comes first: it refuses a document whose content cannot be laid out well (too many words, a photograph off its ratio, a missing alt text) before anything is rendered.

## Criteria

IDs are stable: audit findings and review notes cite them.

### S — System

- **S1 · Grid.** 12 columns on A4, Letter and slides, 4 on Pocket. Every block starts on a column line, inset photographs take whole column spans, and rows snap to the grid. Display type (figures, numerals, titles, headings, closings, statements) stands its ink on the line, every line of it: each line's first letter's side bearing sits left of it. On Pocket, content starts on one line under a one-line or a two-line heading. *Templates; audit S1 (edges a few points off a margin).*
- **S2 · Type scale.** Six steps per format (caption, small, body, lead, heading, display), plus four declared display roles (numeral, statement, section number, small display). The stylesheet never improvises a size. *Audit T1.*
- **S3 · One accent.** The palette is paper, graphite, two muted greys and one accent in three tints: fills, text on paper, text on dark pages. On a table of levels it may stand in several cells of one row or one column when they hold the same level: one message, never two. *Audit C2; brand contract.*
- **S4 · Two weights.** The text voice is set in regular and medium, with italic where the face has one; the display voice in one weight. Nothing is emboldened or slanted by software. *Gate 1; audit T4.*

### P — Page

- **P1 · One idea per page.** Fixed pages hold one point, figure or table, with limits on items and words. *Validator.*
- **P2 · Fits its page.** A fixed page never runs over on A4, Letter or slides, and nothing spills from one page onto the next. *Gate 6; spill gate (text outside every page section).*
- **P3 · Clear hierarchy.** Label, then heading, then content, always in that order and at the same height from page to page (the hang line), running text included. A label is the author's: what the reader finds on the page, or when or for whom it holds, never what kind of page it is. A page without one says its section's name, and a page outside a section says nothing; the title stands at the same height either way. Griffe names only the next steps, an appendix, and the kind of a brief, letter, memo or handout. A page of running text carries no label, since its running head names the section. The hang line is one line per format, measured from the page's top edge (the top margin and the head: 84 mm on A4 and Letter, 43 mm on Pocket), and every page under a head stands its first ink on it, whatever that ink is: the first rule of a table or the options, the cap height of text, the top of a photograph, the first mark or label of a drawing. A page head holds a label and as many heading lines as its height allows (two on Pocket); a longer title is refused by the validator, so content never starts lower because its heading ran on. Section dividers hang their numeral on one line, the same on every divider; a divider's standfirst keeps to two lines in every format (a copy note when it runs longer). A band photograph on a page of its own, with no heading to hang from, centres at the optical centre (45% down the page). A second heading inside running text is a subhead (lead size, in the serif), never a second page title. *Templates (`core/scale.py` HANG, HEAD; `balance.hangs`, measured on the first layout); validator (`scale.head_lines`); audit P3; measured Q1.*
- **P4 · Deliberate white space.** No blank page and no page holding only a label. Space on a page is a decision, never a leftover: on slides, content hangs from one line under the heading, the same on every slide, so nothing steps from one slide to the next, and the space under short content is left open; on Pocket, a page that continues names what it continues. On paper and on Pocket a document breathes in and out: three key figures stack down the field at section or display size (the loud page), and a drawing with a figure page to itself is drawn for the page (labels at lead size, a flow stacked down the field, a larger ring, taller charts), while title, contents and sources pages stay quiet. A fixed page on paper uses a quarter of its field or more, and each template composes its content to get there before the author is asked: appendix parts that follow each other run on, under one head, their titles as subheads; a contents entry carries its section's standfirst, and a document of fewer than three sections takes no contents page or slide (validator); a case without an exhibit sets short parts at lead size; people without portraits read as a roster, one row each. What still holds too little comes back as a copy note that says how the content grows. *Templates; validator; gates 7 and 11; copy notes; measured Q5; review.*
- **P5 · A budget kept.** A brief fits two pages; recipes fix the order of pages. *Gate 14; validator.*

### T — Typography

- **T1 · Every printed size is on the scale.** This includes chart and diagram labels, which are drawn at 100% and never scaled. *Audit, error.*
- **T2 · Measure.** Full lines of running text hold 45 to 85 characters on A4 and Letter, 30 to 52 on Pocket and 30 to 80 on slides. Bringhurst's single-column range is 45 to 75. *Audit, error.*
- **T3 · Hyphenation.** No more than two hyphenated lines in a row; six letters at least, three on each side, and in running text eight at least, four on each side (no "meet-ing", no "dif-ference"). Display roles, labels, dates, proper nouns, table heads, first columns, diagrams and slides are never hyphenated. *Audit, error; stylesheet.*
- **T4 · Faces.** Only the cuts the brand names are embedded: a character none of them holds would be set in a fallback font, so the validator names every one with its line, and the build stops on any that reaches the page. Five signs are the exception: ✓ ✗ ● → ↔ are drawn by Griffe at the stroke of the brand's own face (`core/signs.py`) when that face lacks them. *Validator; audit, error.*
- **T5 · No stranded word.** The last line of a block never holds one word or half a hyphenated word, and a display line never ends on "of", "the" or a sentence-opening short word. *Gate 2; copy notes.*
- **T5b · Short texts break by rule.** One routine sets every heading and every short block (`setlines`, `templates/griffe.typ`), measured by the engine that sets them. A heading takes the fewest lines, as even as they can be. A short block takes the fewest lines, each full, the last a third of the measure or more; when full lines would leave a hole or a stub (Q3, Q4), the same number of even lines instead. Short words stay with the word after them and the last two words stay together, tied in the data. Display text steps down a size before it leaves its place or breaks a word. A text that cannot set clean in its column says so: the build prints a copy note, and the author rewords. So does a heading set under the heading size (a letter's subject, a title that stepped down) whose even lines still leave a hole: at that size it is read as a short block. Running text is the engine's own, with the last two words of every paragraph, list item and note tied. **Measure, fixtures** (the lines fixture sets a body of texts in every place a short text stands).
- **T6 · Orphans and widows.** At least two lines of running text at the foot and head of a page, never one: a paragraph of four lines and more can always split, so a page that continues ends within three lines of its foot (Q6). A figure or a pull quote that does not fit the room at a page's foot floats past the next paragraph, which comes up into the gap; so does one that would push a footnote off its call's page, since a note always prints on the page of its call. When no paragraph of the part can come up (the figure is followed by another figure or a new subhead), the gap is a copy note that names the room and the figure's height: the author adds a few lines above it or trims the text so the figure fits. An appendix block that runs on under the one before it is named in the foot line as the appendix continued, from its first page. A story never opens with a stub under its photograph. *Stylesheet; build (`balance.floats`, `balance.reported`, `balance.stuck`); review; measured Q6.*
- **T7 · Units hold together.** Dates, ranges ("March–September 2026", "2025–2026", held at the dash; "March to September 2026" and "January 2025 to September 2026" held around their "to"), figures with their units, numbers written as words with what they count ("twenty minutes", "two weeks' notice", also into a kept last pair) and the last two words of a line never break. *Stylesheet; gate 2.*
- **T8 · Typographic punctuation.** Curly quotes for the document's language, real dashes, real multiplication and minus signs. The quotes, the dashes and the ellipsis are set for the author; no other character is ever changed ("7(2)(c)" stays as typed). *Markdown typographer; review.*
- **T9 · Figures in columns.** Tabular numerals, right-aligned, with headers on the same edge as their values. Only a column of figures takes them: they also widen a hyphen, and "Year-end" comes apart. A table's source stays with its last row. *Stylesheet; fixtures.*
- **T10 · Two voices.** Reports, propositions, briefs, handouts and slides read as working documents: running text in the text face. The editorial and the letter read as prose: running text in the brand's reading face (Newsreader Text in the neutral brand) one step above body size (11 pt on A4 and Letter, 12 pt on Pocket), on the same line pitch, so the grid holds; a brand with no reading face sets them in its text face; the editorial opens its paragraphs on a one-em indent with no space between them, the letter keeps spaced block paragraphs. A letter page and an editorial opener keep this voice in any document that holds them. *Stylesheet; audit (T1, T2 read both voices).*

### I — Imagery

- **I1 · Five ratios.** Every photograph is shown at 3:2, 4:5, 1:1, 16:9 or 3:4: whole on paper, filling a full-height panel on slides. *Validator; audit.*
- **I2 · Toned.** Every photograph is toned from graphite to paper: no colour, no pure black, no pure white. *Build; audit.*
- **I3 · Resolution.** At least the brand's minimum (150 ppi) at the printed size. *Gate 9.*
- **I4 · No type on photographs.** *Gate 12.*

### D — Data graphics

- **D1 · From data.** Charts are drawn from the numbers in a YAML file, never pasted as pictures. Bars start at zero. *Charts module.*
- **D2 · One highlight.** At most one bar, point, step or matrix item carries the accent on a page: the one that matters. A line chart is graphite, with the accent on its last point. *Validator.*
- **D3 · Direct labels.** Labels and values sit on the marks. No legend, no gridlines, no 3D, no boxes. A line chart prints its first and last values beside their points, at one size, and no lone axis tick; a chart in a pair carries no title of its own (its caption names it) and its plot stands level with its partner's; a rule under a plot stands for zero, so a scale that starts above zero draws none. A matrix draws its two axes alone; each item is a dot on its row's and column's ticks with its label centred under it at the largest size the cells allow (two items in a cell side by side; beside the dot, centred on it, where the cells are short, as on a slide). Diagram stations stand on the column lines; flows and timelines end at their last station, with no arrow tip past it; a ring's arrowheads are closed, at the ring's weight, and so is the return arrow of a stacked loop. On a slide, a pair of charts shares the field's height, one baseline and one value size; on a portrait page the pair stacks, each drawing full width and drawn for the page, the two sharing the field. A ring is as large as its field allows, height and width, and the field wins over its centre label. Values print at one size per role: on paper at lead size, on a slide at 30 pt for a chart with the field to itself and 24 pt for a chart beside text or in a pair, whatever its number of bars (a pair of five bars or more sets its rows at reading size, so both fit the field). A drawing with a figure page to itself fits the field under that page's head (`scale.field`: from the hang line to the foot margin, less its source block when it has one) on every format the document builds in: diagrams step down a size to fit, and the validator draws every figure as the build will and refuses one that cannot fit, naming how many items would. *Charts and diagrams modules; validator.*
- **D4 · Never clipped, never crowded.** Every label is measured against its drawing, against the other labels, and against every arrowhead, dot and rule: a ring's top and bottom labels stand centred above and below their nodes, clear of the arrowheads. *Gate 13.*
- **D5 · Only what the material gives.** A chart shows the source's numbers and never completes a series. *Authoring rules; review.*

### M — Micro-typography and detail

- **M1 · Shared baselines.** Columns that sit side by side share their baselines, including next to a thicker accent rule. *Stylesheet; review.*
- **M2 · Proximity.** A label sits closer to its value than to anything else: name and role, date and recipient, label and figure. Captions, sources and attributions sit with what they describe, never at the page foot; a margin note shares its call's baseline, and a footnote hangs its text past its letter, as sources and steps do. Key figures side by side on paper and slides set their sources on one baseline, the row as tall as its longest label; on a phone each source hangs under its own label. A key figure's label beside its figure stands its cap height on the figure's; under its figure, its cap height stands one reading line below the figure's baseline (measured on the first layout, `balance.figure_labels`). *Stylesheet; review.*
- **M3 · Nothing off the page, nothing on top of something else.** *Gates 8 and 10.*
- **M4 · Rules, not boxes.** Structure comes from rules, dots and white space. No outlined boxes, no shadows, no tints. *Audit G1 and G2.* One exception, the charcoal of a risk map (`terrain`): its four areas are the subject, so each is one seamless shape of the brand's own ink on its own ground (none, 14 %, 28 % and all of it), darker as it is more urgent, and named once inside, or in the list beside the map. A name stands in its cell where the cell holds it, on a slide too; elsewhere the cell prints its score, which leads to the list. Every cell of a map or a matrix is the same size, in every format, whatever it holds. It is not a style: a flow, a table, a page or a ready-made drawing never takes it.

### A — Access and production

- **A1 · Tagged PDF/UA-1.** The PDF is tagged and carries its language and title, and viewers display the title. *Audit.*
- **A2 · Alternative text.** Every photograph, chart and diagram has alt text that says what it shows. *Validator; audit.*
- **A3 · Fonts.** Every font is embedded and maps to Unicode; there are no Type 3 fonts. *Gate 1; audit.*
- **A4 · Weight.** Photographs are downsampled to 300 ppi at their printed size; a page stays under about 1 MB. *Build; audit warning.*
- **C1 · Contrast.** WCAG 2.2 AA on every run of text: 4.5:1 below 18 pt, 3:1 at 18 pt and above. *Audit, error.*
- **C2 · Palette.** Every colour printed is a brand colour. *Audit, error.* The two charcoals of a risk map are allowed on the page of that map alone (M4); text on them is read against the tone it stands on (C1), and the brand contract holds the brand's ink to 4.5:1 on both.

### F — Fitness across formats

- **F1 · Every format equally finished.** The Pocket edition is designed, not shrunk: its pages keep their parts together (fees with their terms, a case with its result, a short table whole) and name what they continue by its heading (in running text, the open subhead); no page holds a heading alone (a gate); no word is hyphenated across a page turn; a numeral shares the baseline of the line it numbers; a numbered row hangs its numeral at the margin, never a column in; a four-column table of short figures stays a table; figure pages draw for the phone (labels at lead size, flows, loops and trees spread down the field, charts sized to it, a drawing taller than the page one size step down); a list never leaves one item alone on its continuation page (3 + 1 becomes 2 + 2), and a short list (three items, about six lines) moves whole with its subhead; options excepted, which fill the first page so the recommended one stays under its heading; no writing lines on a phone page. Slides are composed for the room: nothing the audience reads below 20 pt, figures at full scale, rules a full point, no print matter on a projected slide. *Scale (slides); validator limits; review.*
- **F2 · Same content, every format.** A document builds in every format its front matter names, with no edit. *Build.*

## Measured criteria

What a jury sees by eye but a printed file answers in points (`core/measure.py`). The thresholds are fixed here so every reviewer, and the tests, read them the same way.

| ID | Criterion | Threshold |
|---|---|---|
| Q1 | The first ink under a fixed page's head (a rule, a photograph, a cap height) stands on the hang line | ±0.75 pt |
| Q2 | Every line of display type (heading size and up) stands its ink on a column line | ±0.75 pt |
| Q3 | No line before the last of a short block fills under seven tenths of the block's longest line, unless it ends a sentence. The name of a table's row, up to three words, is free of Q3 and Q4, having one place to break, or two; so is the name of an entry of records, always set as even as it can be | 70 % |
| Q4 | The last line of a short block fills a third of its longest line or more, unless it is a sentence of its own | 33 % |
| Q5 | A fixed page on paper uses a quarter of its field or more; a page of running text carries more than three lines, or none (a page holding only the end of the text before it is shown the same way) | 25 % |
| Q6 | A page of running text that continues overleaf ends its last ink, figures and captions included, within three lines of its foot (its footnotes excepted, and an entry of records or a table's last rows, which are never cut). Four when the page ends on a paragraph's last line, the gap under it counted; six when the next page opens on a heading, which takes its space and its first lines with it | 3 lines |
| Q7 | Running text never leaves a page on a heading | none |
| Q8 | A paragraph that runs over two pages leaves two lines or more on each | 2 lines |

The ids take Q, for quantity, apart from the letters of the design criteria above. A short block is the lines of one element, four at most: display text below heading size, key-figure labels and the short blocks T5b names. Both tools read the format from the page size, never from the file's name. The build's HTML beside the PDF tells which lines are one element (without it, text at a running-text size is taken for running text, and the tool says so), so a date over a signature, broken by the author, is two blocks; a paragraph of the reading flow is running text and is not a short block. Running text keeps its own rule for a kept last pair (the line above holds three quarters of the measure, a copy note otherwise). `tools/test_measures.py` compares every built example and library with `tests/measures.json`: a count that rises fails the suite, a count that falls lowers the baseline.

Two checks of the audit hold for every page whatever its content: no two texts stand in each other's ink (L1), and no text leaves the type area (L2). Each measuring tool is itself tested: `tools/test_faults.py` plants one fault at a time in clean pages and asks for it by name.

## White space in a drawing

A drawing can break no rule and still be crowded. `dev/griffe-studio/tools/drawings.py` reads a drawing's SVG and measures the air in it. Every distance is a share of the label's own size, so paper, phone and slide answer to one rule; ink is read from the cap height to the baseline.

| ID | Criterion | Threshold |
|---|---|---|
| W1 | Two texts on one line stand apart, and none meet corner to corner | 0.4 of the size; 0.35 across a corner |
| W2 | A text stands clear of every rule, dot, bar and edge outside it | 0.25 |
| W3 | A text inside an area stands clear of the area's edge | 0.45 |
| W4 | Two lines of text, one over the other, leave air between them | 0.35 |
| W5 | A text stands on the line three others share, or plainly off it: never almost | 0.35 |
| W6 | Rows step evenly, or plainly differ: never almost | 0.12 |
| W7 | Two bare numbers of one size never stand side by side unless a dot, a word or space says which is which | 2.5 |
| W8 | On a slide, what three texts share as their left edge is a column line; a text led by its numeral, dot or line lets that hold the column | ±0.75 pt |
| W9 | The text of a drawing inks a sixth of it at most: the fullest slide Griffe has finished; words alone, without a mark (a path's numbered steps), are read as a page's text is | 16 %, 28 % for words alone; a list beside a drawing is measured as words, the drawing as a drawing |

A label that runs out of its drawing is reported as D4.

The numbers find crowding, not beauty. A new kind of drawing, or a change to one, also passes a **jury**:

1. **Fresh eyes.** The juror did not draw it, is not told what was hard, and is shown finished pages of the house first.
2. **Five seconds.** The juror writes what the page says before studying it. If that is not the title's point, the page fails.
3. **The title is proved.** Every claim in the title can be read off the drawing, and nothing in the drawing contradicts it.
4. **One meaning per mark.** A dot, a tick, a weight or a tone means one thing across the document.
5. **Every limit.** The smallest content, the largest, the longest words; every format the page kind has; every house brand; and in greyscale.
6. **Scored** on the rubric at the end of this page, at award grade. A fault found by eye that a number could have found becomes a criterion here, with a planted fault to prove it is seen.

## Where a fault is fixed

A fault is fixed where its cause lives, at one of three levels, and a fix names its level:

- **Templates** own geometry: the hang line, the heads and what they hold, the grid, how a block breaks, aligns and measures itself. A fault here is fixed once, for every document, never by editing an example. A page measures what it needs to know about its content while it is laid out; nothing is corrected after layout.
- **Foundation rules** (the registry, the validator, the authoring guide) own what a page can hold: budgets per page and per format, stated in what fits (lines at the format's measure, read with the brand's fonts), not only in words. Whatever the validator accepts, the templates lay out to this standard.
- **Copy** owns the last mile. Text the validator accepts but that cannot set well (a label with a hole at every break, a word alone on a last line) comes back from the build as a copy note that says what to change; the author, or the copy-fit skill, rewords and builds again. The build never hides a fault by bending the template for one text.

## How the standard is enforced

One invariant runs through the tests: **whatever the validator accepts, the build lays out to this standard, or says precisely what to change.** No page fails without saying so. An agent that follows the validator's and the build's messages reaches a finished document; a silent failure is a fault in Griffe.

`uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_all.py` runs every suite:

- **Registry and examples** (`test_registry.py`): every page has worked examples, and every example document passes.
- **Validator messages** (`test_validator.py`): the mistakes agents make, each with its expected message, line and fix (`tests/validator/cases.yaml`).
- **Docs as tests** (`test_docs.py`): every snippet in the authoring guide validates as written, the page reference is current, every path the docs name exists.
- **Brand contract** (`test_brand.py`): every brand's colour pairs.
- **Label line breaks** (`test_balance.py`): the break chooser for drawn labels on fixed widths (even lines, a last line no longer than the one above, a comma preferred near a tie).
- **Charts and diagrams** (`test_figures.py`): every chart type and diagram form at its smallest and largest, in every format and slot, labels inside their frames and on the scale.
- **White space in drawings** (`test_drawings.py`): one fault of each kind planted in a clean drawing, each reported under its own id and nothing else; then every chart, diagram and matrix at its limits, in every format and slot, held to W1–W9 against `tests/drawings.json`, which only moves down.
- **The three drawings of risk** (`test_risk.py`): every wrong file named with its fix; the map, the moves and the ranking from their least to their longest content, in every format, place and language, each drawn without a W finding or refused with what to change; then built in every template that takes a figure, and a map's charcoal refused in a drawing that is not one. `--sheets` writes the pages in colour and in grey for the jury.
- **The other measured drawings** (`test_answers.py`): a chart read against a limit or a plan (`core/plots.py`) and a table of levels (`core/levels.py`), parts of a total (`core/parts.py`), work in time (`core/span.py`) and lines that lead somewhere (`core/paths.py`, `test_paths.py`), held to the same tests as the drawings of risk; they share one pen (`core/pen.py`), which refuses a drawing whose text passes W9.
- **What moves and how far** (`test_moves.py`): a stair, strata, a range, a profile and signs between two rules (`core/stair.py`, `core/strata.py`, `core/ranges.py`, `core/limits.py`), by the same suite: what the check refuses, then every place, brand and language without a finding, and every template built.
- **Tables and ready-made drawings** (`test_documents.py`): a table of text columns in running text, in every template that takes one, and a ready-made SVG in every place a drawing may stand, built without a stop; one off the palette stopped by name. A character the brand lacks, planted in every printed field of every worked example, is named by the validator where, and only where, the build would stop on it.
- **Every example, built strictly** (`build_all.sh`): every format of every example and both page libraries, every gate, no copy note.
- **Measured criteria, never worse** (`test_measures.py`): the measured criteria on every built example and library, against a baseline that only moves down.
- **The tools see planted faults** (`test_faults.py`): one fault of each kind planted in two clean pages; each must be reported under its own id, and nothing else.
- **The fixtures, never worse** (`jigs.py`): every page kind from its least content to its most, every place a short text is set in against a body of texts, and running text meeting a figure, a subhead, a table, a list or a note at every position down a page; counts against `tests/jigs/baseline.json`, which only moves down. See `docs/toolchain.md`.

The build runs the audit on every PDF it makes, so a document that builds has passed both the gates and the measurable half of this standard.

## Brand contract

A brand is a folder of its own (`docs/brands.md`). `core/brand.py` checks that its font files are the families it
names and that its logo files exist, and holds its colours to the pairs the layouts print:

| Pair | Minimum |
|---|---|
| `--fg` on `--bg` | 7:1 |
| `--muted` on `--bg` | 4.5:1 |
| `--accent-text`, `--label`, `--numeral` on `--bg` | 4.5:1 |
| `--accent`, `--rule-accent`, `--highlight` on `--bg` | 3:1 |
| `--on-accent` on `--accent-fill` | 4.5:1 |
| `--bg` on `--fg` (dark pages) | 7:1 |
| `--color-muted-on-graphite` on `--fg` | 4.5:1 |
| `--accent-on-dark` on `--fg` | 4.5:1 |
| `--fg` on a risk map's two charcoals | 4.5:1 |

The four pairs above the last are skipped for a brand that prints no accent page or no dark page.

When a brand's accent is too light or too dark for small text, it adds the tints (`--accent-text`, `--accent-on-dark`) rather than changing the accent.

## Review rubric

Review the contact sheet of every format, then each page at reading size (`core/preview.py`, with `--pages`). Score six dimensions from 0 to 3.

| Dimension | Looks at |
|---|---|
| Composition | grid, hierarchy, white space, pacing |
| Typography | measure, rag, hyphenation, scale |
| Imagery | ratio, crop, tone, placement |
| Data graphics | clarity, labels, one highlight |
| Detail | baselines, proximity, alignment |
| Formats | Pocket and slides as finished as A4 |

- **3:** nothing to fix; a juror would point at it.
- **2:** correct, with a detail that could be finer.
- **1:** a visible flaw a reader would notice.
- **0:** broken: overlap, clipping, a stranded element.

- **Nothing lost.** Every word laid out reaches a page, and all of it shows: a page that holds more than fits stops the build with the page and the amount over; two texts in each other's ink, or a text off the type area, is an audit error. Never a silent cut.
- **Notes and sources never share numbers.** Notes are lettered (a, b, c), sources numbered.
- **No word alone.** A paragraph, a list item and a note keep their last two words together, unless either is long enough to leave a hole above it.

**Award grade:** no gate fails, no audit error, no copy note, every dimension at 2 or more, and at least four at 3. A dimension that does not apply (no photograph, no data graphic) is n/a: it neither fails the 2-or-more rule nor counts as a 3, so a letter, which can have neither, reaches the grade only with every other dimension at 3. Scores for the measured criteria come from `core/measure.py` and its thresholds above, not from a reviewer's own tolerance. Every score below 3 comes with the page and the criterion ID, so the fix can go into the engine, never into one document.
