# Plan — Bluewaves Skills

Adapts at every batch boundary. The spec never moves.
Goal: craftsman, fusion and griffe-studio ready for Anthropic's plugin directory (C60–C68).
Architecture: each plugin folder stands alone as a submission: its README discloses what it
runs, its dependencies are locked inside it, its downloads pinned; a factory gate keeps the
checklist's mechanical rules true on every push, so a later change cannot unready a plugin.
Constraints:
- Source of the rules: https://claude.com/docs/plugins/pre-submission-checklist (2026-12-02).
- The root README is edited by another session; plugin READMEs are new files.
- Releases: annotated `{plugin}-v{version}` tags, pushed atomically with main.
- Griffe's measured records never worse (its test_all.py); Fusion's gates as AGENTS.md.

## Batch 1 — what ships is clean and light (C63, C64, C65)
- [x] 1.1 Two generated portraits and fictional names (C64). Done: 4e49ef8; no real name
      outside the craft ledgers; Griffe test_all → all suites pass.
- [x] 1.2 JPEGs optimized losslessly (C65). Done: 36e57cd; pixels identical for all 39.
- [x] 1.3 Workshop images stored once (C65). Files: dev/griffe-studio/shared-images.txt,
      tools/where.py, tools/build_all.sh, .gitignore. Done: copies deleted then test_all →
      all pass; `git archive` < 40 MiB.
- [x] 1.4 Icons (C63). Done: skills-factory f256db5 (`tools/icons.py`), 1024 px each.

## Batch 2 — locked and pinned (C61, C62)
- [x] 2.1 Griffe: every `uv run` it gives runs `--frozen` against its uv.lock (SKILL.md,
      docs, core docstrings). Doc: uv "Locking and syncing". Done: `git grep -n "uv run"
      plugins/griffe-studio | grep -v -- "--frozen\|--locked"` → nothing; test_all green.
- [x] 2.2 Fusion: each PEP 723 script gets `uv lock --script` → committed `*.py.lock`; every
      `uv run` it gives is `--locked`; render.py's `uv sync --script` locked too.
      Done: same grep → nothing; Fusion gates green.
- [x] 2.3 Pinned downloads (C62): ensure-uv.sh fetches the versioned installer
      (`astral.sh/uv/<x.y.z>/install.sh`, latest stable), all copies identical;
      ensure-fusion.sh installs the CLI at the release tag's commit SHA. Done: grep shows
      no unversioned installer URL; bootstrap tests green.

## Batch 3 — told and checked (C60, C66, C67, C68)
- [x] 3.1 A README per plugin (C60), disclosure table of runs/installs/hosts.
- [x] 3.2 Factory gate `directory-ready` (C66), tests first, run for bluewaves-skills.
- [x] 3.3 `claude plugin validate` clean (C67); release each plugin + tags (C68); runway 0.

## fusion-converter (C69–C73)
Goal: doc-converter's job, convert anything anywhere, as Fusion's fifth skill on the engine
fusion-intake carries. Architecture: `scripts/engine/` becomes the one shared folder, byte
for byte in fusion-intake and fusion-converter (the factory's copies gate learns folders);
what is bucket-free in intake's convert.py (routing, PDF probe and pages, LibreOffice, html,
mail, the engine call) moves into `engine/stage.py`; fusion-converter's `converter.py` is
doc-converter v9.1.3's command line (today dev's render_cli.py) plus staging for the agent,
the bucket hand-over and no overwrite without a yes. The legacy suite then runs against
the shipped script. Constraints: intake's behaviour unchanged (its suite green at every
step); the root README is another session's (C73's marketplace row goes through it).

## Batch 4 — one engine, a converter that stands alone (C69, C70, C71)
- [x] 4.1 `engine/stage.py`: routes, PDF/LibreOffice/html/mail/image staging and the engine
      call, moved out of intake's convert.py, which imports them (refactor). Doc: pymupdf
      Page.get_text / get_pixmap. Done: `bash dev/fusion/fusion-intake/tests/run.sh` green,
      no behaviour change. Done: d95ee61; intake 136, legacy 535.
- [x] 4.2 fusion-converter: SKILL.md, `scripts/converter.py` (`convert`, `cleanup`), its
      PEP 723 lock, `engine/` and `ensure-uv.sh` copies, `references/stage2.md`. Doc:
      agentskills.io spec; uv "Locking scripts". Done: tests first in
      dev/fusion/fusion-converter/tests (extractive beside the source and to a folder,
      batch to converted/, refusal in a bucket, no overwrite, PDF text/scanned, image, mail,
      html staging); the legacy suite runs against converter.py, render_cli.py gone.
      Done: c4554bb; converter 27 (six mutations caught), legacy 535, intake 136.
