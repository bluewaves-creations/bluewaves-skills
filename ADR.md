# Decisions — Bluewaves Skills

Read before re-litigating anything. Newest first.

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
