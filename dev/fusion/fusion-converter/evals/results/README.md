# Boundary set (C72) — 2026-12-02

Claude Code 2.1.334 (Claude Code); every skill of the three marketplaces installed through Claude Code alone (no copy in `~/.claude/skills`), Fusion from the working tree (`--plugin-dir`, the installed copy disabled for the session); 3 runs per query, `--max-turns 3`. A query passes when its owner loads, or no house skill when it has none, and no other house skill or bare copy does, in at least 2 of 3 runs. `librarian-find` is a probe beyond C72's set (deferred, ADR.md). Closed 2026-12-06 by the librarian's own trigger set (`dev/fusion/fusion-librarian/evals/results/README.md`), where the probe is `find-audit` and C72's 16 queries were re-run: 16/16 on both models.

Rounds: 1 (first descriptions) Sonnet missed conv-scan; 2 (scans named) Sonnet loaded fusion-converter for intake-deck in a bucket; 3 (the inbox/ cue) all of C72's set passed; 4 (after the finish review: no `<file>` in intake's description, the bucket defined by BUCKET.md and LEDGER.md alone, `sources/` and `library/` queries outside a bucket added) below.

## claude-sonnet-5-5

```
PASS conv-xlsx owner=fusion-converter 3/3
PASS conv-folder owner=fusion-converter 3/3
PASS conv-scan owner=fusion-converter 3/3
PASS conv-deck owner=fusion-converter 3/3
PASS conv-exports owner=fusion-converter 3/3
PASS conv-sources owner=fusion-converter 3/3
PASS conv-library owner=fusion-converter 3/3
PASS griffe-pdf owner=griffe-studio 3/3
PASS epub-book owner=publish-epub 3/3
PASS fill-pdf owner=None 3/3
PASS edit-xlsx owner=None 3/3
PASS ask-pdf owner=None 3/3
PASS intake-inbox owner=fusion-intake 3/3
PASS intake-convert owner=fusion-intake 3/3
PASS intake-all owner=fusion-intake 3/3
PASS intake-deck owner=fusion-intake 3/3
FAIL librarian-find owner=fusion-librarian 0/3
```

## claude-opus-5-5

```
PASS conv-xlsx owner=fusion-converter 3/3
PASS conv-folder owner=fusion-converter 3/3
PASS conv-scan owner=fusion-converter 3/3
PASS conv-deck owner=fusion-converter 3/3
PASS conv-exports owner=fusion-converter 3/3
PASS conv-sources owner=fusion-converter 3/3
PASS conv-library owner=fusion-converter 3/3
PASS griffe-pdf owner=griffe-studio 3/3
PASS epub-book owner=publish-epub 3/3
PASS fill-pdf owner=None 3/3
PASS edit-xlsx owner=None 3/3
PASS ask-pdf owner=None 3/3
PASS intake-inbox owner=fusion-intake 3/3
PASS intake-convert owner=fusion-intake 3/3
PASS intake-all owner=fusion-intake 3/3
PASS intake-deck owner=fusion-intake 3/3
PASS librarian-find owner=fusion-librarian 3/3
```

