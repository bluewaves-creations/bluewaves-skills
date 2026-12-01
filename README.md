# Bluewaves Skills

> Bluewaves' open skill suites, for Claude Code and every agent that reads Agent Skills.
> Craftsman today; Fusion and Griffe Studio next.

Apache 2.0 ([LICENSE](LICENSE)). Each plugin carries its own LICENSE and NOTICE.

---

## Install

**Claude Code**

```sh
/plugin marketplace add bluewaves-creations/skills
/plugin install craftsman@bluewaves
```

**Any agent** (Codex, Cursor, Gemini CLI, opencode… through the [Vercel skills CLI](https://github.com/vercel-labs/skills))

```sh
npx skills add bluewaves-creations/skills                    # pick skills interactively
npx skills add bluewaves-creations/skills -s craftsman-plan -g
```

**Updating.** A plugin reaches you when its version changes. Refresh the marketplace first;
`plugin update` alone only reads the listing you already have:

```sh
claude plugin marketplace update bluewaves
claude plugin update craftsman@bluewaves
npx skills update            # skills added through the Vercel CLI
```

## Plugins

| Plugin | Skills | For |
|---|---|---|
| **craftsman** | `craftsman-init` · `craftsman-brainstorm` · `craftsman-specify` · `craftsman-plan` · `craftsman-implement` · `craftsman-verify` · `craftsman-review` · `craftsman-fix` · `craftsman-finish` | A lean development flow for frontier coding agents: a ≤ 100-line constitution, nine sharp skills, verdicts by exit code |
| **fusion** | | Document conversion *(arriving next)* |
| **griffe-studio** | | Branded PDF reports *(arriving after Fusion)* |

Every name starts with its family, so a flat `~/.agents/skills` stays readable.

### Craftsman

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
dev/<suite>/                                   checks and docs, never shipped
```

```sh
bash dev/craftsman/check.sh        # structure, frontmatter, line budgets, Flow ↔ skills
uv run dev/craftsman/budget.py     # always-on tokens, o200k and cl100k, ≤ 2000
```

Each push to main and each pull request runs every gate in GitHub Actions
([`gates.yml`](.github/workflows/gates.yml)), the factory's included. Plugins never bundle
an MCP server and never ship an installer: install through the marketplace or the Vercel
CLI.

Contact: contact@bluewaves.boutique
