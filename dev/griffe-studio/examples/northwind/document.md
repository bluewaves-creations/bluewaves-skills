---
griffe: 1
template: report
brand: neutral
formats: [a4, pocket]
lang: en
title: The shape of the work
subtitle: What eighteen months of field notes say about how Northwind decides
client: Northwind Cooperative
date: 2026-11-07
version: 1.0
confidentiality: Confidential
authors:
  - Bertrand Dour, Bluewaves
---

```griffe cover
variant: image
image: assets/harbour.jpg
alt: The Harbour site at dawn, boats moored in still water
```

```griffe title
distribution: Board members and the leadership team
```

```griffe contents
```

```griffe summary
title: What we found
items:
  - Decisions stall wherever ownership is shared. Nobody holds the final word, so the decision waits for the next meeting.
  - Teams that write their reasoning down before they meet decide in less than half the time.
  - Most of the friction is already known to field staff, but the reports never reach them.
  - The Harbour site is the outlier. It adopted a decision log in 2024 on its own initiative.
  - Leadership underestimates the problem. 70% of leaders call decisions clear, against 28% of staff.
  - Nobody is against change. 81% of staff want one owner per decision.
```

```griffe divider
variant: solid
title: Ownership comes first
lead: Where two managers share a decision, both wait for the other.
```

## Where the answer sits

Every organisation already holds the answer to its hardest question. At Northwind it sits in field notes, in a spreadsheet nobody opens, in the pause before someone says what they really think.

Where two managers share a decision, both wait for the other. A shared decision takes a median of 9 days to close. With a single owner it takes 4.[^1]

The pattern repeats at every level. A regional manager waits for the site lead to confirm; the site lead waits for the regional manager to decide. Each believes the other holds the call, and the decision sits in the space between them. Nobody is negligent. The structure never says who decides, so everyone defers politely, and the meeting ends with an action to discuss it again.

The decision log makes the cost visible. Decisions with one named owner close in less than half the time, and they are reopened less often. The difference is not seniority or skill: the same managers close faster when the invitation names one of them.

![Median days to close a decision, by ownership type](assets/closing-time.yaml "Source: Northwind decision log, Jan 2025–Sep 2026")

[^1]: The decision log and an audit of 312 meetings, Jan 2025–Sep 2026.

```griffe numbers
title: What the audit shows
items:
  - value: 46%
    label: of 312 audited meetings ended with no decision on record
    source: Meeting audit 2026
  - value: 9 days
    label: median time to close a shared decision
    source: Northwind decision log
  - value: 4 days
    label: median time to close with a single owner
    source: Northwind decision log
  - value: 2.25×
    label: faster when one person owns the call
    source: 9 days against 4
```

```griffe statement
variant: quote
text: We never lacked information. We lacked someone whose job it was to decide.
attribution:
  name: Site lead
  role: Northwind Field Operations
```

```griffe divider
variant: solid
title: Writing the reasoning first
lead: At Harbour, 78% of meetings end with a decision. Elsewhere, 41%.
```

```griffe table
title: Decisions by site, 2025–2026
columns: [Site, Decisions logged, Median days, Meetings decided]
rows:
  - [Harbour, 142, 4, 78%]
  - [Field, 98, 9, 44%]
  - [Depot, 61, 11, 39%]
  - [Office, 117, 8, 41%]
source: Northwind decision log, 2025–2026
```

```griffe statement
variant: quote
text: The note takes twenty minutes. It saves us the meeting.
attribution:
  name: Harbour team member
```

```griffe image
image: assets/workshop.jpg
alt: Hands sorting printed notes on a workshop table
caption: Preparing the one-page note before a decision meeting.
```

```griffe divider
variant: solid
title: What gets lost
lead: An unrecorded decision is made twice, and staff feel it most.
```

```griffe figure
variant: single
title: Harbour decides almost twice as often
image: assets/sites.yaml
alt: Column chart of meetings ending with a decision by site, Harbour 78%, Field 44%, Depot 39%, Office 41%
source: Northwind meeting audit, 2026
```

```griffe numbers
title: Rework, perception and appetite for change
items:
  - value: 31%
    label: of rework traces back to an unrecorded decision
    source: Rework audit, 2026
  - value: 70%
    label: of leaders find decisions clear
    source: Staff survey, September 2026
  - value: 28%
    label: of staff find decisions clear
    source: Staff survey, September 2026
  - value: 81%
    label: of staff want one owner per decision
    source: Staff survey, September 2026
```

```griffe divider
variant: solid
title: What to change
lead: Three changes, in order, then a rollout with an audit.
```

```griffe steps
title: Three changes, in order
items:
  - title: Name one owner
    text: Every decision gets a single owner, named in the meeting invitation before the meeting.
  - title: Write it first
    text: The owner circulates a one-page note one day ahead, and the meeting discusses the note.
  - title: Record the call
    text: The decision and its reasons go into the shared log the same day.
```

```griffe timeline
title: Rollout plan
items:
  - date: Dec 2026
    title: Pilot at Field and Depot
  - date: Feb 2027
    title: Pilot review
  - date: Mar 2027
    title: Rollout to all sites
  - date: Jun 2027
    title: First audit
  - date: Sep 2027
    title: Board review
```

```griffe image
image: assets/field-team-3x2.jpg
alt: The Field team on site, where the pilot will start
caption: The Field team, one of the two pilot sites.
```

```griffe matrix
variant: 3x3
title: Risks of the rollout
x: { label: Likelihood, low: Low, high: High }
y: { label: Impact, low: Low, high: High }
items:
  - { label: Owners overloaded, x: 2, y: 3 }
  - { label: Log not kept up, x: 3, y: 2 }
  - { label: Managers resist, x: 2, y: 2, highlight: true }
  - { label: Notes grow long, x: 1, y: 2 }
note: Managers resisting the loss of shared control is the risk to watch in the pilot.
```

```griffe actions
title: Next steps
items:
  - action: Appoint owners for the twelve open decisions
    owner: Leadership team
    date: 2026-11-20
  - action: Publish the one-page note template
    owner: Operations
    date: 2026-11-27
  - action: Run the pilot kick-off at Field
    owner: Bluewaves
    date: 2026-12-03
```

```griffe appendix
variant: method
title: Method
```

The study drew on four sources.

- 46 interviews across four sites, March–September 2026.
- An audit of 312 meetings.
- A survey of 220 staff.
- The decision log, 2025–2026.

```griffe appendix
variant: sources
title: Sources
```

1. Northwind decision log, 2025–2026.
2. Meeting audit, 2026.
3. Staff survey, September 2026.

```griffe appendix
variant: glossary
title: Glossary
terms:
  - term: Decision owner
    definition: The one person who makes the final call.
  - term: Decision log
    definition: The shared register of decisions and their reasons.
  - term: Pre-read
    definition: The one-page note circulated a day before the meeting.
```

```griffe back
closing: Thank you for the trust and the candour.
contact:
  - Bluewaves
  - hello@bluewaves.boutique
legal: This report is confidential and intended for the Northwind board members and the leadership team.
```
