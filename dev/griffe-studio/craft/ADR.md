# Decisions — Griffe Studio

Read before re-litigating anything. Newest first.

## 2026-11-30 — State of the system at adoption
Context: Griffe Studio 1.0.0 was built in a session before Craftsman (11 November 2026), handed over in
`TODO-before-we-continue.md` (not committed), and never published; the GitHub repository held an empty README.
Verified (run on this machine, 2026-11-30): `uv sync --locked`; `tools/test_all.py`, 11 suites, all pass (~3.5 min);
`tools/package.py`, 69 files, 17.8 MB; `agentskills validate` (skills-ref 0.1.1): valid. No brand but
`brands/neutral` in the tree (grep for the three private brands: none; "Bluewaves" names the maker and the examples'
fictional author).
Known debt: craft/PLAN.md § Gaps.
Inferred (not verified): the engine notes in `docs/history/` predate Typst (v0.3 chose WeasyPrint); the
handover says Opus, Sonnet and Haiku 5.5 ran the output evals (`evals/MATRIX.md`), not re-run here.
Decision: the bootstrap proof pins the release's one hard line, a package with the neutral brand alone
(tools/test_package.py: red with a brand planted in brands/, green without).