- [x] 4.3 Factory: the copies gate holds `scripts/engine/` identical wherever it appears;
      sync-copies covers it. Done: a drifting engine file fails the gate (test).
      Done: skills-factory gate + 3 tests; render.py drift named on this repo, then pass.

## Batch 5 — measured, told, shipped (C72, C73)
- [x] 5.1 Descriptions and the boundary set (C72): fusion-converter vs fusion-intake,
      griffe-studio, publish-epub and the PDF/Office editing skills; Sonnet and Opus.
- [x] 5.2 Docs: factory taxonomy 44, root README row via its owner session; directory gate
      (C73). Strict lint for all five Fusion skills (C71, and one standard for the plugin):
      the shared ensure-uv.sh prints a download-then-run command (X008; factory canonical,
      both marketplaces synced), each skill names its scripts (X001), fusion-conventions.md's
      `scripts/convert.py` mention (B011), the librarian's keyword list (F027). Done:
      `lint_skill.py --strict` exit 0 on each.
- [x] 5.3 Release fusion 1.6.0 (two commits, C62), tag, prove-update, this machine.

## State
C60–C68 frozen 2026-12-02. Batch 1 closed: archive 18.6 MiB (was 45.8), Griffe all suites
pass from a fresh state. 2.2 done: Fusion's 533 intake tests, librarian and bootstrap green.
- Note: f800f19 carries both 2.2 (C61) and 1.3 (C65, the workshop images stored once): a
  parallel git lock failed the first commit and the second took the whole index; pushed,
  so left as is rather than force-pushed.
- Batch 2 and 3.1–3.2 done: Griffe frozen (8eb1a7a), uv 0.13.12 pinned from the factory
  (e935dbd), READMEs and icons (121a3e6), factory gate directory-ready (skills-factory
  ccaaa65) → pass after its two findings were fixed (953677e). The Fusion CLI stays pinned by
  its release tag (ADR).
- 3.3 done: craftsman-v3.0.1, fusion-v1.5.3, griffe-studio-v1.1.2 on f00bc79, pushed
  atomically; claude plugin validate passes each; factory check 12/12; the site's runway
  0 findings. Next: the series review (c3f4f7e..f00bc79), then the owner validates C60–C68.
