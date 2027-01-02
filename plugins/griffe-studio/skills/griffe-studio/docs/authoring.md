# Griffe Studio — Authoring syntax

> Syntax version 1. How an agent writes a document for Griffe: one markdown file, three constructs, one validator that names every fix.

---

## Contents

- The decision
- A document
- Content
- Folder
- Front matter
- Blocks
- Images
- Body text
- Validate, fix, build
- How the syntax evolves

## The decision

A document is **one markdown file** built from three constructs:

1. **Front matter** describes the document.
2. **Griffe blocks** are pages. Each is a fenced code block whose info string is `griffe <page>`, holding YAML fields.
3. **Markdown outside the blocks** is body text.

Structured pages, such as numbers, steps and timelines, are data, so they are written as YAML fields with types and limits. Running text is prose, so it is written as markdown. Nothing is inferred from layout or position, so the agent never has to guess how a construct will be read.

### Why this syntax

- **Standard markdown only.** Fenced code blocks are CommonMark. Any viewer shows the file readably, any parser finds the blocks, and nothing needs a custom extension. A document written for Griffe stays a readable markdown file.
- **Unambiguous for agents.** Sonnet-class models write fenced YAML and markdown reliably. Each block has one name and declares its variant explicitly. Unknown fields are errors, so a typo can never drop content silently.
- **Cheap to edit.** A 150-page report is still one file, and an agent fixes page 37 by replacing one block, without rewriting the rest.
- **Harness agnostic.** The whole contract is a file plus a command-line validator. It works the same in Claude Code, Codex, Gemini CLI, a sandbox or a plain terminal, with no MCP server and no network.

### Alternatives considered

| Option | Why not |
|---|---|
| Pandoc or MyST directives (`:::`) | Not CommonMark; fields squeezed into attributes |
| One file per page | Ordering by file name, renumbering, context split across files |
| Whole document as YAML or JSON | Long prose in YAML is fragile: indentation, quoting |
| Layout inferred from headings | Ambiguous: the same `##` could mean a divider, a slide or a subheading |

## A document

````markdown
---
griffe: 1
template: report
brand: neutral
formats: [a4, pocket]
lang: en
title: The shape of the work
date: 2026-11-07
---

```griffe cover
variant: image
image: assets/harbour.jpg
alt: A quiet harbour at dawn, boats moored in still water
```

```griffe summary
title: What we found
items:
  - Decisions stall where ownership is shared.
  - The fastest teams write their reasoning down first.
  - Most rework traces back to an unrecorded decision.
```

```griffe divider
variant: solid
title: How teams decide
```

## Ownership comes first

Running text in markdown, with inline figures and margin notes.[^1]

[^1]: Interviews with 46 staff, March to September 2026.
````

A complete example for each template lives in `examples/`.

## Content

- **Write only what the material says.** Never invent a fact, figure, date, name or source to fill a field. Optional fields stay empty when the material has nothing for them.
- **Required editorial text may be written:** titles, takeaways and leads summarise the material in your own words, without adding claims.
- **Give a page a `label` when it helps the reader arrive.** It is the small line over the title, at most 7 words: what they will find, when it holds, or for whom. Without one, the page says its section's name; a page before the first section says nothing. The title never moves.

  | Says something | Says nothing |
  |---|---|
  | Before the August rush | Risk overview |
  | What the bank will see in March | Cash breaks its floor (the title says it already) |
  | Tonight, before departure | Key insights |
  | Every risk, and who holds it | Exhibit |

  The build remarks on a label of the second kind, and never stops for it.
- **When content breaks a limit, restructure; do not distort.** Follow the fix the validator names: split, move to the named page, or shorten wording without losing the meaning.

## Folder

```
my-report/
  document.md
  assets/        photographs, charts and diagrams, referenced by relative path
```

Paths always point inside the document folder. Build output goes to `my-report/build/`.

## Front matter

| Field | Required | Value |
|---|---|---|
| `griffe` | yes | `1`, the syntax version |
| `template` | yes | report, proposition, brief, letter, deck, handout, editorial |
| `brand` | yes | a brand's name: `neutral`, or one of your own (`docs/brands.md`) |
| `formats` | yes | `[a4]`, `[a4, pocket]`, `[letter]` or `[s169]` |
| `lang` | yes | language tag: `en`, `fr`, `pt-PT` |
| `title` | yes | at most 14 words |
| `date` | yes | `YYYY-MM-DD` |
| `subtitle` | | at most 25 words |
| `client` | | |
| `version` | | beside the date on the cover, or on the title page |
| `confidentiality` | | beside the kind of document on a brief, a memo or a handout, beside the date on a letter or a cover, or on the title page |
| `authors` | | list, one per person: `Tomás Reis` or `Tomás Reis, Bluewaves` |

