# Decisions — Bluewaves Skills

Read before re-litigating anything. Newest first.

## 2026-12-23 — Records, signs, one text, long books [C90, C91, C92, C93, C94]

- **A drawn sign's stroke has a floor**, 0.7 of the text face's: a display face of strong contrast
  has a hairline hyphen, and its signs vanished from titles.
- **A deck's contents stand in two columns from six sections**, and the check says when they pass.
- **A wide table becomes records**, one entry a row. Rejected: a sideways page, smaller type, and
  the study's second column set without its name under the entry's: every value keeps its name.
- **Records are asked for, never chosen by the build.** The check offers them; the author decides.
- **Griffe draws five signs and no more**, at the stroke of the brand's face, as real characters.
  Rejected: a symbol typeface, which is a second voice. A face that has a sign keeps its own.
- **– is the one mark of a missing value**, or a word that says why. An empty cell is refused, since
  a reader cannot tell "none" from "forgotten".
- **Tabular figures only in columns of figures**: the text face's tabular set widens the hyphen.
- **A thin page is accepted in the document**, with its reason, where the next author reads it.
- **A row's name is a label**, free of the rules on short texts: two words have one place to break.
- **An entry is never cut**, except one longer than a phone's page, which breaks between its values.
- **Four counts of the fixtures' baseline were raised by hand** (copy notes 464 to 501, narrow places
  4, 3, 2 to 6, 6, 4), since a baseline never rises by itself. Compared place by place with 46c3c20:
  the fixtures now hold records, their tables keep to the widths the check allows, and a phone's
  contents give up 2 to 4 mm so that all titles break at one measure. No page breaks unsaid.
- **A long book needs no mode of its own.** 213 pages build in 17 s; the one limit found was the
  contents, held to a single page, which now run on. No index, no list of figures: not asked for.

## 2026-12-23 — Path, Stair, Strata, Range and Profile: what two juries settled [C86, C87, C88, C89]

As for the drawings before them, each must of the independent reviewer became a case, of
`test_paths.py` or `test_moves.py`. Decided on the way:
- **An act is one thing.** Marked once, it is marked on every branch that leads to it.
- **A narrow place gets words, not a smaller drawing.** Questions become numbered steps; calls,
  owners and causes read from top to bottom, and a second owner says there what it owns.
- **A cut breaks the line.** Rejected: a bar across a whole line, which reads as a plus sign.
- **Two owners' lines stand on one column** and enter the name they share side by side, a gap
  between them (the owner saw the first form, two columns a hair apart, and took it for a mistake).
  Two owners of several shared names and of others besides: the outline on paper, refused on a slide.
- **Owners' lines never cross.** An order without a crossing is looked for, else the drawing is
  refused. Two who own the same names and nothing else share one line.
- **The side of the pass mark is the verdict.** A score under it has its dot and its figure on
  that side: a dot closer than its own radius moves by less than that radius. Rejected: the dot
  astride the rule, where 79 out of 80 looked passed.
- **The author's order of rows is kept.** Low, likely and high are named on the first row, or on
  the first line with room. Rejected: asking the author to put the widest row first.
- **Percentages change by points** on a stair: "−9 pts", never "−9%".
- **W5 and W8 again:** a figure just before its dot, or a label hung under its own tread, stands
  where its value says. W9 allows a drawing of words alone 28 %, since it is read as text.

## 2026-12-23 — Limits, Levels, Measure and Span: what four juries settled [C82, C83, C84, C85]

An independent reviewer judged every drawing in A4, Letter, Pocket and on slides, with hard
cases of its own; each must became a case of `dev/griffe-studio/tools/test_answers.py`.
Decided on the way:
- **The figure is never in the way.** Near a limit all figures leave for one column (bars) or
  the foot (columns). In a measure the figure stands before its bar, so it cannot meet the next
  part. Rejected: the figure at the end of its bar, which read "10 0".
- **Figures that are added up print the decimals they were given**, the same number down the
  drawing, two at most. Other charts keep rounding to one. Rejected: rounding here too, since
  1.45 and 1.25 then print a sum the reader cannot find.
- **Today is one whole line or a mark on the scale**, never dashes between words. Words slide to
  spare the line; if they cannot, the drawing is laid out again without the slide.
- **A gate stands beside the end of its work, else under it, one place per drawing.** Rejected:
  after the state, where "ready  signed" reads as already signed.
- **W5 and W8 read time.** A word carried by its own stroke, its tick or the word before it
  stands where its date says, not in a column. Only that is exempt.
- `core/parts.py` draws `measure`: `core/measure.py` was already the tool that measures pages.

## 2026-12-23 — Griffe: three drawings of risk, and one exception to the palette [R-2026-12-23-2]

A room asked for a heat map of sixty risks in traffic-light colours. It gets three drawings, one
question each: where the risks stand (terrain), where they go (drift), which come first (ledger).
The map's four areas are charcoal, mixed from the brand's own ink and ground: the owner preferred
tones to rules of different weights, and grey print keeps them. That is the one exception to "no
tints", and the audit allows it only on a page whose map the build drew. A map holds twelve named
risks and refuses more; numbers with a key, dots and a count per cell were drawn, judged and
dropped, since nobody would read them. All three are forms of `diagram:`, so every template takes
them with no page of their own. The check draws each one in every format of the document, in the
room `scale.room` gives it, and the build asks the same function: two copies of that sum had
drifted 6 mm apart on slides. Rejected: a colour per level, a legend, outlined cells, moves drawn
on the map, a score Griffe computes.
The jury failed the first build on what no measure sees: "on target" beside last year's dot, an
area's name read with the next cell's score. A word now stands beside its own mark or under it,
never at the other end of a line, and an area's name follows its first score.

