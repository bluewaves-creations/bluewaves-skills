# Spec — Griffe Studio

> What must be true. The agent drafts, Bertrand validates; approval freezes the words; verify alone ticks boxes.
> Criteria IDs (C1, C2…) are stable and never renumbered.

## Spec 1 — The public release, 1.0.0
Approved by Bertrand, 2026-11-30 ("Approved, no Windows, GitHub release is enough"). PDF only: web pages and Office
files are out (Bertrand: modern agents do them well enough).

### Licence
- [x] C1. The repository is under Apache 2.0, with a NOTICE naming Bluewaves, as Fusion and Craftsman are; the
      neutral brand's fonts stay under the SIL Open Font License; the README, pyproject.toml and SKILL.md say so.
      (4b3dfca: test_docs and test_package red before, green after; the zip holds LICENSE and NOTICE.)

### The house's brands stay in the house
- [x] C2. No brand but the neutral one leaves the house: the package carries `brands/neutral` alone, even with
      another brand in `brands/`, and the repository holds none.
      (d5ce794: a planted brand shipped by the old packager, not the new; git ignores brands/ but neutral;
      `git ls-files brands` names neutral alone.)

### Proof on every change
- [x] C3. On every push, GitHub Actions runs every suite on Ubuntu and macOS, green; the workflow installs no
      system library the engine does not use (WeasyPrint's are gone).
      (run 46459827859 on 1a4bf65: ubuntu-24.04 2m47s, macos-15 6m1s; all suites pass on both, the ratchets held on Linux.)

### The release
- [x] C4. bluewaves-creations/griffe-studio holds this history over its first commit (no force-push) and the tag
      `v1.0.0`; a GitHub release carries `griffe-studio-1.0.0.zip`; SKILL.md and pyproject.toml both say 1.0.0.
      (c8b8d09..1a4bf65 fast-forward; tag v1.0.0; release asset sha256 9d69bbae…0d0a9b, GitHub's digest the same.)
- [x] C5. The release, unzipped into an empty folder, builds the brief example: three PDFs, each "ok".
      (2026-11-30: the v1.0.0 asset, sha256 matching, unzipped into an empty folder; a4 2 pages ok, letter 2 pages ok,
      pocket 4 pages ok; exit 0.)
- [x] C6. A brand started with `core/brand.py --new`, kept outside Griffe, builds a document through `--brands`.
      (2026-11-30, from the release: `--new atelier` into a folder outside, its accent made blue; contract ok, exit 0;
      a brief kept outside, `brand: atelier`, built three PDFs ok, exit 0; its colours #2F6FB3/#245A93, no neutral red.)

### Read by Bertrand (human-verified: his written sign-off is the evidence)
- [x] C7. Bertrand looks at one built PDF per template and signs them off.
      (Bertrand, 2026-11-30, on the seven PDFs and contact sheets of preview/reading/: "Validated".)

### Out of spec 1
Windows in CI · a marketplace · web pages and Office files · drafting a griffe from a site · cutting new templates.

## Deferred — open questions
