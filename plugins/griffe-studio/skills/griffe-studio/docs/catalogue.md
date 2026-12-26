# Griffe Studio — Template Catalogue

> The neutral set: seven templates, four formats, one page library, and the rules that keep an agent from guessing.

---

## Contents

- Principles
- Formats
- Brand compliance
- Choosing a template
- The templates
- The page library
- Telling neighbours apart
- Rhythm rules
- The neutral brand
- Print type scale
- What the brand kit leaves to Griffe

## Principles

1. **One page library, many recipes.** A template is an ordered recipe of page types. New templates reuse pages; they never invent private ones.
2. **One name, one job.** Every page type has a single purpose, a "use when" rule, a "never" rule where confusion is possible, and hard content limits. When content breaks a limit, the rule names the page to use instead.
3. **Variants are attributes, not new pages.** `cover` with `image` or `type` is one page with two variants. The agent picks the page first, then the variant.
4. **The template decides surfaces, the agent decides content.** Light, dark or image backgrounds are set by the template recipe, never chosen by the agent.
5. **Tokens only.** Pages read brand tokens (type, colour, grid, image treatment). Nothing in a page is specific to one brand, so a custom brand is a new token file, not new templates.
6. **Single pages, never spreads.** Documents are read on screens. There are no facing pages, no recto or verso, and no blank pages for printing.
7. **Fixed pages carry the grid, flow pages carry the text.** Fixed pages are composed on the Swiss grid. Flow pages are one text column plus a margin column, broken over pages by the layout engine.

## Formats

- **A4 portrait** (210 × 297 mm) and **US Letter portrait** (8.5 × 11 in) share every layout. The grid is computed from the page size, so neither is a resized copy of the other.
- **16:9 landscape** (338.67 × 190.5 mm, the PowerPoint widescreen size) has its own layouts. No flowing text: everything is composed.
- **Pocket** (100 × 180 mm) is the phone edition of every flow template: Report, Proposition, Brief, Editorial and Handout. It uses the brand kit's 4-column phone grid and each module's phone layout (stacked thirds, stacked steps). Same markdown, one more render.
- Each page type declares its formats: **P** for portrait (A4, Letter, Pocket), **L** for landscape.

### Who reads which format

Most clients ask for PDF, few print, and many read on phones.

| Format | Read on | Body text |
|---|---|---|
| A4, Letter | Desktop, tablet, print | 10 pt |
| Pocket | Phone | 12 pt |
| 16:9 | Screen, phone sideways | 24 pt, nothing under 20 pt |

- On a 393 pt-wide iPhone, A4 fitted to the screen shows 10 pt text at about 6.6 pt; Pocket shows 12 pt text at about 16.6 pt.
- A4 and Letter are still built so a phone reader can zoom once and only scroll down: one reading column, nothing essential in the margin column.
- Every format ships with PDF bookmarks, a clickable contents page, and tagging as PDF/UA-1 (structure tree, document language).

## Brand compliance

These rules hold for every brand and override any layout in this catalogue:

1. Paper and graphite, never pure black or white, including inside photographs: images are toned so the deepest shadow is graphite and the brightest highlight is paper.
2. Never type, accent or logo over a photograph. The `image` cover is a split composition: photo field on the grid, type and logo on paper.
3. Images use five ratios only (3:2, 4:5, 1:1, 16:9, 3:4). Image frames on the grid snap to one of them.
4. At most one coloured surface and one full-bleed image per page. One logo per page.
5. Two weights per typeface per page. Labels are uppercase captions with the brand's tracking, the same for every line of capitals.
6. No cards, shadows or boxes: hairline rules separate content.
7. Logos respect each brand's print minimum size and clear space.

### Brand capabilities

A brand says what it does not do (`brands.md`). The same page is then set another way, or refused.

| Capability | Neutral | A brand without it |
|---|---|---|
| Photography | Yes | The validator refuses a photograph |
| Dark pages | Yes | A section opens on paper |
| Accent page | Yes | A thesis is set on paper |

## Choosing a template

Decide by purpose first, then format.

- Selling an engagement → **Proposition**
- Addressed to a named person, correspondence → **Letter**
- A standalone synthesis of one or two pages → **Brief**
- Presenting live on a screen → **Deck**
- Material for participants in a session → **Handout**
- Narrative or brand storytelling → **Editorial**
- Any other substantive document over two pages → **Report**

## The templates

### Report · P

Long client deliverables, 20 to 150 pages.

- **Opens:** `cover` → `title` → `contents` → `summary`
- **Each section:** `divider`, then `body` with any content page from the library
- **Closes:** `appendix` → `back`

### Proposition · P, L

Selling an engagement, 6 to 12 pages. Information first, premium in finish: no decorative imagery; photographs only on the cover and as portraits on `profiles`.

- **Portrait:** `cover` → `summary` → `body` (situation) → `numbers` (if key figures) → `steps` (approach) → `timeline` → `options` (if tiered) → `investment` → `case` or `profiles` (why us) → `actions` (next step) → `back`
- **Landscape:** `cover` → `statement` (thesis) → `text` (situation) → `numbers` (if key figures) → `steps` → `timeline` → `options` → `investment` → `case` → `profiles` → `actions` → `back`
- **No** `contents` and **no** `divider`: it is too short to need them.

