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


def test_a_scanned_pdf_renders_every_page(tmp_path):
    src = tmp_path / "scan.pdf"
    fx.make_scanned_pdf(src)
    _, report = run("convert", "--input", src)
    _, staged = _staged(report)
    assert staged["path"] == "pdf_scanned"
    assert len(staged["images"]) == staged["page_count"] == 1
    assert all(Path(i).is_file() for i in staged["images"])


def test_an_image_and_a_tiff_are_staged_as_images(tmp_path):
    fx.make_png(tmp_path / "photo.png")
    fx.make_tiff(tmp_path / "fax.tif")
    _, report = run("convert", "--input", tmp_path / "photo.png", tmp_path / "fax.tif")
    paths = [_staged(report, i)[1] for i in range(2)]
    assert [s["path"] for s in paths] == ["image", "image"]
    assert Path(paths[1]["images"][0]).suffix == ".png"
    assert (tmp_path / "fax.tif").is_file()  # the tiff itself stays as it is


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


@pytest.mark.skipif(shutil.which("soffice") is None, reason="needs LibreOffice")
def test_an_html_page_goes_through_libreoffice(tmp_path):
    fx.make_html_page(tmp_path / "page.html")
    _, report = run("convert", "--input", tmp_path / "page.html")
    _, staged = _staged(report)
    assert staged["path"] == "libreoffice"
    assert len(staged["images"]) == staged["page_count"] >= 1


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
    return manifest, staged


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


# ── found in review: buckets below, names alike, the report, bad files ────


def test_a_bucket_inside_the_folder_is_left_to_fusion_intake(tmp_path):
    home = tmp_path / "home"
    bkt = home / "bkt"
    (bkt / "sources").mkdir(parents=True)
    (bkt / "BUCKET.md").write_text("---\nname: b\n---\n", encoding="utf-8")
    (bkt / "LEDGER.md").write_text("# Ledger\n", encoding="utf-8")
    fx.make_csv(bkt / "sources" / "secret.csv")
    fx.make_csv(home / "mine.csv")
    (home / "link.csv").symlink_to(bkt / "sources" / "secret.csv")
    done, report = run("convert", "--input", home)
    assert done.returncode == 0, report
    assert [d["source"] for d in report["done"]] == [str(home / "mine.csv")]
    assert not (tmp_path / "converted" / "bkt").exists()
    assert not (tmp_path / "converted" / "link.md").exists()
    skipped = {s["file"]: s["reason"] for s in report["skipped"]}
    assert set(skipped) == {str(bkt / "sources" / "secret.csv"), str(home / "link.csv")}
    assert all("fusion-intake" in r for r in skipped.values())