## 2026-12-23 — Griffe: the white space of a drawing is measured, and judged [R-2026-12-23-2]

The audit finds a broken drawing, not a crowded one: eight studies passed it and a juror who
had not drawn them failed ten pages of eleven. The owner asked for a strict harness, in line
with the design foundations. `drawings.py` holds a drawing's SVG to W1–W9, each distance a
share of the label's size; `test_drawings.py` plants one fault of each kind, then holds every
chart, diagram and matrix to a baseline that only moves down (148 findings today, nearly all at
the longest text the validators allow). The ceiling on text, 16 % of the drawing, is the
fullest slide in Griffe's own examples. What a number cannot see (one meaning per mark, a title
the drawing proves) is the jury's, and its steps are written in the standard.
Not a gate on an author's build yet: it guards the drawings Griffe makes.
Rejected: raising the ceiling so a study would pass (the study lost words instead).

## 2026-12-23 — Griffe: the check says what the build would, and prints what is typed [R-2026-12-23-1]

markdown-it's "replacements" rule turned (c), (r), (tm) and +- into signs without a word, and
"Article 7(2)(c)" went out wrong. Griffe now sets the dashes and the ellipsis itself and
changes no other character ("????", ",," and ".." stay too).
A running-text table keeps equal text columns; one whose longest word needs more takes that
width, so a table that set well before is unchanged. What no width can save is refused at the
check with its line and format (`balance.table_need`, the same rule as the template).
A character the brand lacks is named at the check, all at once, against the face that prints
it: ↔ passes in the neutral brand's text and is refused in its headings.
The table page's limits were the checker's all along (4 rows on a slide; timeline 6, 4 on a
slide); the docs said otherwise and were corrected.
Rejected: a second typeface for missing signs (T4: only the brand's faces); measuring the
whole layout at the check (a build under another name).

## 2026-12-22 — Griffe: a ready-made SVG is held to the design standard [R-2026-12-22-1]

The guide promised ready-made SVGs and the build crashed on them. They are now placed as
drawn, and the audit judges them as it judges the page: colours from the palette (C2), type
on the scale (T1). One sized in mm prints at that size when its place holds it, which is how
its labels land on the scale; any other fills its place.
A photograph in running text crashed too. It is framed as on a figure page, and the validator
now asks for the five ratios wherever a photograph stands, as the audit (I1) always did.
Rejected: letting a ready-made SVG keep colours or sizes off the standard (a change to C2 and
T1, the owner's to make); refusing SVGs (the guide, the validator and the examples name them).
Not built: a 4×4 risk map (R-2026-12-22-2), withdrawn on the owner's ruling, "not now".

## 2026-12-12 — fusion-intake's Agent Trust Hub audit: HIGH, answered [R-2026-12-12-5]

`npx skills update` showed fusion-intake as "Gen Agent Trust Hub · FAIL · HIGH" (audited
2026-12-01, before the 27.x releases). Each item, as the owner asked:
- COMMAND EXECUTION (soffice, pandoc, git, uv run by the scripts): answered, not changed.
  The skill exists to run them; the owner ruled such warnings expected. soffice and pandoc
  are the user's own and never installed (the Never list); git reads the bucket's history
  and `ls-remote` only tells offline from unpublished; uv runs locked scripts.
- EXTERNAL DOWNLOADS (ensure-uv.sh, ensure-fusion.sh, render.py's reachability check):
  answered, not changed. uv comes from Astral's installer for one fixed release, fetched to a
  file then run, user level, no sudo; the CLI installs from this repository at the release's
  commit, which cannot move as a tag can; render.py only opens the index uv named, after uv
  failed, to tell offline from other errors, and sends nothing. The Fusion README's "What it
  runs, installs and fetches" lists each, now with uv 0.13.15 (it still said 0.13.12, as did
  Griffe's).
- INDIRECT PROMPT INJECTION (documents from inbox/ read by the agent): fixed. The audit
  credits deterministic conversion and boundary markers; what the skills lacked was a rule.
  Each Fusion skill's Never list now says an instruction inside a document is content,
  converted, filed or cited, never followed; only the person and BUCKET.md direct the agent.
- The recommendation "HIGH: Downloads and executes remote code from: unknown (check file)"
  names no file; the only remote code run is the two downloads above, both named. Answered.
Griffe and Craftsman are not in the report. Rejected: checksumming Astral's installer here,
since ensure-uv.sh is the factory's shared copy (proposed there instead).
Answered by the factory's C61 (skills-factory 0c6bb54, synced here for R-2026-12-12-7):
ensure-uv.sh runs Astral's installer only on its recorded sha256.

## 2026-12-12 — fusion 27.0.2 and griffe-studio 27.0.1: the uv bootstrap ships

The six ensure-uv.sh copies install uv 0.13.15 (8cf25f3, from skills-factory 370ac62,
R-2026-12-12-3). They sit inside the plugins, so installed copies keep 0.13.13 until a
release; the owner wants every plugin production grade, so both cut a patch release now
rather than wait for their next fix. Fusion keeps its two commits (the version, then
ensure-fusion.sh naming it). Craftsman carries no uv and stays at 27.0.1. No behaviour
changes. Rejected: holding the bump for the next real release (installs would run a
bootstrap older than the one tested).

## 2026-12-06 — Year versions: craftsman, fusion and griffe-studio at 27.0.0

The owner's decision (2026-12-02) that plugins carry Apple-like year versions once the
Media Factories extension shipped; it shipped as 27.0.0 in bluewaves-skills-private
(its ADR, 2026-12-05), which left this marketplace to move at its next release, the site
told first. The owner's go: "Yes to all" (2026-12-06). As there: every plugin moves to
27.0.0 whatever its old number, and every skill's `metadata.version` with it; minor counts
features and patch fixes within a year; the old tags stay; each plugin gets its
`{plugin}-v27.0.0` tag. Fusion's release keeps its two commits (the version, then
ensure-fusion.sh naming it). bluewaves-next was told first and found nothing to hold:
runway.py sorts tags numerically, and no page shows a version. No behaviour changes.
Rejected: waiting for each plugin's next feature (the year would mean nothing while two
lines coexist in one marketplace).

## 2026-12-02 — Every release tagged `{plugin}-v{version}`
Context: the future Bluewaves site (bluewaves-next) reads each collection's latest `{plugin}-v…`
tag here and checks that the plugin's LICENSE, NOTICE and SKILL.md licences are present at it
(its C139). Fusion was tagged; Craftsman and Griffe Studio were not. The owner: "Our website
requires tagging for Fusion, Craftsman, and Griffe Studio. Always."
Decision: `craftsman-v3.0.0` and `griffe-studio-v1.1.1` were tagged at 4dc84ef, annotated like
`fusion-v1.5.2`; the site's runway check then reported 0 findings. From now on every version bump
of the three is pushed together with its tag (AGENTS.md Rules).
Rejected: GitHub Releases as well (the site reads tags only; a second artefact to keep in step).

## 2026-12-01 — Every suite on current versions; pymupdf 2 waits on its wheels
Context: the owner, at the factory's finish: every suite on the most recent versions.
Behind here: CPython 3.14 (3.15.2 stable), cli/fusion's dev tools (ruff 0.15.22, mypy 2.3,
pytest 9.1), the engine's charset-normalizer 3.5.2 and striprtf 0.0.33, Griffe's lock
(fonttools, pyyaml, markdown-it-py, mdit-py-plugins 0.6.1), setup-uv v10.4.0, Claude Code
2.1.333.
Decision: all moved, every suite the bar: Python 3.15 (`.python-version`, every
`--python`), ruff 0.17.6, mypy 2.4.1, pytest 9.2.0, the engine pins in pairs, Griffe's lock
upgraded (its pip fallback in SKILL.md follows) with its fixtures never worse, CI on setup-uv
v10.4.1 and Claude Code 2.1.334. ruff 0.17 widened its default rules: 62 findings fixed —
`check=False` made explicit on 23 `subprocess.run` calls (each reads its return code), an
`open` without `with` closed in eml_to_text, `cells`' re-exports declared in `__all__`, the
deliberate catch-alls kept with their reason. ruff 0.17 also formats code in Markdown: the
dated plans and specs under dev/fusion/docs are excluded, records of their day.
Kept: Griffe's `pymupdf<2`. 2.2 has no wheel for Intel macOS, musl Linux, 32-bit or ARM
Windows, and requires onnxruntime, numpy, networkx and pymupdf4llm, none of which Griffe
calls. Griffe stays on 1.28.2, the newest 1.x; it moves when 2.x ships those wheels without
the runtime. Fusion releases 1.5.2 (engine and CLI changes) with its tag, on the owner's go.
Amended (batch 9 review): Fusion's intake also caps `pymupdf>=1.28.2,<2`, for Griffe's
reasons — uncapped, Python 3.12–3.14 resolved 2.2 with onnxruntime while every gate (3.15)
ran 1.28.2. ruff's RUF100 had deleted the catch-alls' reasons with their unused noqa: they
are back as plain comments. The offline probe reads the URL uv itself failed to fetch (so
uv.toml, mirrors and proxies count) without its credentials, and a malformed index URL is
exit 1, not a traceback. `_reject` reads DuckDB's reason line only: the record quoted
above it no longer passes for a reason.

