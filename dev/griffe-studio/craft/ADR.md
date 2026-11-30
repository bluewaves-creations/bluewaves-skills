# Decisions — Griffe Studio

Read before re-litigating anything. Newest first.

## 2026-11-30 — The examples keep the house's signature
Context: the seven examples Bertrand read (C7) are signed by Bluewaves: his name, hello@bluewaves.boutique, an
Ericeira address, and portraits of him and Érica in the proposition and editorial examples. Asked before the public
release whether to keep them or swap in a fictional house.
Decision: kept. Bertrand's "Validated" on the reading, the question in front of him. The type and colour are the
neutral brand's: the maker's name and people are content, not a brand (C2 holds).
Rejected: a fictional house with non-portrait pictures (a rebuild of the examples and their measured records).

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
