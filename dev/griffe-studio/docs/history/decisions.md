# Griffe Studio — Decisions log

> What was decided in each early version of the catalogue, and what was left open. Kept for the record; the catalogue states the current rules.

---

## Open decisions

- Paired figures on `numbers` (70% of leaders against 28% of staff): an optional comparison value per item
- A key-figure row inside body text (for briefs)
- Running headers and footers, the table style, the chart palette and the diagram style
- Photo toning pipeline (graphite shadows, paper highlights)

Decided in v0.3: the neutral typeface (Newsreader + Inter), the print type scale, the engine (WeasyPrint 70.0, tagged as PDF/UA-1).
Decided in v0.8: the 16:9 page library builds and is reviewed (`tests/library-l`). Slides read on a phone held sideways: headlines at body size, secondary text at `small`, spacing from the `small` line. Photographs take the right of a cover, divider or feature from column 6; image slides keep a caption strip. Timelines run across the slide. Landscape limits: options take at most four criteria, lists at most three entries, tables at most eight rows. New gate: no type on a photograph.
Decided in v0.7: the full portrait page library builds and is reviewed on A4 and Pocket (`tests/library`, every page and variant). A chart is a `.yaml` file placed like an image and drawn for its slot. Pocket transposes comparison tables and sets two-up items as inline blocks. New gates: overlapping text, a page holding only a label.
Decided in v0.6: the chart helper (`core/charts.py`: bar, column, line; neutrals plus one accent highlight). A design pass on the Report: nested rows snap to the page grid, labels sit on the baseline of their text, accent rules are limited to one per exhibit, and every content page starts on the same hang line.
Decided in v0.5: the build (`core/build.py`) for the Report on A4 and Pocket. Photographs are duotoned automatically. Margin notes sit in the margin column on A4 and Letter, and at the foot of the page on Pocket. The minimum photo resolution for the neutral brand is 150 ppi.
Decided in v0.4: the authoring syntax (`authoring.md`): front matter, `griffe <page>` blocks in YAML, markdown body text. Report sections may close on `actions`.
