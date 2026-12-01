# Evaluation matrix

> Measured results for the griffe-studio skill 1.0.0, per harness and model, with the method and its limits.

---

## Pairs tested

| Harness | Model | Trigger | Output |
|---|---|---|---|
| Claude Code 2.1.322 | claude-opus-5-5 | 19 of 20 | 3 of 3 cases |
| Claude Code 2.1.322 | claude-sonnet-5-5 | not run | 3 of 3, after one fix |
| Claude Code 2.1.322 | claude-haiku-5-5 | not run | 3 of 3 |

Run on 11 November 2026. No other harness has been tested: results elsewhere are unknown, not assumed.

## Trigger evals

Twenty queries (`trigger-queries.json`), ten that should load the skill and ten near misses, two runs each, threshold 0.5. The split is fixed in `split.json`. Results are in `results-trigger.json`.

The sandbox was a project folder holding the files the queries name, with four skills installed in it (this one and three brand skills). The account's own skills were present too, some sixty of them, including skills for PDF files, slides, Word and PowerPoint: the skill was chosen, or left alone, against real competition.

| Set | Queries | Passed | Misses |
|---|---|---|---|
| Train | 12 | 12 | none |
| Validation | 8 | 7 | p9 |
| All | 20 | 19 | no false positive |

- **p9** asks to fix and rebuild "the pdf you built". The sandbox held no built document, so the agent looked for one, found none and stopped: a fault of the fixture, not of the description. With a built document in the sandbox the query loaded the skill in 2 of 2 runs (run separately; the table keeps the first result).
- **Turn budget matters.** A first run capped each session at 4 turns and scored 17 of 20: on three queries the agent was still reading the folder when the cap fell. The table is the run with 10 turns.

Description history:

| Version | Turns | Result | Change |
|---|---|---|---|
| a | 6 | 19 of 20 | First description; a handout "to print" was missed |
| b (shipped) | 4 | 17 of 20 | Adds "or to print" |
| b (shipped) | 10 | 19 of 20 | The same, with room to choose |

Version a was read from transcripts: its sessions ended with an error code at the turn cap and the tool did not score them.

## Output evals

Three cases (`evals.json`), each in a fresh session and a fresh folder holding only the case's files and the packaged skill. Records are in `output/`: the grading with its evidence, tokens and time, and the document the agent wrote.

| Round | Package | Model | Report | Brief | Deck |
|---|---|---|---|---|---|
| `iteration-1` | first | Opus 5.5 | 6 of 6 | 5 of 5 | 5 of 5 |
| `iteration-2` | first | Sonnet 5.5 | 6 of 6 | 5 of 5 | 2 of 5 |
| `iteration-2` | first | Haiku 5.5 | 6 of 6 | 5 of 5 | 5 of 5 |
| `iteration-3` | with the fixes | Sonnet 5.5, 2 runs | | | 5 of 5, twice |
| `iteration-3` | with the fixes | Haiku 5.5 | | | 5 of 5 |

A session cost $0.40 to $1.00 on Opus, $0.15 to $0.40 on Sonnet, under $0.10 on Haiku, and took one to two and a half minutes.

What the transcripts show:

- Every session loaded the skill first, read the template's example and its pages in `docs/pages.md`, wrote the document, checked it, built it and looked at the contact sheet.
- No session edited `core/` or `templates/`, and none drew a chart by other means than a data file.
- Every figure, date, name and quote traces to the notes. Each reply lists what was inferred or left out.
- The off-ratio photograph was cropped to an allowed ratio in every case that uses it, and the reply says so.

What the smaller models found, and what was changed for it:

| Finding | Change |
|---|---|
| Sonnet stopped to ask which title to use when the requested one was over the limit | A gotcha gives the default: split or shorten, build, say what changed |
| Haiku cut the title at a comma and kept the comma | The validator refuses a title that ends on a comma, a semicolon or a colon |
| All three reruns first cropped the slide cover's photograph to 16:9, which its upright frame cuts down to too few pixels | The build's message now names the ratio nearest the frame |
| Agents filled required fields the material did not give (a validity date, a split of months) | A gotcha: write the plainest true value and list it in the reply |

One assertion was wrong and was corrected after the first round: it asked for a deck title of at most 8 words, where the validator's limit is 14.

## What was not run

- **No baseline without the skill.** The sandbox did not permit an unattended session with an open shell, which a session without the skill needs to produce any PDF. The cases show that the skill works, not how much better it is than no skill.
- **One run a case and model**, two for the deck on Sonnet after the fix. Variance is barely known.
- **No blind judge and no human review.** Grading was done by the session that wrote the skill, with mechanical checks (validator, page counts, image ratios, a diff of the skill's files) and a reading of each document against its notes. A person should look at the PDFs.
- **No trigger eval on the smaller models.**
- **No brand of one's own through the skill.** Setting up a brand (`docs/brands.md`) has no output case yet; building in a brand kept as a skill is covered by the three brand skills' own cases, on all three models.

## Method notes

- Sessions were started with `claude -p`, tools limited to reading, writing, the skill tool and `uv run`.
- The first two rounds ran on the 1.0.0 package as it stood before the changes in the table above; the last message change (the ratio named with a low resolution) came after the third round and has not met an agent yet.
- The sessions of rounds two and three shared one Python environment to save disk; the package's own install was tested apart, with uv and with pip.
- A single-turn eval undercounts a skill the agent loads only after asking for missing input.
- To re-run the trigger evals, seed the sandbox with a built document so that p9 is answerable.
