# Griffe Studio — Page reference

> Generated from `core/pages.yaml` and `core/templates.yaml` (syntax version 1). Do not edit by hand.

---

## Contents

- Templates: report, proposition, brief, letter, deck, handout, editorial
- Pages: cover, title, contents, first, divider, back, text, feature, summary, statement, appendix, figure, image, numbers, matrix, table, timeline, steps, options, list, profiles, case, investment, actions, exercise

## Templates

### report

Any substantive document over two pages, 20 to 150 pages.

- **Portrait** (`a4`, `letter`, `pocket`): `cover title contents? summary (divider CONTENT+)+ appendix* back`
- **Content pages:** `body`, `figure`, `image`, `numbers`, `matrix`, `table`, `timeline`, `steps`, `options`, `list`, `profiles`, `case`, `statement`, `actions`
- **At most** 1 `statement` page per section (other pages with images do not count)
- **At most** 1 `image` page per section (other pages with images do not count)

### proposition

Selling an engagement, 6 to 12 pages. No decorative imagery; photographs only on the cover and as portraits on profiles.

- **Portrait** (`a4`, `letter`, `pocket`): `cover summary body numbers? steps timeline options? investment (case | profiles)+ actions back`
- **Landscape** (`s169`): `cover statement text numbers? steps timeline options? investment (case | profiles)+ actions back`
- **At most** 2 `case` per document
- **At most** 1 `profiles` per document

### brief

One or two pages. A decision memo or an executive brief.

- **Portrait** (`a4`, `letter`, `pocket`): `first`
- **`first` variants:** `brief`

### letter

Correspondence on letterhead.

- **Portrait** (`a4`, `letter`, `pocket`): `first`
- **`first` variants:** `letter`, `memo`

### deck

Live presentation, exported as PDF.

- **Landscape** (`s169`): `cover contents? (divider CONTENT+)+ actions back`
- **Content pages:** `text`, `summary`, `figure`, `image`, `numbers`, `matrix`, `table`, `timeline`, `steps`, `options`, `list`, `profiles`, `case`, `statement`
- **At most** 1 `statement` page per section (other pages with images do not count)
- **At most** 1 `image` page per section (other pages with images do not count)

### handout

Participant material for workshops and teaching; stays legible in greyscale print.

- **Portrait** (`a4`, `letter`, `pocket`): `first (body | steps | figure | exercise)* back`
- **`first` variants:** `handout`

### editorial

Field notes, magazine-style storytelling, brand showcase.

- **Portrait** (`a4`, `letter`, `pocket`): `cover contents? feature (body | image | statement | list | profiles | figure)* back`
- **Landscape** (`s169`): `cover contents? feature (text | image | statement | list | profiles | figure)* back`

## Pages

Every block also accepts `id`, an anchor for links such as `[see the plan](#plan)`. Every example below passes the validator.

### cover

First page of every template except Brief, Letter and Handout. Prints title, subtitle, client and date from the front matter; the block holds only the image.

- **Formats:** portrait and landscape

**variant: image** — a photograph that passes the resolution check

| Field | Type | Limit | Required |
|---|---|---|---|
| `image` | image |  | yes |
| `alt` | alt |  | yes |

**variant: type** — no suitable photograph

````markdown
```griffe cover
variant: image
image: assets/harbour.jpg
alt: A quiet harbour at dawn, boats moored in still water
```
````

````markdown
```griffe cover
variant: type
```
````

### title

Report only. Prints title, client, date, version, confidentiality and authors from the front matter.

- **Formats:** portrait

| Field | Type | Limit | Required |
|---|---|---|---|
| `distribution` | string |  |  |

- `distribution`: who may read it, e.g. Board members only

````markdown
```griffe title
distribution: Board members and the leadership team
```
````

### contents

Section list with real page numbers, built from the dividers. In a Deck it is the agenda. Takes no fields.

- **Formats:** portrait and landscape

No fields.

````markdown
```griffe contents
```
````

### first

First page of templates without a cover. A compact masthead printing the title and date from the front matter, plus the fields of its variant; the markdown that follows starts on the same page.

- **Formats:** portrait
- **Flow:** markdown written after the block continues on this page

