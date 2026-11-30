# Plan — Griffe Studio

> The path from unticked criteria to green. The spec never moves; the plan does.

Approach: the release is made ready and read locally first (batch 1), then published and proven from the outside
(batch 2). Nothing reaches GitHub before Bertrand has seen the PDFs.

### Batch 1 — Ready to leave the house (C1, C2, C7; C3's workflow)
- [x] 1.1 Licence (C1). Doc: apache.org/licenses/LICENSE-2.0 (appendix), agentskills.io `license`, PEP 639. Files:
      `LICENSE` (Apache 2.0 text, as Craftsman's), `NOTICE`, README § Licence, pyproject `license`, SKILL.md
      `license`, `tools/package.py` (LICENSE, NOTICE shipped), `tools/test_docs.py`. Done: test_docs fails on a
      licence named differently in any of the four, and the package holds LICENSE and NOTICE; all gates green.
- [x] 1.2 The neutral brand alone (C2). Files: `tools/package.py` (ship `brands/neutral` only), `tools/test_package.py`
      (a brand planted in a copy of the tree is not shipped). Done: the test red against today's packager, green after.
- [x] 1.3 CI (C3). Doc: GitHub Actions matrix, astral-sh/setup-uv, actions/checkout (current majors). Files:
      `.github/workflows/test.yml` (ubuntu-24.04 and macos-latest, `uv sync --locked`, test_all; no apt step).
      Done: `uv run --with pyyaml` parses it to the two-OS matrix; proven green on GitHub at 2.1.
- [x] 1.4 Bertrand's reading (C7). Build every example; hand him one PDF per template (paths, and a contact sheet
      through `core/preview.py`). Done: his written sign-off quoted in craft/SPEC.md's tick.

### Batch 2 — Published, then proven from outside (C3, C4, C5, C6)
- [ ] 2.1 Publish (C4, C3). Rebase onto origin/main (c8b8d09, its README replaced by ours), push without force; CI
      green on both systems; tag `v1.0.0`; `gh release create` with dist/griffe-studio-1.0.0.zip. Done: the release
      page lists the zip; CI's run id quoted.
- [ ] 2.2 From the outside (C5, C6). Download the release's zip into an empty folder; build the brief example (three
      PDFs "ok"); a brand made with `brand.py --new` outside it builds a document through `--brands`. Done: the
      outputs quoted. Then Bluewaves: the communiqué rewritten for Bertrand's validation, published there (its C111,
      C118).

## Gaps
Observed at adoption (2026-11-30), each to be disposed through the release spec or accepted in craft/ADR.md:
- **Licence**: none at the root; the README says it is not yet chosen. Bertrand: Apache 2.0, as Fusion and Craftsman.
- **CI**: `.github/workflows/test.yml` installs WeasyPrint's system libraries the engine no longer needs (Typst
  replaced it), and runs on Ubuntu alone, never yet on GitHub.
- **The packager ships all of `brands/`**: today only the neutral brand is there (tools/test_package.py pins it);
  a brand dropped there would leave the house.
- **The examples' sample photographs** and evals were graded by the session that wrote them; no person has read the PDFs.
- **The handover's open items** (TODO, not shipped): no baseline without the skill; trigger evals on Opus only; one
  message never met an agent; no eval for a brand of one's own; Bodoni "Wh" (a private brand's, not shipped).

## State
Adopted under Craftsman 2026-11-30 from Griffe Studio 1.0.0 (iCloud, not a repository; copied without the three
private brand skills, the original brand kit, the packaged zips and the handover note). Spec 1 frozen (d7ef952); next: batch 1 on Bertrand's go.
- Next (Bertrand, 2026-11-30): the three open-source collections (Fusion, Craftsman, Griffe Studio) later consolidate
  into one repository: a Claude-compliant Bluewaves marketplace of plugins, and releases for agents without plugins.
  A later spec; spec 1 publishes Griffe Studio as its own repository.
- Decided (Bertrand, 2026-11-30): PDF only, web and Office removed (modern agents do them well enough); the ledgers
  in craft/, as Fusion keeps them; the repository bluewaves-creations/griffe-studio, under Craftsman.
