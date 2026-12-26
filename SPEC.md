# Spec — Bluewaves Skills

Status: C60–C68 frozen 2026-12-02 on the owner's go ("Yes please, ready for directory";
"Change the names for anonymous people and generate 2 new images"; icons "matching
bluewaves brand and style", a set for all plugins); met, validated by the owner 2026-12-02
("All the rest validated/accepted"). C69–C73 frozen 2026-12-02 on the owner's approval
("Approved, go ahead with C69–C73"). C-ids start at C60 so commit tags stay
unique across the three marketplaces.
The consolidation that founded this marketplace is specified in
`bluewaves-creations/skills-factory` SPEC.md; its C-ids tag this repo's commits.
New work on these suites gets its criteria here, through craftsman-specify.
Craftsman's own criteria up to 2.1.1 live in its source repo, bluewaves-creations/craftsman.

## Ready for the directory — craftsman, fusion, griffe-studio

Story: the owner submits each open-source plugin to Anthropic's plugin directory
(https://claude.com/docs/plugins/pre-submission-checklist) and none is blocked; what a
reviewer will hold is known in advance; a reader of each listing learns what the plugin
runs and fetches; and no real person appears in what ships.

- [x] C60. Each plugin folder holds a `README.md` of at least 40 words outside code blocks:
      what the plugin does, its skills, how to install it, and everything it runs, installs,
      sends or fetches, each host named.
- [x] C61. Every `uv run` a plugin's skills, references or scripts give runs locked
      (`--locked` or `--frozen`) against a lock committed in the plugin; no launcher (`uvx`,
      `npx`, `uv run`, `pipx run`) runs a package without an exact version.
      - Edge: a script with inline (PEP 723) dependencies has its committed `.lock` beside it.
- [x] C62. Nothing a plugin downloads is unpinned: the uv bootstrap fetches a versioned
      installer, and Fusion's CLI installs from a commit, not a moving tag or branch.
- [x] C63. Each plugin has `.claude-plugin/icon.png`: square, 1024 px, in the Bluewaves
      brand, one consistent set with every other plugin of the three marketplaces.
- [x] C64. Griffe Studio's examples, templates and tests name no real person and show no
      real person's portrait: two new generated portraits (young, modern, one consistent
      pair) and fictional names replace them everywhere, help text included.
- [x] C65. The repository archive stays under 40 MiB (directory limit 50 MiB): duplicate
      example images are stored once.
- [x] C66. A factory gate checks the directory rules on every push for the public
      marketplace: README words, licence, icon, file size, count and types, forbidden files
      and names, unlocked or unpinned launchers, archive size.
- [x] C67. `claude plugin validate` passes each plugin with no warning.
- [x] C68. Each plugin ships a new version with its `{plugin}-v{version}` tag; the site's
      runway check reads them with 0 findings.

Non-goals: the submission itself, its listing, data-handling and compliance answers (the
owner's, in the portal); holds a reviewer will clear (example front matter that names its
images, pinned packages run by a launcher), listed in the ADR.

## doc-converter joins Fusion as fusion-converter

Story: anyone converts a document to faithful Markdown anywhere — a single file, a folder,
no bucket needed — with the same engine and quality bar as Fusion's intake, from the Fusion
plugin. Inside a bucket, fusion-intake still owns every conversion. From the owner, 2026-12-02:
"This is exactly the doc converter that should go with fusion. You can of course align it
with the rest of the suite" (the Shaping Room release, `Shaping Room/doc-converter`).
Amends the factory's C1 and C14 ("doc-converter ships as no skill; conversion lives only
inside Fusion").

- [x] C69. Installing Fusion — Claude Code plugin or `npx skills add` — gives a
      `fusion-converter` skill (doc-converter, named in the family taxonomy: Fusion's skills
      are `fusion-<role>`) beside the four others: it converts a file, several
      files or a folder (xlsx, xls, csv, tsv, docx, odt, rtf, pptx, odp, pdf with or without
      a text layer, html, legacy office, images, .eml) to Markdown with the release's YAML
      front matter, written beside each source or to a folder the user names; a batch goes
      to `converted/` beside the input.
      - Edge: an output that exists is never overwritten without the user's yes; a source is
        never changed.
      - Edge: inside a Fusion bucket it converts nothing and hands over to fusion-intake.
- [x] C70. One engine: fusion-converter converts through the engine fusion-intake carries
      (doc-converter v9.1.3's readers and renderers, `fusion.readings/1`), byte-copied into
      both skills and held identical by the factory's copies gate; the PDF routes (text
      layer, rendered pages for the agent to read) serve both.
      - Edge: every conversion fixture of v9.1.3's suite converts as that suite asserts,
        run standalone.