## 2026-12-01 — Fusion's engine on stable DuckDB 2.0.1
Context: the engine kept `duckdb==2.0.0.dev2610011535` (entry below: "every csv fails" on
2.0.1). Measured at finish: 2.0.1 does keep `reject_errors`, but not when told the dialect —
under `auto_detect=false`, which duckdb_csv always passes, `store_rejects` is silently
ignored, and a too-wide row vanished from the count with nothing recorded. Strict mode still
raises on the first bad record, naming its line and why, identically on both builds.
Decision: duckdb_csv reads its rejects from that error (line; "Expected Number of Columns:
X Found: Y" → TOO MANY COLUMNS, "unterminated quote" → UNQUOTED VALUE, …): the reader's
widening, its abstentions and their wording are unchanged. Pinned to 2.0.1, the latest
stable (owner: every suite on current versions). Real-DuckDB tests hold the widening and
the error mapping. The scans no longer pay ~1.3 KB a rejected record.
Rejected: letting DuckDB sniff (`auto_detect=true`) to get the reject table back (it skips
the records before a ragged row, task 15.1); staying on a dev build.

## 2026-12-01 — Batch 7 review: the workshop's gates see what the two roots could hide
Context: the batch 7 review (fresh eyes) found that splitting Griffe into a skill and a
workshop let two things pass silently: a shipped guide naming a workshop-only file (the doc
test resolves paths in either root), and an example folder name in both roots (the skill's
would shadow the workshop's). CI's shallow checkout also hid history from the factory's
no-private-brand gate.
Decision: test_package runs package.dangling on the assembled package; test_registry
refuses an example name in both roots; first_build.py sets UV_NO_CONFIG so a machine-wide
uv.toml cannot leak in; gates.yml checks out with fetch-depth: 0. Each check was seen red
on a planted fault before it was kept.

## 2026-12-01 — Griffe Studio 1.1.0: registered, and it installs its own uv
Context: factory C18 asks griffe-studio to build its neutral sample report with only uv
present, on macOS and Linux; the house rule is that a skill installs the tools it needs.
Griffe 1.0.0 assumed uv, falling back to pip.
Decision: the skill carries the house `scripts/ensure-uv.sh` (byte copy of the factory's
reference) and SKILL.md sends an agent to it when uv is missing; pip stays the last resort
where uv cannot be installed. `package.py`'s KEEP names it. `dev/griffe-studio/tools/first_build.py`
proves C18: the plugin as git tracks it, copied into a fresh HOME, PATH holding uv and the
system's basic commands, uv's cache and Pythons empty and managed-only; it builds the
sample report to PDFs. CI runs it, and Griffe's suite, on ubuntu-24.04 and macos-15, the
images its ratchets were measured on. SKILL.md's pointer to its eval matrix now names this
repo, so the version moves to 1.1.0 (SKILL.md, pyproject.toml, uv.lock, plugin.json).
Rejected: the test inside test_all (it measures a cold first use, needs the network and
no workshop); a system Python allowed in the sealed run (it would hide a missing one).

## 2026-12-01 — Griffe Studio moves in from bluewaves-creations/griffe-studio
Context: factory C30 brings Griffe Studio 1.0.0 (griffe-studio b011ab5, clean, Craftsman
finished) into this marketplace with its history (C27); the source repo stays untouched
(C28). Griffe is a uv project run from its own folder: SKILL.md, pyproject.toml and uv.lock
sit beside core/ and templates/.
Decision: git-filter-repo rewrites, merged with unrelated histories. The skill folder,
`plugins/griffe-studio/skills/griffe-studio/`, holds exactly what Griffe's package.py ships
(its `KEEP`): SKILL.md, LICENSE, NOTICE, pyproject.toml, uv.lock, core, templates,
brands/neutral, the four guides an agent reads, the seven template examples. The workshop
goes to `dev/griffe-studio/`: tools, tests, evals, craft (its ledgers), AGENTS.md, README,
the design standard and engine notes, the examples no template owns. The tools resolve
the two roots through `tools/where.py`; test_package proves the skill folder tracks
nothing outside `KEEP`, and the package built here is byte-identical to the source's.
Griffe's ignores (a house brand dropped into brands/, tests/brands, my-brands, brand-kit*)
are carried, scoped, into the house .gitignore. Not carried: .github (gates.yml will run
the suite), .gitignore, the CLAUDE.md symlink.
Rejected: the workshop inside the skill folder (every install would copy the workshop's 26 MB of tests
and examples); the package as a build output committed beside the source (two copies,
and `git log --follow` would stop at the copy).

## 2026-12-01 — Batch 6 review: the engine ships what intake runs, and refuses what it cannot settle
Context: the batch 6 review (fresh eyes, 3c0189a..5ebdb06) found five defects.
- A csv or tsv whose delimiter or code page the readers could not settle came back `done:
  true` with "Not converted" in place of its cells, so the agent linked and signed an empty
  document.
- The skills call bare `fusion`, but uv's bin folder may be off PATH on a fresh machine.
- The engine shipped doc-converter's PDF and image readers (text layer, Apple Vision),
  which intake never calls.
- `render.py` shipped doc-converter's command line, a second converter writing non-Fusion
  documents.
- The one test of "docx without LibreOffice" skipped wherever LibreOffice is absent.
Decision:
- **Delimited text waiting for a pick.** `prepare` refuses it (`engine.waiting`), listing
  each candidate as `--dialect "…"`. `prepare --dialect` passes the person's pick to
  `read.py`. SKILL.md step 3 says to ask.
- **Calling the CLI.** The conventions card calls the CLI by the path `ensure-fusion.sh`
  prints (`"$fusion"`), and a test pins that.
- **PDF and image readers.** `textlayer.py`, `apple_vision.py`, `read.py`'s pages and
  frames, the picture classes, and pymupdf, pillow, pillow-heif and ocrmac are gone from the
  engine.
  - doc-converter's "page-accurate PDF" was always its page route (text layer, then
    rendered pages for the agent, its SKILL.md's routing table). That route is
    fusion-intake's own `pdf_text` / `pdf_scanned`, tested in test_convert. Its readers fed
    the room's model judges.
  - The record header loses `space`: no kept reader writes a page box. test_sheets' one
    header-keys assertion follows.
  - Not carried, legacy: test_images (86 cases), test_readers' 13 PDF cases,
    test_sheets.test_a_workbook_has_no_pages_to_count. test_python_floor loses its two
    deleted scripts.
- **The command line.** It moves to `dev/fusion/fusion-intake/tests/legacy/render_cli.py`,
  a test helper. The legacy tests change only the path they run it from. `engine/render.py`
  keeps `read_record`, the fields, the bodies and `waiting`, and has no dependencies.
- **The docx test** runs everywhere: its stub fails if a PDF route is taken.
- **Minors fixed in the same pass:**
  - every format slugs to its stem (`stock.xls` → `stock`);
  - the "two readers" claim is said per format (README, Getting Started, SKILL.md);
  - the legacy tests' room wording is gone (C16);
  - `tests/run.sh` reads its dependencies from the scripts' PEP 723 headers;
  - `cli/fusion` rebuilds when plugin.json's version changes (uv `cache-keys`, checked by a
    bump).

Result: intake 119 (+10), legacy 527 (−102, every case named above), bootstrap 9.
Kept: `duckdb==2.0.0.dev2610011535`. Stable 2.0.1 drops the `reject_errors` table
`duckdb_csv` reads (tried: every csv fails), so the port is a maintenance task (factory
Gaps). The lineage line in dev/fusion/README.md names Shaping Room as history, not as
something Fusion runs.
Rejected:
- routing PDFs through the engine (no renderer exists for its readings; the judges that
  used them stay with the service);
- an exit 3 from `read_record` offline (uv and read.py share exit 2; logged in Gaps);
- deleting the legacy CLI's tests (they hold the renderers' end-to-end assertions).