**variant: brief** — Brief

| Field | Type | Limit | Required |
|---|---|---|---|
| `for` | string |  |  |
| `from` | string |  |  |
| `lead` | prose | ≤ 40 words |  |

- `for`: the reader, e.g. Maria Santos, Chief Executive
- `from`: the author and organisation
- `lead`: the recommendation or answer, in one or two sentences

**variant: letter** — Letter to a named person

| Field | Type | Limit | Required |
|---|---|---|---|
| `to` | list | 1–6 items | yes |
| `subject` | text | ≤ 14 words |  |
| `sender` | list | ≤ 5 items |  |
| `signature` | mapping |  | yes |
| `signature.name` | string |  | yes |
| `signature.role` | string |  |  |

- `to`: name, organisation, address lines
- `sender`: the sender's lines at the top right: organisation, address, email, web. Leave out to print the brand's own letterhead

**variant: memo** — Internal memo

| Field | Type | Limit | Required |
|---|---|---|---|
| `to` | list | 1–8 items | yes |
| `from` | string |  | yes |
| `cc` | list | ≤ 8 items |  |
| `subject` | text | ≤ 14 words | yes |

**variant: handout** — Handout

| Field | Type | Limit | Required |
|---|---|---|---|
| `session` | string |  | yes |
| `lead` | prose | ≤ 40 words |  |

- `session`: workshop or course name

````markdown
```griffe first
variant: brief
for: Maria Santos, Chief Executive
from: Tomás Reis, Bluewaves
lead: Adopt the single-owner rule at two pilot sites in December, then everywhere from March if closing times fall.
```
````

````markdown
```griffe first
variant: letter
to:
  - Maria Santos
  - Northwind Cooperative
  - Rua do Norte 12, 2655 Ericeira
subject: Confirming the field study
signature:
  name: Tomás Reis
  role: Founder, Bluewaves
```
````

````markdown
```griffe first
variant: memo
to: [Leadership team]
from: Operations
cc: [Site leads]
subject: New one-page note template
```
````

````markdown
```griffe first
variant: handout
session: Decision practice, workshop 1
lead: Today we map one real decision from question to record.
```
````

### divider

Opens a section in Report and Deck. Numbered automatically. Must be followed by at least one content page; body text is one of them.

- **Formats:** portrait and landscape

**variant: solid** — default

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words | yes |
| `lead` | prose | ≤ 25 words |  |

**variant: image** — a photograph for this section

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words | yes |
| `lead` | prose | ≤ 25 words |  |
| `image` | image |  | yes |
| `alt` | alt |  | yes |

````markdown
```griffe divider
variant: solid
title: How teams decide
lead: Three patterns that separate fast teams from stuck ones.
```
````

````markdown
```griffe divider
variant: image
title: What to change
image: assets/portrait.jpg
alt: Hands sorting printed notes on a workshop table
```
````

### back

Last page. Closing line, contact and legal text. The colophon is added automatically.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `closing` | text | ≤ 20 words (≤ 6 landscape) |  |
| `contact` | list | ≤ 6 items (≤ 3 landscape) |  |
| `legal` | prose | ≤ 60 words (≤ 12 landscape) |  |

- `contact`: one line each: organisation, email, phone, address

````markdown
```griffe back
closing: Thank you for your trust.
contact:
  - Bluewaves
  - hello@bluewaves.boutique
legal: This report is confidential and intended for the Northwind board.
```
````

### text

Landscape counterpart of body text. A headline and at most 80 words.

- **Formats:** landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 14 words (≤ 10 landscape) | yes |
| `text` | prose | ≤ 80 words (≤ 28 landscape) | yes |
| `exhibit` | mapping |  |  |
| `exhibit.image` | image |  | yes |
| `exhibit.alt` | alt |  | yes |
| `exhibit.caption` | text | ≤ 20 words (≤ 5 landscape) |  |

````markdown
```griffe text
title: Ownership comes first
text: Decisions stall where ownership is shared and nobody holds the final word. The fastest teams name one owner before the meeting starts.
```
````

### feature

Editorial only. Opening composition with headline, lead and image; in portrait the text that follows starts on this page.