- Series review (fresh eyes, c3f4f7e..f00bc79): 5 important, 9 minor, all confirmed
  against the code. Fixed: C62 as frozen (CLI from a commit, two-commit release, every
  dependency and build package pinned; ADR supersedes the tag entry); the gate's command
  forms, ../.. undercount, icon, Windows characters, option values, HEAD-only reading
  (skills-factory d16b5ab); the vacuous credential test (now kills a _bare mutation, and
  found two more bugs: the port dropped, uv's reason unredacted); 5xx tunnels offline;
  environment-only proxies; README hosts; the holds' ADR entry; shared-images both ways.
  Released fusion-v1.5.4 and griffe-studio-v1.1.3 on d15b841; the CLI installed from GitHub
  on a clean HOME reports 1.5.4; runway 0; factory check 12/12.
- Decided: shipped examples keep their own images (Griffe reads images only inside a
  document's folder, by design); only workshop copies are stored once.
- Learned: locked scripts fetch the lock's URLs whatever the index, so Fusion's offline
  tests simulate with a proxy; urlopen caches the first proxy settings, so render builds
  an opener per call.

Batch 5 done: boundary set 14/14 on Sonnet and Opus (6111bcb); README, guide and factory
name table list fusion-converter (d2d4ace, factory fdc6c2d); fusion-v1.6.0 on 60e9c4c,
pushed atomically, CI green; prove-update 1.5.4 → 1.6.0 lands five skills, no dev files;
prove-flat 44 skills; this machine: Claude Code fusion 1.6.0 and five skills in
~/.agents/skills. C73 awaits the owner's validation.

Finish (2026-12-02): C69–C73 ticked and validated. Batch 5 review (2 rounds): 1 important
(F022 in intake's description), 6 minor, all fixed with tests first (f54a0ad, 01bf66d,
7b46395, 0a1df33); round 4 of the boundary set: C72's 16 queries 3/3 on Sonnet and Opus.
Full QA fresh on the final tree, CI green on 9cd7d12. Deferred: two gaps (ADR, 2026-12-02).
Shipped: fusion-v1.6.0, then fusion-v1.6.1 with the finish fixes (9ed2008; prove-update
1.6.0 → 1.6.1, prove-flat 44, CI green, this machine on 1.6.1). ADR consolidated (b0e1853).
Suggested next spec: a librarian trigger pass on its own query set (ADR deferral).

## Terrain, Drift and Ledger (C74–C81) [R-2026-12-23-2]

Goal: an author writes a small YAML file and gets a risk map, its moves or its ranking, at
award grade, on a slide, a page or a phone.
Architecture: three new forms of `diagram:`, so the check, the build, the slots and every
template take them as they take a flow. The drawing lives in one module that measures its text
and picks its layout for the place; the words it prints come from the language, never from code.
Constraints: W1–W9 without a finding; no legend, no outlined box; charcoal on Terrain alone;
the studies the owner approved are the reference (their generator is kept outside the repo).

Files (S = plugins/griffe-studio/skills/griffe-studio):
- S/core/risk.py — the three forms: validate, fit, draw
- S/core/diagrams.py — hands the three kinds to risk.py
- S/core/words.py — the words Drift and Ledger print, per language
- S/core/audit.py, S/core/brand.py — the tone behind a text, the tones' contract
- dev/griffe-studio/tools/test_risk.py — every limit, every format, every brand, W1–W9

### Batch 6 — the charcoal map, end to end (C74, C75, C76)
- [x] 6.1 Terrain draws every risk by its name, twelve at most, on the four formats (C74, C75).
      Doc: docs/design-standard.md S1, D2, W1–W9. Files: create S/core/risk.py; modify
      S/core/diagrams.py, S/core/document.py. Interfaces: risk.validate(spec) → [str];
      risk.render(spec, brand, fmt, slot, room, lang) → svg; risk.Refused, raised by render
      with what to change. Done: test_risk.py green for terrain.
- [x] 6.2 The exception to M4 and C2 (C76). Files: S/core/audit.py, S/core/brand.py,
      docs/design-standard.md. Done: a built map passes the audit in every format; the same
      tones in a ready-made SVG are refused; test_brand.py checks the tones' pairs.
### Batch 7 — Drift and Ledger (C77, C78)
- [x] 7.1 Drift (C77). Files: S/core/risk.py, S/core/words.py. Done: test_risk.py green for drift.
- [x] 7.2 Ledger (C78). Files: same. Done: test_risk.py green for ledger.
### Batch 8 — every place, every brand, judged (C79, C80, C81)
- [x] 8.1 Six templates, four formats, every house brand; greyscale (C79). Files:
      dev/griffe-studio/tools/test_documents.py, tests/validator/cases.yaml, the page library.
      Done: test_all.py green.
- [x] 8.2 The limits (C80): least, most and longest, no W finding; each refusal names its line.
      Done: test_risk.py and test_drawings.py green.
- [x] 8.3 Docs: authoring.md, catalogue.md, SKILL.md, the plugin README. Done: test_docs.py green.
- [x] 8.4 The jury, on built pages in every format (C81). Done: award grade, no must left.

## Every other need, Griffe's own way (C82–C95), for R-2026-12-23-2

Goal: an author writes a small YAML file and gets each remaining drawing at award grade, on a
slide, a page or a phone; and the daily work around a document gets its missing tools.
Architecture: as for risk: each drawing measures its text and picks its layout for the place, its
words come from words.py, a refusal says what to change. A limit and a plan extend charts.py; the
new forms are kinds of `diagram:`. The pen of risk.py is shared from its third user on.
Constraints: W1–W9 without a finding; one accent; no legend, no stacked bar, no charcoal area
outside Terrain; the studies the owner approved are the reference (generator kept outside the repo).
C95 closes a drawing: a batch is done when its drawings pass every place, the harness and the jury.

### Batch 9 — a limit, a plan, and levels (C82, C83)
- [x] 9.1 A limit and a plan on bar and column; a limit and a second series on line (C82).
      Files: S/core/charts.py, S/core/document.py, dev test_figures.py. Done: test_figures.py green.
- [x] 9.2 Levels (C83). Files: the new forms' module, S/core/diagrams.py, S/core/words.py, its
      test. Done: its test green at the least, the most and the longest, in every format.
- [x] 9.3 Docs, every place, every brand, the jury (C95). Done: test_all.py green, no must left.
### Batch 10 — Measure and Span (C84, C85)
- [x] 10.1 Measure, and the running total on bars (C84). Done: its test green.
- [x] 10.2 Span (C85). Done: its test green.
- [x] 10.3 Docs, every place, every brand, the jury (C95). Done: as 9.3.
### Batch 11 — Path (C86)
- [x] 11.1 Questions, on Pocket as numbered steps; who alerts whom; who owns whom; causes that
      meet (C86). Done: test_paths.py green in every place and brand, no must left.
### Batch 12 — Stair, Strata, Drift wider (C87, C88, C89)
- [x] 12.1 Stair, Strata, Range and Profile; Ledger says "same". Done: test_moves.py green in
      every place and brand, the jury's musts fixed, each with its case.
### Batch 13 — daily work (C90, C91, C92, C93)
- [x] 13.1 Records, signs, one text, messages (C90–C93). Done: test_documents.py, test_validator.py
      and test_text.py green in every place and brand, the jury's musts fixed, each with its case.
### Batch 14 — the two guides, a book of 200 pages (C94)
- [x] 14.1 moving-a-report.md and long-books.md; contents that run over pages. Done: test_book.py green.

## Griffe meets real content (C96–C114), for R-2026-12-24-1 and R-2026-12-24-3

Goal: an author brings real names and figures, and the page says its one sentence.
Architecture: each drawing measures its text and picks its layout for the place; a refusal says how
many or how long. The studies the owner approved are the reference (kept outside the repo).
Constraints: those of C82–C95; every cell of a map one size. A batch closes when its drawings pass
every place, brand, the harness and the jury (C108), its guide in the same commit.

### Batch 15 — the risk map (C96, C109, C98)
- [x] 15.1 Equal cells; names inside, beside or under; axes named; the list measured as words.
      Files: S/core/risk.py, S/core/pen.py, dev drawings.py, test_risk.py. Done: test_risk.py green.
- [x] 15.2 Its cases in every brand (green in 4, 24 December); the jury (C108; ADR, 24 December). Done: no must left.
### Batch 16 — names and refusals (C97, C99, C112, C113, C110)
- [x] 16.1 A name measured, not counted, and refusals that say what fits, in every drawing (C97, C99).
- [x] 16.2 Ledger's control, Calls' first and dropped fields (C112, C110).
- [x] 16.3 A brief's confidentiality, true messages, lines run over, small things (C111, C113, C114).
### Batch 17 — what the page must not hide (C100, C101, C102, C103, C104)
- [x] 17.1 A date to meet on Span.
- [x] 17.2 The broken line on Line and Calls.
- [x] 17.3 A limit at one point.
- [x] 17.4 Two kinds of blank; Measure at 6 by 4 on a slide.
### Batch 18 — new drawings, the guide, the samples (C105, C106, C107, C108)
- [x] 18.1 Signs.
- [x] 18.2 The wide Range.
- [x] 18.3 The guide.
- [x] 18.4 The 26 samples redrawn, the whole QA.

## Griffe is read in seconds (C115–C125)

Goal: which risk is where, what is missing, and why this page is the reader's, seen at once.
Architecture: type sizes stay in S/core/scale.py; each drawing still picks its layout for its place.
The studies the owner approved are the reference (kept outside the repo). A batch closes when its
drawings pass every place, brand, the harness and the jury (C125), its guide in the same commit.

### Batch 19 — the page (C122, C123, C124)
- [ ] 19.1 Pocket's sizes, and every drawing on Pocket at them (C122). Files: S/core/scale.py, pen.py,
      charts.py, diagrams.py, levels.py, the fixtures. Done: test_all.py green at the new sizes.
- [ ] 19.2 The author's label, the section's name, or none; its two remarks; the guide's examples (C123).
- [ ] 19.3 Master Shaper in the examples and tests (C124).
### Batch 20 — the risk map (C115, C116)
- [ ] 20.1 Names on the slide's map; scores in the cells where they do not fit. Done: test_risk.py green.
### Batch 21 — what is missing, what is red (C117, C118, C119, C120, C121)
- [ ] 21.1 "10 of 50 shown" on every drawing and table.
- [ ] 21.2 A level over time: true distance, a report that never came.
- [ ] 21.3 Several red cells for one message; the remark on title and red.
### Batch 22 — every place, the jury, the samples, 27.4.0 (C125)
- [ ] 22.1 The 26 samples again, the jury, the whole QA, the release.

## Gaps
- Pocket, 2026-12-24: with four or more footnotes on a page, the engine (Typst) may set the last one at the
  foot of the page before its call's. Seen once in 104 dense fixture notes, whole and legible; older than 27.2.1.
- (the two fusion-converter gaps deferred at finish are closed, ADR.md 2026-12-02:
  converter.py reshaped, 979cab2; the librarian's trigger set, dev/fusion/fusion-librarian/evals)