- [x] C71. Aligned with the suite: uv runs locked against committed locks, the pinned uv
      bootstrap, no `..` paths, LibreOffice only for the formats that need it (missing: the
      install command printed, never installed), Apache 2.0, a SKILL.md that passes
      skill-shaper's strict lint and skills-ref.
- [x] C72. Zero ambiguity, measured: a boundary set — convert a file outside a bucket,
      intake inside one, make a PDF (griffe-studio), edit or fill a PDF or Office file, an
      ebook (publish-epub) — run on Claude Code with every skill of the three marketplaces
      installed loads each query's owner and no other, in at least 2 of 3 runs, on Sonnet
      and Opus.
- [x] C73. Fusion's README, the marketplace README and the factory's name table (44
      skills) list fusion-converter; Fusion ships a new minor version with its
      `fusion-v{version}` tag; the directory gate passes; this machine holds it in Claude
      Code and `~/.agents/skills`.

Owner, 2026-12-02: "We need perfect consistent taxonomy. Pick the best option" (the name);
standalone only (the Shaping Room mode stays out).

Non-goals: the Shaping Room mode (its intake gate, routing.yaml, extractor plug-ins,
sources/ + library/ filing, notary, judges, Qwen reader, DuckDB datasets): it stays with
the Shaping Room service in `shaping-rooms`. Retiring the claude.ai doc-converter is the
owner's.

## Griffe draws risk its own way: Terrain, Drift and Ledger

Status: C74–C81 frozen 2026-12-23 on the owner's approval ("Approved"), given with three
differences from the request named to them: 7 risks on a slide's Drift, not 10; a full map's
dots, since replaced (C75); Ledger prints a control only when it is weak. C75 and C77 amended
the same day on the owner's choice. [R-2026-12-23-2]

Story: an author shows where risks stand (Terrain), where they move (Drift) and which come
first (Ledger), on a slide, a page or a phone, and each looks made for its page. Griffe's
design standard decides the form; the author's data decides what it says. The owner,
2026-12-23: "Corporate traditional is a NO GO"; "NO single element becomes clunky, crowded,
heavy, or awkward. We aim for design award grade"; "Pay a lot of attention to spacing and use
of white space"; "It should perfectly align with the existing design foundations".

- [x] C74. **Terrain, the charcoal map.** A map of 4 × 4 levels in four areas, from paper to
      graphite: the darker, the more urgent. Each area is one seamless shape and says its name
      once, inside, in its first cell. Everything is set flush left on one inset: a cell's score,
      its risk's name under it, the level under its column. A row shares its baselines with the
      level it belongs to. One risk at most carries the accent.
      - Data: the names of the levels, each cell's score and area, and the areas' names are the
        author's. Griffe checks that they agree, names the line that does not, and never
        computes a score.
- [x] C75. **Terrain shows a choice.** Twelve risks at most, in every format, each by its name in
      its cell; a row grows when a cell holds more than one. Beyond twelve Griffe refuses: "a map
      holds twelve risks: keep those the reader must decide on". No numbered map, no key, no
      count. (Amended 2026-12-23 on the owner's choice, "Replace C75", after the room that asked
      for sixty risks took it back: nobody would read them.)
- [x] C76. **One exception to M4 and C2, written in the standard:** areas of charcoal on
      Terrain alone, mixed from the brand's own ink and ground (14 % and 28 %), never a colour.
      Text on every tone holds C1, and the audit reads the tone behind the text. A brand whose
      mixes cannot carry its text is refused by the brand contract, with the pair named.
- [x] C77. **Drift.** One line per risk on the scale of scores: an open dot for last year, a
      full dot for today, a small one for the target, each named once beside its own mark; "same",
      "new" and "on target" said in words; one rule where action starts, at the score it names.
      7 risks on a slide, 12 on paper (amended with C75).
- [x] C78. **Ledger.** The ranked list, in one column per area under a rule whose weight says
      the urgency: score, name, change and owner; a change is printed when there is one, a control
      when it is weak, and an area that shows part of its risks says so ("4 of 6"). 10 risks on
      a slide.
- [x] C79. **Every place a drawing may stand.** The three build in every template that takes a
      figure (report, deck, proposition, brief, handout, editorial; a letter takes none), in a4,
      letter, pocket and s169, for every house brand, and read in greyscale.
- [x] C80. **The harness.** Each drawing has no finding under W1 to W9 (`drawings.py`) at its
      least content, its most and its longest words, in every format it allows; what cannot be
      set that way is refused at the check, with its line and what to change.
