# /// script
# requires-python = ">=3.11"
# dependencies = ["pymupdf>=1.24.0", "pillow>=10.0"]
# ///
"""LibreOffice, headless, as a second reader's parse: a source written
again in a format one of our readers reads (an xls as xlsx, an odp as
pptx), so the parse that can go wrong is LibreOffice's and its lineage is.

It runs in a profile of its own, so a LibreOffice the person has open is
never touched. Where it is not installed, the reader built on it abstains."""

import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from readers import Unreadable

_TIMEOUT = 300


def available() -> bool:
    return (shutil.which("soffice") or shutil.which("libreoffice")) is not None


def _soffice() -> str:
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if exe is None:
        raise Unreadable(
            "unreadable (LibreOffice is not installed: no soffice on PATH)"
        )
    return exe


def version(package: Path) -> str:
    """The version LibreOffice signs what it writes with (`docProps/app.xml`,
    `LibreOffice/26.8.0.3$…`): no second launch to ask it."""
    try:
        with zipfile.ZipFile(package) as z:
            app = z.read("docProps/app.xml").decode("utf-8", "replace")
    except (KeyError, zipfile.BadZipFile, OSError):
        return "unknown"
    m = re.search(r"<Application>LibreOffice/([0-9][0-9.]*)", app)
    return m[1] if m else "unknown"


def convert(path: Path, out: Path, to: str) -> Path:
    """`path` written again as `to` (a suffix: xlsx, pptx) by LibreOffice, under `out`."""
    exe = _soffice()
    profile = out / "profile"
    try:
        run = subprocess.run(
            [
                exe,
                f"-env:UserInstallation={profile.as_uri()}",
                "--headless",
                "--convert-to",
                to,
                "--outdir",
                str(out),
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=_TIMEOUT,
        )
    except subprocess.TimeoutExpired as exc:
        raise Unreadable(f"unreadable (LibreOffice took over {_TIMEOUT} s)") from exc
    written = out / f"{path.stem}.{to}"
    if run.returncode != 0 or not written.is_file():
        why = (run.stderr.strip().splitlines() or [f"no {to} written"])[-1]
        raise Unreadable(f"unreadable (LibreOffice could not convert it: {why})")
    return written