- **Formats:** portrait and landscape
- **Flow:** markdown written after the block continues on this page

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 8 landscape) | yes |
| `lead` | prose | ≤ 45 words (≤ 16 landscape) | yes |
| `image` | image |  | yes |
| `alt` | alt |  | yes |

````markdown
```griffe feature
title: Notes from the harbour
lead: Eighteen months with the teams who load, sail and repair, and what they taught us.
image: assets/harbour.jpg
alt: A quiet harbour at dawn, boats moored in still water
```
````

### summary

Key findings as numbered sentences. Figures belong on numbers.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words | yes |
| `items` | list | 3–6 items (≤ 3 landscape), each ≤ 28 words (≤ 14 landscape) | yes |

````markdown
```griffe summary
title: What we found
items:
  - Decisions stall wherever ownership is shared.
  - Teams that write their reasoning first decide in half the time.
  - Most rework traces back to a decision that was never recorded.
```
````

### statement

One sentence given a page of its own. At most one per section.

- **Formats:** portrait and landscape

**variant: thesis** — our own claim

| Field | Type | Limit | Required |
|---|---|---|---|
| `text` | text | ≤ 30 words (≤ 18 landscape) | yes |

**variant: quote** — someone else's words

| Field | Type | Limit | Required |
|---|---|---|---|
| `text` | text | ≤ 30 words (≤ 18 landscape) | yes |
| `attribution` | mapping |  | yes |
| `attribution.name` | string |  | yes |
| `attribution.role` | string |  |  |

- `text`: the words only, without quotation marks
- `attribution.name`: the person's name, or their role when anonymous

````markdown
```griffe statement
variant: quote
text: We never lacked information. We lacked someone whose job it was to decide.
attribution:
  name: Site lead
  role: Northwind Field Operations
```
````

````markdown
```griffe statement
variant: thesis
text: Decide once, write it down, move on.
```
````

### appendix

Reference material at the end of a Report. Sources and method are written as markdown after the block; a glossary is written in the block. Several appendices may follow each other.

- **Formats:** portrait
- **Flow:** markdown written after the block continues on this page
- **May repeat:** two in a row are allowed

**variant: sources** — references; write them after the block as a numbered list

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 6 words | yes |

**variant: method** — how the work was done; write it after the block as markdown

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 6 words | yes |

**variant: glossary** — terms and definitions

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 6 words | yes |
| `terms` | list | 2–80 items | yes |
| `terms[].term` | string |  | yes |
| `terms[].definition` | prose | ≤ 50 words | yes |

````markdown
```griffe appendix
variant: sources
title: Sources
```
````

````markdown
```griffe appendix
variant: glossary
title: Glossary
terms:
  - term: Decision owner
    definition: The one person who makes the final call.
  - term: Pre-read
    definition: The one-page note circulated a day before the meeting.
```
````

### figure

A chart or diagram that needs full width. The title is the takeaway, written as a sentence. Photographs belong on image.

- **Formats:** portrait and landscape

**variant: single** — one exhibit

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 15 words (≤ 10 landscape) | yes |
| `image` | image |  | yes |
| `alt` | alt |  | yes |
| `source` | text | ≤ 25 words (≤ 10 landscape) |  |

**variant: pair** — two exhibits read side by side

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 15 words (≤ 10 landscape) | yes |
| `figures` | list | 2–2 items | yes |
| `figures[].image` | image |  | yes |
| `figures[].alt` | alt |  | yes |
| `figures[].caption` | text | ≤ 12 words (≤ 8 landscape) | yes |
| `source` | text | ≤ 25 words (≤ 10 landscape) |  |

````markdown
```griffe figure
variant: single
title: Decisions with one owner close in half the time
image: assets/chart.yaml
alt: Bar chart of median days to close a decision, 9 shared against 4 with one owner
source: Northwind decision log, 2025–2026
```
````

````markdown
```griffe figure
variant: single
title: Four stages; the pilot is where the practice proves itself
image: assets/diagram.yaml
alt: Flow diagram of four stages, from listening to hand over, with the pilot highlighted
```
````

