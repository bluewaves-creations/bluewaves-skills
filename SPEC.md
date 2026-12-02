# Spec — Bluewaves Skills

Status: C60–C68 frozen 2026-12-02 on the owner's go ("Yes please, ready for directory";
"Change the names for anonymous people and generate 2 new images"; icons "matching
bluewaves brand and style", a set for all plugins); met, validated by the owner 2026-12-02
("All the rest validated/accepted"). C-ids start at C60 so commit tags stay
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

## Deferred — open questions
- (none)
