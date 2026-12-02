# Bluewaves — Griffe Studio

> An agent skill that writes and builds designed, print-quality PDF documents. Open source, harness agnostic, for agents on the local computer and in sandboxes.

---

An agent writes one markdown file; Griffe checks it, lays it out and reads the finished pages back. Seven templates, four formats, one neutral brand built in, and any brand of your own kept outside.

> **Sewn in, not printed on.**

```
cd plugins/griffe-studio/skills/griffe-studio                  # from the repository's root: the skill's own folder
uv sync
uv run python core/document.py examples/report/document.md      # check
uv run python core/build.py examples/report/document.md         # build the PDFs (A4 and Pocket)
uv run python core/preview.py examples/report/build/document-a4.pdf   # the pages as one picture
```

Nothing else to install: the layout engine (Typst 0.15.2) comes as a Python wheel, and uv fetches Python 3.11 or later if the machine has none.

## For an agent

`SKILL.md` is the skill: what to do, in which order, and what the build's messages mean. The skill lives in `plugins/griffe-studio/skills/griffe-studio/`, and that folder is exactly what installs: everything else of Griffe, the workshop, lives here in `dev/griffe-studio/` and never ships.

| To install | Do |
|---|---|
| From a release | Unzip `griffe-studio-<version>.zip` into the client's skills folder |
| From this repository | Run the package command (below), then copy `dev/griffe-studio/dist/griffe-studio/` there |

## What is here

Paths from the skill's folder (`plugins/griffe-studio/skills/griffe-studio/`) or the workshop's (`dev/griffe-studio/`); the tools find each in its own.

| Path | Holds | Shipped |
|---|---|---|
| `SKILL.md` | The skill | yes |
| `core/` | The validator, the build, the drawings, the gates, brands, preview | yes |
| `templates/` | The page model (Typst) | yes |
| `brands/neutral/` | The neutral brand | yes |
| `docs/authoring.md`, `pages.md`, `catalogue.md`, `brands.md` | What an agent reads | yes |
| `examples/` | One worked document a template; the workshop's `northwind`, `proposition-l`, `broken` | one a template |
| `docs/engine.md`, `toolchain.md`, `design-standard.md`, `history/` | How it is made, and to which standard | no |
| `tools/`, `tests/` | The workshop: scoreboard, fixtures, test suites | no |
| `shared-images.txt` | The workshop's photographs stored once: each copy a test needs and its single source, copied in by `tools/where.py` before any tool runs (the copies are git-ignored) | no |
| `evals/` | The skill's eval cases and results | no |

## Examples

One worked document per template, all built from the same fictional engagement, each passing its recipe and every gate.

| Template | Example | Formats |
|---|---|---|
| Report | `examples/report`, `examples/northwind` | A4, Pocket |
| Proposition | `examples/proposition` | A4, Letter, Pocket |
| Proposition, landscape | `examples/proposition-l` | 16:9 |
| Brief | `examples/brief` | A4, Letter, Pocket |
| Letter | `examples/letter` | A4, Letter, Pocket |
| Deck | `examples/deck` | 16:9 |
| Handout | `examples/handout` | A4, Letter, Pocket |
| Editorial | `examples/editorial` | A4, Pocket |

`examples/broken` is the opposite: a document with deliberate mistakes, to show what the validator says.

## Brands

The neutral brand is built in. A brand of your own is a folder kept outside Griffe: colours, typefaces, a logo, what it allows. `docs/brands.md` explains how to make and check one.

```
uv run python core/brand.py --new acme --into my-brands
uv run python core/build.py report/document.md --brands my-brands
```

## The workshop

From the repository's root, in the skill's own locked environment (Python 3.15, as `.python-version` here says):

```
uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_all.py   # every test suite (--quick skips the slow ones)
uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/check.py "what changed" --jigs   # the scoreboard and the fixtures
uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/package.py   # the skill, packaged
```

`docs/toolchain.md` explains the parts and the fixtures; `docs/design-standard.md` the bar every page is held to.

## Licence

[Apache 2.0](../../plugins/griffe-studio/skills/griffe-studio/LICENSE) © 2026 Bluewaves. Redistributions carry the [NOTICE](../../plugins/griffe-studio/skills/griffe-studio/NOTICE). The fonts of the neutral brand keep their own licence, the SIL Open Font License (`brands/neutral/fonts/`).