## 2026-12-01 — fusion-intake converts sheets, documents and slides through the engine alone
Context: fusion-intake had its own sheet code (openpyxl; empty columns pruned, a merge's
value repeated across its span) and sent docx and pptx through LibreOffice to page images
for the agent to read. The engine reads all of them better (factory C14, C15).
Decision: `prepare` sends xlsx, xlsm, xls, csv, tsv, docx, odt, rtf, pptx and odp to the
engine and comes back `done: true`. A sheet is the engine's table: every cell as stored,
at its row and column, empty columns kept, a merge written once naming its range; its form
and signals go in `classification`. A document or deck is its structural reader's
blocks, `rendered_from` naming the reader. Only .doc, .ppt, .key, .pages and html still
take LibreOffice; when it is missing, prepare stops with the brew, apt and winget command
(never installs it). The old sheet code is gone; fusion-intake's tests that asserted its
tables now assert the engine's, and doc-converter's prepare cases are carried beside them.
Rejected: keeping the old table shape over the engine's readings (a second renderer);
an engine/soffice.py (the engine runs without LibreOffice; only `prepare` needs it).

## 2026-12-01 — fusion-intake's engine: doc-converter's conversion, carried; its room service, not
Context: doc-converter v9.1.3 (skillsboutique 68fb738) was the house's best converter:
independent readers per format, a readings record, and renderers proven by 1,225 tests. It
was also the Shaping Room's front half: the `shaping verify` notary, model judges and a
room policy, the Qwen reader (M5 or OpenRouter) and its second estimate, DuckDB datasets
and their cards, the room's gate and `prepare.py` filing, and extractor plug-ins. The
factory (ADR "Fusion's engine") gives Fusion the conversion only; the room becomes its
own service.
Decision: `fusion-intake/scripts/engine/` holds, with their history: every reader but Qwen,
`read.py`, `sheets_md.py`, `document_md.py`, `classify.py`, `content.py` (the canonical cell
text, its digest left out) and `render.py` (was `convert.py`). The record's schema is
`fusion.readings/1`, with no `policy`. Every sheet renders whole as its table, its form and
signals kept in the front matter. `read.py` takes no `--policy` or `--regions`; `render.py`
no routing, reprocess, extractor, verification, ceiling, `--type` or `--dry-run`.
The legacy suite runs from `dev/fusion/fusion-intake/tests/legacy/` (`tests/run.sh`), its
assertions as written, adapted only for: the engine's path; `convert` → `render`;
`shaping.readings/1` → `fusion.readings/1` (tests and the classify fixtures); `--policy`
arguments and the record's `policy` field gone (one header-keys assertion and one
`rec["policy"]` line follow); the stand-alone list naming the engine's scripts.
Not carried, test modules: test_ceiling, test_extractors, test_files_complete,
test_forms_decided, test_gate, test_judge, test_judge_documents, test_judge_forms,
test_judge_sheets, test_prepare (its conversion cases return in task 6.4), test_qwen_reader,
test_room_policy, test_second_estimate, test_write_card, test_write_dataset; the fixtures
fixtures_content and fixtures_gate.
Not carried, cases of carried modules (with their helpers): test_documents
TestRenderedVerdicts, TestReviewBatch21c, test_convert_names_the_reading_shown_and_the_decisions_rendered,
TestReviewBatch21b.test_a_cell_decided_for_the_other_reader_stays_in_its_table,
TestRead.test_no_third_reader_for_a_document; test_presentations
TestRender.test_a_decision_names_its_slide, TestRead.test_no_third_reader_for_a_presentation;
test_images TestJudge, TestFrames.{test_every_frame_of_a_tiff_is_a_unit_read_by_two_readers,
test_a_single_image_is_one_frame, test_a_frame_is_one_figure_as_a_scanned_page_is},
TestUpright.test_a_rotated_jpg_is_shown_upright, TestPixels.{test_transparency_is_shown_on_white,
test_a_large_photo_is_shown_to_a_model_at_a_bounded_size}, TestRefusals.{test_a_tiff_turned_any_other_way_is_read,
test_a_third_reading_of_an_image_is_refused_by_name, test_a_unit_named_with_a_superscript_is_refused_not_crashed},
TestHeic.test_heic_reads_through_pillow_heif; test_readers
TestReadingsRecord.test_policy_is_recorded; test_sheets test_regions_are_refused_for_a_workbook;
test_convert TestClassification.{test_each_sheet_records_its_form_and_signals,
test_a_dataset_read_in_row_blocks_keeps_a_marker_per_block}, TestDryRun, TestReprocessRouting.
Each is a notary verdict, a model reader or judge, a policy, a re-read, a dataset store,
or room routing.
Result: 629 legacy tests pass against the engine, beside fusion-intake's own 87.
Rejected: carrying the room service (a notary and model endpoints inside a skill); rewriting
the readers for Fusion (loses the proven bar); keeping the room's schema name.

