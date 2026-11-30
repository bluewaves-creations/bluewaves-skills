# Typst spike

> The bounded test that decided the move from WeasyPrint to Typst (November 2026): its contract, then its results. Kept as the record; the paths and numbers are those of the time.

---

# Part 1: the contract

## Why

After 24 review rounds on WeasyPrint the measured criteria converge and the reviews do not. Two causes: the engine
cannot tell content its own size (so the build renders, inspects and patches up to three times), and the design asks
for things only an eye can judge. This spike tests a different road on one template before anything is migrated.

## Scope

- Two templates: the proposition (`examples/proposition`, `examples/proposition-l`) and, in the extension, the
  report (`examples/report`), same `document.md`, unchanged; a stress document made from the report.
- Formats: A4, Letter, Pocket, 16:9.
- Reused as they are: the parser and validator (`core/document.py`), the scale (`core/scale.py`), the charts
  (`core/charts.py`), photo toning, the audit and measure tools.
- New: `emit.py` (document to data, about one screen per concern), `griffe.typ` (the page model and the pages)
  and `check.py` (one command, one scoreboard, every run logged).
- Changed for both engines: `tools/measure.py` reads a structure file when a build prints no HTML, and resolves
  font names a PDF cut short.

## The page model

Two kinds of pages, and a page is one or the other.

- **Design pages** (cover, summary, key figures, steps, timeline, options, investment, case, people, next steps,
  closing, every slide). Each element is placed at a grid coordinate: a column, and a distance from the hang line.
  Nothing on a design page depends on a measurement taken after layout. The validator's content limits are what
  guarantee the fit.
- **Flow pages** (running text with its notes and figures). Typst sets them: line breaks, page breaks, footnotes.
  We give it parameters (measure, pitch, widows and orphans) and do not correct its result afterwards.

## What is true by construction

These hold because of how a page is written, not because a later pass measured and adjusted:

1. **Scale.** Every size is a role of `core/scale.py`. The templates have no other number for type.
2. **Grid.** Every left edge is `col(n)`; every width is `span(n)`.
3. **Hang line.** Text is set from its cap height (`top-edge: "cap-height"`), so a block placed at the hang line
   starts its ink there, whatever its font or size.
4. **Pitch.** One baseline distance per role.
5. **Top-hung.** Content starts at the hang line and runs down. Space under it is allowed and is not a fault.
6. **Breaks.** Short words stay with the word after them and the last two words stay together (bound in the data);
   a heading sets at the narrowest width that keeps its line count. Running text is Typst's own.
7. **Figures.** A chart is drawn for the slot it is placed in.

## Dropped on purpose

Fill-the-field, optical centring, tiered sense breaks, moving figures after layout, roomy variants, per-pair
alignment corrections. If the pages need one of these to be good, that is a finding of the spike.

## Who judges what

- **The tools** (`tools/audit.py`, `tools/measure.py`) judge correctness: scale, grid, hang, short blocks.
- **Bertrand's eye** judges taste, on contact sheets of both engines side by side.
- **No juror rounds.**

## Exit

One pass to build, one pass to fix what the tools flag, then stop and compare:

| Measure | How |
|---|---|
| Engine size | lines of engine code and stylesheet |
| Build time | seconds per format |
| Correctness | audit errors, measured misses |
| Passes | renders per build |
| Gaps | what Typst could not do |

The decision to migrate, stay, or go hybrid is taken on that table and on the contact sheets.

# Part 2: the results

Read with `docs/toolchain.md`. The fixtures built after the spike showed what its two examples could not: the
templates held for those documents' content, and broke on 57 of 73 combinations of page kind and format somewhere
between the least and the most content the validator allows. They hold on all 73 now. The numbers below are the
spike's own, kept as they were.

## What was built

The proposition (A4, Letter, Pocket, 16:9) and the report (A4, Pocket), from their unchanged `document.md`, plus a
stress document: the report with thirty paragraphs, five figures, two tables and six notes. Twenty page kinds.
Contact sheets of both engines are in `compare/`.

    uv run python tools/check.py "what changed"

One command builds the eight PDFs, audits and measures them, and prints one scoreboard in about five seconds.

## Where it stands

| Measure | Current engine | Typst spike |
|---|---|---|
| Engine code | 3,995 lines | 1,046 lines |
| Page kinds covered | 26 | 20 |
| Build, per format | about 3.2 s | about 0.3 s |
| Layout passes | 2 to 3 renders | 1 compile |
| Audit errors, 8 PDFs | 0 | 0 |
| Measured misses, 8 PDFs | 1 | 3 |
| Accessibility | tagged PDF | PDF/UA-1 enforced |