````markdown
```griffe figure
variant: pair
title: Harbour decides faster and redoes less
figures:
  - image: assets/chart.svg
    alt: Median closing days by site, Harbour lowest at 4
    caption: Median days to close
  - image: assets/chart.svg
    alt: Share of rework by site, Harbour lowest
    caption: Share of rework
source: Northwind decision log, 2025–2026
```
````

### image

A full-bleed photograph, a breathing page. At most one per section. Charts and diagrams belong on figure.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `image` | image |  | yes |
| `alt` | alt |  | yes |
| `caption` | text | ≤ 20 words (≤ 8 landscape) |  |

- `caption`: on a slide, only beside a portrait photograph: a landscape one fills the slide without a caption

````markdown
```griffe image
image: assets/harbour.jpg
alt: A quiet harbour at dawn, boats moored in still water
```
````

````markdown
```griffe image
image: assets/workshop.jpg
alt: Hands sorting printed notes on a workshop table
caption: Preparing the one-page note.
```
````

### numbers

Headline figures, each with a label and, when known, a source. Findings written as sentences belong on summary.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 9 landscape) | yes |
| `items` | list | 3–6 items (≤ 4 landscape) | yes |
| `items[].value` | string | ≤ 7 chars | yes |
| `items[].label` | text | ≤ 10 words (≤ 6 landscape) | yes |
| `items[].source` | text | ≤ 15 words (≤ 5 landscape) |  |

- `items[].value`: €4.2m, 37%, 1,200

````markdown
```griffe numbers
title: Where the time goes
items:
  - value: 46%
    label: of meetings end without a decision
    source: Meeting audit, n = 312
  - value: 9 days
    label: median wait when decisions are shared
  - value: 2.25×
    label: faster when one person decides
    source: 9 days against 4
```
````

### matrix

Items positioned on two axes, such as effort and effect. Risks with scores and areas are a map, the terrain diagram of a figure page. For choosing between alternatives, use options.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 12 words (≤ 9 landscape) | yes |
| `x` | mapping |  | yes |
| `x.label` | string | ≤ 3 words (≤ 1 landscape) | yes |
| `x.low` | string | ≤ 2 words (≤ 1 landscape) | yes |
| `x.high` | string | ≤ 2 words (≤ 1 landscape) | yes |
| `y` | mapping |  | yes |
| `y.label` | string | ≤ 3 words (≤ 1 landscape) | yes |
| `y.low` | string | ≤ 2 words (≤ 1 landscape) | yes |
| `y.high` | string | ≤ 2 words (≤ 1 landscape) | yes |
| `items` | list | 2–16 items (≤ 4 landscape) | yes |
| `items[].label` | string | ≤ 4 words (≤ 2 landscape) | yes |
| `items[].x` | int | 1–size | yes |
| `items[].y` | int | 1–size | yes |
| `items[].highlight` | bool |  |  |
| `note` | text | ≤ 25 words (≤ 10 landscape) |  |

- `x`: horizontal axis; low is printed at position 1, high at the last position
- `y`: vertical axis; position 1 is the bottom
- `items[].highlight`: the one item the note talks about; it alone carries the accent

**variant: 2x2** — two levels per axis

**variant: 3x3** — three levels per axis

**variant: 4x4** — four levels per axis (paper and Pocket only)

````markdown
```griffe matrix
variant: 3x3
title: Risks of the rollout
x: { label: Likelihood, low: Low, high: High }
y: { label: Impact, low: Low, high: High }
items:
  - { label: Owners overloaded, x: 2, y: 3, highlight: true }
  - { label: Log lags, x: 3, y: 2 }
  - { label: Paperwork creep, x: 1, y: 2 }
note: Overloaded owners are the risk to watch.
```
````

### table

Structured data in columns. In portrait it breaks across pages with repeated headers; on a slide it holds at most 4 rows and 4 columns. Entries with prose belong on list.

- **Formats:** portrait and landscape
- **May repeat:** two in a row are allowed

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 12 words (≤ 9 landscape) | yes |
| `columns` | list | 2–8 items (≤ 4 landscape), each ≤ 4 words (≤ 2 landscape) | yes |
| `rows` | list | 1–200 items (≤ 4 landscape), cells ≤ 12 words (≤ 2 landscape) | yes |
| `records` | bool |  |  |
| `of` | int | 1–1000000 |  |
| `source` | text | ≤ 25 words (≤ 10 landscape) |  |