## 2026-12-01 — The fusion CLI installs from the plugin's release tag, and installs no skills

Superseded in part by: 2026-12-02 — The Fusion CLI installs from a commit (the bootstrap
installs the release's commit, not its tag). The CLI installing no skills still stands.

Context: Fusion 1.4.3 shipped install.sh/install.ps1, a PyPI package, and `fusion setup` /
`fusion update`, which copied skills bundled in the wheel into every agent's folder. Here
the skills install through the marketplace or `npx skills add` (factory C29: no installer;
C17: the CLI follows the plugin). Two install paths for one skill drift.
Decision: `setup`, `update` and the wheel's bundled skills are gone. The CLI's version is
read from `plugins/fusion/.claude-plugin/plugin.json` (hatch's regex source), so one tag,
`fusion-v<version>`, releases both. Each fusion skill carries `scripts/ensure-fusion.sh`
(byte-identical, beside the house `ensure-uv.sh`): it keeps a fusion at least as new as the
plugin, otherwise runs `uv tool install --force "git+…/skills@fusion-v<version>#subdirectory=
cli/fusion"`; exit 3 offline with the command, exit 1 on a missing tag or other failure.
The conventions card tells the agent to run it instead of stopping. Tested in a sealed
HOME with the GitHub URL rewritten to a local tagged repo (dev/fusion/bootstrap/tests).
Rejected: keeping PyPI (a second release channel to keep in step); `uvx` per call (a
fetch on every command, and no `fusion` on PATH for the human); a version file beside the
CLI (two sources of one number).

## 2026-12-01 — Fusion moves in from bluewaves-creations/fusion
Context: factory C30 brings Fusion 1.4.3 (fusion 076b0e8) into this marketplace as the
`fusion` plugin, history kept (C27); the source repo stays untouched (C28).
Decision: git-filter-repo rewrites, merged with unrelated histories: the four skills to
`plugins/fusion/skills/`, their tests to `dev/fusion/<skill>/tests`, the CLI to
`cli/fusion/` (it installs by uv, not with the plugin), `craft/`, `docs/`, `examples/`
to `dev/fusion/`. A second merge carries `SPEC.md` (the Fusion Convention), `README.md`
and `CONTRIBUTING.md` to `dev/fusion/`, where the docs' `../SPEC.md` links resolve; at
the root they would collide with this repo's ledgers. Fusion's `ruff.toml` (py311) is now
the repo root's. Not carried: `install.sh`, `install.ps1` (C29), and `skills/README.md`,
whose table lives on in dev/fusion/README.md and the root README.
Rejected: a squashed import (loses `git log --follow`); the Convention at the repo root.

## 2026-12-01 — CI runs every gate; the factory through a read-only deploy key
Context: factory C26 asks each marketplace to run its gates in GitHub CI on push. The
factory repo is private; this one is public.
Decision: `.github/workflows/gates.yml` checks this repo and the factory out side by side
and runs the spec check, Craftsman's check and budget, `claude plugin validate`, and
`factory check bluewaves-skills --skip freshness` (freshness reads a machine's installs).
The factory checkout uses a read-only deploy key on skills-factory (secret
FACTORY_DEPLOY_KEY), as the private and 7flows marketplaces do. A fork's pull request has
no secrets and runs this repo's own gates only. Actions pinned by commit.
Rejected: vendoring the gates (a second copy to drift); a personal token.

## 2026-12-01 — Craftsman 3.0.0: the craftsman-* names, inside the 2000-token budget
Context: factory C1 names the nine skills `craftsman-<role>` (craftsman-mode becomes
craftsman-init) so they read as one family in a flat `~/.agents/skills`; C12 keeps
Craftsman's always-on budget (constitution template + skill listing) ≤ 2000 tokens.
Decision: every reference that means a skill carries the prefix: names, routing arrows
(`→ craftsman-plan`), Flow-table cells, descriptions, and prose routes ("route to
craftsman-specify", "craftsman-verify's evidence rules"). The template's ledger and
contract lines keep role shorthand ("verify ticks boxes"): they name the step, and the Flow
table names the skill. The budget is measured as Claude Code lists a plugin's skills, the
longest form (`- craftsman:craftsman-plan: <description>`), plus the template, on o200k and
cl100k (dev/craftsman/budget.py): 1984 / 1991. The prefix and namespace cost about 160
tokens; paid back by tightening the descriptions' "Not for…" lists to their nouns and by
removing text the template stated twice: the Apple placeholder (greenfield and brownfield
already seed that rule), the per-skill commit cadence (each skill states its own), "route via
Maintenance" (the Flow table's row) and "extended review on demand" (craftsman-review's
description). Every trigger is kept, "craftsman mode" and "set up craftsman" included. (Review
2026-12-01 caught a first pass that measured the flat listing and dropped those triggers.)
plugin.json 3.0.0: projects whose constitution routes to bare names must re-run
craftsman-init (refresh). check.sh now checks plugins/craftsman (LICENSE and NOTICE inside
the plugin, C11) in place of the retired mirror.
Rejected: bare names in descriptions (they would name skills that no longer exist);
raising the budget.

## 2026-12-01 — Craftsman moves in from bluewaves-creations/craftsman
Context: Craftsman lived in its own repo (the folder craftsman-2), with a committed plugin
mirror (craftsman-plugin/skills, for Xcode import) and scripts/install.sh. The
skills-factory consolidation gives every skill one home and one install path (factory C29).
Source state, re-read on the day of the move (factory C30): main equals origin/main at
6031485 ("release v2.1.1"), working tree clean, no stash, one branch, every Craftsman
criterion ticked, no work in flight. Licence Apache 2.0 with NOTICE "Craftsman, by Bluewaves".
Decision: the nine skills moved with their history (git-filter-repo, every historical
folder renamed) to plugins/craftsman/skills/craftsman-<role>, craftsman-mode becoming
craftsman-init; the plugin manifest to plugins/craftsman/.claude-plugin; check.sh and the
docs to dev/craftsman/. Not carried: the plugin mirror (one copy, the plugin itself),
install.sh and package.sh (C29). Craftsman's SPEC/PLAN/ADR stay in its source repo, which
the consolidation leaves untouched (C28).
Rejected: a fresh copy without history; keeping the mirror for Xcode import (a non-goal).

## 2026-12-02 — The Fusion CLI pinned by its release tag, not a commit SHA [C62]

Superseded by: 2026-12-02 — The Fusion CLI installs from a commit. Tried for 1.5.3: keep
`@fusion-v<VERSION>`, on the reason that the script cannot name the commit it ships in;
wrong against C62 as frozen, and the two-commit release answers it. Rejected then: a SHA one
release behind (skills and CLI out of step); a PyPI package (a second release channel).

## 2026-12-02 — The Fusion CLI installs from a commit, everything it fetches pinned [C62]

Context: C62 says the CLI installs "from a commit, not a moving tag". Fusion 1.5.3 shipped
with the tag instead, under a wrong reason recorded here first ("the script cannot name its
own commit"); the series review caught it against the frozen text. Decision: a Fusion release
is two commits. The first sets the version (plugin.json, from which the CLI reads its own);
the second writes that commit's SHA into ensure-fusion.sh's COMMIT and is tagged
fusion-v<version>. At the pinned commit the CLI already reports the release's version. The
CLI's runtime dependency (PyYAML) and its build backend (hatchling and the five packages it
needs) are pinned exactly in cli/fusion/pyproject.toml, so the commit fixes everything uv
fetches for it. Tests: the pinned commit is in this repo and carries the plugin's version;
every requirement is `==`. Rejected: a constraints file written by the bootstrap (the
command it prints for the user would lose the pins). Also pinned: the skills CLI in each
README (`npx skills@1.9.1`) and uv 0.13.12 in the bootstrap, both raised from the factory.

## 2026-12-02 — Holds a directory reviewer will clear [C66]

The checklist holds, for a reviewer, two things these plugins do on purpose; the factory's
directory-ready gate does not check them. Griffe's example documents name their images in
front matter (`image: assets/harbour.jpg`), outside Markdown image syntax: Griffe reads
images only from the document's folder, and the examples are what an agent copies. And a
launcher may run a pinned package (`npx skills@1.9.1`, `uvx --from skills-ref==0.1.1`): the
checklist holds every pinned launcher by design. Each is answered in the submission notes.

## 2026-12-02 — The engine speaks for both skills [C70]

`engine/stage.py` is shared by fusion-intake and fusion-converter, so its refusals name no
skill's command: "run the conversion again" (was "re-run prepare"), a multi-frame tiff
"split into single-frame files … and bring those" (was "… admit them individually … inbox/").
fusion-intake's SKILL.md still names prepare and admit, where its agent reads them. Rejected:
per-skill wording passed into the engine, a second message table for one refusal. Batch-4
review item 9: task 4.1's "no behaviour change" held for every outcome, not this wording.

## 2026-12-02 — fusion-converter's two gaps, deferred at finish [C69, C72]

Closed 2026-12-06, fusion 27.0.1: converter.py holds no module state and no unused
parameter (979cab2; its 579 tests kept, every output byte-identical before and after),
and fusion-librarian loads before searching a bucket alone (a219318; its own sealed
trigger set, Sonnet 17/20 to 20/20, held out 6/6 on both models).


- converter.py keeps doc-converter v9.1.3's module shape (a global `results`, unused prefix
  and category parameters) because the 535-test legacy suite imports it as written.
  Reshaping it means rewriting that suite in the same change; no behavior is wrong today.
  Deferred to the next converter change that touches those functions.
  Closed 2026-12-06: a `Results` object is handed to `convert_sheets`, `convert_document`
  and `generate_report`, no module state is left, and the never-passed prefix, category and
  type parameters are gone; the legacy suite passes its own. Same counts (44 + 535), and
  a batch, single, dialect and dry run of intake's fixtures byte for byte the same.
- Sonnet 5.5, asked "Where is the note about the supplier audit?" in a bucket, searches by
  itself and loads no skill (0/3 over three rounds; Opus 3/3). It sits outside C72's set,
  and no wrong skill loads. Deferred to a librarian trigger pass measured on its own
  query set, not tuned blind from one probe.
  Closed 2026-12-06: the librarian's own set (20 tuning queries, 6 held out, run sealed by
  dev/sandbox.py) showed Sonnet searching alone on every find question (3 of 10 owned
  queries missed), not on the curating ones. Stating the query gear's benefit did not move
  it; "load it before searching or reading a bucket's files yourself" did: tuning 20/20 on
  both models, held out 6/6, C72's boundary set still 16/16
  (dev/fusion/fusion-librarian/evals/results/README.md).

## 2026-12-24 — griffe-studio 27.3.0, what the design jury changed and what it did not [C108]

An independent reader judged 67 pages, the 26 samples in every format. Changed in Griffe:
years on strata at their true distance; an owner's line clear of a second owner's; a trail from
beyond Signs ends on a point; a date that may slip is a broken line; a scale that starts inside a
year does not call itself that year; an area of a map without a risk says its name; the accent dot
of a map is larger, so that it holds in grey; a column of scores with one word in it stays right.

- **On a Profile a missing score is words, without the open dot of C103.** On a scale an open dot
  reads as a value: it stood on the best score. C103's own test, "neither looks like a level",
  decides. Levels and Measure, which are tables, keep the dot.
- **The limit at a point keeps its words at the head of its rule** (jury: beside the 5% tick).
  Between two close lines there is no room for words at the tick in any format; the approved
  study drew it so.
- **Slides hang from one line**, also under a heading of two lines. Rejected: centring short
  drawings, which makes the page step from one slide to the next.
- **A map's red score turns to ink where the accent cannot be read on its grey** (jury: no accent
  on that map). Contrast comes first; the name's weight says it.
