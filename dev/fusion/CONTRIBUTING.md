# Contributing

The spec is the contribution. Fusion is a convention first
([SPEC.md](SPEC.md)); the CLI and skills in this repository are reference
implementations. That shapes what contributing means here:

## Amend the convention

SPEC.md changes rarely, and only through a versioned change: open an issue
stating the problem the current convention causes (real usage evidence
beats taste), the amendment lands with a version bump and a line in the
spec's history. Vocabulary sets (auroras, ledger verbs, error codes) are
closed on purpose — the bar for widening them is high.

## Improve the reference tools

Bug fixes and capability work on the CLI (`cli/fusion/`) and skills
(`plugins/fusion/skills/`) are welcome as pull requests. House rules: TDD (the suites are the spec's
teeth), `fusion check dev/fusion/examples/crazy-ones` stays at zero errors and zero
warnings, the static checks stay green (`ruff check`, `ruff format`,
strict `mypy` — CI blocks on all three), the four
`references/fusion-conventions.md` stay byte-identical (so do the
`scripts/ensure-*.sh` bootstraps), and single-writer
registers are never hand-edited — not even in tests.

fusion-intake converts through `plugins/fusion/skills/fusion-intake/scripts/engine/`,
doc-converter's readers, carried with their history and their bar:
`bash dev/fusion/fusion-intake/tests/run.sh` runs the skill's suite and doc-converter's
legacy suite against the engine. A change to a reader keeps both green; what the legacy
suite left behind, and why, is in the repository's `ADR.md`.

A change to a skill's description is measured, never guessed: fusion-converter's boundary
set (`dev/fusion/fusion-converter/evals/`) and fusion-librarian's trigger set
(`dev/fusion/fusion-librarian/evals/`, its `run.sh` documents the run) load each query's
owner on Sonnet and Opus, every agent sealed by `dev/sandbox.py`. Their results READMEs
name the scores and the descriptions that made them.

## Rewrite it entirely

The intended fork: reimplement the tools in any language you like. Buckets
that follow the convention are Fusion, whether or not our tools ever touch
them. You don't need permission — but we'd love an issue telling us it
exists.
