"""Bluewaves — Griffe Studio · the first build on a machine that has only uv: install the plugin, build a report.

    python3 dev/griffe-studio/tools/first_build.py

Copies the plugin as an install does (the files git tracks under plugins/griffe-studio/, nothing else) into a
fresh HOME, then follows SKILL.md from the installed folder: `scripts/ensure-uv.sh` finds uv, and uv builds the
neutral sample report, written in a folder of the user's own, to a PDF. PATH holds uv and the system's basic
commands, and nothing else; uv's cache and its Pythons start empty, inside that HOME, and only a Python uv manages
may run: the first use fetches everything, as it does for a new user. Needs the network. Not part of test_all:
it measures a first use, which is slow by design and needs no workshop.
Exit codes: 0 the PDF was built, 1 a step failed (its output is printed).
"""
import os, shutil, subprocess, sys, tempfile
if "--help" in sys.argv[1:] or "-h" in sys.argv[1:]: print(__doc__.strip()); sys.exit(0)   # a tool asked what it does says so, and does nothing

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from where import REPO, SKILL

PLUGIN = os.path.dirname(os.path.dirname(SKILL))


def installed(home):
    """the plugin as an install copies it: what git tracks, never a .venv or a build left in the working tree"""
    files = subprocess.run(["git", "-C", REPO, "ls-files", "-z", os.path.relpath(PLUGIN, REPO)],
                           capture_output=True, text=True, check=True).stdout.split("\0")
    dst = os.path.join(home, ".claude", "plugins", "cache", "bluewaves", "griffe-studio")
    for f in filter(None, files):
        to = os.path.join(dst, os.path.relpath(os.path.join(REPO, f), PLUGIN))
        os.makedirs(os.path.dirname(to), exist_ok=True); shutil.copy2(os.path.join(REPO, f), to)
    return os.path.join(dst, "skills", "griffe-studio")


def sealed(home):
    """only uv and the basic commands on PATH; uv's cache and Pythons inside HOME, its managed Pythons only"""
    uv = shutil.which("uv")
    if not uv: sys.exit("uv is not on PATH: this test proves a build with uv alone, so it needs uv to begin with")
    bin_dir = os.path.join(home, "bin"); os.makedirs(bin_dir); os.symlink(uv, os.path.join(bin_dir, "uv"))
    return {"HOME": home, "PATH": os.pathsep.join([bin_dir, "/usr/bin", "/bin"]), "LANG": "C.UTF-8",
            "UV_CACHE_DIR": os.path.join(home, ".cache", "uv"), "UV_PYTHON_INSTALL_DIR": os.path.join(home, ".local", "share", "uv", "python"),
            "UV_PYTHON_PREFERENCE": "only-managed", "UV_PYTHON_DOWNLOADS": "automatic",
            "UV_NO_CONFIG": "1"}   # a machine-wide uv.toml (/etc/uv) would be the host leaking in


def main():
    with tempfile.TemporaryDirectory(prefix="griffe-first-build-") as home:
        env, skill = sealed(home), installed(home)
        work = os.path.join(home, "work", "report")   # the user's document lives outside the skill
        shutil.copytree(os.path.join(skill, "examples", "report"), work, ignore=shutil.ignore_patterns("build"))
        steps = [
            ["bash", "-c", 'uv="$(bash scripts/ensure-uv.sh)" && "$uv" run python core/build.py "$0"', os.path.join(work, "document.md")],
        ]
        for cmd in steps:
            r = subprocess.run(cmd, cwd=skill, env=env, capture_output=True, text=True)
            if r.returncode:
                print(f"failed ({r.returncode}): {' '.join(cmd[:3])}"); print((r.stdout + r.stderr).strip()[-4000:]); return 1
        pdfs = sorted(f for f in os.listdir(os.path.join(work, "build")) if f.endswith(".pdf")) if os.path.isdir(os.path.join(work, "build")) else []
        good = [f for f in pdfs if open(os.path.join(work, "build", f), "rb").read(5) == b"%PDF-"]
        if not good:
            print("the build ran but wrote no PDF"); return 1
        print(f"built from the installed skill with uv alone: {', '.join(good)}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
