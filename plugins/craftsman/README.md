# Craftsman

> **Guide and show, don't tell and control.**

A lean development flow for frontier coding agents. Nine skills carry a piece of work from
the first idea to a finished, delivered change: brainstorm, specify, plan, implement,
verify, review, fix and finish, with init to set a project up. Every verdict comes from an
exit code (a test, a linter, a build), never from the agent's own assessment, and every
decision lands in files the next session can read: `SPEC.md`, `PLAN.md`, `ADR.md` and the
project's constitution, `AGENTS.md`.

## Skills

| Skill | Use it to |
|---|---|
| `craftsman-init` | Set up the flow in a new or existing project: constitution, ledgers, gates |
| `craftsman-brainstorm` | Open a design space and converge on one direction |
| `craftsman-specify` | Turn intent into checkable acceptance criteria |
| `craftsman-plan` | Break a frozen spec into batches of small tasks |
| `craftsman-implement` | Do one task, test first |
| `craftsman-verify` | Prove a task is done with fresh evidence |
| `craftsman-review` | Judge whether finished work is good |
| `craftsman-fix` | Repair a defect at its root cause |
| `craftsman-finish` | Close a series of batches as delivered work |

## Install

```sh
/plugin marketplace add bluewaves-creations/bluewaves-skills
/plugin install craftsman@bluewaves
```

Any other agent that reads Agent Skills: `npx skills@1.10.1 add bluewaves-creations/bluewaves-skills`.

## What it runs, sends and fetches

Craftsman is instructions only: it ships no script, starts no server and makes no network
call of its own.

| What | When | Where |
|---|---|---|
| Your project's own commands: tests, linters, type checkers, builds | Verifying a task, as your `AGENTS.md` declares them | Your machine |
| `git` (status, diff, log, commit) | Recording each task and batch | Your repository; it never pushes unless you ask |
| Reading official documentation pages | Planning and implementing, to use current APIs | The sites your project's documentation list names |

Nothing is sent anywhere else, and no data is collected.

## Licence

Apache License 2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)). Made by
[Bluewaves](https://bluewaves.boutique); its page on the house's site:
[bluewaves.boutique/fashion-week/craftsman](https://bluewaves.boutique/fashion-week/craftsman/). Source and issues:
[github.com/bluewaves-creations/bluewaves-skills](https://github.com/bluewaves-creations/bluewaves-skills).
