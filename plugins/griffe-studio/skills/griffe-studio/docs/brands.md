# Griffe Studio — Brands

> What a brand is to Griffe Studio, how one is made, what it may change, and how it is tested.

---

## Contents

- What a brand is
- brand.yaml
- brand.css
- Fonts
- What a brand cannot change
- Testing a brand

## What a brand is

A brand is a folder. Griffe ships one, `brands/neutral`. Every other brand lives where its owner keeps it, outside
Griffe, and is found by name:

    GRIFFE_BRANDS=/path/to/my-brands uv run --frozen python core/build.py report/document.md
    uv run --frozen python core/build.py report/document.md --brands /path/to/my-brands

`GRIFFE_BRANDS` holds one or more folders (separated as `PATH` is), and a document names its brand in its front
matter (`brand: acme`). The document, the brand and Griffe may be in three different places. The folder named may be
any of three things, so one path finds every brand kept there:

| The folder named | Where the brand is found |
|---|---|
| A folder of brands | `<folder>/acme/` |
| A brand kept as a skill | `<folder>/assets/acme/` |
| A folder of such skills | `<folder>/<skill>/assets/acme/` |

| File | Holds |
|---|---|
| `brand.yaml` | What the build needs to know: faces, logo, what the brand allows |
| `brand.css` | Colours and tracking, as role tokens |
| `fonts/` | One static font file a cut, and each licence |
| `logos/` | The logo files `brand.yaml` names |

Start one from the neutral brand, edit it, and check it:

    uv run --frozen python core/brand.py --new acme --into my-brands      # a copy of the neutral brand, to edit
    uv run --frozen python core/brand.py acme --brands my-brands          # its contract: what fails, and what to change

Nothing in Griffe's code names a typeface, a colour or a brand folder: the build, the drawings, the validator, the
audit and the measure tool all ask `core/brand.py`.

## brand.yaml

```yaml
name: Acme
type:
  display: {family: "Acme Serif Display", regular: AcmeSerifDisplay-Regular.ttf}
  heading: {family: "Acme Serif Text", regular: AcmeSerifText-Regular.ttf, italic: AcmeSerifText-Italic.ttf}
  text:    {family: "Acme Sans", regular: AcmeSans-Regular.ttf, italic: AcmeSans-Italic.ttf, strong: AcmeSans-Medium.ttf}
logo:
  file: logos/acme-full.svg
  width: 40
  cols: 3
  pocket: {file: logos/acme-wordmark.svg, width: 26}
letterhead: [Acme, "12 Harbour Street, Lisbon", hello@acme.example]
capabilities: {photography: true, graphite_pages: true, accent_fill: true}
gestures: {top_band: 2, section_accent: true}
```

Every key is known: a key the build does not read stops the brand from loading and names the keys there are.

**`type`** names the brand's two voices, each in two cuts by size.

| Voice | Sets | When absent |
|---|---|---|
| `display` | Display voice, 24 pt and up | required |
| `heading` | Display voice, below 24 pt | `display` |
| `text` | Text, labels, numbers | required |
| `text_large` | Text voice, 20 pt and up | `text` |
| `reading` | Long prose: an editorial, a letter | `text`, at the body size |

Each voice gives its `family` (the name inside the font files: the page asks for it by that name), its `weight`
(400 when not said) and the file of its `regular` cut; `italic` and `strong` when the face has them. The strong cut
is weight 500. A text face with no italic sets stress in its strong cut: nothing is ever slanted or emboldened by
the software. One family may serve both voices at two weights (a light for display, a regular for text).

The `reading` voice is set one step above the body size, on the body's line pitch, so a serif's smaller x-height
meets the text face's. An editorial then runs its paragraphs on, each after the first indented by one em; a letter
keeps spaced paragraphs.

**`logo`** is the supplied file and the least width its rules allow in print, in mm. `cols` sets it on that many
columns of the page where they are wider. `pocket` names the smaller version a phone's page takes. A slide sets the
logo half as wide again. `logo: null` prints none. The logo signs a cover and a back page at the left edge, a
letter at the top left, and a brief, memo or handout at the top right.

**`capabilities`** say what the brand does not do; the same page is then set another way, or refused.

| Capability | When false |
|---|---|
| `photography` | The validator refuses a photograph, and says so |
| `graphite_pages` | A section opens on paper |
| `accent_fill` | A thesis is set on paper |

**`gestures`** are the few marks a brand signs its pages with. Each is off unless named.

| Gesture | Does |
|---|---|
| `headline_point: true` | The final point of the main headline is set in `--accent-text`; the author ends the title with a full stop |
| `top_band: 2` | A band in the ink colour, so many mm tall, across the head of every page no photograph touches there; the accent on a dark page |
| `section_accent: true` | A section's lead is set in the heading voice's italic, in the accent (needs `type.heading.italic`) |
| `caption_caps: true` | A photograph's caption is set in tracked capitals, muted |

