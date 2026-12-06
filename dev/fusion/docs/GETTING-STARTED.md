# Getting started

Fusion is a plugin: install its five skills, and the first bucket skill you
use brings the CLI. Then you make your first bucket and start living in it.
Ten minutes, no wizard.

## What you need

- [uv](https://docs.astral.sh/uv/) — installs and runs the CLI. A skill
  installs it for you (user level, no sudo) if it is missing.
- `git` — every bucket is its own repo; `fusion new` runs `git init` and
  the first commit for you (and only warns if git is missing).
- An agent that reads [Agent Skills](https://agentskills.io) — Claude Code,
  Pi, Goose, or whatever comes next.
- Optional: LibreOffice (`soffice` on PATH) — fusion-intake needs it only for
  legacy office files (.doc, .ppt, .key, .pages) and html, and prints the
  install command when it is missing. Workbooks, csv, docx, odt, rtf, pptx
  and odp convert without it; where installed, LibreOffice reads an xls or
  an odp a second time, and pandoc an odt or rtf.

## Install

**Claude Code**

```bash
/plugin marketplace add bluewaves-creations/bluewaves-skills
/plugin install fusion@bluewaves
```

**Any agent** (Codex, Cursor, Gemini CLI, opencode… through the
[Vercel skills CLI](https://github.com/vercel-labs/skills))

```bash
npx skills add bluewaves-creations/bluewaves-skills -s fusion-intake fusion-librarian fusion-planner fusion-analyst fusion-converter -g
```

Four skills, four accountabilities: **fusion-intake** guards what enters,
**fusion-librarian** owns the library, **fusion-planner** runs activities,
**fusion-analyst** builds reports and exports. A fifth, **fusion-converter**,
turns any document outside a bucket into faithful markdown with the same
engine as intake, and needs neither a bucket nor the CLI.

The first time a skill needs the CLI, it runs its `scripts/ensure-fusion.sh`:
uv installs the `fusion` CLI released with the plugin (the same version), and
upgrades an older one. To install it yourself first:

```bash
uv tool install --force "git+https://github.com/bluewaves-creations/bluewaves-skills@fusion-v27.0.1#subdirectory=cli/fusion"
fusion --version
```

The CLI is the notary: it records (ledger), registers (hub, manifest,
indexes), checks (the convention), and composes your day. It never judges —
that's the skills' job.

## Your first bucket

A bucket is a life-domain — personal, your studio, one per company. Few and
bold. Each is its own git repo, private by construction.

```bash
fusion new ~/buckets/personal --kind personal \
  --description "Home base: admin, health, house, money."
```

That scaffolds six zones (`inbox/ sources/ library/ activities/ workbench/
output/`), writes `BUCKET.md`, opens the ledger, and registers the bucket in
the hub (`~/.fusion/hub.md`) — the one-file map your agent reads to know
your world.

```bash
fusion hub          # your buckets
fusion status       # this bucket at a glance
fusion check        # audit against the convention — 0 errors, carry on
```

## Live in it

**You never file.** Drop anything — a PDF, a spreadsheet, a mail export —
into `inbox/` and tell your agent to run intake. The gate classifies it
(new, updated, duplicate, conflicting), preserves the original byte-for-byte
under `sources/`, converts it losslessly to markdown in the library, and
signs the ledger. You judge; it operates; the files remember.

It looks like this:

```
You:    process the inbox
Agent:  Intake report — 3 files.
        contract.pdf     → new        converting
        brochure.pdf     → duplicate  auto-skipped (exact)
        q1-report.xlsx   → updated    supersede q1-report.xlsx — confirm?
You:    yes
Agent:  Admitted, converted, ledger signed, fusion check green.
```

"Process the inbox", "run intake", "archive this", "what's on my plate",
"report on X" — plain words; the skills know their triggers.

Each morning:

```bash
fusion today        # commitments and active work, across every bucket
fusion agenda       # the wider horizon: dated things first
```

And once a week, ask the librarian to **reflect**: it reads the ledger,
proposes prunes and conventions, you judge, it signs `reflected`. That's the
metabolism — the bucket learns.

## When something goes wrong

- `fusion: command not found` — ask any Fusion skill to run (it installs
  the CLI), or run the `uv tool install` line from [Install](#install). uv
  puts it in `~/.local/bin`; add that folder to your PATH if the shell
  still can't see it (`uv tool update-shell` does it for you).
- `fusion check` is red — every code (E1–E8 errors, W1–W8 warnings) is
  defined in [SPEC.md §11](../SPEC.md#11-conformance); the message names
  the file. And a bucket is a git repo: `git diff` shows what changed,
  `git checkout` undoes it. Nothing is unrecoverable.
- `git` was missing when you ran `fusion new` — the bucket scaffolded
  without a repo; install git, then `git init && git add -A && git commit`
  inside the bucket.
- A skill says it could not install the CLI — it prints the exact command;
  exit 3 means you were offline. Run that command when you're back online.

## Staying current

```bash
claude plugin marketplace update bluewaves
claude plugin update fusion@bluewaves
npx skills update            # skills added through the Vercel CLI
```

The new skills carry the new CLI version; the next skill that runs
upgrades `fusion` to match. Nothing else to do.

## Leaving cleanly

```bash
claude plugin uninstall fusion@bluewaves     # or: npx skills remove fusion-intake fusion-librarian fusion-planner fusion-analyst fusion-converter -g
uv tool uninstall fusion-cli
```

Buckets are yours — nothing touches them.

## Where to go next

- [A finished bucket to wander](../examples/README.md) — see the
  convention instantiated before you read it abstract.
- [Buckets everywhere](BUCKETS-EVERYWHERE.md) — migrate a messy folder
  in, sync a bucket between machines, rebuild the hub on a new one,
  track a project whose code lives outside.
- [The convention itself](../SPEC.md) — SPEC.md is the actual product.
- [The CLI, command by command](../../../cli/fusion/README.md).
- [The five skills](../../../plugins/fusion/skills/).
