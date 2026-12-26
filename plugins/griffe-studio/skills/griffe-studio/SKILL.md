---
name: griffe-studio
description: >-
  Writes and builds designed, print-quality PDF documents and slide decks from content, in one consistent brand,
  with charts and diagrams drawn from data. Use when the user wants a finished document as a PDF or to print:
  something to send a client, present in a meeting, hand to participants or sign, on A4, US Letter, 16:9 or a phone-sized page,
  even if they only ask to make their material look professional or to put it in their brand. Use it too when
  they want a brand of their own set up for such documents. Loading it adds a layout engine with a validator and
  measured checks, so the pages are typeset and verified, not improvised. Not for editing or extracting from an
  existing PDF, filling forms, or producing Word, PowerPoint or web pages.
license: Apache-2.0
compatibility: >-
  Needs Python 3.11 or later and uv (or pip), with network access on first use to fetch the pinned packages. No
  system libraries. Runs locally or in a sandbox on macOS and Linux. Evaluated with Claude Code 2.1 and Claude
  Opus 5.5, Sonnet 5.5 and Haiku 5.5 (dev/griffe-studio/evals/MATRIX.md in bluewaves-creations/bluewaves-skills); other harnesses are untested.
metadata:
  version: "27.4.0"
  syntax: "1"
---

# Griffe Studio

One markdown file goes in, typeset PDFs come out. You write `document.md`; the validator names every fault with its fix; the build lays the document out, then reads the finished pages back and says what to change. Nothing is judged by eye that can be measured.

Run every command from this skill's folder (it is a uv project) and give the document's path. A brand, a document and this skill may live in three different places.

## Workflow

1. **Choose the template and the formats** from the two tables below.
2. **Read the example** of that template, `examples/<template>/document.md`, and in `docs/pages.md` the entry of each page you will use (search `### <page>`): its fields, limits and a worked example.
3. **Write** `<folder>/document.md`, with photographs and chart files in `<folder>/assets/`.
4. **Check** until it prints `ok`. Every issue has its line and its fix; there are no warnings.

   ```bash
   uv run --frozen python core/document.py <folder>/document.md
   ```

5. **Build.** The PDFs are written to `<folder>/build/`, one a format.

   ```bash
   uv run --frozen python core/build.py <folder>/document.md
   ```

6. **Act on what the build prints** (table below), then build again. The document is finished when no `✗` and no `· copy` line is left.
7. **Look at the pages.** This writes one picture of the whole document and prints its path; open it if you can see images.

   ```bash
   uv run --frozen python core/preview.py <folder>/build/document-a4.pdf
   ```

8. **Hand over** the PDFs in `<folder>/build/`, and say which copy notes or thin pages you left, if any.

## Templates

| Template | For | Formats |
|---|---|---|
| `report` | Any substantive document over two pages | a4, letter, pocket |
| `proposition` | Selling an engagement, 6 to 12 pages | a4, letter, pocket, or s169 |
| `brief` | A decision memo of one or two pages | a4, letter, pocket |
| `letter` | Correspondence on letterhead | a4, letter, pocket |
| `deck` | A live presentation | s169 |
| `handout` | Material for participants in a session | a4, letter, pocket |
| `editorial` | Narrative, field notes, storytelling | a4, letter, pocket, or s169 |

Each template is a recipe: which pages, in which order. `docs/pages.md` gives it under the template's name, and the validator refuses any other order.

## Formats

| Format | Page | Read on |
|---|---|---|
| `a4`, `letter` | Portrait | Desktop, tablet, print |
| `pocket` | 100 × 180 mm | A phone |
| `s169` | 16:9 slide | A screen, a room |

One document builds every portrait format it names: `formats: [a4, pocket]`. Slides use other pages, so a 16:9 version is a second document.

## A document

````markdown
---
griffe: 1
template: brief
brand: neutral
formats: [a4, pocket]
lang: en
title: Pilot the single-owner rule at two sites
client: Northwind Cooperative
date: 2026-11-20
---

```griffe first
variant: brief
for: Maria Santos, Chief Executive
from: Tomás Reis
lead: Adopt the rule at Field and Depot in December, and extend it in March if closing times fall.
```

## What we found

A decision with two owners waits for both of them.[^1]

![Decisions with one owner close in half the time](assets/closing-time.yaml "Source: decision log, 2026")

[^1]: 312 decisions logged across four sites.
````

A page is a fenced block whose info string is `griffe` plus the page name, holding YAML fields; a variant is a field. Text outside the blocks is running text. The chart is a YAML file of data, placed like an image:

```yaml
type: bar          # bar, column or line
unit: days
items:
  - { label: Shared ownership, value: 9 }
  - { label: Single owner, value: 4, highlight: true }
```

## What the build prints

| Line | Means | Do |
|---|---|---|
| `document.md:31 …` then `→ …` | The validator refused the document | Apply the fix after the arrow |
| `✗ page 9: content is 6 mm taller than its place` | The page cannot hold it | Shorten, or use the page that holds more |
| `✗ <file>: … runs outside the drawing` | A chart or diagram label is too long | Shorten the label to the number of characters it gives |
| `✗ <photo>: … prints at N ppi` | Too few pixels for its frame | Use a larger photograph, or crop to the ratio the line names |
| `✗ T4 page N: “☐” is set in a fallback font` | The brand's typefaces lack that character (the check names most of them first) | Say it in words |
| `· copy: page N: “…”: … a line stays short` | A short text breaks badly in its column | Reword it by a word or two |
| `· thin: page N: …` | A page holds little | Allowed; add or cut copy if it reads badly, or accept it for good: `thin: <why>` on its block, or on the block the text follows |