- **What you write is printed.** A field no page of the document prints (`subtitle` or `authors` in a brief) is refused, with where to say it instead.
- **Formats share one orientation.** Portrait formats (a4, letter, pocket) render the same file. A landscape version (s169) uses different pages, so it is a second document.
- **A page title fits its head.** Every page with a label and a heading holds as many heading lines as its head allows: two on Pocket (about 40 characters), five on A4 and Letter. The validator measures the title with the brand's fonts on every format the document builds in and names the length to aim for; the detail goes in the page's text. On slides the word limits apply.
- **A contents page needs three sections.** It lists the dividers; a document of one or two sections takes no contents page, and the validator says so.
- **A figure fits its page.** A chart or diagram with a figure page to itself is drawn for that page on every format the document builds in. When it cannot fit (too many bars or steps for a phone page), the validator says how many would; the full series belongs in a table.
- **A title is a whole phrase.** It does not end on a comma, a semicolon or a colon: a title cut at a clause reads as cut off. When the wording you were given is over a limit, split it into `title` and `subtitle` at a natural break, or shorten it, and say what you changed.
- **Appendix parts run on.** Consecutive `appendix` blocks share pages: the first opens under the Appendix head, the next ones follow with their titles as subheads.
- **Long titles step down.** On covers, dividers and features, a title over 36 characters is set one display size smaller, and over 64 characters smaller again, so it never runs into the photograph. A short title is set largest.
- **Covers and title pages take no text fields.** They read title, subtitle, client, date and authors from the front matter. A fact is written once.

## Blocks

````markdown
```griffe numbers
title: Where the time goes
items:
  - value: 46%
    label: of meetings end without a recorded decision
    source: Meeting audit, n = 312
  - value: 9 days
    label: median time to close a shared decision
  - value: 2.25×
    label: faster when one person owns the call
    source: 9 days against 4
```
````

- The info string is exactly `griffe` plus the page name. A variant is a field: `variant: quote`.
- A page with variants always states one. No variant is implied.
- Fields have types and limits (words, items, characters). When content breaks a limit, the validator names the page to use instead.
- Text and prose fields accept inline markdown: `*italic*`, `**strong**`, `[links](url)`. Write quotations without quotation marks; the page sets them.
- Every block accepts `id`, which other text can link to: `[see the plan](#plan)`.
- A block with no fields is written empty: an opening and a closing fence.
- The fields of every page are listed in `pages.md`, which is generated from the registry.
- **Key figures: short values set largest.** On A4 and Letter, three figures stack down the page; when every value is short (`46%`, `2.1×`, `312`, `1,200`: about four characters; the build measures each one) they set at section size, the loudest numerals in the system. One wider value (`9 days`, `€4.2m`) sets all three at display size. A unit stays with its figure (`9 days`, not `9` and a label that starts with *days*).

### YAML rules

The validator reads every value as text, so `yes`, `no`, `1.0`, `142` and `2026-11-07` arrive exactly as written and need no quotes. **When in doubt, quote: a value in double quotes is always read correctly.** Three rules say when quotes are required:

1. **Quote a value that contains `: ` or `#`, or that starts with** `[ ] { } # & * ! | > ' " % @`, a backtick, or `- `, `? `, `: ` (the symbol then a space): `title: "Risk: what changed"`. YAML would otherwise drop everything after a `#` as a comment, so the validator refuses an unquoted `#`. Symbols elsewhere are fine: `value: 46%`, `fee: €18,000`, `value: 2.1×`, `label: -5% margin`.
2. **Inside inline lists and mappings, a comma separates items.** In `[a, b]` and `{ k: v, k: v }`, quote any value that contains a comma: `values: [8 weeks, 1 site, "€38,000"]`. When an item holds a sentence, write it in block style instead:

   ```yaml
   phases:
     - name: Pilot
       fee: €31,000
       text: Two sites, measured on closing time and rework.
   ```

3. **Indent list items under their field**, with `- ` for each item.

## Images

- **Photographs** (on `cover`, `divider`, `image`, `feature`, `profiles`, or as a figure) use one of five ratios: 3:2, 4:5, 1:1, 16:9 or 3:4, within 1%. When a photograph does not fit, crop it, never stretch it. The validator names the nearest ratio. A crop with Pillow, run through uv:

  ```python
  from PIL import Image
  im = Image.open("assets/team.jpg"); w, h = im.size; r = 3 / 2      # target ratio
  cw, ch = (int(h * r), h) if w / h > r else (w, int(w / r))
  im.crop(((w - cw) // 2, (h - ch) // 2, (w + cw) // 2, (h + ch) // 2)).save("assets/team-3x2.jpg", quality=90)
  ```

