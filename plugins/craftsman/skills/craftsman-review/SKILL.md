---
name: craftsman-review
description: >
  Judge whether the work is good — architecture, design, code quality —
  after craftsman-verify proved it works. Use when a batch's tasks are all verified
  (systematic batch review), or when the human asks for a review, critique,
  or feedback ("review this", "is this good", extended architecture /
  security / performance passes). Not for proof (craftsman-verify),
  task fixes (craftsman-implement), or re-planning (craftsman-plan).
license: Apache-2.0
compatibility: Benefits from a subagent-capable harness for fresh-context review; requires git.
metadata:
  version: "27.0.1"
---

# Review

Verify proves it works; review asks if it's good — the one verdict that
legitimately belongs to an agent. Picky is the job: no finding is too
small. The bar is AGENTS.md — apply, never invent; propose bar changes to
the human. Name what is *good* too — accurate praise teaches taste.

Mode: batch fully verified → batch review (fixes inline). Any other ask,
or a human-named scope → extended (advisory, no code). Unsure → ask.

## Batch review — closes every batch

1. **Dispatch fresh eyes** — a read-only subagent on the batch range:
   previous boundary commit (batch 1: the spec-freeze commit) → HEAD; you
   compute both SHAs and pass them. Give it: the batch's criteria and
   tasks, the AGENTS.md bar, the checklist below, severity calibration
   (not everything is critical), and the evidence rule — every finding
   cites file:line plus a failure scenario or concrete counterexample.
   No subagent → self-review after re-reading spec and bar, same rules;
   a single-task batch may use it too — note the choice in the report.
   Tripwire: your dispatch contains "do not flag", "at most minor", or a
   pre-graded severity → delete it; the reviewer adjudicates, never you.
2. **Checklist** — spec compliance (the diff does what the criteria say,
   nothing else — and if the plan itself is wrong, say so) · architecture
   & design (`references/architecture.md`) · code quality
   (`references/code-quality.md`) · tests (meaningful assertions — would
   the mutation die?) · conventions (AGENTS.md examples; platform-vendor
   skills — e.g. Apple's for SwiftUI/testing — outrank generic idiom).
3. **Receive with rigor** — verify each finding against the code before
   acting; no performative agreement. Unconfirmable → mark plausible, the
   human decides. Any finding unclear → clarify before fixing *any*;
   findings interrelate. Wrong finding → push back with reasoning.
4. **Improvement loop** — fixes follow craftsman-implement's rules (fix/refactor
   commits) → craftsman-verify (fresh evidence) → re-review the fix diff only;
   craftsman-verify's "→ craftsman-review" inside the loop resumes here — step 1's full
   dispatch happens once per batch. Loop until no critical or important
   findings remain; minors: fix now or log to PLAN.md Gaps with the
   reason inline — never silently dropped.
5. **Report** — strengths, findings with outcomes, what went to Gaps.
   Then "→ craftsman-plan" (re-plan) closes the boundary.

## Extended review — on demand, advisory, never a gate

The human names the scope; read the lenses that fit: `references/architecture.md`,
`references/code-quality.md`, `references/security-performance.md` (trust, speed).
Output: ranked findings (evidence rule) and a proposed improvement batch
for PLAN.md — the human approves first. This mode changes no code.

## Never

- Skip batch review because the batch "was simple".
- Re-litigate or contradict a gate's verdict — gate output is settled fact.
- Fix a finding you haven't confirmed against the code.
- Land review fixes without going back through craftsman-verify.
- Let an extended review block a commit, a batch, or a ship.