### Brief · P

One or two pages. A decision memo, an executive brief.

- `first` (variant `brief`) → `body` if a second page is needed
- Allowed inside the flow: one inline figure and pipe tables. The masthead names the reader (`for`) and the author (`from`).
- **No** `cover`, **no** `back`. Over two pages → **Report**.

### Letter · P

Correspondence on letterhead.

- `first` (variant `letter` or `memo`) → `body` for continuation pages
- Signature block is a slot of the last page. **No** figures.

### Deck · L

Live presentation, exported as PDF.

- **Opens:** `cover` → `contents` (agenda)
- **Each section:** `divider`, then any landscape page
- **Closes:** `actions` → `back`

### Handout · P

Participant material for workshops and teaching. The one template designed to survive printing: it stays legible in greyscale.

- `first` (variant `handout`) → `body`, `steps`, `figure`, `exercise` → `back`

### Editorial · P, L

Field notes, magazine-style storytelling, brand showcase.

- `cover` → `contents` (optional) → `feature` → `body` → `image`, `statement`, `list`, `profiles` as the story needs → `back`

## The page library

Twenty-six page types: twenty-five blocks plus `body`, which is the markdown written between blocks. Variants in brackets. Fields and limits are in `pages.md`; the syntax is in `authoring.md`.

### Framing pages

- **cover** · P, L · [`image`, `type`] — First page of every template except Brief, Letter and Handout. `image` needs a photograph that passes the resolution check; otherwise use `type`.
- **title** · P · — Report only. Client, date, version, confidentiality, authors.
- **contents** · P, L · — Section list with real page numbers. Use from 3 sections up. In a Deck it is the agenda.
- **first** · P · [`brief`, `letter`, `memo`, `handout`] — First page of templates without a cover: a compact masthead, then the text starts on the same page.
- **divider** · P, L · [`image`, `solid`] — Opens a section in Report and Deck. Number, title, one-line lead. Never two in a row.
- **back** · P, L · — Last page. Closing line, contact, colophon, legal.

### Text pages

- **body** · P · flow — The workhorse. Running text, margin notes, inline figures that read at column width. Never in landscape.
- **text** · L · — Landscape counterpart of body: a headline, at most 80 words, optional small exhibit. Over 80 words → split into two slides.
- **feature** · P, L · — Editorial only. Opening composition: headline, lead, image field, start of text.
- **summary** · P, L · — Key findings as 3 to 7 numbered sentences. Findings are sentences; figures belong on `numbers`. More than 7 → split by theme.
- **statement** · P, L · [`quote`, `thesis`] — One sentence, at most 30 words. `quote` needs an attribution. At most one per section.
- **appendix** · P · flow · [`sources`, `glossary`, `method`] — Reference material at the end of a Report.

### Exhibit pages

- **figure** · P, L · [`single`, `pair`] — A chart or diagram that needs full width. Its title is the one-line takeaway; a source line is optional. Data and diagrams only; photographs belong on `image`. Risks with scores go here: a map (`diagram: terrain`), their moves (`drift`) or their ranking (`ledger`). Things rated by criteria are `diagram: levels`, parts of a total `measure`, work on a time scale `span`, a decision `path`, an alert `calls`, ownership `owners`, a chain of `causes`, steps from a start to an end, or a level over time, `stair`, themes that grow or fade `strata`, a low, likely and high `range`, scores against a mark `profile`; a chart read against a limit or a plan says it in its own file.
- **image** · P, L · — A full-bleed photograph, optional caption. A breathing page. At most one per section.
- **numbers** · P, L · — 3 to 6 headline figures, each with a label and, when known, a source. More than 6 → `table`.
- **matrix** · P, L · [`2x2`, `3x3`, `4x4`] — Items positioned on two axes, such as a prioritisation grid. Risks with scores and areas are a map: `figure` with `diagram: terrain`. Positioning, not choosing; for choosing use `options`.
- **table** · P flow, L — Structured data in columns. In portrait it breaks across pages with repeated headers; on a slide it holds at most 4 rows and 4 columns: split a longer one into several slides. Too wide for its page: `records: true` sets each row as an entry, each value under its column's name (up to 10 columns; on a slide, three records of three values or two of six).

### Structure pages

- **timeline** · P, L · — 3 to 6 dated phases or milestones, 4 at most on a slide. Has dates; without dates use `steps`. More → `table`.
- **steps** · P, L · — 3 to 6 stages of a method or process, no dates. Future to-dos with owners belong on `actions`.
- **options** · P, L · — 2 or 3 alternatives compared on the same criteria. More than 3 → `table`.
- **list** · P, L · — A ruled list of entries, each with meta line, title and short excerpt: initiatives, articles, notebooks. Entries have prose; columns of data belong in `table`.
- **profiles** · P, L · — 2 to 6 people with name, role and short bio, optional portrait.
- **case** · P, L · — One reference engagement: context, action, result, optional figure. At most two per Proposition.
- **investment** · P, L · — Proposition only. Fees, phases, terms, validity date.
- **actions** · P, L · — Next steps with owner and date, 2 to 6 items. The call to action of a Proposition or Deck.
- **exercise** · P · — Handout only. Prompt, instructions, answer space.