- **On slides (s169), photographs run full height.** On `cover`, `divider` and `feature`, the photograph fills a 4:5 panel on the right, bleeding off three edges; on an `image` slide, a landscape photograph fills the whole slide (16:9) and takes no caption, since type never sits on a photograph; a portrait photograph runs full height with its caption (at most 8 words) beside it. Griffe crops these panels from the centre of the photograph, so keep the subject near the middle of the frame. Portrait formats always show the whole photograph.
- **Make imagery for its frame.** Photographs are shot or generated to fit the frame they will fill, at least roughly: Griffe crops from the centre and never moves a subject. Portraits on one `profiles` page share one framing: the eyes on the same line (about a third from the top) and heads the same size, so the row reads as a set.
- **Ready-made SVG figures** may have any ratio; YAML charts and diagrams are sized by Griffe. An SVG goes where a chart goes (an inline figure, a `figure` page, an exhibit), never where a photograph goes. One that gives its `width` and `height` in mm prints at that size when its place holds it; any other fills its place. The build holds it to the brand like the rest of the page: its colours are the brand's, and its labels print at a size of the format's type scale, so draw it in mm at the size it will print, one file for each format whose sizes differ.
- **Charts come from data.** Write the numbers in a small YAML file and place that file wherever an image goes: an inline figure, a `figure` page, a `case` or `text` exhibit. Griffe draws it in the brand (neutral bars, one accent highlight, no gridlines, the brand's type) at the exact width of its place and in the type sizes of each format. Values are plain numbers; the unit goes in `unit`.

  ```yaml
  type: bar          # bar, column or line
  unit: days
  items:
    - { label: Shared ownership, value: 9 }
    - { label: Single owner, value: 4, highlight: true }
  ```

  ```markdown
  ![Decisions with one owner close in half the time](assets/closing.yaml "Source: decision log, 2026")
  ```

  Bar and column charts take 2 to 12 items, line charts 3 to 24 points, and at most one item is highlighted; a label has at most 8 words. A chart in the side exhibit of a `case` or `text` page takes at most 6 items. Chart only data the material gives; never complete a series.

  Griffe adapts the drawing to its place, so the same file works everywhere: a column chart whose labels cannot fit their columns is drawn as horizontal bars, and bars beyond six (or in an exhibit) are set compactly, label beside bar.
- **A chart may be read against a limit or a plan.** Give the chart its `limit`, or give every item its `plan`. The limit is one thin rule that says its own words where it stands; the plan is a tick on each bar, or a thin grey line. There is no legend to add.

  ```yaml
  type: bar          # or column
  unit: days
  limit: { value: 10, label: We accept }   # printed “We accept 10 days”; the label has at most 4 words
  items:
    - { label: Harbour, value: 14, highlight: true }
    - { label: Depot, value: 11 }
    - { label: Field, value: 7 }
  ```

  ```yaml
  type: bar          # actual and plan, both figures in columns; `type: column` is drawn as bars too
  unit: days
  names: { value: Spent, plan: Budget }    # optional: other words for the two figures, 2 words at most
  items:
    - { label: Audits, value: 12, plan: 9, highlight: true }
    - { label: Contracts, value: 10, plan: 11 }
  ```

  ```yaml
  type: line         # a plan, a limit, or both
  unit: "%"
  limit: { value: 55, label: We stop at }
  items:
    - { label: January, value: 30, plan: 30 }
    - { label: February, value: 33, plan: 32 }
    - { label: March, value: 41, plan: 34 }
  ```

  ```yaml
  type: line         # what is expected, after what happened: a broken line. Griffe never extends a line itself
  unit: M€
  assumes: at this pace      # what the expected values rest on, printed at the end of the line
  items:
    - { label: Q1 2026, value: 3.6 }
    - { label: Q3 2026, value: 2.9 }
    - { label: Q1 2027, expected: 2.3 }
  ```

  ```yaml
  type: line         # a limit that holds at one point: `at` places each point at its true distance
  unit: "%"
  x: { label: Loss in a year, unit: million }
  limit: { at: 25, value: 5, label: we accept }    # one of the points stands at the limit
  names: { value: with the plan, plan: today }     # each line is named where it is read
  items:
    - { at: 10, value: 12, plan: 22 }
    - { at: 25, value: 3.2, plan: 8.8 }
    - { at: 40, value: 0.8, plan: 2.4 }
  ```

  ```yaml
  type: bar          # each bar and the total so far; `type: column` is drawn as bars too
  unit: days
  items:             # Griffe checks that each `running` is the sum so far; 2 decimals at most, printed as given
    - { label: Harbour, value: 14, running: 14, highlight: true }
    - { label: Depot, value: 11, running: 25 }
    - { label: Field, value: 7, running: 32 }
  ```

  Bars take a limit, a plan or a running total, one of them: keep the one the page is about. Every item has a plan, or none has. On a slide such a chart takes a `figure` page of its own.
- **Diagrams come from structure.** A diagram is a YAML file too, placed exactly like a chart. The key `diagram` names its form; Griffe draws it with rules, dots and type only (no boxes, no shadows, one accent) and lays it out for its place: side by side when the labels fit, stacked on Pocket and in narrow places.

  ```yaml
  diagram: flow              # a process in order: 2 to 7 steps
  steps:
    - { label: Listen, note: Read every record }
    - { label: Pilot, note: Two sites, highlight: true }
    - { label: Hand over }
  ```

  ```yaml
  diagram: cycle             # a loop that repeats: 3 to 6 steps, clockwise from the top
  centre: The decision habit # optional, up to 4 words
  steps:
    - { label: Name an owner, note: Before the meeting }
    - { label: Decide, highlight: true }
    - { label: Record, note: Same day }
  ```

  ```yaml
  diagram: tree              # a structure on two levels: 2 to 6 branches of up to 5 leaves
  root: Decision practice
  branches:
    - { label: The rule, leaves: [One owner per decision, Named in the invitation] }
    - { label: The log, highlight: true, leaves: [Decision and reasons] }
  ```

  A name is as long as its place holds: the check measures it and says how many letters fit. A note has at most 8 words; at most one step or branch is highlighted. In a narrow place a cycle is drawn as a vertical loop, with a line returning to its first step. Pick the form by the idea: an order is a `flow`, a habit that returns to its start is a `cycle`, a whole made of parts is a `tree`. Risks have three forms of their own, and levels, parts of a total, work in time lines that lead somewhere and what moves have theirs, below. Anything else (items placed on two axes without scores, a timeline, a comparison) already has its own page.
- **Risks have three forms.** One question each: *where do they stand* is a `terrain`, *where are they going* is a `drift`, *which come first* is a `ledger`. They are diagrams like the others: the same `diagram` key, placed the same way.

  ```yaml
  diagram: terrain           # a map of 4 by 4: likelihood across, impact up
  x: [Rare, Possible, Likely, Frequent]
  y: [Minor, Moderate, Major, Critical]   # from the bottom of the map
  areas: [Decide, Act, Watch, Accept]     # from the most urgent; the darker the charcoal, the more urgent
  cells:                     # as the map is seen, its top row first: each cell's score and its area
    - [4 Watch, 8 Act, 12 Decide, 16 Decide]
    - [3 Watch, 6 Watch, 9 Act, 12 Decide]
    - [2 Accept, 4 Watch, 6 Watch, 8 Act]
    - [1 Accept, 2 Accept, 3 Watch, 4 Watch]
  axes: { x: Likelihood, y: Impact }      # optional: other words for the two axes
  risks:                     # 12 at most, 10 on a slide, each by its name
    - { label: Sole source, x: Frequent, y: Critical, highlight: true }
    - { label: Port strike, x: Possible, y: Critical }
    - { label: Late audits, x: Frequent, y: Major }
  ```

  ```yaml
  diagram: drift             # last year, today and the target: 2 to 12 risks, 7 on a slide
  scale: [1, 16]             # the lowest and the highest score
  act: 8                     # optional: the score from which the reader acts
  names: { before: 2025, now: 2026 }   # optional: other words for last year, today and target
  risks:                     # leave out `before` for a new risk, `target` when none is set
    - { label: Sole source, before: 9, now: 16, target: 6, highlight: true }
    - { label: Late audits, before: 16, now: 12, target: 6 }
    - { label: Data entry, now: 4, target: 2 }
  ```

  A drift also looks ahead: today, a first step, and the target after it. `names` says so.

  ```yaml
  diagram: drift
  scale: [1, 16]
  names: { before: today, now: in June, target: next year }
  risks:
    - { label: Sole source, before: 16, now: 9, target: 4, highlight: true }
    - { label: Late audits, before: 12, now: 8, target: 6 }
    - { label: Port strike, before: 8, now: 6 }              # one step, and no second one planned
  ```

  ```yaml
  diagram: ledger            # ranked, one column an area: 12 risks at most, 10 on a slide
  areas: [Decide, Act]       # 2 to 4, from the most urgent
  total: { Act: 6 }          # optional: prints “2 of 6” where an area holds more than it shows
  risks:                     # change: points since last year (0 prints “same”), or `new`; control: weak, partial, good or proven
    - { label: Sole source, score: 16, area: Decide, change: 7, owner: Buying, control: weak, highlight: true }
    - { label: Late audits, score: 12, area: Decide, change: -4, owner: Quality }
    - { label: Price drift, score: 9, area: Act, owner: Finance }
    - { label: Port strike, score: 8, area: Act, owner: Logistics }
  ```

  The levels, the areas and the scores are yours. Griffe checks that they agree and never computes one: a higher score cannot stand in a calmer area, and a risk that gives its `score` or `area` on a map must match its cell. A map shows a choice: past 12 risks, keep those the reader must decide on, or make one map per subject; the full register is a table or a spreadsheet. A ledger prints a control when it is weak, because that is the one to act on, and says a control nobody assessed when others were: beside the risk, or, when most were not, in one line under the ranking while the few that were each say theirs (a slide says how many were not). Silence means the control is there. Every cell of a map is the same size. The names stand in their cells while the fullest cell holds them: on a slide the map then takes the page's width, with two lines of names in a cell at most. When a cell cannot hold them, each risk is a dot, its cell prints its score, and the names stand whole in a list ranked by score beside the map, or under it on a phone; where two cells share a score, the list adds a level (“Decide, likely”). You choose nothing: write the names as people say them. On a slide a short name earns its place on the map: “Late audits” stands there, “Audits that close late every spring” sends every name to the list. Each form takes a `figure` page on a slide, and a map with a list over a source line holds 8 risks instead of 10.
- **A table of levels is a form too.** Things by criteria, one word a cell: where is the work? The weakest level is set in medium ink, the next in ink, the others in grey, so the eye goes where it must.

  ```yaml
  diagram: levels
  levels: [none, partial, good, proven]    # your words, from the weakest: 3 to 5 (quote a bare "yes" or "no")
  criteria: [Policy, Training, Testing]    # 1 to 6, 4 on a slide
  unseen: to inspect                       # optional: the words of a cell nobody has looked at (“no data” without it)
  empty: not reviewed yet                  # optional: what a row with nothing says
  never: no evening boat, so no night landing    # why a “–” stands in the table, said once under it
  rows:                                    # 2 to 12, 8 on a slide
    - { label: Harbour, levels: [good, none, partial], highlight: Training }   # the cell that matters
    - { label: North, levels: [partial, null, good] }                          # null: nobody has looked. An open dot and its words
    - { label: Quay, levels: [good, –, partial] }                              # –: it cannot happen there
    - { label: South }                                                         # nothing known: said once
  ```

  The two blanks are never one for the other, nor either for a level. `null`, `–`, `unseen` and `never` are written the same way in a `measure` and a `profile`; a profile says it in words alone, for on a scale an open dot would read as a score. Cells that hold sentences or figures are a table, not levels.

  When the title counts two, two may be red: `highlight: [Policy, Training]` on one row, or the same criterion on several rows. The cells must hold the same level, in one row or in one column; anything else is refused, for a title says one thing.
- **Parts of a total, and work in time,** are two more forms. A `measure` answers *where do the points come from*: parts side by side, each from its own zero, never stacked. A `span` answers *what happens when, and is it ready*: a heavy stroke is not ready, a thin one is ready or done, and the word says it too.

  ```yaml
  diagram: measure
  parts: [Quality, Delivery, Cost]         # 2 to 4
  most: 10                                 # optional: the most a part can hold, prints “19 of 30”
  # absent: Not scored                     # optional: the part that counts what has no answer, drawn as a thin line, never a bar
  rows:                                    # 2 to 12, 6 on a slide (4 when a name takes two lines); Griffe checks that the parts add up to the total
    - { label: Field, values: [5, 8, 6], total: 19 }
    - { label: Depot, values: [4, 3, 9], total: 16, highlight: Cost }
    - { label: Office, values: [2, 3, null], total: 5 }   # null: an open dot, “not scored”, never a zero
  ```

  ```yaml
  diagram: span
  from: 2027-01                            # months, or days written 2027-01-15
  to: 2028-12
  today: 2027-06-15                        # optional: the one accent
  lanes:                                   # 12 lanes and 20 pieces of work at most; 6 and 10 on a slide, in 6 rows: pieces of a lane whose words would touch take a row each
    - label: Contracts
      work:                                # state: done, ready or not ready
        - { label: Renew, from: 2027-01, to: 2027-05, state: done }
        - { label: Second source, from: 2027-09, to: 2028-04, state: not ready, gate: signed, owner: Legal }
    - label: Systems
      work:
        - { label: Supplier portal, from: 2027-08, to: 2028-08, state: not ready, gate: live }
  ```

  Work that must be ready for a day has a form of its own, a piece of work a lane, 6 on a slide:

  ```yaml
  diagram: span
  from: 2030-06
  to: 2034-12
  due: applies               # optional: what the day is called, in one or two words, said once (“due” without it)
  lanes:
    - { label: Kettle Act, from: 2030-06, to: 2031-05, done: 75, due: 2031-06-01 }            # done: the share of the work, in %
    - { label: Door Rule, from: 2031-09, to: 2032-04, due: 2032-01-01 }
    - { label: Repair Label, from: 2031-06, to: 2032-03, due: 2032-09-01, slip: 2033-09-01 }  # slip: the day it may move to
  ```

  `due` and `slip` are whole dates. Work that ends after its day carries the accent from that day on, and the drawing says by how long: Griffe counts it, you never write it.

  A `gate` is what must be true at the end of the work, with its `owner` when it has one. Three to six dated phases with a sentence each are a `timeline` page instead.
- **Lines that lead somewhere have four forms.** *What do I do* is a `path`, *who alerts whom* is `calls`, *who owns whom* is `owners`, *what leads to it* is `causes`. On Pocket, and in running text on A4 and Letter when it asks more than one question, a path becomes numbered steps that say where to go next: give it a `figure` page to keep its lines. The three others are read from top to bottom where the place is narrow.

  ```yaml
  diagram: path              # questions with two answers each; 3 in a row on a slide, 4 on paper
  question: Is anyone hurt?
  answers:
    - answer: yes
      question: Is the site safe?
      answers:
        - { answer: yes, act: "Call 112, then stay", note: at once }
        - { answer: no, act: Warn the crisis team, note: within 1 hour, highlight: true }
    - answer: no
      question: Can it stop supply?
      answers:             # the same act on two neighbouring branches is drawn once, where they meet
        - { answer: yes, act: Warn the crisis team, note: within 1 hour }
        - { answer: no, act: Log it, note: no deadline }
  ```

  ```yaml
  diagram: calls             # 2 to 12 roles, 3 levels on a slide, 4 on paper
  role: Site manager
  calls:
    - role: Crisis lead
      within: 15 min
      by: phone              # optional
      highlight: true
      calls:
        - { role: Board, within: 2 hours, by: phone }
    - { role: Families’ line, if: someone is hurt, or: Duty nurse }   # called on a condition: a broken line. `or`: who stands in
    - { role: Safety officer }   # no `within`: “delay not set” is printed, never a guess
                             # the role you start from “calls first”, unless another has `first: true`; for the one alerted first, `within: first alert`
  ```

  ```yaml
  diagram: owners            # 2 to 12 names, two owners at most for one of them
  names:
    - { name: Holding }
    - { name: Services, owner: Holding, share: 100 }
    - { name: Port company, owners: { Holding: 60, Partner: 40 }, highlight: true }
    - { name: Partner }
  ```

  ```yaml
  diagram: causes            # 2 to 9 causes, 2 in a row on a slide, 3 on paper
  effect: We miss orders
  from:
    - cause: The line stops
      from:
        - { cause: One supplier, cut: a second supplier }   # the one action that breaks the chain: “cut by a second supplier”
        - { cause: No spare stock }
    - { cause: Late payments }
  ```

  A question has at most 8 words, an act or a note 6, a cause or a cut 5, a role or a name 4; a slide has room for a little less, and Griffe says so.
- **What moves, and how far, has four forms.** *How do we get from here to there* is a `stair`, *what grows and what fades* is `strata`, *how far could it go* is a `range`, *what passes* is a `profile`.

  ```yaml
  diagram: stair             # 2 to 8 signed steps; Griffe checks that they add up
  from: { label: Today, value: 10 }
  steps:
    - { label: Second source, change: -3 }
    - { label: Audits, change: -2 }
    - { label: New site, change: 1 }
  to: { label: Next year, value: 6 }
  ```

  ```yaml
  diagram: stair             # the same line for a level over time: 3 to 10 dates
  levels:
    - { label: 2024, value: 12 }
    - { label: 2025, value: 10 }
    - { label: 2026, value: 7 }
  ```

  ```yaml
  diagram: stair             # each report at its true distance, by its day or its day and hour
  unseen: no report          # optional: the words where nobody reported
  levels:
    - { label: Mon 06:40, at: 2026-11-23 06:40, value: 1 }
    - { label: Mon 11:15, at: 2026-11-23 11:15, value: 1 }        # changes nothing: a tick on the line of time
    - { label: Tue 05:30, at: 2026-11-24 05:30, value: null }     # never came: the line breaks there and says so
    - { label: Tue 13:00, at: 2026-11-24 13:00, value: 5 }
  ```

  Give `at` to every date or to none: without it the steps are equal. On a phone the line of time runs down the page. `value: null` breaks the line in both.

  ```yaml
  diagram: strata            # 2 to 10 themes, 6 on a slide, over 3 to 8 periods
  periods: [2024, 2025, 2026, 2027]        # years stand at their true distance: [2026, 2029, 2036] opens three years, then seven
  levels: [faint, present, strong, dominant]                  # your four words, from the weakest
  themes:                                                     # a strength from 1 to 4 a period
    - { label: Supply, strength: [1, 2, 3, 4] }
    - { label: Trade rules, strength: [null, null, 2, 4], highlight: true }   # “not yet seen” is written
  ```

  ```yaml
  diagram: range             # low, likely, high: 2 to 12 rows, 7 on a slide
  unit: € million
  scale: [0, 40]
  limit: { value: 25, label: We can carry }                   # optional, prints “We can carry 25”
  rows:
    - { label: Recall, low: 8, likely: 18, high: 36, highlight: true }
    - { label: Port strike, low: 10, likely: 16, high: 24 }
  ```

  ```yaml
  diagram: range             # values far apart: each mark is ten times the last, and the drawing says so
  unit: Million crowns a year
  scale: [0.1, 20]           # above zero; refused when a plain scale would do
  tens: true
  rows:
    - { label: Kettles recalled, low: 0.4, likely: 3, high: 14 }
    - { label: Low Quay floods, low: 0.1, likely: 0.9, high: 6.5, highlight: true }
  ```

  ```yaml
  diagram: profile           # one score a row, against the mark to pass
  unit: Points
  scale: [0, 20]
  limit: { value: 12, label: Pass from }
  rows:
    - { label: Delivery, value: 17 }
    - { label: Traceability, value: 6, highlight: true }
  ```

  The rows keep your order. A level over time marks its last date: when the title names another one, give that one `highlight: true`. The strengths and the scores are yours; Griffe never computes one.
- **Are we still safe** is `signs`: indicators in different units on one drawing, each between its own stop and its own alert, which stand on the same two rules. The safe side is always on the right.

  ```yaml
  diagram: signs             # 2 to 8 rows, 6 on a slide
  since: a week ago          # optional: what the open dot is
  rows:
    - { label: Conductors per train, unit: people, stop: 2, alert: 2.4, before: 2.8, now: 1.9, highlight: true }
    - { label: Coldest cabin, unit: degrees, stop: 12, alert: 16, before: 20, now: 18 }
    - { label: Toilets out of order, unit: of 168, stop: 20, alert: 10, before: 9, now: 6 }   # a low value is good: its stop is above its alert
  ```

  `before` is optional, `names: { stop: we close, alert: we call }` renames the two rules. The limits are yours; a sign far on the safe side of its alert is refused, because nobody has to watch it.
- **Drawings known by other names.** Griffe answers the question behind each with a form it has:

  | You are asked for | Write | What it says |
  |---|---|---|
  | A funnel | `stair`, each loss a step down | what is lost at each step, and what is left |
  | Ranked causes, a Pareto | a `bar` chart, ranked, one bar highlighted | which cause weighs most |
  | A supplier map | `terrain` for where they stand, `drift` for who moved | who to see first |
  | A dashboard of dials or lights | `signs` | which sign is near its stop |
  | A bow-tie | `levels`, one row an ending, one column a barrier | which barrier is missing where |
  | A heat map | `terrain` for risks, `levels` for things rated | where to act |
- **Alt text** describes what the image shows, for a reader who cannot see it: what is in the picture, or what the chart says. It is required with every image, at least three words.
- **Resolution** is checked at build: a photograph must keep enough pixels for its printed size.

## Body text

Markdown outside the blocks is body text. In portrait it flows across as many pages as it needs. Landscape documents have none: every idea is a `text` page.

- **After `first`, `feature` and `appendix`**, body text continues on the same page. After any other block, it starts a new `body` page.
- **Headings:** `##` and `###` only, never `#`. In Report and Deck a section opens with a `divider` block; in the other templates, `##` marks a topic within the text.
- **Inline figures:** an image on its own line, with its caption as the image text, and an optional source as the title: `![Decisions with one owner closed in half the time](assets/owners.svg "Source: decision log, 2026")`. A photograph may stand there too, in one of the five ratios.
- **Lists:** bullet and numbered lists are allowed.
- **Slides hold fewer words than pages.** Slides are read across a room: nothing the audience reads is set below 20 pt, so many fields have a lower limit in landscape documents (the validator says "at most N on a slide"); `docs/pages.md` lists them. On slides, a chart takes at most 6 bars (5 in a pair, 4 beside text); a flow at most 4 steps; a cycle shows its steps without notes; a tree at most 3 branches of 2 leaves, branch labels of 3 words and leaves of 4; a diagram beside text at most 3 steps, without notes; a matrix is 2×2 or 3×3. Text beside an exhibit has a shorter limit than the same field without one ("beside an exhibit on a slide").
- **One divider design per document.** Every section opens the same way: all `solid`, or all `image`.
- **One accent per page.** In a matrix, mark the item the note talks about with `highlight: true`; it alone carries the accent. In a pair of charts, where the line chart carries the accent, mark the item the heading names in the other chart with `emphasis: true`: medium weight, no accent. Options take one `recommended: true`, and the two charts of a pair share one highlight. A table of levels may carry it in several cells when they are one message. The build remarks, and never stops, when a title names another row than the red one, or when a title over a table of levels counts more cells than are red.
- **Line breaks in titles.** Griffe ties short words ("of", "in", "the") to the word after them, so a title never ends a line on one. You never type a line break.
- **Portraits:** a `profiles` page shows at most 4 people with portraits, or 6 without.
- **Never cite a page number in the text.** The same document builds in several formats, and pages move between them. Refer to what a page holds instead: "the first exercise", "the timeline".
- **Give each stretch of body text room.** Every block starts a new page, so a stretch of two short paragraphs between blocks leaves a page mostly empty. In reports and editorials, write at least half a page between blocks, or fold the thought into the block's own text.
- **Margin notes:** footnote syntax, `[^1]`, with the definition `[^1]: …` anywhere in the same stretch of body text, usually right after the paragraph that cites it. Notes sit in the margin column on A4 and Letter, and at the foot of the page on Pocket.
- **Tables:** pipe tables with short cells, at most 12 words each. Longer entries belong on a `list` page. A paragraph directly after a table that starts with `Source:` is printed as the table's source line. Text columns share the width equally, and one whose longest word needs more takes it; when the words cannot stand side by side on a format, the check names the table and that format.
- **A wide table is set as records.** Each row becomes an entry under its rule, named by its first column, with each value under its column's name. In running text, write `Layout: records` on its own line under the table; on a `table` page, `records: true` (10 columns at most; on a slide, three records of three values or two of six).
- **A value that does not exist is written, never left blank.** In a table, `–`, or a word that says why: none, not known. A column of figures stays one. In a chart, leave the item out and say so in the source line.
- **What was left out is said.** When a drawing or a table shows some of a longer list, write how many there are in all: `of: 50` in the drawing's YAML file, or on a `table` page. The line under it then opens with “10 of 50 shown”, before the source. Griffe counts the ten; a total lower than that is refused. On `calls` it counts every role on the page, the one who starts included. A pipe table in running text says it in its `Source:` line, in your words.
- **What you type is what is printed.** Griffe sets the quotes, the dashes (`--` and `---`) and the ellipsis (`...`), and nothing else: "Article 7(2)(c)", (r) and +- stay as written. Five signs are always there, ✓ ✗ ● → ↔: Griffe draws those a brand's typeface lacks, at that typeface's own stroke, and they stay characters of the PDF's text. Any other sign it lacks is refused with its line: say it in words.
- **Not allowed:** raw HTML, `#` headings, `####` and deeper, and Mermaid blocks.
- **Charts and diagrams are files.** Write them as YAML (see Images) and place them as inline figures, on `figure` pages or as exhibits. A ready-made SVG works too; a figure is always a file.

## Validate, fix, build

```
uv run --frozen python core/document.py my-report/document.md     # check: every issue with its line and fix (--json for data)
uv run --frozen python core/build.py my-report/document.md        # check, then build a PDF for every format in the front matter
uv run --frozen python core/preview.py my-report/build/document-a4.pdf   # the pages as one picture, to look at
```

The build refuses a document that fails the check. Every issue states the line, the page, the problem and the fix:

```
document.md:31  divider  unknown field `subtitle`
    → use one of: `id`, `lead`
document.md:48  timline  unknown page `timline`
    → did you mean `timeline`?
document.md:65  options  `items[1].values` has 2 values for 3 criteria
    → give one value per criterion, in the same order
```

The check has no warnings. If something is worth saying before the build it is an error, so the agent never has to decide whether to act on a message.

After layout, the build prints one line a format, then what it found on the pages:

```
my-report/build/document-pocket.pdf [pocket]: 18 pages
   ✗ page 9: content is 6.2 mm taller than its place
   · copy: page 15: “Read the files, meet everyone involved.”: no clean break in this column: a line stays short
   · thin: page 12: the page uses 16% of its field
   · remark: line 58: the label “Risk overview” names a kind of page → say what the reader finds on this one, or leave it out
```

| Mark | Means | Do |
|---|---|---|
| `✗` | The build stops: a page cannot hold its content, a drawing or a photograph failed, or the audit found a fault | Change what the line names, build again |
| `· copy` | A short text sets with a short line | Reword it by a word or two, build again |
| `· thin` | A page uses little of its field, or carries only the end of the text before it | Allowed; add or cut copy if it reads badly |
| `· remark` | Words that seem not to do their work, by their line in the document | Allowed; read them once more, and change them if the remark is right |

Four things can be changed when content does not fit, in this order: **the copy** (shorten, split, reword), **the page kind** (the validator and the reference name the page that holds more), **the template** (a brief that grows becomes a report), **the picture** (crop or remake it for its frame). Type is never shrunk and a page is never edited to fit one document.

The document is finished when the build prints no `✗` and no `· copy` line. `--strict` makes a copy note stop the build too: the examples are built that way.

- **Lines** point at the field or list item concerned.
- **Indexes count from 1:** `items[3]` is the third item.
- **Words** are counted as runs of characters separated by spaces; a link counts by its visible text.

### What the validator checks

1. Front matter: required fields, the template, the brand folder, formats that share one orientation.
2. Each block: known page, variant, required and unknown fields, types, word, item and character limits.
3. Assets: the file exists inside the folder, the format is supported, and photographs use the five allowed ratios.
4. The template recipe: pages in the allowed order.
5. Rhythm: no two identical pages in a row, except `body`, `table` and `appendix`, which may run on; per-section limits (one statement and one image).
6. Body text: headings, inline figures with captions, short table cells, no raw HTML.

The build adds the checks that need layout: page count, single-word last lines, fonts, and image resolution.

## How the syntax evolves

- **`griffe: 1` pins the syntax.** A document always declares the version it was written for, and the validator refuses versions it does not know.
- **The registry, not the parser, defines pages.** A new page type is an entry in `core/pages.yaml` plus its page in `templates/griffe.typ`. A new template is an entry in `core/templates.yaml`. The parser stays unchanged.
- **Additive changes keep the version.** New pages, new variants and new optional fields keep a version-1 document valid.
- **Breaking changes raise the version.** Renaming, removing or tightening a field raises the version.
- **The reference is generated.** `pages.md` is rebuilt from the registry, so the agent's documentation and the validator are always the same thing.
