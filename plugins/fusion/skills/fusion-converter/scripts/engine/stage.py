# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pymupdf>=1.28.2,<2",  # 2.x: fewer wheels, an ML runtime never called (ADR)
#   "pillow>=10.0.0",
# ]
# ///
"""What converting a file needs whoever converts it: fusion-intake inside a bucket,
fusion-converter anywhere. Routing by format; the engine's call for what its readers read
(workbooks, delimited text, documents, presentations); and, for the rest, the pages and
images the agent reads (PDF text layer and rendered pages, LibreOffice's PDF of a legacy
file or html, a mail's text and attachments, an image). Nothing here knows a bucket or
writes a document: the two skills' scripts do. Shared byte for byte by both skills.

Imported, never run: the script that imports it supplies these dependencies too.
"""

import re
import shlex
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path

import render as engine

# what the engine reads: workbooks, delimited text, flowing documents and
# presentations — each read twice, never through a PDF
EXTRACTIVE_EXTS = set(engine.SHEET_SUFFIXES | engine.DOCUMENT_SUFFIXES)
# what no reader of the engine reads: LibreOffice prints it as pages for the agent
LIBREOFFICE_EXTS = {".doc", ".ppt", ".key", ".pages", ".html", ".htm"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
TIFF_EXTS = {".tif", ".tiff"}
MAIL_EXTS = {".eml"}
TEXT_EXTS = {".md", ".txt", ".json", ".yaml", ".yml"}

TEXT_COVERAGE_MIN_CHARS = 100  # below this a page is scanned/figure
RENDER_DPI = 150


class StageError(Exception):
    """Strict-writer refusal — named loudly, never silently skipped."""


_PNG_NATIVE_MODES = {"1", "L", "LA", "P", "RGB", "RGBA", "I"}


def tiff_to_png(src: Path, dest: Path) -> None:
    """Deterministic, lossless-pixel tiff -> PNG. Single frame only: a
    multi-frame tiff (fax/scan stacks, layered exports) is refused outright
    rather than silently keeping just the first frame: a lossy conversion
    is a failed conversion, so refusal, never a first-frame-wins."""
    from PIL import Image

    with Image.open(src) as img:
        n_frames = getattr(img, "n_frames", 1)
        if n_frames > 1:
            raise StageError(
                f"multi-frame tiff refused: {src.name} carries {n_frames} "
                "frames — keeping just the first would silently lose the rest "
                "(a lossy conversion is a failed conversion); split it into "
                "single-frame files, or save it as single-frame tiff or png, "
                "and bring those"
            )
        img.load()
        # PNG cannot encode every tiff pixel mode (CMYK, palette variants
        # with exotic depth, …) — fall back to a standard mode rather than
        # let Pillow's save() raise. RGB/RGBA/L/LA/P/1/I pass through with
        # their pixels untouched (lossless); anything else is converted
        # once, to the closest PNG-native mode (RGBA if it carries alpha,
        # else RGB).
        if img.mode not in _PNG_NATIVE_MODES:
            img = img.convert("RGBA" if "A" in img.mode else "RGB")
        dest.parent.mkdir(parents=True, exist_ok=True)
        img.save(dest, format="PNG")


def probe_pdf_text_layer(pdf_path: Path):
    import pymupdf

    records = []
    doc = pymupdf.open(str(pdf_path))
    try:
        for i, page in enumerate(doc, 1):
            text = page.get_text().strip()
            records.append(
                {
                    "page": i,
                    "text": text,
                    "text_chars": len(text),
                    "needs_vision": len(text) < TEXT_COVERAGE_MIN_CHARS,
                }
            )
    finally:
        doc.close()
    return records


def render_pdf_pages(pdf_path: Path, out_dir: Path, pages=None):
    import pymupdf

    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    doc = pymupdf.open(str(pdf_path))
    try:
        targets = list(range(1, doc.page_count + 1)) if pages is None else sorted(pages)
        for n in targets:
            if 1 <= n <= doc.page_count:
                pix = doc.load_page(n - 1).get_pixmap(dpi=RENDER_DPI)
                img = out_dir / f"page-{n:03d}.png"
                pix.save(str(img))
                written.append(img)
    finally:
        doc.close()
    return written


# LibreOffice needs an administrator to install: the person is told how, never
# installed for (factory C13)
INSTALL_LIBREOFFICE = (
    "macOS: brew install --cask libreoffice · "
    "Debian/Ubuntu: sudo apt install libreoffice · "
    "Windows: winget install TheDocumentFoundation.LibreOffice"
)


def require_soffice() -> str:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        raise StageError(
            "LibreOffice not found: 'soffice' must be on PATH for legacy office "
            f"formats (.doc, .ppt, .key, .pages) and html. Install it — {INSTALL_LIBREOFFICE} "
            "— then run the conversion again. No fallback."
        )
    return exe


def soffice_to_pdf(src: Path, out_dir: Path) -> Path:
    exe = require_soffice()
    out_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [exe, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(src)],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    pdf = out_dir / (src.stem + ".pdf")
    if proc.returncode != 0 or not pdf.exists():
        raise StageError(
            f"soffice failed on {src.name} (rc={proc.returncode}): "
            f"{proc.stderr.strip()[:400]}"
        )
    return pdf


class _HTMLText(HTMLParser):
    """Text of an HTML mail body: entities decoded (convert_charrefs),
    script/style dropped whole, block tags become line breaks."""

    _SKIP = frozenset({"script", "style"})
    _BREAK = frozenset(
        {"p", "br", "div", "tr", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6"}
    )

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._chunks: list = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self._skip_depth += 1
        elif tag in self._BREAK:
            self._chunks.append("\n")

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1
        elif tag in self._BREAK:
            self._chunks.append("\n")

    def handle_data(self, data):
        if not self._skip_depth:
            self._chunks.append(data)


def html_to_text(html: str) -> str:
    parser = _HTMLText()
    parser.feed(html)
    parser.close()
    lines = [
        re.sub(r"[ \t]+", " ", ln).strip()
        for ln in "".join(parser._chunks).splitlines()
    ]
    return "\n".join(ln for ln in lines if ln)


def eml_to_text(path: Path, work_dir: Path):
    with open(path, "rb") as raw:
        msg = BytesParser(policy=policy.default).parse(raw)
    lines = [f"{h}: {msg[h]}" for h in ("From", "To", "Date", "Subject") if msg[h]]
    body = msg.get_body(preferencelist=("plain", "html"))
    content = body.get_content() if body else ""
    if body and body.get_content_subtype() == "html":
        content = html_to_text(content)
    attachments = []
    # the work dir's own manifest.json is never an attachment's name
    seen_lower = {"manifest.json"}
    for part in msg.iter_attachments():
        name = Path(part.get_filename() or "attachment.bin").name
        if name in {"", ".", ".."}:
            name = "attachment.bin"
        stem, dot, ext = name.partition(".")
        n = 2
        while name.lower() in seen_lower:
            name = f"{stem}-{n}{dot}{ext}"
            n += 1
        (work_dir / name).write_bytes(part.get_payload(decode=True) or b"")
        attachments.append(name)
        seen_lower.add(name.lower())
    return "\n".join(lines) + "\n\n" + content, attachments


def route(ext: str) -> str:
    ext = ext.lower()
    if ext in EXTRACTIVE_EXTS:
        return "extractive"
    if ext in LIBREOFFICE_EXTS:
        return "libreoffice"
    if ext == ".pdf":
        return "pdf"
    if ext in IMAGE_EXTS:
        return "image"
    if ext in MAIL_EXTS:
        return "mail"
    if ext in TEXT_EXTS:
        return "text"
    raise StageError(
        f"unsupported format: {ext} — the gate refuses what it cannot preserve"
    )


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def dialect_option(pick: str) -> str:
    """`--dialect` with `pick` as a shell reads it back: in double quotes, as
    a person would type it, unless the pick holds what they would expand."""
    if any(c in pick for c in '"$`') or "\\\\" in pick:
        return f"--dialect {shlex.quote(pick)}"
    return f'--dialect "{pick}"'


def extract(src: Path, dialect: Sequence[str] = ()) -> tuple[dict, str, str]:
    """(front matter fields, summary, body) of a file the engine reads: read
    by every reader into a readings record, then rendered from it alone. A
    delimiter or code page the readers could not settle is refused, never
    written: the document would hold no cell of it."""
    with tempfile.TemporaryDirectory(prefix="fusion-engine-") as tmp:
        try:
            record = engine.read_record(src, Path(tmp), dialect)
            sheets = src.suffix.lower() in engine.SHEET_SUFFIXES
            pending = engine.waiting(record) if sheets else None
        except engine.Offline:
            raise  # its own exit: the command to run once online
        except engine.RecordError as exc:
            raise StageError(str(exc)) from exc
        if pending:
            kind, picks = pending
            options = ", ".join(dialect_option(pick) for pick in picks)
            raise StageError(
                f"{src.name}: its {kind} waits for a person's pick — show them the "
                f"file's first lines, ask which reads it, then run the conversion "
                f"again with it ({options})"
            )
        if sheets:
            fields = {"classification": engine.sheet_fields(record)["classification"]}
            body = "".join(engine.sheets_body(record))
            count = len(set(re.findall(r"^<!-- sheet (\d+)", body, flags=re.MULTILINE)))
            summary = (
                f"Tabular data converted from {src.name}: {plural(count, 'sheet')}."
            )
        else:
            fields = {"rendered_from": engine.document_fields(record)["rendered_from"]}
            body = engine.document_body(record)
            slides = len(re.findall(r"^<!-- slide \d+ -->", body, flags=re.MULTILINE))
            summary = (
                f"Presentation converted from {src.name}: {plural(slides, 'slide')}."
                if slides
                else f"Document converted from {src.name}, as {fields['rendered_from']} read it."
            )
    return fields, summary, body.rstrip("\n")


def stage(src: Path, work: Path) -> dict:
    """The pages and images the agent reads for a file the engine does not read, staged
    in `work`: `path` (libreoffice, pdf_text, pdf_scanned, image, mail, text), `pages`
    (every page recorded, a page with too little text flagged needs_vision, so no output
    can be silently empty), `images`, `attachments`, `intermediate_pdf`."""
    path = route(src.suffix)
    record = {
        "path": path,
        "pages": [],
        "images": [],
        "attachments": [],
        "intermediate_pdf": None,
    }
    if path == "libreoffice":
        pdf = soffice_to_pdf(src, work)
        record["intermediate_pdf"] = pdf
        record["pages"] = probe_pdf_text_layer(pdf)
        record["images"] = render_pdf_pages(pdf, work)  # ALL pages
    elif path == "pdf":
        probe = probe_pdf_text_layer(src)
        record["pages"] = probe
        if all(p["needs_vision"] for p in probe):
            record["path"] = "pdf_scanned"
            record["images"] = render_pdf_pages(src, work)  # ALL pages
        else:
            record["path"] = "pdf_text"
            record["images"] = render_pdf_pages(
                src, work, pages=[p["page"] for p in probe if p["needs_vision"]]
            )
    elif path == "image":
        copy = work / src.name
        shutil.copy2(src, copy)
        record["pages"] = [
            {"page": 1, "text": "", "text_chars": 0, "needs_vision": True}
        ]
        record["images"] = [copy]
    elif path == "mail":
        text, attachments = eml_to_text(src, work)
        record["pages"] = [
            {"page": 1, "text": text, "text_chars": len(text), "needs_vision": False}
        ]
        record["attachments"] = attachments
    elif path == "text":
        text = src.read_text(encoding="utf-8", errors="replace")
        record["pages"] = [
            {"page": 1, "text": text, "text_chars": len(text), "needs_vision": False}
        ]
    else:
        raise StageError(
            f"{src.name} is read by the engine: call extract(), not stage()"
        )
    record["page_count"] = len(record["pages"])
    return record