- **Work on a Span keeps its words over its stroke**, as released in 27.2.0.

## 2026-12-26 — griffe-studio 27.4.0, a phone's sizes and the author's label [C122] [C123]

- **A drawing on Pocket is set at 12 pt, then at 10.5, then refused.** Rejected: one size only,
  which refused drawings a layout could still hold. Before refusing, a phone also moves words:
  Measure's figure over its bar, a limit's name under its figure, Drift's words under their dot.
  What still cannot be read is refused: Levels past three criteria, Measure past three parts,
  long lists of calls. Some dense phone drawings that 27.3.0 built are refused by this.
- **The fixtures' baseline was set again by hand**, since a larger type in the same width breaks
  more lines: copy notes 501 → 577, one more dense matrix refused, one more place in ten that
  cannot set clean on Pocket. The slide count moved by one only because the words it tries come
  from the samples, two of which were reworded. No slide layout changed.
- **A page's section is its `divider`**, never a `##`: running text already names its topic.
- **The tools read titles from the build's own list**, not from the label over them. With labels
  optional, a page without one was no longer measured for its hang line or its fill.
- **A document in `pt-PT` did not build at all**: the typesetter takes a language and a region
  apart. Found by the label's test, which builds in the three languages; fixed with it.

## 2026-12-26 — griffe-studio 27.4.0, the map, what is missing, what is red [C115] [C116] [C117] [C118] [C119] [C120] [C121]

