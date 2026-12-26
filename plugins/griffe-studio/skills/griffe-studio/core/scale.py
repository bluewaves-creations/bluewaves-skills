"""Griffe Studio · print type scale and page geometry per format.

Derived from the brand kit's shared scale (caption, small, body, lead, heading, display) and line heights.
Web sizes are fluid in px; documents need fixed points per format. Each format maps to one grid tier of
the brand kit: A4 and Letter to the 12-column desktop grid, 16:9 to the 12-column desktop grid read at
a distance, Pocket to the 4-column phone grid.

One unit = one line of body text (body size x body line height), as in the brand kit's spacing scale.
"""

LINE_HEIGHT = {"caption": 1.5, "small": 1.6, "body": 1.6, "lead": 1.45, "heading": 1.1, "display": 1.04}
# slides read short lines at room size: 20 and 24 pt text set closer, so short copy holds the field under a heading
LINE_HEIGHT_SLIDE = {"caption": 1.4, "small": 1.4, "body": 1.45}

FORMATS = {
    #           page (mm)          columns  margin  gutter   caption small body  lead  heading display
    "a4":     dict(size=(210, 297),   cols=12, margin=16, gutter=4,
                   scale=dict(caption=7,  small=8,  body=10, lead=13.5, heading=28, display=60)),
    "letter": dict(size=(215.9, 279.4), cols=12, margin=16, gutter=4,
                   scale=dict(caption=7,  small=8,  body=10, lead=13.5, heading=28, display=60)),
    "pocket": dict(size=(100, 180),   cols=4,  margin=8,  gutter=4,
                   scale=dict(caption=9, small=10.5, body=12, lead=14, heading=19, display=30)),
    "s169":   dict(size=(960 * 25.4 / 72, 190.5), cols=12, margin=20, gutter=7.5,
                   scale=dict(caption=20, small=20, body=24, lead=30, heading=40, display=80)),   # read across a room: nothing the audience reads below 20 pt, labels and sources included
}

def format_of(width_pt, height_pt):
    """the format a printed page belongs to, from its size alone (the file name and anything beside the file are not
    evidence): the format whose page is within 1 mm of it, else None"""
    for f, g in FORMATS.items():
        w, h = (x * 72 / 25.4 for x in g["size"])
        if abs(w - width_pt) < 3 and abs(h - height_pt) < 3: return f
    return None


# How each format is read: points of screen width it is fitted to, for the legibility check.
READ_ON = {"a4": ("iPad portrait", 820), "letter": ("iPad portrait", 820),
           "pocket": ("iPhone", 393), "s169": ("iPhone sideways", 852 * 393 / 852)}
MIN_SCREEN_PT = {"body": 13.5, "caption": 9}   # smallest acceptable rendered size on the reading device

MM = 72 / 25.4
MARGIN_TOP = {"a4": 20, "letter": 20, "pocket": 13, "s169": 20}
MARGIN_BOTTOM = {"a4": 20, "letter": 20, "pocket": 14, "s169": 20}
HEAD = {"a4": 64, "letter": 64, "pocket": 32, "s169": 42}          # height of a page head (mm), a label and two heading lines on Pocket
HANG = {f: MARGIN_TOP[f] + HEAD[f] for f in MARGIN_TOP}               # the hang line, from the page's top edge: every page under a head starts its first ink here
HEAD_PAD = {"a4": 0, "letter": 0, "pocket": 14, "s169": 0}

# a slide's head holds two heading lines (a slide's title is its takeaway, a sentence): this much more than HEAD, in mm
SLIDE_HEAD = 6

def field(fmt, source=True):
    """the tallest drawing a figure page holds under its head (mm): from the hang line to the foot margin, less the
    block under the drawing when it has one (two caption lines, a source line and the gap above them). Charts and
    diagrams are drawn to fit it (core/charts.py, core/diagrams.py) and the validator refuses one that cannot"""
    s = FORMATS[fmt]["scale"]; lh = LINE_HEIGHT_SLIDE if fmt == "s169" else LINE_HEIGHT
    caption = (3 * s["caption"] * lh.get("caption", LINE_HEIGHT["caption"]) + (SLIDE_LINE if fmt == "s169" else unit(fmt))) / MM
    return FORMATS[fmt]["size"][1] - HANG[fmt] - MARGIN_BOTTOM[fmt] - (caption if source else 0)            # space kept under the heading inside the head (pt), where the head grows with it

def room(fmt, source=False, pair=False):
    """the most a drawing on a figure page may take (mm): the field, less the source line when there is one; for a
    pair, less the two-line caption under each, and on paper shared by the two. The build and the check both ask here"""
    s = FORMATS[fmt]["scale"]; lhs = dict(LINE_HEIGHT, **(LINE_HEIGHT_SLIDE if fmt == "s169" else {})); line = lambda r: s[r] * lhs[r] / MM; u = (SLIDE_LINE if fmt == "s169" else unit(fmt)) / MM
    left = field(fmt, False) - SLIDE_HEAD * (fmt == "s169") - (line("caption") + 0.75 * u if source else 0); cap = 2 * line("small") + 0.75 * u
    return left - 2 if not pair else left - cap - 4 if fmt == "s169" else (left - 2 * cap - 1.5 * u) / 2

