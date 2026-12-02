"""Bluewaves — Griffe Studio · pages as pictures, to look at what was built.

    uv run --frozen python core/preview.py report/build/document-a4.pdf                  # every page on one contact sheet
    uv run --frozen python core/preview.py report/build/document-a4.pdf --pages 3,4      # chosen pages side by side, at reading size

A build is checked by measurement; what the page looks like is still judged by an eye. The contact sheet shows a
whole document at a glance (rhythm, thin pages, a title that reads badly); chosen pages show one page at the size
it is read.

  --pages 1,2,5   only these pages (from 1), side by side, at --dpi (default 100)
  --per N         pages in a row of the contact sheet (default 6)
  --height PX     height of a page on the contact sheet (default 520)
  --out FILE.png  where to write (default: preview/<name>.png beside the PDF, or <name>-p3-4.png for chosen pages)

Prints the path of the picture. Exit codes: 0 written, 2 usage or a file that cannot be read.
"""
import os, sys


def render(pdf, out=None, pages=None, per=6, height=520, dpi=100):
    import pymupdf
    from PIL import Image
    doc = pymupdf.open(pdf); gap = 16
    nums = pages or range(1, len(doc) + 1)
    bad = [n for n in nums if not 1 <= n <= len(doc)]
    if bad: raise ValueError(f"{os.path.basename(pdf)} has {len(doc)} pages: no page {bad[0]}")
    ims = []
    for n in nums:
        pg = doc[n - 1]; z = dpi / 72 if pages else height / pg.rect.height
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(z, z)); ims.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    rows = [ims] if pages else [ims[i:i + per] for i in range(0, len(ims), per)]
    W = max(sum(i.width for i in r) + gap * (len(r) - 1) for r in rows)
    H = sum(max(i.height for i in r) for r in rows) + gap * (len(rows) - 1)
    sheet = Image.new("RGB", (W, H), "#8a8a8a"); y = 0
    for r in rows:
        x = 0
        for i in r: sheet.paste(i, (x, y)); x += i.width + gap
        y += max(i.height for i in r) + gap
    if not out:
        name = os.path.splitext(os.path.basename(pdf))[0] + (f"-p{'-'.join(map(str, pages))}" if pages else "")
        out = os.path.join(os.path.dirname(os.path.abspath(pdf)), "preview", name + ".png")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); sheet.save(out)
    return out


def main(argv):
    if not argv or "--help" in argv or "-h" in argv: print(__doc__.strip()); return 0 if argv else 2
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv and argv.index(k) + 1 < len(argv) else d
    taken = {i + 1 for i, a in enumerate(argv) if a in ("--pages", "--per", "--height", "--out", "--dpi")}
    files = [a for i, a in enumerate(argv) if not a.startswith("--") and i not in taken]
    if len(files) != 1: print("usage: preview.py file.pdf [--pages 1,2] [--per N] [--height PX] [--dpi N] [--out FILE.png]", file=sys.stderr); return 2
    try:
        pages = [int(x) for x in opt("--pages").split(",")] if opt("--pages") else None
        print(render(files[0], opt("--out"), pages, int(opt("--per", 6)), int(opt("--height", 520)), int(opt("--dpi", 100))))
    except Exception as e:
        print(f"preview: {e}", file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
