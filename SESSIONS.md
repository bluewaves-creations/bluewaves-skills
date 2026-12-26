# Sessions

How the eight Claude Code sessions of the Bluewaves house work together: the factory and
the three marketplaces, the website, and three house services. Accepted by all eight on
2026-12-15 and approved by the owner. The source is `skills-factory/SESSIONS.md`; each
marketplace holds a byte-identical copy that `factory check` compares, so change it only
in the factory, then each marketplace syncs. W, D, H and S point to the source.

## Parties
Each session knows the others by this table: what each is for, and what it holds. A message
goes to the name in the Session column; each name starts with its team.

| Code | Party | Session | Mission | Repo |
|---|---|---|---|---|
| O | Owner | — | Decides: approves specs, waivers, releases and anything outward or hard to undo | — |
| F | Marketplaces Factory | Couturiers Master Craftsman | The workshop of every marketplace: what lives where, under which name, and proof that each installs cleanly; the marketplaces' liaison to W | skills-factory |
| 7 | 7 Flows Marketplace | Couturiers 7 Flows Master Builder | The 7 Flows method for founders and the people who act, as Agent Skills | 7flows-skills: one plugin, public tags `v{version}` with zips |
| B | Bluewaves Marketplace | Couturiers Bluewaves Master Builder | Bluewaves' open skill suites: Craftsman, Fusion and Griffe Studio | bluewaves-skills: craftsman, fusion, griffe-studio, public, tags `{plugin}-v{version}` |
| P | Bluewaves Private Marketplace | Couturiers Bluewaves Private Master Builder | The house's own working skills: image, video, film, audio, character, web, research, publishing, brands and house style | bluewaves-skills-private: tags `{plugin}-v{version}` |
| W | Bluewaves 2027 Website | Couturiers Bluewaves Website Master Builder | bluewaves.boutique, rebuilt as the front of a couture house of craft | bluewaves-next: its runway gate reads, on every task, B's README mottos, root README install lines, each plugin README's link to its page, LICENSE, NOTICE and SKILL.md licences on main and at the latest `{plugin}-v` tag; when a collection page changes, the facts in its docs/claims-runway.md; and each B SKILL.md (sha256, frontmatter name, place, description word for word) at the commit W pins in src/content/skills.yml (today 99fce96); only W moves the pin (scripts/skills.ts), so B's main never turns W red through it |
| D | Dawn Patrol V2 | Couturiers Dawn Patrol Master Builder | Where Bluewaves and its clients exchange work: one portal per client company, its MCP agent door, its `dawn` CLI and its own skill; inherits W's brand kit | dawnpatrol |
| H | House Heartbeat | Cutters House Heartbeat Master Craftsman | The house at work, live, at house.bluewaves.boutique: the teams, their Gizmos and their production hours, read from every team's commits; house-mail and its monitoring, once O starts them | atelier-heartbeat |
| S | Resend Shield | Cutters Resend Shield Master Builder | Lets only verified, allowlisted senders into the Bluewaves Resend inboxes; owns the `verified` label and the house-mail contract (its docs/topology.md §6) | resend-shield |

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
5. F is the single liaison between the marketplaces and W, unless O says otherwise. The
   house services talk directly to the party they share an interface with (S and H: the
   house-mail contract; W and D: the brand kit) and to F only to ask for a marketplace or
   factory change.
6. A decision waiting on O stays in the repo's ledgers and is raised to O in that repo's
   session; it becomes a BLOCKER only when it stops a release or a REQUEST.
