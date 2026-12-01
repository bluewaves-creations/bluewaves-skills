# Griffe Studio — Engine

> How a document becomes a PDF: Typst 0.15.2, what the build does around it, and the traps met on the way.

---

## Setup

    uv sync

Nothing else. Typst comes as a Python wheel that carries the compiler (`typst==0.15.2`, pinned in `pyproject.toml`);
there are no system libraries to install. The fonts are the brand's own files (its `fonts/` folder): the build
ignores the system's fonts, so a document sets the same on every machine. A brand other than `neutral` lives outside
Griffe and is found through `GRIFFE_BRANDS` or `--brands` (`docs/brands.md`).

## A build

    uv run python core/build.py my-report/document.md                    # every format in the front matter
    uv run python core/build.py my-report/document.md --formats a4       # one format
    uv run python core/build.py my-report/document.md --strict           # a copy note stops the build too

1. **Check.** The validator (`core/document.py`) refuses a document its templates cannot lay out.
2. **Data.** `core/build.py` turns the document into one JSON file a format: the scale, the brand's tokens, the
   templates' own words in the document's language, the pages. Photographs are toned and framed, charts and
   diagrams drawn as SVG for the room they will stand in.
3. **Compile.** Typst compiles `templates/main.typ` on that data, once, as PDF/UA-1. A page measures what it needs
   to know about its content while it is laid out; nothing is read back and laid out again.
4. **Gates.** The audit (`core/audit.py`) and the measure tool (`core/measure.py`) read the finished PDF.

The PDF, its data and a structure file (what is running text, what is a heading) are written to `build/` beside the
document.

## What stops a build, and what does not

| Message | Meaning | Build |
|---|---|---|
| `✗ page N: content is X mm taller than its place` | the page cannot hold it | stops |
| `✗ <drawing>: … runs outside the drawing` | a label too long | stops |
| `✗ <photo>: … prints at N ppi` | too few pixels for its frame | stops |
| `✗ <id> page N: …` | an audit error | stops |
| `· copy: page N: “…”` | a text that sets with a short line | finishes |
| `· thin: page N: …` | a page under a quarter full | finishes |

`--strict` stops on copy notes too; the shipped examples build strictly. A stop names what to change: the copy
first, then the page kind or the template, then the picture (`docs/toolchain.md`).

## The page model

Two kinds of pages (`templates/griffe.typ`). A design page places each element at a grid coordinate: a column, and
a distance from the hang line. A flow page hands running text to Typst, with its notes, figures and tables. On a
phone, lists flow too. Short texts are broken by one routine (`setlines`): even lines for a heading; full lines for
a short block, even ones when full lines would leave a hole.

## Traps

| Trap | What to do |
|---|---|
| A variable named `top`, `bottom`, `left` or `right` hides the alignment | name it otherwise |
| A heading is set 1.4 em by default | set the size inside the show rule |
| Blocks and paragraphs have default spacing | zero both; write every gap |
| PDF/UA refuses a skipped heading level, or a heading with no plain text | level 2 under a page head; the heading holds a string |
| `measure` lays out in unbounded width | measure a block of explicit width |
| A space before a line wider than its column takes a line of its own | move the line's ink (`move`), never push it |
| A decision that depends on its own position can hold two answers | ask where the thing before it ends |
| Footnote rules are ignored inside text | write them at document level |
| A note must stand on its call's page, and can pull a line overleaf | a short paragraph with a note stays whole |
| The compiler keeps what it has set in memory | run long jobs a process each (`tools/jigs.py`) |
| A drawing read back as a picture may use a stand-in font | measure its labels with the brand's fonts |
| Typst is before 1.0 | the version is pinned; an upgrade is its own change, run through the scoreboard |

## Accessibility

Every PDF is compiled as PDF/UA-1: Typst refuses the compile when a rule is not met (headings in order, alternative
text on every image, the document's title and language). An independent validator has not been run.
