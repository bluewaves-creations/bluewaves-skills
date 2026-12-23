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
Span, Path and Strata, which are drawn and wait for a spec of their own.

## Deferred — open questions
- (none)