Two of the spike's three misses are one rule: a next-steps page that uses 20% of its field, which the contract
allows. The third is a short middle line in a phone biography, found once the tools were tested (below). The
current engine's one miss is a short page before a figure in the stress document. The code counts are closer to
like for like than before but still not equal: the spike has no gates beyond fit, no copy notes, six page kinds
fewer.

## The loop

Every run is logged in `tests/log.jsonl` with its note. Nineteen runs took the spike from its first state to here.

| Item | Runs | What it took |
|---|---|---|
| Structure for the measure tool | 1 | a file written from the data |
| Ink on the column line | 5 | scripted lines, a side-bearing table |
| Short last lines | 3 | the same scripted lines, fill mode |
| One item alone on a phone page | 1 | page breaks chosen by script |
| The report: 6 page kinds, tables, notes | 5 | margin notes placed by position |
| Figure too tall for the page foot | 3 | float decided from a fixed mark |

- **Failed compiles: 4 of 19.** Each was my slip in Typst (a key type, a name that hid another, a definition
  order, a skipped heading level). Each error named its cause and was fixed in the next run.
- **Regressions: none that held.** One run made three lines worse. The scoreboard showed it at once, and the
  cause was the measuring tool, not the page (below).
- **No fix needed a second layout pass.** Every rule sits in the page that it governs.

## What the engine answers from inside

These are the things the current engine learns by rendering, reading the result and rendering again.

- **How wide is this line?** Headings and short blocks choose their own breaks from the engine's measure. One
  routine, two modes: even lines for a heading, full lines with a last line of a third or more for a short block.
- **Where does this start its ink?** Each display line moves left by its first letter's side bearing.
- **Where am I on the page?** A margin note places itself on the baseline of its call. A figure learns whether
  the page has room for it and, if not, floats to the next page while the text fills the foot.
- **Does this fit?** A placed stack reports when it is taller than its room.
- **What does this page continue?** The foot line asks where the last head stands.
- **How do these items share pages?** Items are measured and their page breaks chosen, so none stands alone.

## What went wrong, and what it says

- **The measuring tool had a blind spot.** It could not resolve the display face's name as Typst writes it, so it
  read ink as origin and passed headings it could not see. Fixing the page first made the score worse. Tools need
  planted-fault tests: a document with a known fault that the tool must flag.
- **A decision that depends on its own result can hold two answers.** The first float asked where the figure
  stood; once overleaf it had room and stayed there. Asking where the text before it ends fixed it. This is the
  one kind of bug the engine does not report.
- **Typst has defaults to switch off.** Heading size, block spacing, footnote size and where footnote rules may
  be written each cost one run.

## The tools, tested against planted faults

`tools/test_faults.py` plants one known fault at a time in two clean pages and asks the tools for it by name. Its
first run found two more blind spots, in both engines' measurements:

- **Short blocks at small and body size were never measured.** The PDF reader puts each line of generously
  leaded text in a block of its own, so a three-line block arrived as three one-line blocks. Lines are now grouped
  by the column of text they stand in.
- **A page under a head was never checked for stopping short.** The foot check skipped every first page of a
  part.

With both fixed, the current engine's examples show nothing new, and the spike shows one real fault it had hidden:
a biography on a phone page with a short middle line. It is a copy-level fault (the words do not fit that column
without a hole) and the spike has no copy notes yet. The scoreboard now runs the planted-fault test first.

## Not solved, or not tested

- A margin note called on a page's last line runs below the text block. Two notes close together would collide.
- Tables or figures longer than a page. Photographs in running text. The other five templates.
- PDF/UA-1 is Typst's own check at compile time. No independent validator was run.
- Typst is at 0.15 and still changes between releases. The version must be pinned.
- Taste. The pages are plainer than the current ones. That judgement is for the eye, on the contact sheets.

## What I would claim, and what I would not

The remaining faults were closed one at a time, in one to five runs each, without one fix undoing another. On the
current engine the same kinds of fault took rounds and came back. The difference is structural: the engine tells
a page what it needs to know, and the whole check takes seconds.

It is still a young codebase of a thousand lines, written and judged by the same hand. The current engine was
also clean once. What should hold as it grows is the contract: rules where they act, no pass over a finished
layout, one scoreboard.
