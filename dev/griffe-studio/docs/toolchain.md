# Griffe Studio — Toolchain

> What the suite is built from, why each part was chosen, how the templates are held to their promise, and what is still open.

---

## The parts

| Part | Choice |
|---|---|
| Authoring | Markdown with YAML blocks |
| Parsing and rules | `core/document.py` |
| Scale and grid | `core/scale.py` |
| Data | one JSON per format |
| Layout | Typst 0.15.2, pinned |
| Brand | a folder, read by `core/brand.py` |
| Charts, diagrams | Python to SVG |
| Photographs | Pillow |
| Correctness | audit and measure on the PDF |
| Reading the PDF | PyMuPDF 1.28, below 2 |
| Trust in the tools | planted-fault tests |
| Trust in the templates | fixtures |
| The loop | one scoreboard, every run logged |
| Taste | contact sheets, read by a person |
| The skill | `SKILL.md`, packaged by `tools/package.py` |

## Why these

- **Typst** answers a page's questions while it lays the page out: how wide a line is, where a point stands,
  whether a block fits. Rules live in the page they govern. It installs through uv as a wheel that carries the
  compiler, so any agent harness that runs `uv run` builds a document with nothing else to set up.
- **JSON between Python and Typst** is a seam both sides can be tested at. The validator guards what goes in; the
  templates never parse text. Every fixture hands pages over at this seam.
- **The tools read the finished PDF** with a different library from the one that made it. A page is not judged by
  the engine that set it. What only the engine can know it says itself: content taller than its place, a text that
  cannot set clean.
- **PyMuPDF stays below 2.** Version 2 ships wheels for fewer platforms (no Intel Mac, no musl Linux) and pulls in
  a machine-learning runtime Griffe never calls. Version 1.28 has neither cost and reads the same pages: the
  scoreboard and the measured criteria are identical under both. Python 3.11 is the least version, so every
  machine resolves the same set of packages (`uv.lock`).
- **Planted faults** keep the tools honest. A tool that cannot see a fault scores a page as clean.
- **Charts stay in Python** because they are the most stable part and are drawn to a slot's exact size.

The move from WeasyPrint is recorded in `docs/history/typst-spike.md`.

## The fixtures

An example says whether one document is right. A fixture holds one kind of work in place and says whether the
template is: the same check, made the same way, on every content the validator lets through. Three of them
(`tools/jigs.py`), each built from a fault that kept coming back in review:

| Fixture | What it holds | What it says |
|---|---|---|
| Ladder | every page kind, least to most content | the rung where a page breaks |
| Lines | every place a short text is set in | how often a text cannot set clean there |
| Flow | running text at a page's foot | what a figure, a note, a table does there |

- **Ladder.** The registry's limits generate each page kind at five rungs, in the four formats. A page that fails
  without saying so is the template's fault. A page that says it cannot hold its content, or a text that cannot
  set clean, is the author's to mend: the build names it. Each page draws its words from a stream of its own, seeded
  by what it is: a field added to one page moves that page's words and no other's, so a count stays comparable
  with its baseline. `--seed=1` draws other words: a clean ladder is clean on its draw, so new work is run on
  several.
- **Lines.** The pages report every place they set a short text in: a size, a face, a column width. Each place is
  then tried with a body of texts of the length it is given. A rate near zero is copy to reword. A high rate is a
  place too narrow for its type: a decision of design, with a number.
- **Flow.** Eight things meet a page's foot at twenty-eight positions each, and a table runs longer than a page.

Their counts are kept in `tests/jigs/baseline.json` and may only fall. Their findings are grouped by cause: one
cause usually shows on many pages, and it is fixed once.

    # from the repository's root, in the skill's own environment
    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/check.py "what changed"          # every example, about twenty seconds
    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/check.py "what changed" --jigs   # and the fixtures, about four minutes
    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/jigs.py ladder --list --sheets   # one fixture, every finding, contact sheets
    uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/check.py "what changed" --accept # take the current layout as the accepted one

Each run of the scoreboard also names the pages that moved since the accepted layout (`tests/accepted.json`), so a
change to a template shows where it landed before any eye is asked.

## How a document that does not fit is handled

Four levers, in the order they are tried. The build's messages name which one applies.