`letterhead` (the sender lines of a letter), `photo_tone` (the two colours photographs are toned between: the
brand's two grounds when not said) and `min_ppi` (150) complete the file.

## brand.css

One flat `:root` block of custom properties. A printed page has no dark mode and no breakpoints: a website's token
file, with its media queries, is not this file. Keep the colour values the same in both.

| Role | Prints |
|---|---|
| `--bg`, `--fg` | Paper and ink; the two grounds |
| `--muted` | Captions, sources, meta |
| `--accent` | Dots, bars, large numerals |
| `--accent-text` | Small accent text |
| `--accent-on-dark` | Numerals on dark pages |
| `--accent-fill`, `--on-accent` | An accent page and the text on it |
| `--color-muted-on-graphite` | Meta on dark pages |
| `--tracking-label` | Every line of capitals |
| `--tracking-display` | Display type, 24 pt and up |

Six roles are optional. A brand sets them when it keeps its accent away from a place.

| Role | Prints | When absent |
|---|---|---|
| `--label` | Tracked labels | `--accent-text` |
| `--numeral` | Step and section numerals | `--accent-text` |
| `--rule-accent` | The short heavy rule | `--accent` |
| `--highlight` | The one mark a drawing highlights | `--accent` |
| `--highlight-fill` | The one bar a chart fills | `--highlight` |
| `--diagram-line` | The lines of a diagram | `--fg` |

Every colour a page may print is a `#RRGGBB` token of this file: the audit refuses any other. One drawing is excepted: a risk map (`diagram: terrain`) stands on two charcoals mixed from `--fg` and `--bg` (14% and 28% of the ink), which no brand declares; the brand contract checks that `--fg` reads at 4.5:1 on both.

## Fonts

The build sets a page from static font files, one a cut, and ignores the system's fonts.

- **A variable font** is cut at the axis values the brand uses: `uv run --frozen python core/font_cut.py Source[opsz,wght].ttf
  fonts/Family-Style.ttf --family "Family Name" opsz=16 wght=450`. The cut takes its own family name, so two optical
  sizes of one typeface are two families. Only where the licence allows a modified version under another name (the
  SIL Open Font License does, unless the name is reserved).
- **A letter the typeface forgot to kern** takes the kerning of the letter of its shape: `--kern-like W=V:0.75`
  fills W's empty pairs with V's, scaled. Values the typeface gives are never changed.
- **A font that may not be modified or redistributed** is used as its foundry's own static files, and is not kept
  with the brand when the brand is shared: the brand carries a script that fetches it, and `fonts_note` in
  `brand.yaml` says how when a file is missing.
- **Cap heights are measured**, from the top of each face's H. A font's own table is not trusted: two of the first
  five families set with Griffe declare a height their capitals do not have.
- **Five signs are drawn for every brand**, ✓ ✗ ● → ↔, from the stroke and the capitals of its text face, when that face lacks them.
- **A face without the § sign** is told when the brand is checked: legal texts need it.
- **A character no face of the brand holds** would be set in a fallback font. The check names every one, with its
  line, before anything is built; the audit still stops a build on one.

## What a brand cannot change

The grid, the type scale, the page kinds and the line setter are Griffe's. A brand changes the voice, not the
structure: this is what lets one document set in any brand. Margin and section scales of a website's tokens are not
read.

## Testing a brand

The contract is the first test, and the only one an installed copy of Griffe runs:

    uv run --frozen python core/brand.py acme --brands my-brands

It checks that each font file is the family `brand.yaml` says, that the logo files exist, and that every colour pair
the brand's pages print meets its contrast (a failing pair is named, with the ratio it needs). Pairs of pages the brand does not
print are skipped. Then build a real document in the brand and look at it (`core/preview.py`).

Griffe's repository holds the workshop tools for the rest:

    export GRIFFE_BRANDS=my-brands
    GRIFFE_BRAND=acme uv run --frozen python tools/check.py "note"    # every example in this brand, and the brand's own
    GRIFFE_BRAND=acme uv run --frozen python tools/jigs.py            # the fixtures in this brand

1. **The scoreboard** builds Griffe's examples in the brand, from copies, then the brand's own documents. A
   document the brand cannot set (a photograph, in a brand with none) is listed apart and is no fault.
2. **The fixtures** run every page kind at every size of content in the brand's faces. A brand with no photographs
   gets a ladder with none.

The brand's own documents and its record (log, accepted layout, fixtures baseline) are kept with the brand: in
its own folder (examples and tests), or, for a brand kept as a skill (under the skill's assets folder), in the
skill's evals folder, which is not part of what the skill ships.

Another typeface changes how copy sets: a line that held in one brand may be a word too long in another. The build
says so, as it does for any document (a copy note, or a refusal that names the page), and the answer is the same:
the copy, the template, or the picture.