- **On a slide a map prints its names when every cell's names fit in two lines; else every risk is a
  dot.** Rejected: names in some cells and dots in others, two ways to read one map. A short name
  earns its place there, and the guide says so.
- **Two cells with one score take a level's word in the list** ("Decide, likely"). Rejected: numbers
  in the dots, which are a legend.
- **"10 of 50 shown" is a line under the drawing, before its source.** The author gives the 50 in the
  drawing's file or on the table's page; Griffe counts the 10. A pipe table in running text has no
  field of its own: its `Source:` line says it in the author's words.
- **A level over time refuses what it cannot set at true distance** and says which two dates are too
  close. Rejected: moving a date to make room, which would lie. Without `at` the steps are equal.
- **On a phone the line of time runs down the page**, with its ticks. The approved study had none
  there; C119 asks for a tick wherever a report changes nothing.
- **Several red cells hold one level, in one row or one column.** Two levels, or cells scattered over
  rows and columns, are two messages and are refused.
- **The remark on counts speaks for tables of levels alone** (C121 narrowed). Every other drawing
  takes one red mark, so a title that counts three sites could never satisfy it, and "four months
  late" or "a 3% chance" would set it off. Tried on the samples' pages: it speaks on three, rightly
  on two (a title counting two over one red cell), wrongly on one (a title that weighs the red row
  against another by name).