def head_lines(fmt):
    """how many heading lines a page head holds: its height, less the space kept under the heading and the label above
    it (a caption line and its gap, one unit), in heading lines. The validator holds every title to it on every format
    a document builds in (design standard P3): a longer heading would push the content off the hang line"""
    s = FORMATS[fmt]["scale"]; lh = (LINE_HEIGHT_SLIDE if fmt == "s169" else LINE_HEIGHT)
    room = HEAD[fmt] * MM - HEAD_PAD[fmt] - (s["caption"] * lh.get("caption", LINE_HEIGHT["caption"]) + (SLIDE_LINE if fmt == "s169" else unit(fmt)))
    return int(room / (s["heading"] * LINE_HEIGHT["heading"]) + 0.02)
ASCENT, DESCENT = 0.96875, 0.2412109375     # Inter: hhea ascender and descender / unitsPerEm

def baseline(size, lh):
    """distance from the top of a line box to its baseline, in pt: the line box centres the
    ascender-to-descender box, so baseline = half the line height + half (ascender - descender)"""
    return lh * size / 2 + (ASCENT - DESCENT) / 2 * size

def geometry(fmt, margin_scale=1.0):
    f = FORMATS[fmt]; w, h = f["size"]
    margin = f["margin"] * margin_scale
    col = (w - 2 * margin - (f["cols"] - 1) * f["gutter"]) / f["cols"]
    return dict(width=w, height=h, margin=margin, gutter=f["gutter"], col=col, cols=f["cols"])

def unit(fmt):
    s = FORMATS[fmt]["scale"]; return s["body"] * LINE_HEIGHT["body"]

def rendered(fmt, role):
    """size in screen points when the page is fitted to its reading device"""
    w_pt = FORMATS[fmt]["size"][0] * MM
    if fmt == "s169":   # fitted by height on a phone held sideways (393 pt tall)
        k = 393 / (FORMATS[fmt]["size"][1] * MM)
    else:
        k = READ_ON[fmt][1] / w_pt
    return FORMATS[fmt]["scale"][role] * k

SLIDE_LINE = 24.0   # the spacing unit on slides: a 15 pt line (15 x 1.6), so room-sized type does not inflate every gap

# Display roles beyond the six steps: declared here, never improvised in the stylesheet. Each is a fixed size of
# its format, so the audit can hold every printed size to the scale (docs/design-standard.md, T1).
# `serif` is the running text of the serif voice (editorial and letter, portrait): Newsreader Text one step above the
# body size, so its x-height meets Inter's, set on the same line pitch (one unit).
ROLES = {
    "a4":     {"numeral": 42, "statement": 42, "section": 120, "display-s": 60, "serif": 11},
    "letter": {"numeral": 42, "statement": 42, "section": 120, "display-s": 60, "serif": 11},
    "pocket": {"numeral": 30, "statement": 26, "section": 48, "display-s": 30, "serif": 13},
    "s169":   {"numeral": 60, "statement": 60, "section": 128, "display-s": 60},
}

def roles(fmt):
    return ROLES[fmt]


def css(fmt, margin_scale=1.0):
    g = geometry(fmt, margin_scale); s = FORMATS[fmt]["scale"]; u = unit(fmt)
    out = [f"/* Griffe · {fmt} · generated by core/scale.py */", ":root {"]
    for role, size in s.items():
        out.append(f"  --size-{role}: {size}pt; --lh-{role}: {LINE_HEIGHT_SLIDE.get(role, LINE_HEIGHT[role]) if fmt == 's169' else LINE_HEIGHT[role]};")
    for role, size in ROLES[fmt].items():
        out.append(f"  --size-{role}: {size}pt;")
    out.append(f"  --unit: {u:.2f}pt;")
    # spacing follows a reading line: on slides a 15 pt line (SLIDE_LINE), so the room-sized type does not also inflate
    # every gap, head and hang
    su = SLIDE_LINE if fmt == "s169" else u
    for i, k in enumerate([.25, .5, 1, 1.5, 2, 3, 4, 6], 1):
        out.append(f"  --space-{i}: {su * k:.2f}pt;")
    out += [f"  --page-width: {g['width']}mm; --page-height: {g['height']}mm;",
            f"  --margin: {g['margin']:.2f}mm; --gutter: {g['gutter']}mm; --col: {g['col']:.3f}mm; --cols: {g['cols']};",
            f"  --measure: 34em;",
            f"  --hang: {HANG[fmt]}mm; --head: {HEAD[fmt]}mm; --head-pad: {HEAD_PAD[fmt]}pt;",
            f"  --caption-to-body: {baseline(s['body'], LINE_HEIGHT['body']) - baseline(s['caption'], LINE_HEIGHT['caption']):.2f}pt;", "}"]
    return "\n".join(out)

if __name__ == "__main__":
    for fmt in FORMATS:
        g = geometry(fmt)
        print(f"{fmt:7} col {g['col']:.2f}mm  unit {unit(fmt):.1f}pt  " +
              "  ".join(f"{r} {FORMATS[fmt]['scale'][r]}→{rendered(fmt, r):.1f}" for r in ("caption", "body", "heading")))
