# Griffe Studio

> **Sewn in, not printed on.**

Designed, print-quality PDF documents from one markdown file. Write the content with a short
front matter; Griffe lays it out in one of seven templates (report, proposition, deck,
editorial, brief, letter, handout) and four formats (A4, US Letter, 16:9 slides and a
phone-sized pocket page), draws charts and diagrams from data, limits, plans and risk maps
included, and checks the result: a validator names every fault with its line and its fix, and
every page is measured against a written design standard. A neutral brand is built in; your own brand stays in a folder of
yours.

## Skill

| Skill | Use it to |
|---|---|
| `griffe-studio` | Write and build a finished PDF document or slide deck, or set up a brand of your own |

## Install

```sh
/plugin marketplace add bluewaves-creations/bluewaves-skills
/plugin install griffe-studio@bluewaves
```

Any other agent that reads Agent Skills: `npx skills@1.12.2 add bluewaves-creations/bluewaves-skills`.
It needs Python 3.11 or later; uv provides it if your machine has none.

## What it runs, installs and fetches

Griffe builds on your machine. It sends no document and no usage data anywhere.

| What | When | Where it comes from |
|---|---|---|
| [uv](https://docs.astral.sh/uv/), at the version `scripts/ensure-uv.sh` pins, installed for your user only (no sudo, no shell profile edited) | First use, if uv is missing | astral.sh (Astral's installer for that release, run only if it matches its recorded sha256), which downloads uv from releases.astral.sh |
| Python packages: Typst (the layout engine), PyMuPDF, Pillow, fontTools, PyYAML, markdown-it-py; every version locked in `uv.lock` and run with `--frozen` | First build | pypi.org and files.pythonhosted.org |
| A Python interpreter, if none suitable is installed | First build | uv's managed Python downloads (github.com, python-build-standalone) |

Fonts (Inter and Newsreader, SIL Open Font License) and the example photographs ship with the
plugin. The people in the examples are fictional and their portraits generated.

## Licence

Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)); the fonts keep their own licence.
Made by [Bluewaves](https://bluewaves.boutique); its page on the house's site:
[bluewaves.boutique/fashion-week/griffe-studio](https://bluewaves.boutique/fashion-week/griffe-studio/). Source and issues:
[github.com/bluewaves-creations/bluewaves-skills](https://github.com/bluewaves-creations/bluewaves-skills).
