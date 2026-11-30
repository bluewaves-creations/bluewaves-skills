# Spec — Griffe Studio

> What must be true. The agent drafts, Bertrand validates; approval freezes the words; verify alone ticks boxes.
> Criteria IDs (C1, C2…) are stable and never renumbered.

## Spec 1 — The public release, 1.0.0
Approved by Bertrand, 2026-11-30 ("Approved, no Windows, GitHub release is enough"). PDF only: web pages and Office
files are out (Bertrand: modern agents do them well enough).

### Licence
- [ ] C1. The repository is under Apache 2.0, with a NOTICE naming Bluewaves, as Fusion and Craftsman are; the
      neutral brand's fonts stay under the SIL Open Font License; the README, pyproject.toml and SKILL.md say so.

### The house's brands stay in the house
- [ ] C2. No brand but the neutral one leaves the house: the package carries `brands/neutral` alone, even with
      another brand in `brands/`, and the repository holds none.

### Proof on every change
- [ ] C3. On every push, GitHub Actions runs every suite on Ubuntu and macOS, green; the workflow installs no
      system library the engine does not use (WeasyPrint's are gone).

### The release
- [ ] C4. bluewaves-creations/griffe-studio holds this history over its first commit (no force-push) and the tag
      `v1.0.0`; a GitHub release carries `griffe-studio-1.0.0.zip`; SKILL.md and pyproject.toml both say 1.0.0.
- [ ] C5. The release, unzipped into an empty folder, builds the brief example: three PDFs, each "ok".
- [ ] C6. A brand started with `core/brand.py --new`, kept outside Griffe, builds a document through `--brands`.

### Read by Bertrand (human-verified: his written sign-off is the evidence)
- [ ] C7. Bertrand looks at one built PDF per template and signs them off.

### Out of spec 1
Windows in CI · a marketplace · web pages and Office files · drafting a griffe from a site · cutting new templates.

## Deferred — open questions