## Telling neighbours apart

- `figure` or `image`: data and diagrams, or a photograph?
- `timeline` or `steps`: are there dates?
- `steps` or `actions`: a method, or future work with owners?
- `list` or `table`: entries with prose, or data in columns?
- `options` or `matrix`: choosing between alternatives, or positioning items?
- `summary` or `numbers`: findings as sentences, or figures?
- `body` or `text`: portrait or landscape?

## Rhythm rules

1. **No repeats.** Never two identical pages in a row, except `body`, `table` and `appendix`, which may run on: a long table split into several slides, or method, sources and glossary in sequence.
2. **Breathe from content, never from filler.** After 4 to 6 flow pages, place an exhibit or `statement` if the content offers one. Never invent content to make a breathing page.
3. **Sections open with a divider** in Report and Deck only.
4. **Scarcity keeps weight.** At most one `statement` and one `image` per section.
5. **Overflow has a destination.** When content breaks a page's limits, use the page its rule names. Never shrink type to make it fit.

## The neutral brand

A brand is a folder of tokens, faces and settings (`brands.md`). The neutral brand inherits the shared foundations unchanged (paper, graphite, muted, rules, scale, spacing, column addresses) and adds:

| Token | Value | Use |
|---|---|---|
| Accent | #F9423A | Fills, rules, large numerals |
| Accent text | #C8322B | Labels, links, small text |
| Accent fill | #C8322B | A page set in the accent (statement) |
| On accent | Paper | Text on the accent fill |
| Label tracking | 0.1 em | Every line of capitals: labels, table heads, axis names |

- The accent is **Warm Red, inspired by Pantone Warm Red C**; never named as the Pantone colour itself.
- Contrast on paper: accent 3.1:1 (large text and shapes only), accent text 4.6:1 (any size). A statement page is set on the deeper accent fill, where paper reads at 4.6:1, so it holds across a room as well as on paper.
- Its placements are the slots every custom brand fills: cover bar, section label, numerals, links, one rule per exhibit.
- Typeface: **Newsreader** for display and headings, **Inter** for text, labels and numbers. Both are under the SIL Open Font License with no Reserved Font Name, and are cut into static fonts from the variable masters (`core/font_cut.py`):

| Cut | Axes | Used for |
|---|---|---|
| Newsreader Display, regular and italic | opsz 72, wght 400 | Display and headings at 24 pt and up |
| Newsreader Text, regular, italic and medium | opsz 16, wght 400 and 500 | Headings below 24 pt; the reading voice of an editorial and a letter |
| Inter Text, regular, italic and medium | opsz 14, wght 400 and 500 | Body, captions, labels, tables |
| Inter Display, regular and medium | opsz 32, wght 400 and 500 | Inter at 20 pt and up (16:9 body) |

Two weights per family per page, as the brand kit requires: Newsreader 400 with its italic, and Inter 400 and 500.

## Print type scale

One scale per format, from the brand kit's six roles and line heights. The spacing unit is one line of body text (24 pt on slides, where small text and body are set closer: 1.4 and 1.45). The "On device" column gives the size in screen points when the page is fitted to the device it is usually read on. The generator is `core/scale.py`.

| Role | Line height | A4 and Letter | Pocket | 16:9 |
|---|---|---|---|---|
| Caption | 1.5 | 7 pt | 9 pt | 20 pt |
| Small | 1.6 | 8 pt | 10.5 pt | 20 pt |
| Body | 1.6 | 10 pt | 12 pt | 24 pt |
| Lead | 1.45 | 13.5 pt | 14 pt | 30 pt |
| Heading | 1.1 | 28 pt | 19 pt | 40 pt |
| Display | 1.04 | 60 pt | 30 pt | 80 pt |
| Unit | | 16 pt | 19.2 pt | 24 pt |
| Grid | | 12 columns, 16 mm margins, 4 mm gutter | 4 columns, 8 mm margins, 4 mm gutter | 12 columns, 20 mm margins, 7.5 mm gutter |
| Body on device | | 13.8 pt (iPad), 13.4 pt for Letter | 16.6 pt (iPhone) | 17.5 pt (phone sideways) |

- Body text has a floor of 13.5 pt on screen, with 0.6 pt of tolerance so that Letter (13.4 pt) passes. Captions have a floor of 9 pt.
- Overflow never shrinks type: content that does not fit moves to the page its rule names.

## What the brand kit leaves to Griffe

The kit is web-first. Griffe defines, for every brand:

- the print type scale per format;
- running headers and footers;
- the table style;
- diagram styles;
- the chart palette: neutrals plus one accent highlight, never categorical rainbows (`core/charts.py`).