1. **The copy.** A text that cannot set clean in its column gets a copy note; a page that cannot hold its content
   stops the build with the page and the amount over. Shorter words, fewer items.
2. **The template.** Another page kind, or another template, for the same content.
3. **The page itself.** A template is reviewed and adjusted after a first generation, as part of production.
4. **The picture.** A photograph is cropped from its centre to the nearest of the five ratios; when the crop is
   wrong, or the photograph too small for its frame, the image is made again.

So the promise to an author is this: the build lays the document out, or says precisely what to change.

## Rules of the loop

- One change, one run of `check.py`, one note in the log (`tests/log.jsonl`).
- A line that got worse is looked at before anything else is changed.
- A fault is fixed where its cause is: the page, the data, the copy, or the tool that measured it.
- No pass over a finished layout. If a rule seems to need one, the rule is wrong or the page model is.

## The skill

The skill's folder, `plugins/griffe-studio/skills/griffe-studio/`, is the skill as it installs: `SKILL.md` at its root
tells an agent what to do; the engine, the neutral brand, four guides and one example a template sit beside it, and
nothing else (`tools/test_package.py` holds every file git keeps there to the package's list). The workshop lives in
`dev/griffe-studio/`: everything in `tools/` and `tests/`, the standard, these notes. `tools/where.py` names the two
folders, and a path the docs give (`examples/northwind`, `docs/pages.md`) is found in whichever holds it.
`tools/package.py` writes the installable copy and its archive, and refuses to if a shipped guide names a file the
package does not hold.

Whether the skill earns its place is a separate question from whether the pages are right, and it has its own
record in `evals/`: the cases an agent is given, the queries that should and should not load the skill, and the
results by harness and model (`evals/MATRIX.md`). A skill is portable to the pairs it was evaluated on, and to no
others.

## Brands

A brand is data the same toolchain runs on (`docs/brands.md`): `GRIFFE_BRAND=name` runs the scoreboard and the
fixtures in that brand, and keeps the brand's record in the brand's own folder. Three things were learnt from the
first three brands, and are now how every brand is treated:

- **A font's own tables are not evidence.** Cap heights are measured from the H (`core/metrics.py`): two of five
  families declare one their capitals do not have, by up to 7% of the size.
- **A character the brand's faces do not hold** would be set in a fallback font without a word. The validator names
  every one with its line before a build, and the audit stops on one that reaches the page (T4). The suite's own arrow (a matrix's axis names) is left out for a face that has none.
- **A face without superior letters** sets a note's mark as the text's letter at six tenths of its size; the audit
  knows it (T1).

Another typeface moves the counts of the fixtures a little (a wider face fills a narrow cell sooner) and no page
kind fails in a new way. The same items stay open in every brand.

## Open on the board

- Slide kinds with narrow cells (summary, steps, options, entries, a case with its exhibit) refuse the longest
  content the validator lets through. The build stops and names the page; the limits could be lowered instead.
- A matrix with several items in one cell can set two labels over each other; the build stops on it (a drawing's
  gate, or the audit), and the remedy is the author's: fewer items a cell, or shorter labels.
- In the neutral brand no cell of the ladder fails without saying so. In a brand whose labels are tracked wider,
  one does: on a slide, a table's column heads of two words break one word a line, which the tool counts as a
  short line (Q3, Q4) and the page does not report.
- Places where more than a tenth of the texts they are given cannot set clean are counted by the lines fixture.
  Nearly all are narrow cells: three columns on paper, a quarter of a slide. Each says so with a copy note.
- On a phone, a long paragraph whose last line calls a footnote can still lose that line to the next page (a
  short one is kept whole).
- On a phone, the running-text fixture finds a few more short lines and early page ends in other typefaces than
  in the neutral one (a subhead, a table or a note at the foot of a page): the same weakness, met at other positions.
- Thin pages are shown and not counted: content hangs from the top.
- PDF/UA-1 is checked by Typst at compile time. An independent validator has not been run.

## Risks kept in view

- Typst is before 1.0 and its syntax changes between releases: the version is pinned and upgrades are their own
  change, run through the scoreboard.
- The Python wheel is maintained by the community. The compiler's own command line takes the same inputs, so
  `core/build.py` can call it instead.
