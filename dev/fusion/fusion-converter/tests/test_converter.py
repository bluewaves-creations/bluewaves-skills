"""fusion-converter (C69, C70): a file, several or a folder converted anywhere through
Fusion's engine; never inside a bucket, never over an existing document, never touching
a source; what the engine does not read staged for the agent, then checked and cleaned."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import make_fixtures as fx
import pytest
import yaml
from conftest import SCRIPTS

CONVERTER = SCRIPTS / "converter.py"
SEED = (
    "title",
    "type",
    "source_file",
    "source_path",
    "source_category",
    "converted_date",
    "format_version",
)
EPOCH = {"SOURCE_DATE_EPOCH": "1791244800"}  # 2026-10-06


def run(*args, cwd=None, env=None):
    """The converter as the skill runs it: `uv run --locked`, JSON on stdout."""
    done = subprocess.run(
        ["uv", "run", "--locked", "--quiet", str(CONVERTER), *map(str, args)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=cwd,
        env=os.environ | EPOCH | (env or {}),
        timeout=600,
        check=False,
    )
    try:
        report = json.loads(done.stdout) if done.stdout.strip() else {}
    except json.JSONDecodeError:
        report = {}
    return done, report


def front(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---\n")[1])


def digests(folder: Path) -> dict:
    return {
        p.relative_to(folder): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*"))
        if p.is_file()
    }


# ── engine formats: written, beside the source or where asked ────────────


def test_a_workbook_converts_beside_its_source(tmp_path):
    src = tmp_path / "Scores 2026.xlsx"
    fx.make_xlsx(src)
    done, report = run("convert", "--input", src)
    assert done.returncode == 0, done.stderr
    out = tmp_path / "scores-2026.md"
    meta = front(out)
    assert all(meta[k] for k in SEED)
    assert meta["source_file"] == "Scores 2026.xlsx"
    assert str(meta["converted_date"]) == "2026-10-06"
    assert meta["format_version"] == "2.0.0"
    assert meta["classification"]
    text = out.read_text(encoding="utf-8")
    assert "Acme Corp" in text and "78.5" in text and "steady \\| improving" in text
    assert report["done"] == [{"source": str(src), "output": str(out)}]
    assert report["needs_agent"] == [] and report["errors"] == []
    # one file: no report beside it, nothing else written
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "Scores 2026.xlsx",
        "scores-2026.md",
    ]


def test_a_document_converts_to_the_folder_named(tmp_path):
    src = tmp_path / "procedure.docx"
    fx.make_docx(src)
    done, _ = run("convert", "--input", src, "--output", tmp_path / "out")
    assert done.returncode == 0, done.stderr
    doc = tmp_path / "out" / "procedure.md"
    assert front(doc)["rendered_from"] == "own WordprocessingML"
    assert "Onboarding procedure for the studio bucket." in doc.read_text(
        encoding="utf-8"
    )


def test_a_presentation_keeps_its_slides(tmp_path):
    src = tmp_path / "deck.pptx"
    fx.make_pptx(src)
    done, _ = run("convert", "--input", src)
    assert done.returncode == 0, done.stderr
    doc = tmp_path / "deck.md"
    assert front(doc)["type"] == "presentation"
    assert "<!-- slide 1 -->" in doc.read_text(encoding="utf-8")


def test_a_folder_goes_to_converted_beside_it_mirroring_its_folders(tmp_path):
    docs = tmp_path / "docs"
    (docs / "finance").mkdir(parents=True)
    fx.make_xlsx(docs / "finance" / "budget.xlsx")
    fx.make_csv(docs / "stock.csv")
    (docs / ".hidden.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (docs / "~$budget.xlsx").write_bytes(b"lock")
    (docs / "notes.md").write_text("# already markdown\n", encoding="utf-8")
    before = digests(docs)
    done, report = run("convert", "--input", docs)
    assert done.returncode == 0, done.stderr
    out = tmp_path / "converted"
    assert (out / "finance" / "budget.md").is_file()
    assert (out / "stock.md").is_file()
    assert (out / "conversion-report.md").is_file()
    assert sorted(p.name for p in out.rglob("*.md")) == [
        "budget.md",
        "conversion-report.md",
        "stock.md",
    ]
    assert report["report"] == str(out / "conversion-report.md")
    assert digests(docs) == before  # sources never changed, nothing written among them


def test_several_files_go_to_converted_in_the_folder_holding_them(tmp_path):
    fx.make_csv(tmp_path / "a.csv")
    (tmp_path / "sub").mkdir()
    fx.make_docx(tmp_path / "sub" / "b.docx")
    done, _ = run("convert", "--input", tmp_path / "a.csv", tmp_path / "sub" / "b.docx")
    assert done.returncode == 0, done.stderr
    assert (tmp_path / "converted" / "a.md").is_file()
    assert (tmp_path / "converted" / "sub" / "b.md").is_file()


def test_two_sources_of_one_name_keep_both_documents(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    fx.make_csv(docs / "plan.csv")
    fx.make_docx(docs / "plan.docx")
    done, _ = run("convert", "--input", docs)
    assert done.returncode == 0, done.stderr
    names = sorted(p.name for p in (tmp_path / "converted").glob("plan*.md"))
    assert names == ["plan-csv.md", "plan-docx.md"]


# ── never over a document, never in a bucket ─────────────────────────────


def test_an_existing_document_is_never_overwritten_without_a_yes(tmp_path):
    src = tmp_path / "stock.csv"
    fx.make_csv(src)
    doc = tmp_path / "stock.md"
    doc.write_text("the person's own notes\n", encoding="utf-8")
    done, report = run("convert", "--input", src)
    assert done.returncode == 1
    assert "exists" in report["errors"][0]["error"]
    assert "--overwrite" in report["errors"][0]["error"]
    assert doc.read_text(encoding="utf-8") == "the person's own notes\n"
    done, _ = run("convert", "--input", src, "--overwrite")
    assert done.returncode == 0, done.stderr
    assert "Jazzmaster 1962" in doc.read_text(encoding="utf-8")


def test_inside_a_bucket_nothing_is_converted_and_intake_is_named(bucket):
    src = bucket / "inbox" / "stock.csv"
    fx.make_csv(src)
    done, report = run("convert", "--input", src)
    assert done.returncode == 4
    assert "fusion-intake" in report["refused"]
    assert str(bucket) in report["refused"]
    assert sorted(p.name for p in (bucket / "inbox").iterdir()) == ["stock.csv"]


def test_an_output_inside_a_bucket_is_refused_too(tmp_path, bucket):
    src = tmp_path / "stock.csv"
    fx.make_csv(src)
    done, report = run("convert", "--input", src, "--output", bucket / "library")
    assert done.returncode == 4
    assert "fusion-intake" in report["refused"]
    assert not (bucket / "library").exists()


def test_a_dry_run_names_every_output_and_writes_nothing(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    fx.make_csv(docs / "a.csv")
    fx.make_text_pdf(docs / "b.pdf")
    done, report = run("convert", "--input", docs, "--dry-run")
    assert done.returncode == 0, done.stderr
    assert report["plan"] == [
        {"source": str(docs / "a.csv"), "output": str(tmp_path / "converted" / "a.md")},
        {"source": str(docs / "b.pdf"), "output": str(tmp_path / "converted" / "b.md")},
    ]
    assert not (tmp_path / "converted").exists()


# ── a delimiter or code page waits for a person ──────────────────────────


def test_a_delimiter_the_readers_cannot_settle_waits_for_a_pick(tmp_path):
    src = tmp_path / "tie.csv"
    src.write_bytes(b"a;b,c\n1;2,3\n")
    done, report = run("convert", "--input", src)
    assert done.returncode == 1
    error = report["errors"][0]["error"]
    assert "waits for a person's pick" in error
    assert "--dialect \"delimiter ';'\"" in error
    assert not (tmp_path / "tie.md").exists()
    done, _ = run("convert", "--input", src, "--dialect", "delimiter ';'")
    assert done.returncode == 0, done.stderr
    assert "| 2 | 1 | 2,3 |" in (tmp_path / "tie.md").read_text(encoding="utf-8")


# ── the rest staged for the agent ────────────────────────────────────────


def _staged(report, index=0):
    manifest = Path(report["needs_agent"][index]["manifest"])
    return manifest, json.loads(manifest.read_text(encoding="utf-8"))


def test_a_pdf_with_a_text_layer_is_staged_with_its_text(tmp_path):
    src = tmp_path / "audit.pdf"
    fx.make_text_pdf(src)
    done, report = run("convert", "--input", src)
    assert done.returncode == 0, done.stderr
    manifest, staged = _staged(report)
    assert staged["path"] == "pdf_text"
    assert staged["page_count"] == len(staged["pages"]) == 2
    assert all(not p["needs_vision"] for p in staged["pages"])
    assert staged["images"] == []
    assert staged["output_file"] == str(tmp_path / "audit.md")
    assert set(staged["front_matter_seed"]) == set(SEED)
    assert staged["front_matter_seed"]["source_file"] == "audit.pdf"
    # the work dir lives apart from the person's folder
    assert not manifest.is_relative_to(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["audit.pdf"]
    shutil.rmtree(manifest.parent)


def test_a_scanned_pdf_renders_every_page(tmp_path):
    src = tmp_path / "scan.pdf"
    fx.make_scanned_pdf(src)
    _, report = run("convert", "--input", src)
    manifest, staged = _staged(report)
    assert staged["path"] == "pdf_scanned"
    assert len(staged["images"]) == staged["page_count"] == 1
    assert all(Path(i).is_file() for i in staged["images"])
    shutil.rmtree(manifest.parent)


def test_an_image_and_a_tiff_are_staged_as_images(tmp_path):
    fx.make_png(tmp_path / "photo.png")
    fx.make_tiff(tmp_path / "fax.tif")
    _, report = run("convert", "--input", tmp_path / "photo.png", tmp_path / "fax.tif")
    paths = [_staged(report, i)[1] for i in range(2)]
    assert [s["path"] for s in paths] == ["image", "image"]
    assert Path(paths[1]["images"][0]).suffix == ".png"
    assert (tmp_path / "fax.tif").is_file()  # the tiff itself stays as it is
    for i in range(2):
        shutil.rmtree(_staged(report, i)[0].parent)


def test_a_multi_frame_tiff_is_refused(tmp_path):
    fx.make_tiff(tmp_path / "stack.tif", frames=3)
    done, report = run("convert", "--input", tmp_path / "stack.tif")
    assert done.returncode == 1
    assert "multi-frame" in report["errors"][0]["error"]


def test_a_mail_is_staged_with_its_attachments(tmp_path):
    fx.make_eml(tmp_path / "mail.eml")
    _, report = run("convert", "--input", tmp_path / "mail.eml")
    manifest, staged = _staged(report)
    assert staged["path"] == "mail"
    assert "Subject:" in staged["pages"][0]["text"]
    for name in staged["attachments"]:
        assert Path(name).is_file() and Path(name).is_relative_to(manifest.parent)
    shutil.rmtree(manifest.parent)


@pytest.mark.skipif(shutil.which("soffice") is None, reason="needs LibreOffice")
def test_an_html_page_goes_through_libreoffice(tmp_path):
    fx.make_html_page(tmp_path / "page.html")
    _, report = run("convert", "--input", tmp_path / "page.html")
    manifest, staged = _staged(report)
    assert staged["path"] == "libreoffice"
    assert len(staged["images"]) == staged["page_count"] >= 1
    shutil.rmtree(manifest.parent)


def test_without_libreoffice_the_install_is_named_never_run(tmp_path, monkeypatch):
    import converter

    (tmp_path / "old.doc").write_bytes(b"\xd0\xcf\x11\xe0 legacy")
    monkeypatch.setattr(shutil, "which", lambda _: None)
    result = converter.convert([tmp_path / "old.doc"])
    (error,) = result["errors"]
    assert "LibreOffice not found" in error["error"]
    assert "brew install --cask libreoffice" in error["error"]
    assert result["needs_agent"] == []


def test_what_it_cannot_convert_is_an_error_when_named(tmp_path):
    (tmp_path / "notes.md").write_text("# hi\n", encoding="utf-8")
    (tmp_path / "blob.xyz").write_bytes(b"?")
    done, report = run(
        "convert", "--input", tmp_path / "notes.md", tmp_path / "blob.xyz"
    )
    assert done.returncode == 1
    assert [e["file"] for e in report["errors"]] == [
        str(tmp_path / "notes.md"),
        str(tmp_path / "blob.xyz"),
    ]


def test_readings_belong_to_one_file(tmp_path):
    fx.make_csv(tmp_path / "a.csv")
    fx.make_csv(tmp_path / "b.csv")
    done, _ = run(
        "convert",
        "--input",
        tmp_path / "a.csv",
        tmp_path / "b.csv",
        "--readings",
        tmp_path / "r",
    )
    assert done.returncode == 2


# ── the agent's document checked, the work dir cleaned ───────────────────


def _agent_writes(staged, body="# Audit\n\nPage one text.\n", **override):
    seed = staged["front_matter_seed"] | override
    Path(staged["output_file"]).write_text(
        "---\n" + yaml.safe_dump(seed, sort_keys=False) + "---\n\n" + body,
        encoding="utf-8",
    )


@pytest.fixture
def staged_pdf(tmp_path):
    fx.make_text_pdf(tmp_path / "audit.pdf")
    _, report = run("convert", "--input", tmp_path / "audit.pdf")
    manifest, staged = _staged(report)
    yield manifest, staged
    shutil.rmtree(manifest.parent, ignore_errors=True)


def test_a_faithful_document_passes_the_check(staged_pdf):
    manifest, staged = staged_pdf
    _agent_writes(staged, title="Supplier audit", type="audit")
    done, report = run("check", "--manifest", manifest)
    assert done.returncode == 0, report
    assert report == {"ok": True, "problems": []}


@pytest.mark.parametrize(
    "body, override, problem",
    [
        ("# Audit\n", {}, "empty"),
        ("# Audit\n\nText.\n", {"source_file": "other.pdf"}, "source_file"),
        ("# Audit\n\nText.\n", {"format_version": None}, "format_version"),
    ],
)
def test_a_document_short_of_the_contract_fails_the_check(
    staged_pdf, body, override, problem
):
    manifest, staged = staged_pdf
    _agent_writes(staged, body, **override)
    done, report = run("check", "--manifest", manifest)
    assert done.returncode == 1
    assert any(problem in p for p in report["problems"]), report


def test_a_missing_document_fails_the_check(staged_pdf):
    manifest, _ = staged_pdf
    done, report = run("check", "--manifest", manifest)
    assert done.returncode == 1 and "not written" in report["problems"][0]


def test_cleanup_removes_its_work_dir_and_nothing_else(staged_pdf, tmp_path):
    manifest, _ = staged_pdf
    done, _ = run("cleanup", "--run-dir", manifest.parent)
    assert done.returncode == 0 and not manifest.parent.exists()
    keep = tmp_path / "keep"
    keep.mkdir()
    (keep / "manifest.json").write_text("{}", encoding="utf-8")
    done, _ = run("cleanup", "--run-dir", keep)
    assert done.returncode == 1 and keep.is_dir()


def test_the_script_runs_on_its_locked_header():
    done = subprocess.run(
        ["uv", "run", "--locked", "--quiet", str(CONVERTER), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stderr
