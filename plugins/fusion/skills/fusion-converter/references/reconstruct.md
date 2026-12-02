# Reconstruct a staged file

`convert` staged the file and returned its `manifest.json`. You are the
vision half of the engine: write the document faithfully, then check it.

## Read the manifest

`path` (how it was staged), `pages`, `images`, `attachments`,
`front_matter_seed`, `output_file`, `run_dir`. Every path in it is absolute.

| `path` | What you have |
|---|---|
| `pdf_text` | each page's text; only pages with too little text rendered as images |
| `pdf_scanned` | every page rendered as an image, no text layer |
| `libreoffice` | a legacy office file or html printed to PDF: text and every page rendered |
| `image` | the image itself (a tiff arrives as its PNG) |
| `mail` | headers and body as text; attachments saved in the work dir |

## Reconstruct

Walk `pages` in order:
- `needs_vision: false` → use the page's `text` verbatim. Do not paraphrase;
  do not "clean up" numbers.
- `needs_vision: true` → Read its image (`page-NNN.png`, or the staged
  image) and transcribe what you see: headings, paragraphs, every table
  whole — every column, every row, no cap — and each figure as a one-line
  caption (`*Figure: monthly deliveries trending up since March.*`).

By kind:
- **image**: a photo gets a faithful description, a screenshot of text gets
  the text.
- **mail**: the body becomes the document; From, To, Date and Subject go in
  a short header list under the title. Tell the person the attachments were
  saved in the work dir and offer to keep them: convert them with
  `convert --input <attachments> --output <a folder of theirs>`, or copy
  them there, before cleanup removes the work dir.

## Write the document

To `output_file`, exactly this shape:

```markdown
---
title: <from the content; the seed's is the file name>
type: <the seed's, or better from the content>
source_file: <seed, verbatim>
source_path: <seed, verbatim>
source_category: <seed, verbatim>
converted_date: <seed, verbatim>
format_version: <seed, verbatim>
---

# <title>

<the reconstructed body>
```

Only `title` and `type` may change; the other five fields stay exactly as
seeded (`check` refuses a change).

## Before `check`

1. Every manifest page is in the body (count them).
2. Every table's rows and columns match its page (spot-check the image).
3. Anything you could not read faithfully is flagged in the document
   (`> Unreadable: the lower half of page 3 is cut off in the scan.`) and in
   your answer to the person.

Then `check --manifest`, and `cleanup --run-dir` once it is green.
