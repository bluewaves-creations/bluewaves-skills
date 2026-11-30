# Plan — Griffe Studio

> The path from unticked criteria to green. The spec never moves; the plan does.

No batches yet: the first comes from the release spec (→ specify, then plan).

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
private brand skills, the original brand kit, the packaged zips and the handover note). Next: → specify, the release.
- Next (Bertrand, 2026-11-30): the three open-source collections (Fusion, Craftsman, Griffe Studio) later consolidate
  into one repository: a Claude-compliant Bluewaves marketplace of plugins, and releases for agents without plugins.
  A later spec; spec 1 publishes Griffe Studio as its own repository.
- Decided (Bertrand, 2026-11-30): PDF only, web and Office removed (modern agents do them well enough); the ledgers
  in craft/, as Fusion keeps them; the repository bluewaves-creations/griffe-studio, under Craftsman.
