---
griffe: 1
template: report
brand: nuetral
formats: [a4, s169]
lang: en
title: The shape of the work
date: 7 November 2026
---

```griffe cover
variant: image
image: assets/odd.jpg
```

```griffe title
```

```griffe contents
```

```griffe summary
title: Findings: the short version
items:
  - One.
```

```griffe divider
variant: solid
title: How teams decide
subtitle: Three patterns
```

# Ownership comes first

Some text with <b>raw HTML</b>.

![](assets/signal-flow.svg)

```mermaid
graph LR; A-->B
```

```griffe statement quote
text: We lacked someone whose job it was to decide.
```

```griffe timline
title: Plan
```

```griffe matrix
variant: 2x2
title: Risks
x: { label: Likelihood, low: Rare, high: Frequent }
y: { label: Impact, low: Minor, high: Severe }
items:
  - { label: Data loss, x: 3, y: 2 }
  - { label: Delay, x: 1, y: 1 }
```

```griffe options
title: Three ways forward
criteria: [Cost, Speed, Risk]
items:
  - { name: Build, summary: Build it ourselves., values: [High, Slow] }
  - { name: Buy, summary: Buy a platform., values: [Medium, Fast, Low], recommended: yes }
```

```griffe statement
variant: thesis
text: Decide once, write it down, move on.
```

```griffe statement
variant: thesis
text: The log is the memory of the organisation.
```