def test_names_alike_never_share_a_document(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    fx.make_csv(docs / "Budget 2024.csv")
    (docs / "budget-2024!.csv").write_bytes(b"a,b\n3,4\n")
    done, report = run("convert", "--input", docs)
    assert done.returncode == 0, report
    outputs = [d["output"] for d in report["done"]]
    assert len(set(outputs)) == 2
    texts = [Path(o).read_text(encoding="utf-8") for o in outputs]
    assert any("Jazzmaster 1962" in t for t in texts) and any(
        "| 2 | 3 | 4 |" in t for t in texts
    )


def test_the_report_never_takes_a_documents_place(tmp_path):
    docs = tmp_path / "d"
    docs.mkdir()
    (docs / "Conversion Report.csv").write_bytes(b"a,b\n1,2\n")
    fx.make_csv(docs / "x.csv")
    done, report = run("convert", "--input", docs)
    assert done.returncode == 0, report
    for d in report["done"]:
        assert Path(d["output"]).name != "conversion-report.md"
        assert Path(d["output"]).is_file()
    assert (
        Path(report["report"])
        .read_text(encoding="utf-8")
        .startswith("# Conversion Report")
    )


def test_a_persons_own_report_file_is_never_replaced(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "conversion-report.md").write_text("mine\n", encoding="utf-8")
    fx.make_csv(tmp_path / "a.csv")
    fx.make_csv(tmp_path / "b.csv")
    done, report = run(
        "convert", "--input", tmp_path / "a.csv", tmp_path / "b.csv", "--output", out
    )
    assert (out / "conversion-report.md").read_text(encoding="utf-8") == "mine\n"
    assert report["report"] is None
    assert any("conversion-report.md" in w for w in report["warnings"])
    assert done.returncode == 0, report


def test_a_file_outside_a_sources_folder_is_a_reference(tmp_path):
    fx.make_csv(tmp_path / "x.csv")
    done, _ = run("convert", "--input", tmp_path / "x.csv")
    assert done.returncode == 0
    meta = front(tmp_path / "x.md")
    assert (meta["type"], meta["source_category"]) == ("reference", "reference")


def test_a_bad_file_fails_alone_and_the_batch_goes_on(tmp_path, work_dirs):
    d = tmp_path / "d"
    d.mkdir()
    fx.make_csv(d / "a.csv")
    (d / "bad.png").write_bytes(b"not a png")
    (d / "bad.tif").write_bytes(b"not a tiff")
    (d / "broken.pdf").write_bytes(b"%PDF-1.7 nothing else")
    done, report = run("convert", "--input", d)
    assert done.returncode == 1
    assert [x["source"] for x in report["done"]] == [str(d / "a.csv")]
    failed = {e["file"] for e in report["errors"]}
    assert {str(d / "bad.tif"), str(d / "broken.pdf")} <= failed
    # whatever was staged is named; nothing failed leaves a work dir behind
    staged = {Path(n["manifest"]).parent for n in report["needs_agent"]}
    assert work_dirs() == staged


def test_offline_mid_batch_reports_what_was_done(tmp_path, monkeypatch, work_dirs):
    import converter

    fx.make_png(tmp_path / "a.png")
    fx.make_csv(tmp_path / "b.csv")
    fx.make_csv(tmp_path / "c.csv")

    def offline(*_):
        raise converter.Offline("offline: run `uv sync` once online")

    monkeypatch.setattr(converter, "read_record", offline)
    result = converter.convert(
        [tmp_path / "a.png", tmp_path / "b.csv", tmp_path / "c.csv"]
    )
    assert "uv sync" in result["offline"]
    assert len(result["needs_agent"]) == 1
    assert work_dirs() == {Path(result["needs_agent"][0]["manifest"]).parent}
    assert (
        converter.main(["convert", "--input", str(tmp_path / "b.csv")])
        == converter.OFFLINE
    )


@pytest.mark.parametrize("layout", ["only-markdown", "output-is-input"])
def test_nothing_to_convert_is_never_a_green_run(tmp_path, layout):
    docs = tmp_path / "my docs"
    docs.mkdir()
    if layout == "only-markdown":
        (docs / "a.md").write_text("# a\n", encoding="utf-8")
        args = ("--input", docs)
    else:
        fx.make_csv(docs / "x.csv")
        args = ("--input", docs, "--output", docs)
    done, report = run("convert", *args)
    assert done.returncode == 1
    assert "nothing to convert" in report["errors"][0]["error"]


def test_a_dry_run_names_the_documents_that_exist(tmp_path):
    fx.make_csv(tmp_path / "a.csv")
    (tmp_path / "a.md").write_text("mine\n", encoding="utf-8")
    done, report = run("convert", "--input", tmp_path / "a.csv", "--dry-run")
    assert done.returncode == 0
    assert report["plan"] == [
        {
            "source": str(tmp_path / "a.csv"),
            "output": str(tmp_path / "a.md"),
            "exists": True,
        }
    ]


def test_checking_a_missing_manifest_answers_in_json(tmp_path):
    done, report = run("check", "--manifest", tmp_path / "nope.json")
    assert done.returncode == 1
    assert report["ok"] is False and "nope.json" in report["problems"][0]


def test_an_attachment_named_manifest_keeps_its_bytes(tmp_path):
    from email.message import EmailMessage

    msg = EmailMessage()
    msg["From"], msg["Subject"] = "a@example.com", "data"
    msg.set_content("see attached\n")
    msg.add_attachment(
        b'{"theirs": 1}',
        maintype="application",
        subtype="json",
        filename="manifest.json",
    )
    (tmp_path / "m.eml").write_bytes(bytes(msg))
    _, report = run("convert", "--input", tmp_path / "m.eml")
    manifest, staged = _staged(report)
    (theirs,) = staged["attachments"]
    assert Path(theirs).name != "manifest.json"
    assert Path(theirs).read_bytes() == b'{"theirs": 1}'
    assert (
        json.loads(manifest.read_text(encoding="utf-8"))["tool"] == "fusion-converter"
    )


def test_a_report_file_of_the_persons_in_any_encoding_is_left_alone(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "conversion-report.md").write_bytes(b"# Conversion Report\ncaf\xe9\n")
    fx.make_csv(tmp_path / "a.csv")
    fx.make_csv(tmp_path / "b.csv")
    done, report = run(
        "convert", "--input", tmp_path / "a.csv", tmp_path / "b.csv", "--output", out
    )
    assert done.returncode == 0, done.stderr
    assert (
        out / "conversion-report.md"
    ).read_bytes() == b"# Conversion Report\ncaf\xe9\n"
    assert report["report"] is None and len(report["done"]) == 2


def test_a_report_this_wrote_is_rewritten_by_the_next_run(tmp_path):
    fx.make_csv(tmp_path / "a.csv")
    fx.make_csv(tmp_path / "b.csv")
    args = (
        "convert",
        "--input",
        tmp_path / "a.csv",
        tmp_path / "b.csv",
        "--output",
        tmp_path / "o",
    )
    run(*args)
    done, report = run(*args, "--overwrite")
    assert done.returncode == 0, report
    assert report["report"] == str(tmp_path / "o" / "conversion-report.md")


def test_files_in_the_output_folder_are_named_as_left_out(tmp_path):
    docs = tmp_path / "my docs"
    (docs / "sub").mkdir(parents=True)
    fx.make_csv(docs / "x.csv")
    fx.make_csv(docs / "sub" / "y.csv")
    done, report = run("convert", "--input", docs, "--output", docs / "sub")
    assert done.returncode == 0, report
    assert [s["file"] for s in report["skipped"]] == [str(docs / "sub" / "y.csv")]
    assert "output folder" in report["skipped"][0]["reason"]


def test_nothing_to_convert_names_a_bucket_only_when_one_was_left_out(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    fx.make_csv(docs / "x.csv")
    done, report = run("convert", "--input", docs, "--output", docs)
    assert done.returncode == 1
    error = report["errors"][0]["error"]
    assert "outside the output folder" in error
    assert "bucket" not in error


def test_a_report_name_that_is_a_link_is_never_written_through(tmp_path):
    elsewhere = tmp_path / "elsewhere.md"
    fx.make_csv(tmp_path / "a.csv")
    fx.make_csv(tmp_path / "b.csv")
    args = (
        "convert",
        "--input",
        tmp_path / "a.csv",
        tmp_path / "b.csv",
        "--output",
        tmp_path / "o",
    )
    run(*args)
    (tmp_path / "o" / "conversion-report.md").rename(elsewhere)
    (tmp_path / "o" / "conversion-report.md").symlink_to(elsewhere)
    before = elsewhere.read_bytes()
    done, report = run(*args, "--overwrite")
    assert done.returncode == 0, report
    assert report["report"] is None
    assert elsewhere.read_bytes() == before