When content does not fit, change one of four things, in this order: the copy, the page kind, the template, the picture. Exit code 0 means built, 1 means something to change, 2 means the command was wrong.

## One text

A report that also lives in another file is written once and compared, never corrected twice:

```bash
uv run --frozen python core/text.py document.md --out words.txt   # its plain words, a paragraph a line
uv run --frozen python core/text.py document.md report.md         # each word that differs, with its line in both
```

## Gotchas

- **Nothing is inferred.** An unknown field or page is an error with a suggestion, never ignored. Leave an optional field out when the material has nothing for it; never invent a figure, a date, a name or a source to fill one. When a required field has no material, write the plainest value that is true (`Month 1`, `On confirmation`) and list it in your reply as yours to confirm.
- **Quote YAML values that contain `: ` or `#`**, and any value with a comma inside an inline list: `values: [8 weeks, "€38,000"]`. The validator refuses an unquoted `#` because YAML would drop the rest of the line.
- **Running text uses `##` and `###` only.** After `first`, `feature` and `appendix` it continues on the same page; after any other block it starts a new page, so two short paragraphs between blocks leave a page nearly empty. Write at least half a page, or fold the thought into the block.
- **Slides have no running text.** In an `s169` document every idea is a page (`text`, `numbers`, `steps` …), and most fields take fewer words than on paper; the validator says "at most N on a slide".
- **Charts and diagrams are data, not pictures.** Write a YAML file (`type: bar`, `column`, `line`, or `diagram: flow`, `cycle`, `tree`; for risks `terrain`, a map, `drift`, their moves, `ledger`, their ranking; `levels`, things rated by criteria, `measure`, parts of a total, `span`, work in time; `path`, questions and what to do, `calls`, who alerts whom, `owners`, who owns whom, `causes`, what leads to it; `stair`, step by step from a start to an end, or a level over time, `strata`, what grows and fades, `range`, how far it could go, `profile`, scores against a mark, `signs`, indicators between a stop and an alert; a chart takes a `limit`, a `plan` or a `running` total) and place it wherever an image goes. Griffe draws it for its place in the brand. When a drawing or a table shows some of a longer list, say how many there are in all, `of: 50`, and the page prints “10 of 50 shown”. Do not render charts yourself.
- **Photographs come in five ratios**: 3:2, 4:5, 1:1, 16:9 or 3:4, within 1%. Crop, never stretch; the validator names the nearest ratio. Every image needs `alt` text of three words or more. Photographs are toned to the brand automatically.
- **A page title is short.** It must fit its head: about 40 characters on a phone page. The validator counts the lines in the brand's own typeface and tells you when a title is too long.
- **When the user's own wording is over a limit, adapt it and say so.** Split a long title into `title` and `subtitle` at a natural break, or shorten it; build; then tell the user what you changed. Do not stop to ask: they asked for a document, and they can ask for another wording once they see it.
- **Never type a line break or cite a page number.** Griffe breaks lines, and pages move between formats.
- **A brand may refuse a page.** A brand without photography refuses photographs and says so; use `cover` with `variant: type`, and charts or diagrams.
- **Do not edit `core/` or `templates/` to make one document fit.** The four levers above are the fix; a page that truly cannot hold valid content is a fault to report.
- **The first run downloads packages.** Later runs start in about a second; a build takes a few seconds a format.

## Brands

`brand: neutral` is built in. Any other brand is a folder kept outside this skill and found by name. Name where it is kept on both commands: the folder that holds the brand, or the brand's own skill folder.

```bash
uv run --frozen python core/document.py <folder>/document.md --brands <where-the-brand-is-kept>
uv run --frozen python core/build.py <folder>/document.md --brands <where-the-brand-is-kept>
```

If the validator says a brand is not found, add `--brands`; do not switch to another brand.

To make a brand (colours, typefaces, logo, what it allows), read `docs/brands.md`. It starts with one command, `uv run --frozen python core/brand.py --new <name> --into <folder>`, and ends with the brand's contract check.

## References

| File | Read it when |
|---|---|
| `docs/pages.md` | Always, for the pages you use: fields, limits, examples |
| `docs/authoring.md` | A rule here is not enough: YAML quoting, images, charts, diagrams, body text |
| `docs/catalogue.md` | Unsure which template or page fits the content, or how pages may follow each other |
| `docs/brands.md` | Making, changing or checking a brand |
| `docs/moving-a-report.md` | The report already exists, in Word, PDF or Markdown |
| `docs/long-books.md` | Over about 60 pages |
| `examples/<template>/` | Before writing a document of that template |

## If a command cannot run

- **No uv:** `bash scripts/ensure-uv.sh` installs it for this user (no sudo, no shell profile changed) and prints its path; use that path in place of `uv`. Exit 3 means offline: it prints the install command for the user. Where uv cannot be installed, create a virtual environment and install the pinned packages, then use its Python in place of `uv run --frozen python`.

  ```bash
  python3 -m venv .venv
  .venv/bin/pip install typst==0.15.2 pymupdf==1.28.2 pillow==13.0.0 fonttools==4.69.1 pyyaml==6.0.5 markdown-it-py==4.4.0 mdit-py-plugins==0.8.0
  .venv/bin/python core/build.py <folder>/document.md
  ```

- **No network and no installed packages:** the document can still be written and checked by reading `docs/pages.md`; say that it could not be built, and why.
- **Run from another folder:** `uv run --frozen --project <this-skill-folder> python <this-skill-folder>/core/build.py <folder>/document.md`.
