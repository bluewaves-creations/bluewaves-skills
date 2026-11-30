# Decisions — Griffe Studio

Read before re-litigating anything. Newest first.

## 2026-11-30 — Finish: the handover's open items and the review's minors disposed
Context: at finish every Gap is fixed, deferred or accepted. Bertrand: "All validated… I follow your
recommendations for the best production grade quality."
Decision:
- Deferred to the consolidation spec (memory: one repository, a plugin marketplace and releases for agents without
  plugins): the evals the handover left open — a baseline without the skill, the trigger evals beyond Opus, the one
  validator message no agent has met, an eval of a brand of one's own. They are a matrix across agents and harnesses,
  which that spec's releases need anyway; 1.0.0's suites and CI prove the engine meanwhile.
- Accepted: Bodoni's "Wh" pair (a private brand's, never shipped); tools/test_package.py's copy loop (the second
  occurrence; DRY extracts at the third); a brand dropped into brands/ builds and is untracked (docs/brands.md keeps
  a brand outside Griffe, and the package and the repository are tested to hold neutral alone).
- Fixed: CI ran twice on a pull request from a branch; push now runs on main alone.
Rejected: building the evals into 1.0.0 (a release spec of their own, across harnesses this repository does not hold).

## 2026-11-30 — Published: the histories merged, not rebased
Context: the GitHub repository held one commit (an empty README, c8b8d09); the plan said rebase onto it. A rebase
rewrites every local SHA, and the ledgers cite them (4b3dfca, d5ce794, 6caf4d5 …).
Decision: merge origin/main into main (unrelated histories, our README kept), pushed without force. Bertrand's "You
can go" on the boundary report that asked for the push answered its two open questions, and "Public is OK" confirmed them, the portraits being generated pictures, not photographs ("Images from Érica and Bertrand aren't real anyway"): Érica's portrait goes
public (the examples' signature, kept above), and the copyright holder is "Bluewaves" (the house's name everywhere,
the OÜ in legal documents only — as Fusion's).
Rejected: rebase (cited SHAs dangle); force-push over c8b8d09 (needs his word, and gains nothing).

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