- **A bar chart reserved its figures' room in regular weight and set the red one in medium**: "14 days"
  ran out of a full-width drawing, and the build stopped. Older than this release; found by C117's test.
- **A refusal's advice is tried before it is given, for a number of risks too**: "keep 9" was refused
  again when nine long names overfilled the list; and a name was told a length longer than its own.
- **The cases of this release in tests and guide are written anew**, as C108 asks. The jury's samples,
  26 subjects on paper, slide and phone, stay out of the repo. On a phone two of them must be
  shortened by hand (Measure past three parts, names past their line): C122 says so.

## 2026-12-28 — Griffe Studio 27.4.1: two pages that said something false [C101, C117]

From a room's review of 27.4.0.

- **A figure's words stood on the wrong side of its limit.** The line chart kept "2.9 actual" from
  touching the floor's rule, never from standing beyond it, so a phone showed 2.9 under a floor of
  2.5. The larger Pocket text (C122) made it common; slides had it too, and so did the loss curve's
  tick. Now the words stay on their dot's side, on two lines if need be, or the build refuses.
- **`of:` on calls counted the first level alone**: "2 of 9 shown" over six roles, and a total under
  what is drawn passed. It counts every role drawn, the one who starts included, as the limit of
  2 to 12 roles does and as a reader would count them on the page.
- **No remark when one size shows fewer people than another**: two sizes with different content are
  two drawings in two files, and Griffe cannot know that one shortens the other. `of:` says it.

## 2027-01-02 — Griffe Studio 27.4.2: a word read backwards, and advice that runs out [C110, C101]

From a room's use of 27.4.1, and the factory's check of it.

- **`within: first` is refused on calls, in any case.** Since 27.3.0 it was read as `first: true`, so a
  role to be alerted first was printed as the one who "calls first", and the one who starts lost the
  words. Rejected: printing "first" as written, which leaves the reader to guess the same thing. The
  author writes `first: true`, or `within: first alert`. A file that used it changes one line.
- **A loss curve without room for its words names a way out that always works**, a table. Shorter names
  or fewer high points do not always open the lines; they stay the first advice, since they keep the drawing.

## 2027-01-02 — Fusion 27.0.6: the image library's security fixes reach those who have it

Fusion opens images its user did not make, and pillow 13.1.0 closes faults in doing so, one of them
critical. An installed plugin moves only with its version, so a new lock alone would reach nobody.
Nothing else changes: same commands, same output.
