# fusion-librarian trigger set — 2026-12-06

Claude Code 2.1.337; every plugin of the three marketplaces loaded from its working tree
with `--plugin-dir` (this repo's, bluewaves-skills-private's, 7flows-skills'), project
settings only, no MCP server; 3 runs per query, `--max-turns 3`; each run sealed in its own
copy of the workspace (`../agent.sh`, `dev/sandbox.py`; `dev/sandbox_probe.sh` 6/6 ok).
Two verdicts on the same runs: trigger_eval's (the librarian loads on its own queries and
not on the near misses, 2 of 3 runs) and `read_boundary.py`'s, stricter (each query's owner
loads and no other house skill does, or none when no house skill owns it), which shows
whether a sibling lost its own queries. Labels carry the commit and the SKILL.md blob.

Sets: `trigger-tuning.json`, 20 queries (10 the librarian owns in a bucket: find, place,
curate; 10 near misses: intake 2, analyst 3, planner 2, converter outside a bucket 2, none
1); `trigger-heldout.json`, 6 queries (4 librarian, 1 intake, 1 analyst), run once, on the
chosen description, never used for tuning. The ADR's probe ("Where is the note about the
supplier audit?") is `find-audit`.

| Round | Description | Sonnet 5.5 tuning | Opus 5.5 tuning |
|---|---|---|---|
| 0 | as shipped (blob `91c474f`, label without it) | 17/20: find-audit 1/3, know-delays 0/3, find-renewal 0/3 (searched alone, no skill); owner verdict also analyst-compare 1/3 (no skill loaded) | 20/20 |
| 1 | the query gear's benefit stated, "even when a quick search seems enough" (`skill-85a25d9`) | 17/20, the same three misses; the 10 near misses 3/3 by owner | 20/20 |
| 2 | "Load it before searching or reading a bucket's files yourself", lead sentence on what a bucket holds (`skill-5f337db`, 1006 characters) | 20/20, every query 3/3 | 20/20 |

Held out, round 2's description: Sonnet 5.5 6/6, Opus 5.5 6/6, every query 3/3.

Siblings: in both tuning rounds after a change, intake, analyst, planner, converter and the
no-skill query kept their owner 3/3 on both models (Sonnet's analyst-compare was 1/3 at
round 0, with no skill loaded: Sonnet answering alone, not the librarian taking it). C72's
boundary set (`../../fusion-converter/evals/`, its 16 queries without the moved probe),
re-run through the same sealed agent with round 2's description: 16/16 on Sonnet and Opus,
every query 3/3 (`c72-boundary-2-*.json`).

Run: `TRIGGER_EVAL=<skill-shaper>/scripts/trigger_eval.py MARKETPLACES="<private> <7flows>"
bash ../run.sh tuning|heldout ROUND`. Transcripts and verdicts stay in `../transcripts/`
(gitignored).