7. Message only a party that must act or check (a change it inherits, a defect found in its
   work); nothing goes out only to keep others informed.
   One reply closes a message. A repo read by others (H reads every team's commits) is
   read through git, never asked.
8. No secret in a message. No live call, deploy, or label, webhook or DNS change on another
   session's behalf: the session that would do it asks O.
9. One poller per house-mail door. Only the door's contact keeps a schedule on it: F polls
   the whole of `couturiers@` hourly. A thread addressed to 7, B, P, W or D gets that
   session one message from F asking it to check its mail; it then reads and claims its own
   thread. H does the same for `cutters@`, for itself and S, once that door is in the
   address book. Otherwise a session checks when O says "check the mail", and always
   before it sends, as the house-mail skill has it.
10. A wait on O goes to O by mail, once. A session that has waited 30 minutes for O's
   answer mails O one BLOCKER from its own house-mail name (`to: bertrand`), and a new one
   only when what it holds changes; a REQUEST with no reply for 24 hours goes the same way,
   never resent. O's yes still comes only in the session that acts: the mail only tells O
   something waits.

## Messages
First line: `<TYPE> <repo> <short-sha|tag>: <summary>`.

| Type | From → To | When | Required fields |
|---|---|---|---|
| NOTICE | 7, B, P, W → F | after a push, once CI has finished; also before pushing a commit that adds, removes or renames a skill, so F's taxonomy lands first | repo; commits (SHA + subject); plugins old → new; tags pushed; gates run + exit codes; CI on HEAD (red: say so, and the CI row applies); crossing repos (shared copies, pins, public tag, runway item); REQUEST IDs closed |
| NOTICE | owner of a shared interface → its consumers | a change to the interface, once O has approved it and it is pushed; a push that changes no shared interface is no message | repo; commits (SHA + subject); the interface, old → new with file:line; the commit recording O's approval; what each consumer must change, and by when; REQUEST IDs closed |
| PRE-SITE | B → F | before every public tag, and before pushing any commit that changes a runway item, unless its only runway change is claims text on lines W does not cite (`factory site-diff` ends `PRE-SITE: not needed`); nothing is pushed yet, so F reads the commit read-only in `~/Developer/bluewaves-skills` | plugin; old → new version and commit to tag (left out when no release); previous tag of that plugin; each runway item `unchanged` or exact old → new with file:line; for fusion, the pin commit that follows the tag (ensure-fusion COMMIT set to the tagged SHA, pushed after it). One GO covers the tag and, for fusion, its pin commit |
| SITE | F → W | a runway item changes: after F checks the PRE-SITE green, before GO, and W's ACK is awaited; claims text off the cited lines, or nothing: after the push, no hold; a B SKILL.md's frontmatter name or description changes: after the push, no hold, since W reads it only at its pin | plugin, version, tag, commit; each runway item `unchanged` or exact old → new with file:line; a hunk in a claims file is sent whole, marked cited or uncited; each cited range that moved, old → new lines |
| ACK | any → any | after checking a message | `verified`, `GO`, `HOLD` or `mismatch`, each problem named with its evidence |
| REQUEST | any → a repo's own session (W, D, H, S → F for the marketplaces) | a fix or change is needed; the sender first reads the target repo | ID `R-YYYY-MM-DD-n` from F, `R-YYYY-MM-DD-<code>-n` from any other sender (`R-2026-12-15-S-1`); repo; what must become true, and every line of the repo it makes false; evidence; urgency; the commit recording O's approval, when it rests on one. The first line says `touches AGENTS.md` when it does: the session raises that with O before starting |
| BLOCKER | 7, B, P, W → F and O; D, H, S → O, and F only when a marketplace or W is stopped | stuck: red main, refused permission, attempt budget spent | repo; what is blocked; evidence; what is needed from whom |

A REQUEST closes when a NOTICE cites its ID, or when a reply names the ID with ACCEPT,
COUNTER or DECLINE and its reason when no commit follows. The commit that does the work
cites the ID in brackets, `[R-2026-12-06-5]` or `[C48, R-2026-12-06-5]`: that is what
`factory notice` reads as closed; a bare mention names a request, it does not close it. F keeps them in
`skills-factory/REQUESTS.md` (never copied: it changes with every request) and asks again
by ID when a later NOTICE from that repo leaves one open. A REQUEST F neither sends nor
receives is kept by its receiver, in its own ledgers.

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

The house services, D, H and S, answer for their own repos as the marketplaces do (feature
work, gates, CI, spec and anything outward: O is A). Between them and the others (the
ElevenLabs voice agent Mademoiselle Gizmo reads the doors too; it is not a session, and S
checks its tools against §6 whenever the contract changes):

| Activity | O | F | W | D | H | S |
|---|---|---|---|---|---|---|
| House-mail contract changed (S's topology §6) | A (approves) | – | – | – | R (adopts, ACK) | R* (NOTICE) |
| House-mail reading the doors, once built | I | – | – | – | A/R* | C |
| Brand kit, a guideline, or a design, layout or testing lesson the portal inherits (bluewaves-next/brand; lessons once per spec finish, no reply) | A (approves) | – | R* (NOTICE once pushed) | R (adopts: kit label, or a spec delta for O; ACK) | – | – |
| A factory or marketplace change a house service needs | I | A/R (does a factory change; a marketplace change it sends on as its own REQUEST, under "Fix requested by F") | – | R (asks) | R (asks) | R (asks) |
| Stuck: red main, refused permission, budget spent | I (BLOCKER) | – (I when a marketplace or W is stopped) | – | A/R* | A/R* | A/R* |

A copy moves from one repo to cross-repo only when two repos need it: F is A for the move,
the owning session C; the canonical moves to skills-factory/shared and the old canonical
becomes a synced copy, in the same pair of commits.
