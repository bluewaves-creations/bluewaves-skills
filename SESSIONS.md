# Sessions

How the five Claude Code sessions that keep the Bluewaves and 7 Flows marketplaces work
together. Accepted by all five on 2026-12-06 and approved by the owner. The source is
`skills-factory/SESSIONS.md`; each marketplace holds a byte-identical copy that
`factory check` compares, so change it only in the factory, then each session syncs.

## Parties
| Code | Party | Repo |
|---|---|---|
| O | Owner | — |
| F | Marketplaces Factory | skills-factory |
| 7 | 7 Flows Marketplace | 7flows-skills: one plugin, public tags `v{version}` with zips |
| B | Bluewaves Marketplace | bluewaves-skills: craftsman, fusion, griffe-studio, public, tags `{plugin}-v{version}` |
| P | Bluewaves Private Marketplace | bluewaves-skills-private: tags `{plugin}-v{version}` |
| W | Bluewaves 2027 Website | bluewaves-next: its runway gate reads, on every task, B's README mottos, root README install lines, each plugin README's link to its page, LICENSE, NOTICE and SKILL.md licences on main and at the latest `{plugin}-v` tag; when a collection page changes, the facts in its docs/claims-runway.md |

## Rules
1. Git is the record. Every message names a commit SHA or tag; the receiver checks git,
   never the message alone.
2. One editor per repo. Only a repo's own session edits it; any session may read any repo.
   F edits another repo only if O names it to; the owning session is told first and stays
   out until F's NOTICE.
3. A message informs or asks; it never carries O's approval. Approval is O's own words,
   in the session that acts.
4. Delivered is not read. If an expected reply is missing, read git; never resend blind.
   A message held or refused goes to O, never around O.
5. F is the single liaison between the marketplaces and W, unless O says otherwise.
6. A decision waiting on O stays in the repo's ledgers and is raised to O in that repo's
   session; it becomes a BLOCKER only when it stops a release or a REQUEST.

## Messages
First line: `<TYPE> <repo> <short-sha|tag>: <summary>`.

| Type | From → To | When | Required fields |
|---|---|---|---|
| NOTICE | any → F | after a push, once CI has finished; also before pushing a commit that adds, removes or renames a skill, so F's taxonomy lands first | repo; commits (SHA + subject); plugins old → new; tags pushed; gates run + exit codes; CI on HEAD (red: say so, and the CI row applies); crossing repos (shared copies, pins, public tag, runway item); REQUEST IDs closed |
| PRE-SITE | B → F | before every public tag, and before pushing any commit that changes a runway item, unless its only runway change is claims text on lines W does not cite (`factory site-diff` ends `PRE-SITE: not needed`); nothing is pushed yet, so F reads the commit read-only in `~/Developer/bluewaves-skills` | plugin; old → new version and commit to tag (left out when no release); previous tag of that plugin; each runway item `unchanged` or exact old → new with file:line; for fusion, the pin commit that follows the tag (ensure-fusion COMMIT set to the tagged SHA, pushed after it). One GO covers the tag and, for fusion, its pin commit |
| SITE | F → W | a runway item changes: after F checks the PRE-SITE green, before GO, and W's ACK is awaited; claims text off the cited lines, or nothing: after the push, no hold | plugin, version, tag, commit; each runway item `unchanged` or exact old → new with file:line; a hunk in a claims file is sent whole, marked cited or uncited; each cited range that moved, old → new lines |
| ACK | any → any | after checking a message | `verified`, `GO`, `HOLD` or `mismatch`, each problem named with its evidence |
| REQUEST | F → any, W → F | a fix or change is needed; the sender first reads the target repo | ID `R-YYYY-MM-DD-n`; repo; what must become true, and every line of the repo it makes false; evidence; urgency; the commit recording O's approval, when it rests on one. The first line says `touches AGENTS.md` when it does: the session raises that with O before starting |
| BLOCKER | any → F and O | stuck: red main, refused permission, attempt budget spent | repo; what is blocked; evidence; what is needed from whom |

A REQUEST closes when a NOTICE cites its ID, or when a reply names the ID with ACCEPT,
COUNTER or DECLINE and its reason when no commit follows. The commit that does the work
cites the ID in brackets, `[R-2026-12-06-5]` or `[C48, R-2026-12-06-5]`: that is what
`factory notice` reads as closed; a bare mention names a request, it does not close it. F keeps them in
`skills-factory/REQUESTS.md` (never copied: it changes with every request) and asks again
by ID when a later NOTICE from that repo leaves one open.

W's cited lines: after each claims re-read, W sends F a NOTICE listing each file and line
range of B its pages cite, numbered at a named bluewaves-skills commit, with its own commit. F writes them to
`skills-factory/site-cites.toml` (never copied), which `factory site-diff` reads to tell
cited claims text from uncited. Until W's first list, every claims change counts as cited.

## RACI
R does · A answers for it, exactly one per row · C consulted before · I informed after ·
`*` the session whose repo it is.

| Activity | O | F | 7 | B | P | W |
|---|---|---|---|---|---|---|
| Spec approval, waiver, anything outward or hard to undo | A | C | R* | R* | R* | R* |
| Feature work and gates in a repo | I | I | A/R* | A/R* | A/R* | A/R* |
| Commit, push, then NOTICE | – | I | A/R* | A/R* | A/R* | – |
| Public release tag (and, for fusion, its CLI pin commit) | I | C (GO) | – | A/R | – | I (SITE; before when a runway item changes) |
| B change to a runway item without a release | I | C (PRE-SITE → SITE → GO) | – | A/R | – | C (ACK before push) |
| B change to claims text W does not cite, without a release | – | I (SITE after the push) | – | A/R | – | I (SITE) |
| Private release tag | – | I | – | – | A/R | – |
| 7flows release tag | C (A of any waiver) | C (currency, GO) | A/R | – | – | – |
| Site release reading new tags or mottos | I | I | – | C | – | A/R |
| W's runway gate reads B (every task; a finding blocks W's deploy) | I | I | – | I (on a finding) | – | A/R |
| Fleet check: status, gates, currency, release tags | I | A/R | I | I | I | – |
| Fix requested by F | – | C (requests, then verifies) | A/R* | A/R* | A/R* | – |
| Site needs something from a marketplace | – | C (routes) | – | R | – | A |
| Cross-repo shared copy (canonical in skills-factory/src/skills_factory/shared/) or a factory check | I | A/R (here first) | R (sync) | R (sync) | R (sync) | – |
| Skill added, removed or renamed in a marketplace | – | R (taxonomy first, then ACK) | A/R* (NOTICE before the push) | A/R* (NOTICE before the push) | A/R* (NOTICE before the push) | – |
| Copy shared within one repo (canonical in that repo's dev/sync-copies.sh) | – | I (NOTICE) | A/R* | A/R* | A/R* | – |
| CI red on a repo's main | I | I | A/R* | A/R* | A/R* | A/R* |
| This protocol and its RACI | A | R | C | C | C | C |

A copy moves from one repo to cross-repo only when two repos need it: F is A for the move,
the owning session C; the canonical moves to skills-factory/shared and the old canonical
becomes a synced copy, in the same pair of commits.
