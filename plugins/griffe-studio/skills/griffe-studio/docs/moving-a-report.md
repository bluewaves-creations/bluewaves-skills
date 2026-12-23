# Moving an existing report to Griffe

For a report that already exists, in Word, in a PDF or in Markdown. Its words stay; its layout is chosen again. Count on one pass over the text and one over the figures.

## 1. Get the words

Turn the report into Markdown with the converter you have, and keep that file: it is what you compare with at the end. Take the figures' numbers from their source, never from the picture of a chart.

## 2. Choose

A report over two pages takes `template: report`. A memo of one or two pages takes `brief`, a text read as prose `editorial`. Choose the formats now: a table or a drawing is checked for each of them.

## 3. Give each part its place

| In the old report | In Griffe |
|---|---|
| Cover, title page, table of contents | `cover`, `title` and `contents`: the front matter fills them, and the page numbers are found by the build |
| Executive summary | `summary`, one sentence a finding |
| Chapter | `divider`, then running text |
| Heading inside a chapter | `##`, and `###` under it |
| Numbered headings, "see page 12" | Write the name of what you point to: pages move between formats |
| Footnote | `[^1]` in the text, its words under the paragraph |
| Table | A pipe table; when it is too wide, `Layout: records` under it |
| Full register, over 200 rows | A spreadsheet beside the report; the report shows the rows that call for a decision |
| Coloured box, callout | A paragraph, or a `statement` page when it is the point of the section |
| Annexes, glossary, sources | `appendix`, its own variant for each |

Figures are drawn again from their numbers, by the question they answer (`docs/authoring.md` has an example of each):

| The old figure | The Griffe one |
|---|---|
| Bar or line chart with a coloured threshold | The same chart, with a `limit` |
| Stacked bars | `measure`, or one chart a series |
| Heat map in red, amber and green | `terrain`, at most twelve risks, then `ledger` for their order |
| Before and after, arrows between two scores | `drift` |
| Waterfall | `stair` |
| Gantt chart | `span` |
| Decision tree | `path` |
| Escalation chart, call list | `calls` |
| Ownership or legal structure | `owners` |
| Fault tree, bow tie | `causes` |
| Table of coloured dots | `levels` |
| Radar | `profile`, one score a line against the mark to pass |

## 4. Check, build, look

Work section by section: check after each one, since every message names a line. When a text is over a limit, the message quotes the words that are over. Cut there, or move them to the running text.

## 5. Prove that nothing was lost

```bash
uv run --frozen python core/text.py document.md old-report.md
```

It compares the words and ignores the layout: capitals, punctuation, line breaks and marks. Each difference comes with its line in both files. What is left should be what you decided: headings made shorter, figures moved to their own files, a contents list that the build now writes.

From then on the Griffe document is the one to correct. When someone needs the text alone, write it from there:

```bash
uv run --frozen python core/text.py document.md --out report.txt
```