- [x] C81. **The jury.** Each drawing, in each format, passes the jury of the design standard at
      award grade, by a reviewer who did not draw it, before the owner sees it.

Non-goals: a legend, a traffic light, an outlined box; moves drawn on the map; Measure, Stair,
Span, Path and Strata, which have a spec of their own, below.

## Griffe answers every need its own way: the drawings and tools still missing

Status: C82–C95 frozen 2026-12-23 on the owner's approval ("approved"), given on the studies and
with four things named as not drawn yet: who owns whom, two branches that meet, the running total
and the phone versions; the owner sees them as built pages. For R-2026-12-23-2.

Story: an author shows where points come from, what happens when, who to call, what grows and
what passes a limit, and each page looks made for its subject. The owner, 2026-12-23: "address
the underlying needs but to completely preserve the design philosophy, integrity, quality, and
originality of griffe. We won't go traditional boring corporate or add colors for the sake of
pleasing outdated habits."

First, asked by four or five rooms each:
- [x] C82. **A limit and a plan on charts.** A bar, column or line chart takes one limit: a thin
      rule that says its own name and value where it stands, ink on paper and paper on a bar. A
      bar or column takes a plan per item: a short tick across its line, both figures in columns.
      A line takes one second series, thinner and grey, named at its end.
- [x] C83. **Levels.** Rows by criteria, the word itself in each cell: the weakest level in
      medium ink, the next in ink, the others in grey. "no data" is written and is never a zero;
      a row with nothing says so once. 8 rows by 4 criteria on a slide, 12 by 6 on A4 and Letter.
- [x] C84. **Measure.** Parts side by side, each from its own zero on one shared scale, the total
      as a figure; "not scored" is written and its total says out of how many points. Griffe
      refuses parts that do not add up to the total given. A bar chart takes a running total, as
      a figure per bar. 6 rows by 4 parts on a slide, 12 by 4 on paper.
- [x] C85. **Span.** Work on a true time scale, in lanes: a heavy stroke is not ready, a
      thin one is ready or done, and the word says it too; a gate is a short tick at the end of
      its work, with its name and, when given, its owner; today is the accent. No label
      touches a rule. 6 lanes and 10 entries on a slide, 12 and 20 on paper.

Then:
- [x] C86. **Path.** Lines carry the answers, dots the moments, words the action. Questions, 3
      deep on a slide and 4 on paper, where two branches may meet; who alerts whom, 12 roles at
      most, a missing delay said to be missing; who owns whom, where one may have two owners;
      causes that meet, with the place where an action cuts the chain. On Pocket, questions are
      numbered steps that say where to go next.
- [x] C87. **Stair.** From a start to an end by 2 to 8 signed steps, refused when they do not add
      up; the same line shows a level over time.
- [x] C88. **Strata.** Themes over 3 to 8 periods, strength 1 to 4 as the weight of a stroke and
      as a word at its end; "not yet seen" is written. 6 themes on a slide, 10 on paper.
- [x] C89. **Drift, wider.** A range (low, likely, high) and a score against a pass mark or a
      limit, on Drift's own line and dots. 7 lines on a slide, 12 on paper. An unchanged score
      reads "same" in Ledger as it does in Drift.

For daily work:
- [x] C90. **Records.** A table too wide for its page may be set as records: one entry under its
      rule, each value under its name, in every format. The check offers it by name.
- [x] C91. **Signs.** Griffe draws a short list of signs itself (check mark, dot, two-way arrow)
      when the brand's typeface lacks them, never with a second typeface; their words stay in the
      PDF's text. A brand without the section sign is told so when the brand is checked.
- [x] C92. **One text.** One command writes a document's plain words; another compares the words
      of two texts, layout ignored, and names each difference with its line.
- [x] C93. **Messages.** They say a chart label's length in characters, what to write when a value
      is missing (one rule everywhere), the words over the limit in a cell, and how to put a
      matrix in a brief. A thin page may be accepted once, with its reason in the document.
- [x] C94. **Two guides.** Moving an existing report to Griffe; long books, with a document of
      200 pages built, timed and audited, and the limits found written down.

For every drawing:
- [x] C95. **Every place, the harness and the jury.** C79, C80 and C81 hold for each drawing of
      C82 to C90: every template that takes a figure, four formats, every house brand, greyscale,
      no finding under W1 to W9 at the least, the most and the longest content, and award grade
      from a reviewer who did not draw it, before the owner sees it. The data is the author's:
      Griffe checks that it agrees, names the line that does not, and never computes a score.

Answered by what Griffe has: a funnel is a bar chart; a scatter with two lines is the 2 × 2
matrix, which says the quarter and not the exact value; indicators against thresholds are C89.

