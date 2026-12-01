# Decisions — Bluewaves Skills

Read before re-litigating anything. Newest first.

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
