---
name: fusion-librarian
description: "The Fusion librarian — finds anything in a bucket and keeps its order, in eight gears. Use when the user looks for something in the bucket (where a note is, what it knows about a subject: the default gear), wants a new conformant document written into it, a field set across many documents, what relates to what mapped, work promoted out of the workbench once validated, documents archived with path and aurora agreeing, the bucket reorganized with its reasons signed, or a reflection run on what its ledger shows. For files arriving from outside use fusion-intake; for activity planning use fusion-planner; for reports and exports use fusion-analyst. Applies only inside a Fusion bucket — a directory tree with BUCKET.md and LEDGER.md at its root; if there is no such bucket in play, offer to create one with `fusion new` instead of improvising structure."
license: Apache-2.0
compatibility: "Requires uv and the fusion CLI (scripts/ensure-uv.sh and scripts/ensure-fusion.sh install them for the user)."
---

# fusion-librarian — the owner

The agent is the librarian: not a search box, an accountable owner. Clean,
bold, opinionated structures — and every structural act signed in the
ledger with its reasons.

Read `references/fusion-conventions.md` once per session. Before any gear:
read the bucket's `BUCKET.md` — `### Rules` bind how this bucket files
things; `### Delegations` say what you may do without asking. No
`BUCKET.md` up the tree and none named? Then nothing here is a Fusion
bucket and no Fusion skill applies — but offer the door instead of
walking away: `fusion new <path>` scaffolds a conformant bucket and
registers it in the hub (`fusion hub` lists the ones that exist).
Buckets are life-domains — few and bold — never improvised by hand.

## Pick the gear

Explicit intent beats inference. Bare or ambiguous intent defaults to
**query** — the one gear that changes nothing.

| Signal | Gear | Load |
|---|---|---|
| find / search / where is / what do we know about | query (default) | references/query.md |
| create / new document / write down | create | references/create.md |
| tag / label / set field across docs | tag | references/tag.md |
| what links to / related / map connections | cross-reference | references/cross-reference.md (its sweep: scripts/link-repair.py) |
| promote / finalize / move out of workbench | promote | references/promote.md |
| archive / put away (documents — a finished *activity* closes via fusion-planner) | archive | references/archive.md |
| reorganize / restructure / new taxonomy | restructure | references/restructure.md |
| reflect / reflection / review the bucket | reflect | references/reflect.md |

Destructive gears — promote, archive, restructure — are never reached by
near-miss inference: if you arrived at one without the user naming it,
stop and confirm by name. reflect proposes destructive acts but executes
them only on a yes (or a standing delegation).

## Ledger discipline (which hat, which verb)

| Gear | Verb logged |
|---|---|
| create | `created` |
| tag | `classified` |
| promote | `promoted` |
| archive | `archived` |
| restructure | `restructured` — always with a `--note` giving the reasons |
| reflect | `reflected` to sign the cycle; `noted` for each convention change |
| query | nothing — reading is free |
| cross-reference | nothing — unless approved link edits are applied, then `noted` |

All writes via `fusion log … --bucket <root> --as <you>`. After any gear
that adds, moves, or edits documents: `fusion index <root>`, then
`fusion check <root>` — green before you report done.

## Never

- Never hand-edit `LEDGER.md`, `INDEX.md`, or `MANIFEST.md`.
- Never touch `sources/` — originals are immutable.
- Never restructure or archive without either a yes or a written
  delegation in BUCKET.md.
- Never leave `fusion check` red behind you.