- `rows`: one list per row, one cell per column; numbers are right-aligned automatically; – where there is no value
- `records`: true sets a wide table as records: one entry under its rule, named by its first column, each value under its column's name
- `of`: how many rows there are in all, when the table shows some of them: the line under it then opens with “10 of 50 shown”

````markdown
```griffe table
title: Decisions by site, 2025–2026
columns: [Site, Decisions, Median days, In meeting]
rows:
  - [Harbour, 142, 4, 78%]
  - [Field, 98, 9, 44%]
source: Northwind decision log
```
````

### timeline

Dated phases or milestones. Without dates, use steps.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 9 landscape) | yes |
| `items` | list | 3–6 items (≤ 4 landscape) | yes |
| `items[].date` | string | ≤ 16 chars | yes |
| `items[].title` | text | ≤ 5 words (≤ 4 landscape) | yes |
| `items[].text` | prose | ≤ 20 words (≤ 8 landscape) |  |

- `items[].date`: a short label: 2027-03, Mar 2027, Q2 2027, Week 1-4

````markdown
```griffe timeline
title: Rollout
items:
  - date: Dec 2026
    title: Pilot at two sites
    text: Field and Depot test the practice.
  - date: Mar 2027
    title: All sites
  - date: Jun 2027
    title: First audit
```
````

### steps

Stages of a method, no dates. Future work with owners belongs on actions.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 6 landscape) | yes |
| `items` | list | 3–6 items (≤ 4 landscape) | yes |
| `items[].title` | text | ≤ 5 words (≤ 4 landscape) | yes |
| `items[].text` | prose | ≤ 24 words (≤ 10 landscape) | yes |

````markdown
```griffe steps
title: Three changes, in order
items:
  - title: Name one owner
    text: Every decision gets a single owner, named in the invitation.
  - title: Write it first
    text: The owner circulates a one-page note a day ahead.
  - title: Record the call
    text: The decision and its reasons are logged the same day.
```
````

### options

Two or three alternatives compared on the same criteria.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 6 landscape) | yes |
| `criteria` | list | 2–4 items (≤ 3 landscape), each ≤ 4 words (≤ 1 landscape) | yes |
| `items` | list | 2–3 items | yes |
| `items[].name` | string | ≤ 4 words (≤ 2 landscape) | yes |
| `items[].summary` | prose | ≤ 20 words (≤ 3 landscape) | yes |
| `items[].values` | list | each ≤ 6 words (≤ 2 landscape) | yes |
| `items[].recommended` | bool |  |  |

- `items[].summary`: what the option is; how options differ goes in values

````markdown
```griffe options
title: Three ways to engage
criteria: [Duration, Sites, Price]
items:
  - name: Essential
    summary: Designed with you.
    values: [8 weeks, 1 site, "€38,000"]
  - name: Practice
    summary: Design, pilot, rollout.
    values: [6 months, 4 sites, "€96,000"]
    recommended: true
```
````

### list

A ruled list of entries, each with a meta line, title and short excerpt. Columns of data belong on table.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 9 landscape) | yes |
| `items` | list | 2–24 items (≤ 3 landscape) | yes |
| `items[].meta` | string | ≤ 8 words (≤ 5 landscape) |  |
| `items[].title` | text | ≤ 12 words (≤ 5 landscape) | yes |
| `items[].text` | prose | ≤ 40 words (≤ 10 landscape) |  |

````markdown
```griffe list
title: Field notebooks
items:
  - meta: Notebook 3 · March 2026
    title: The pause before the answer
    text: What people say after the meeting, never in the minutes.
  - meta: Notebook 4 · April 2026
    title: Two owners, no decision
```
````

### profiles

People with name, role and short bio. Portraits for all or for none.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words (≤ 5 landscape) | yes |
| `people` | list | 2–6 items (≤ 4 with portraits) | yes |
| `people[].name` | string | ≤ 4 words (≤ 2 landscape) | yes |
| `people[].role` | string | ≤ 8 words (≤ 2 landscape) | yes |
| `people[].bio` | prose | ≤ 40 words (≤ 8 landscape, 4 with three or more portraits or five or six people) |  |
| `people[].image` | image |  |  |
| `people[].alt` | alt |  |  |