Non-goals: stacked bars, a traffic light, a legend, a sideways page in a report, a second
typeface; charcoal areas outside Terrain (C76).

## Griffe meets real content: what twenty-six samples showed

Status: C96–C109 frozen 2026-12-24 on the owner's answer to the studies: "Nice ideas in the
studies. Just one is important: in a matrix, the cell sizes should always be constant, the values
can usually be smaller", which is C109; "We'll build tomorrow". For R-2026-12-24-1 and the samples
of the room that asked for C74 to C95.

Story: an author brings real names and real figures, and the page says its one sentence without
the author renaming things to please the tool. Measured on 27.2.0: 25 of the 26 samples drew in
at least one format, most after shortening names; both risk maps were refused on a slide.

First, what stops a real page:
- [x] C96. **Terrain on a slide: the names beside the map.** On s169 the map holds one dot a
      risk, in its cell, on the charcoal areas of C76; beside it stands the list, each name whole
      on one line, ranked by score and then as the map is read, its score once a cell and its
      area once an area. The highlighted risk is the accent in both. 10 risks. No number to look
      up, no legend. Paper and Pocket keep the names in the cells while they fit (C109). (Amends C75 on a slide: "each
      by its name in its cell".) The list is measured as words, the map as a drawing (W9).
- [x] C109. **Every cell the same size.** In a map or a matrix all cells have one width and one
      height, in every format, whatever they hold: no row grows and none closes up. On paper and
      Pocket the scores and the areas' names are set smaller than the risks' names; on a slide,
      where nothing is read below 20 pt, the map prints no score, the list does. When the fullest
      cell cannot hold its names at that size, the names go beside the map, or under it on Pocket,
      as in C96. (Amends C75: "a row grows when a cell holds more than one".)
- [x] C97. **A name is measured, not counted.** In every drawing the four-word limit on a name
      becomes the room it has in its place, in the brand's own typeface: a five-word name that
      fits is accepted. How many risks, rows or steps a drawing takes does not change.
- [x] C98. **Which axis is which.** Terrain names its two axes, "Likelihood →" and "Impact ↑" in
      the document's language, or the author's own words, in every format.
- [x] C99. **A refusal says what fits.** Terrain, Drift and Ledger say how many risks the place
      holds, or about how many letters a name may have there; so do the drawings of C82 to C89.

Then, what the page must not hide:
- [x] C100. **A date to meet.** Work on a Span may carry the day it must be ready for: a tick of
      its own at that day. Work that runs past it is the accent from that day to its end, and says
      by how long. A date that may slip has a second, thinner tick. The done part of a piece of
      work is thin, the rest heavy (C85). 6 lanes hold on a slide.
- [x] C101. **What has not happened is a broken line.** One sign for it everywhere. A line chart
      takes values its author expects: a broken line from the last actual to its end, which says
      its value and its assumption; the plan runs on. On Calls, a call made only on a condition is
      reached by a broken line and says the condition; a role may name its stand-in. Griffe never
      extends a series by itself.
- [x] C102. **A limit at one point.** A line chart on a numeric scale takes a limit that holds at
      one value ("above 25 million, we accept 5 %"): a rule at that value, a tick at the limit, and
      what each line reads there. The points stand at their true distances.
- [x] C103. **Two kinds of blank.** On Levels, "to inspect" (nobody has looked) is written with an
      open dot; "–" says it cannot happen there, and one line under the table says why. Neither
      looks like a level. Measure and Profile write what is missing the same way.
- [x] C104. **Measure on a slide holds 6 rows by 4 parts:** each figure stands before its bar, on
      one line, and an absent answer ("not scored") is a thin line, never a bar.

New:
- [x] C105. **Signs against two lines.** Indicators in different units on one drawing: every row
      stands between the same two rules, its stop and its alert, with the safe side always on the
      right, whether a high or a low value is good. An open dot for a week ago (or the date the
      author names), a full dot for today, today's value in its own unit. A trail from beyond the
      drawing has no open dot. 6 rows on a slide, 8 on paper and Pocket.
- [x] C106. **A very wide range.** A Range may ask for a scale where each mark is ten times the
      last; the drawing says so in words. Refused when the values do not need it, or reach zero.

From six rooms' real pages, added 2026-12-24 on the owner's yes (for R-2026-12-24-3); each fault is
reproduced before it is fixed:
- [x] C110. **Calls says who is first, and drops nothing.** "Calls first" stands beside the role the
      author marked first, or beside the root when none is marked, never beside both. A `within` or
      `by` on the root is printed, or refused with what to do; never dropped in silence.
- [x] C111. **A brief prints its confidentiality.** What the author writes there is on the page in
      every format a brief takes. A field a template cannot print is refused, not accepted.
- [x] C112. **A control nobody assessed says so.** A Ledger tells a control that was not assessed
      from one that is good, in words, and stays quiet where all is well. (With C103.)
- [x] C113. **Messages that are true.** A colon in `lead` gives the YAML fault alone, not "missing
      `variant`". A brief that runs onto a further page says by how many lines.
- [x] C114. **Small things a reader trips on.** A number or a range stays with its unit at a line's
      end; a French ":" or "?" standing alone is not counted as a word; Levels takes one criterion;
      the guide says what a Path becomes in A4's text column, or the drawing does what the guide says.

For all of it:
- [x] C107. **The guide** also shows a Drift from today to a target, with a second step later;
      and says which drawing answers a funnel (Stair), ranked causes and a supplier map.
- [x] C108. **Every place, the harness, the jury, and the samples.** C95 holds for each drawing
      above. The 26 samples are drawn again: each says its one sentence, or the spec says why not.
      They stay out of this repo; the cases that enter it are written anew.

Left out, on the studies: causes and effects on one drawing (a bow-tie), whose strokes stand in
no order the eye can read; its question is answered by Levels, one row an ending. Size and movement
on a map, whose lines run through other names; Drift says who moved, a bar chart who costs most.

Later, as studies for the owner after 27.3.0: an order on Calls; each step's share of the start on
Stair; the few that outweigh the many.

Non-goals: those of C74 to C95; a legend, a second accent, stacked bars, a scatter.

## Griffe Studio 27.4.0 — a page is read in seconds, and by its own reader

Status: C115–C125 frozen 2026-12-26 on the owner's "Approved", given to the studies and this text.

Story: a reader opens a page and sees in seconds which risk is where, what is missing, and why
this page is theirs. From a room's review of the 26 samples on all three sizes, 24 to 26 December 2026.

- [x] C115. **The names stand on the map, on a slide too.** Where each cell's names fit in two lines, the
      slide's map takes the page's width, with its levels named along both axes, each area named in one of
      its free cells, and no list. Every cell keeps one size (C109). (Amends C96: "the names beside the map".)
- [x] C116. **Where names do not fit, the score leads to them.** The map keeps its dots and its list, and
      each cell that holds a risk prints its score, on slide and Pocket. Where two such cells share a
      score, the list adds one word of place: "Board, likely". (Amends C109: "the map prints no score".)
- [x] C117. **What was left out is said.** A drawing or a table may say how many there are in all. The line
      under it then opens with "10 of 50 shown". Griffe counts what is drawn; a total lower than that is refused.
- [x] C118. **A report that never came.** On a level over time, a date without a level breaks the line there,
      with an open dot and "no report", or the author's words. Never joined across, never dropped in silence.
- [x] C119. **Dates at their true distance.** A level over time takes the day and hour of each report and sets
      them at their true distance; a report that changes nothing is a tick. Without times, all steps are equal, as now.
- [x] C120. **One message may be red in more than one place.** On Levels, several cells may carry the accent
      when they hold the same level in one row or one column. Anything else is refused. (Amends C82 to C89's single highlight, for Levels.)
- [x] C121. **The title and the red speak of the same thing.** The build remarks, and never stops, when the
      title names another row than the red one, or counts more than is red. Tried on the samples, with its false alarms counted.
- [x] C122. **Text for a phone.** On Pocket the body is 12 points, a drawing's names 12, and nothing in a
      drawing is under 10.5; labels, sources and folios are 9. A drawing that cannot hold this says what to shorten.
      A table of levels holds three criteria there.
- [x] C123. **A label of the page's own.** Every page may carry a label its author writes, seven words at most.
      Without one it takes its section's name; without a section, no label, and the title does not move. "Exhibit",
      "Table", "Method" and the like are gone in the three languages. Kept: "Next steps", "Appendix",
      "Recommended", a form's "Your answer", and the kind of a brief, letter, memo or handout. The build remarks on
      a label that repeats the title or names the kind of page. The guide shows good and poor labels side by side.
- [x] C124. **A Master Shaper is a person.** The examples, the guide's pages and the tests say "Master Shaper"
      where they gave a person the role "Master Builder". (R-2026-12-26-6.)
- [x] C125. **Every place, the harness, the jury, the samples.** C108 holds for all of the above.

Later, as studies: the mill plan (what waits for what), the cold night, purchases beside the supplier map,
an order on Calls, each step's share of the start on Stair, the few that outweigh the many.
Non-goals: numbers in the dots, a legend, a second accent colour.

## Deferred — open questions
- (none)
