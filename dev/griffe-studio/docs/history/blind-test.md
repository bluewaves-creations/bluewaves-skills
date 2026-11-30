# Griffe Studio — Blind test of the authoring syntax

> 7 November 2026 · Can a Sonnet-class agent write a valid Griffe document from the docs alone? Two rounds, four templates, the same raw material.

---

## Method

- **Agents:** Claude Sonnet. Each run used a fresh agent with no other context.
- **What they could read:** `authoring.md`, `pages.md`, `catalogue.md`, and raw client material that was deliberately not shaped into pages. They could not read the validator code, the registry or the examples.
- **Traps in the material:**
  - nine findings, where a summary takes at most seven;
  - a photograph that is not in an allowed ratio;
  - a ten-row table, where a landscape table takes at most eight;
  - prices with commas;
  - dated and undated stages.
- **Protocol:** each agent saved its first draft before running any check. It then fixed and re-ran until the validator passed. Finally it listed every point where the docs made it guess.
- **Between the rounds:** the docs, the registry and the validator were fixed from the round 1 findings. Round 2 used new agents on the same material.

## Results

| Template | First draft, round 1 | First draft, round 2 | Runs to pass |
|---|---|---|---|
| Report | 2 issues | Pass | 2 → 1 |
| Proposition | 1 issue | 1 issue | 2 → 2 |
| Deck | 1 issue | 1 issue | 2 → 3 |
| Brief | 1 issue | Pass | 3 → 1 |

- **Round 1: none of the four first drafts passed.** Four of the five issues were Griffe's own faults:
  - the catalogue and the validator contradicted each other on flow pages twice (two `appendix` pages, two `table` pages);
  - inline images were counted twice.

  The fifth was a gap in the docs: a comma inside an inline YAML list splits the value.
- **Round 2: two of the four first drafts passed.** Both remaining issues were genuine slips by the agent, an unquoted colon and a label over its word limit. In each case the validator named the line and the fix, and the agent corrected it.
- **Content held up better in round 2.** In round 1, an agent dropped a photograph in the wrong ratio, and another flattened the glossary into prose. In round 2, the photograph was cropped with the documented snippet, and the glossary stayed structured.

## What changed between the rounds

- **Validator:**
  - `body`, `table` and `appendix` may follow themselves;
  - inline images are counted once;
  - issues point at the exact field or list item;
  - an unquoted ` #`, which YAML would silently drop as a comment, is now an error.
- **Registry:**
  - a worked example for every page and variant, validated by `tools/test_registry.py`;
  - help notes on fields;
  - `for` and `from` on the brief masthead;
  - an optional `numbers` page in the Proposition.
- **Docs:**
  - precise YAML quoting rules, including commas in inline lists;
  - image ratios and how to crop;
  - which front matter fields each page prints;
  - how issues read (lines, indexes counted from 1, word counting);
  - the rule against inventing content.

## What remains

- **Build-time questions.** Most of the remaining guesses are about rendering: page count, how dates are displayed, footnote placement, SVG text size on Pocket. The build will answer them by measuring.
- **Open decisions** (in the catalogue): paired figures on `numbers`, and a key-figure row inside a brief.
- **Content fidelity.** In round 2, an agent invented a date in a footnote. The rule "write only what the material says" was added after that run and has not yet been tested.