````markdown
```griffe profiles
title: The team
people:
  - name: Tomás Reis
    role: Founder, Bluewaves
    bio: Board advisor; leads decision and governance programmes.
    image: assets/portrait.jpg
    alt: Portrait of Tomás Reis, half smiling, in a light linen shirt
  - name: Léa
    role: Master Shaper
    bio: Designs the working rituals and coaches the teams.
    image: assets/portrait.jpg
    alt: Portrait of Léa in a black knit, against grey
```
````

### case

One reference engagement. At most two per Proposition.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 10 words (≤ 9 landscape) | yes |
| `client` | string |  |  |
| `context` | prose | ≤ 50 words (≤ 10 landscape, 6 beside an exhibit) | yes |
| `action` | prose | ≤ 50 words (≤ 10 landscape, 6 beside an exhibit) | yes |
| `result` | prose | ≤ 50 words (≤ 10 landscape, 6 beside an exhibit) | yes |
| `exhibit` | mapping |  |  |
| `exhibit.image` | image |  | yes |
| `exhibit.alt` | alt |  | yes |
| `exhibit.caption` | text | ≤ 12 words (≤ 4 landscape) |  |
| `exhibit.source` | text | ≤ 12 words (≤ 4 landscape) |  |

````markdown
```griffe case
title: Decisions that close in five days
client: A retail cooperative
context: Decisions bounced between regions and the centre for 14 days.
action: One owner per decision and a shared log, coached.
result: Closing fell to 5 days, and rework by a third.
```
````

### investment

Proposition only. Fees, phases, terms and validity.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words (≤ 5 landscape) | yes |
| `phases` | list | 1–4 items (≤ 4 landscape) | yes |
| `phases[].name` | string | ≤ 4 words (≤ 2 landscape) | yes |
| `phases[].fee` | string | ≤ 12 chars | yes |
| `phases[].text` | prose | ≤ 15 words (≤ 3 landscape) |  |
| `total` | string | ≤ 14 chars |  |
| `terms` | prose | ≤ 40 words (≤ 12 landscape) |  |
| `valid_until` | date |  | yes |

````markdown
```griffe investment
title: Investment
phases:
  - { name: Listen, fee: "€18,000" }
  - { name: Shape, fee: "€22,000" }
  - name: Pilot
    fee: €31,000
    text: Two sites.
total: €71,000
terms: Excluding VAT. Travel at cost. 30% at signature, the rest by phase.
valid_until: 2026-12-31
```
````

### actions

Next steps with owner and date. The call to action of a Proposition or Deck.

- **Formats:** portrait and landscape

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words (≤ 5 landscape) | yes |
| `items` | list | 2–6 items (≤ 4 landscape) | yes |
| `items[].action` | text | ≤ 10 words (≤ 7 landscape) | yes |
| `items[].owner` | string | ≤ 4 words (≤ 2 landscape) | yes |
| `items[].date` | string | ≤ 16 chars | yes |

- `items[].date`: a short label: 2026-11-20, 20 Nov 2026, Within 2 days

````markdown
```griffe actions
title: Next steps
items:
  - action: Appoint owners for the twelve open decisions
    owner: Leadership team
    date: 2026-11-20
  - action: Publish the one-page note template
    owner: Operations
    date: 27 Nov 2026
```
````

### exercise

Handout only. Prompt, instructions and space to answer.

- **Formats:** portrait

| Field | Type | Limit | Required |
|---|---|---|---|
| `title` | text | ≤ 8 words | yes |
| `prompt` | prose | ≤ 30 words | yes |
| `instructions` | list | ≤ 3 items, each ≤ 12 words |  |
| `lines` | int | 0–8 |  |

- `lines`: ruled answer lines, 8 when omitted; 0 for an open space

````markdown
```griffe exercise
title: Map one decision
prompt: Pick a decision your team made last month. Who owned it, and where is it written down?
instructions:
  - Write the decision in one sentence.
  - Name the person who made the final call.
lines: 8
```
````
