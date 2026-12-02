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

## Deferred — open questions
- (none)
