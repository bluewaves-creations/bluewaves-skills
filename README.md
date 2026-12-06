# Bluewaves Skills

[![Gates](https://github.com/bluewaves-creations/bluewaves-skills/actions/workflows/gates.yml/badge.svg)](https://github.com/bluewaves-creations/bluewaves-skills/actions/workflows/gates.yml) [![License: Apache 2.0](https://img.shields.io/badge/license-Apache_2.0-blue)](LICENSE)
[![craftsman version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbluewaves-creations%2Fbluewaves-skills%2Fmain%2Fplugins%2Fcraftsman%2F.claude-plugin%2Fplugin.json&query=%24.version&label=craftsman&color=0B3D91)](plugins/craftsman) [![fusion version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbluewaves-creations%2Fbluewaves-skills%2Fmain%2Fplugins%2Ffusion%2F.claude-plugin%2Fplugin.json&query=%24.version&label=fusion&color=0B3D91)](plugins/fusion) [![griffe-studio version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fbluewaves-creations%2Fbluewaves-skills%2Fmain%2Fplugins%2Fgriffe-studio%2F.claude-plugin%2Fplugin.json&query=%24.version&label=griffe-studio&color=0B3D91)](plugins/griffe-studio)
[![Claude Code plugin marketplace](https://img.shields.io/badge/Claude_Code-plugin_marketplace-D97757?logo=claude&logoColor=white)](https://code.claude.com/docs/en/plugin-marketplaces) [![Agent Skills](https://img.shields.io/badge/Agent_Skills-open_standard-111827)](https://agentskills.io) [![npx skills](https://img.shields.io/badge/npx_skills-add-000000?logo=vercel&logoColor=white)](https://github.com/vercel-labs/skills)

> Bluewaves' open skill suites, for Claude Code and every agent that reads Agent Skills.
> Craftsman, Fusion and Griffe Studio.

Apache 2.0 ([LICENSE](LICENSE)). Each plugin carries its own LICENSE and NOTICE.

---

## Install

**Claude Code**

```sh
/plugin marketplace add bluewaves-creations/bluewaves-skills
/plugin install craftsman@bluewaves
/plugin install fusion@bluewaves
/plugin install griffe-studio@bluewaves
```

**Any agent** (Codex, Cursor, Gemini CLI, opencode… through the [Vercel skills CLI](https://github.com/vercel-labs/skills))

```sh
npx skills add bluewaves-creations/bluewaves-skills                    # pick skills interactively
npx skills add bluewaves-creations/bluewaves-skills -s craftsman-init craftsman-brainstorm craftsman-specify craftsman-plan craftsman-implement craftsman-verify craftsman-review craftsman-fix craftsman-finish -g
npx skills add bluewaves-creations/bluewaves-skills -s fusion-intake fusion-librarian fusion-planner fusion-analyst fusion-converter -g
npx skills add bluewaves-creations/bluewaves-skills -s griffe-studio -g
```

**Versions.** Every plugin carries a year version, as Apple does: 27.0.0 is the 2027 line,
its minor and patch numbers counting features and fixes within the year. Each release is
tagged `{plugin}-v{version}` (`fusion-v27.0.0`); the earlier tags stay.

**Updating.** A plugin reaches you when its version changes. Refresh the marketplace first;
`plugin update` alone only reads the listing you already have:

```sh
claude plugin marketplace update bluewaves
claude plugin update craftsman@bluewaves
claude plugin update fusion@bluewaves
claude plugin update griffe-studio@bluewaves
npx skills update            # skills added through the Vercel CLI
```

## Plugins

| Plugin | Skills | For |
|---|---|---|
| **craftsman** | `craftsman-init` · `craftsman-brainstorm` · `craftsman-specify` · `craftsman-plan` · `craftsman-implement` · `craftsman-verify` · `craftsman-review` · `craftsman-fix` · `craftsman-finish` | A lean development flow for frontier coding agents: a ≤ 100-line constitution, nine sharp skills, verdicts by exit code |
| **fusion** | `fusion-intake` · `fusion-librarian` · `fusion-planner` · `fusion-analyst` · `fusion-converter` | A working environment for knowledge an agent keeps honest: buckets of plain markdown with a ledger, where every document arrives losslessly, is filed and linked, and feeds plans and reports; and its conversion engine for any document, no bucket needed |
| **griffe-studio** | `griffe-studio` | Designed, print-quality PDF documents from one markdown file: seven templates, four formats, every page checked against a measured design standard |

Every name starts with its family, so a flat `~/.agents/skills` stays readable.

### Craftsman

> **Guide and show, don't tell and control.**

Start a project with **craftsman-init** ("init craftsman"). It writes a constitution
(`AGENTS.md`, with `CLAUDE.md` linked to it) and the ledgers `SPEC.md`, `PLAN.md` and
`ADR.md`, then routes every step through its Flow table: brainstorm → specify → plan →
implement → verify → review → finish, with fix for defects. Everything an agent loads every
session (the constitution and the nine skill descriptions) stays under 2000 tokens.

**Upgrading from Craftsman 2.** Version 3.0.0 renames the skills (table below).

1. Remove the old copies Craftsman 2's installer left, so no agent routes work to them (the
   old installer wrote to `~/.agents/skills`, or to a project's `.agents/skills` with
   `--project`):
   ```sh
   for s in brainstorm craftsman-mode finish fix implement plan review specify verify; do
     rm -rf ~/.agents/skills/$s
   done
   ```
2. Install Craftsman 3 through either channel above.
3. Run **craftsman-init** in each project to refresh its constitution, so its Flow table
   routes to the new names.

### Fusion

A bucket is a folder for one domain of your life or work: `inbox/` to drop things in,
`sources/` keeping every original byte for byte, `library/` and `activities/` holding
summary-first markdown, `output/` for deliverables, and a `LEDGER.md` every change is
signed in. Four skills keep it:

- **fusion-intake**: "process the inbox". Classifies what arrived (new, updated,
  duplicate, conflicting), keeps the original, and converts it: workbooks, csv, docx, odt,
  rtf, pptx and odp through its engine (every cell at its address, every heading and
  table), xlsx, csv, docx and pptx each read by two readers, the rest by one and a second
  where pandoc or LibreOffice is installed; pdf, images and mail page by page for the agent.
- **fusion-librarian**: find, file, tag, link, promote, archive, restructure, reflect.
- **fusion-planner**: activities, horizons, closing what is done.
- **fusion-analyst**: reports, assessments, comparisons and exports into `output/`.

Outside a bucket, a fifth skill:

- **fusion-converter**: "convert this to markdown". Any document, one file or a whole
  folder, to faithful markdown with front matter, through the same engine as intake;
  scanned PDFs and images read page by page by the agent. Written beside the original,
  in a folder you name, or for a batch in `converted/` beside it; never over an existing
  file without your yes. Inside a bucket it converts nothing and hands over to
  fusion-intake.

The skills run the `fusion` CLI (`new`, `check`, `index`, `log`, `today`…). It installs
itself the first time a skill needs it, through [uv](https://docs.astral.sh/uv/), from
this plugin's release tag, so the skills and the CLI always match. LibreOffice is needed
only for legacy office files and html; the skill prints the install command if it is
missing. Start with "make me a Fusion bucket for my studio", or read
[Getting Started](dev/fusion/docs/GETTING-STARTED.md) and the
[Fusion Convention](dev/fusion/SPEC.md).

### Griffe Studio

**griffe-studio** turns one `document.md` into typeset PDFs: "make a board report of
this", "a proposal in A4 and on slides". Seven templates (report, proposition, brief,
letter, deck, handout, editorial) in four formats (A4, US Letter, 16:9, Pocket). The
validator names every fault with its fix; the build reads the finished pages back against
a measured design standard and says what to change.

It needs only [uv](https://docs.astral.sh/uv/), which the skill installs for you if it is
missing; the first build fetches the pinned packages (Typst comes as a wheel, so no system
libraries). The neutral brand is built in. A house brand of your own is kept outside the
skill and named with `--brands` or `GRIFFE_BRANDS`; [docs/brands.md](plugins/griffe-studio/skills/griffe-studio/docs/brands.md)
makes one. The workshop (tests, evals, the design standard) is in
[dev/griffe-studio](dev/griffe-studio/README.md).

## Renamed skills

The suites moved here from their own repositories under family-prefixed names.

| Old name | New name |
|---|---|
| `brainstorm` | `craftsman-brainstorm` |
| `craftsman-mode` | `craftsman-init` |
| `finish` | `craftsman-finish` |
| `fix` | `craftsman-fix` |
| `implement` | `craftsman-implement` |
| `plan` | `craftsman-plan` |
| `review` | `craftsman-review` |
| `specify` | `craftsman-specify` |
| `verify` | `craftsman-verify` |

## Developing

This repository is a Craftsman project: [AGENTS.md](AGENTS.md) is its constitution, with
[SPEC.md](SPEC.md), [PLAN.md](PLAN.md) and [ADR.md](ADR.md) beside it. Every marketplace is
checked from `bluewaves-creations/skills-factory`
(`uv run factory check bluewaves-skills`).

```
plugins/<plugin>/.claude-plugin/plugin.json    what ships, one folder per plugin
plugins/<plugin>/skills/<skill>/               SKILL.md, references/
cli/fusion/                                    the fusion CLI, installed by uv, not by the plugin
plugins/griffe-studio/skills/griffe-studio/    a uv project: its folder is the package, run in place
dev/<suite>/                                   checks, tests and docs, never shipped
```

```sh
bash dev/craftsman/check.sh        # structure, frontmatter, line budgets, Flow ↔ skills
uv run dev/craftsman/budget.py     # always-on tokens, o200k and cl100k, ≤ 2000
(cd cli/fusion && uv run pytest && uv run ruff check && uv run ruff format --check && uv run mypy)
bash dev/fusion/fusion-intake/tests/run.sh   # intake, and doc-converter's legacy suite on the engine
uv run --no-project --with pytest --with pyyaml pytest dev/fusion/fusion-librarian/tests
uv run --no-project --with pytest pytest dev/fusion/bootstrap/tests   # the CLI from a tag, sealed HOME
uv run --project plugins/griffe-studio/skills/griffe-studio --python 3.15 python dev/griffe-studio/tools/test_all.py
python3 dev/griffe-studio/tools/first_build.py   # the installed plugin builds a PDF with uv alone, sealed HOME
```

Each push to main and each pull request runs every gate in GitHub Actions
([`gates.yml`](.github/workflows/gates.yml)), the factory's included. Each week the factory
checks every pin against its latest stable release (`factory currency`);
[`currency.yml`](.github/workflows/currency.yml) runs the same check here on demand. Plugins never bundle
an MCP server and never ship an installer: install through the marketplace or the Vercel
CLI.

Contact: contact@bluewaves.boutique
