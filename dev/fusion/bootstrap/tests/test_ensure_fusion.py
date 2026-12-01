"""Factory C17, C29: a fusion skill installs the CLI from the plugin's own release tag.

Every run is sealed off: a temporary HOME, uv tool and cache folders, a PATH holding only uv
and the system tools, and a git config that points the public repo's URL at a local bare
repo tagged like a release. Nothing reaches GitHub, and no real install is touched.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[4]
PLUGIN = REPO / "plugins" / "fusion"
SCRIPTS = PLUGIN / "skills" / "fusion-librarian" / "scripts"
ENSURE = SCRIPTS / "ensure-fusion.sh"
PUBLIC = "https://github.com/bluewaves-creations/bluewaves-skills"
VERSION = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["version"]
GIT = {
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}


def git(*args: str, cwd: Path, env: dict[str, str]) -> None:
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A bare repo holding the CLI and the plugin manifest at tag fusion-v<VERSION>."""
    root = tmp_path_factory.mktemp("release")
    work = root / "work"
    shutil.copytree(
        REPO / "cli" / "fusion",
        work / "cli" / "fusion",
        ignore=shutil.ignore_patterns(
            ".venv", "__pycache__", "*.egg-info", "build", "dist"
        ),
    )
    shutil.copytree(
        PLUGIN / ".claude-plugin", work / "plugins" / "fusion" / ".claude-plugin"
    )
    env = {**os.environ, **GIT, "GIT_CONFIG_GLOBAL": os.devnull}
    git("init", "-q", "-b", "main", cwd=work, env=env)
    git("add", "-A", cwd=work, env=env)
    git("commit", "-qm", "release", cwd=work, env=env)
    git("tag", f"fusion-v{VERSION}", cwd=work, env=env)
    git("clone", "-q", "--bare", str(work), str(root / "skills.git"), cwd=root, env=env)
    return root / "skills.git"


def sandbox(tmp: Path, target: Path) -> dict[str, str]:
    """HOME, uv and git all inside tmp; the public URL rewritten to `target`."""
    tools = tmp / "path"
    tools.mkdir()
    uv = shutil.which("uv")
    assert uv, "uv must be on PATH to run these tests"
    (tools / "uv").symlink_to(uv)
    gitconfig = tmp / "gitconfig"
    gitconfig.write_text(f'[url "file://{target}"]\n\tinsteadOf = {PUBLIC}\n')
    return {
        "HOME": str(tmp / "home"),
        "PATH": f"{tools}:/usr/bin:/bin",
        "UV_TOOL_DIR": str(tmp / "uv-tools"),
        "UV_TOOL_BIN_DIR": str(tmp / "bin"),
        "UV_CACHE_DIR": str(tmp / "uv-cache"),
        "UV_PYTHON_INSTALL_DIR": str(tmp / "uv-python"),
        "UV_NO_GITHUB_FAST_PATH": "1",  # resolve tags through git, so the rewrite applies
        "GIT_CONFIG_GLOBAL": str(gitconfig),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
    }


def ensure(env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(ENSURE)],
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )


def test_the_bootstrap_pins_the_plugins_version() -> None:
    assert f'VERSION="{VERSION}"' in ENSURE.read_text()


def test_every_fusion_skill_carries_both_bootstraps() -> None:
    for skill in sorted((PLUGIN / "skills").iterdir()):
        for name in ("ensure-uv.sh", "ensure-fusion.sh"):
            copy = skill / "scripts" / name
            assert copy.read_bytes() == (SCRIPTS / name).read_bytes(), f"{copy} drifted"


def test_the_card_calls_fusion_by_the_path_the_bootstrap_prints() -> None:
    # uv's bin folder is often off PATH on a fresh machine (the install above
    # proves the printed path runs there): the card must use that path
    for card in sorted((PLUGIN / "skills").glob("*/references/fusion-conventions.md")):
        text = card.read_text()
        assert 'fusion="$(bash scripts/ensure-fusion.sh)"' in text, card
        assert '`"$fusion"`' in text, card


def test_with_only_uv_it_installs_the_plugins_version(
    tmp_path: Path, release: Path
) -> None:
    env = sandbox(tmp_path, release)
    first = ensure(env)
    assert first.returncode == 0, first.stderr
    fusion = first.stdout.strip()
    assert fusion == str(tmp_path / "bin" / "fusion")
    assert (
        subprocess.run(
            [fusion, "--version"], capture_output=True, text=True, check=False
        ).stdout.strip()
        == f"fusion {VERSION}"
    )
    for gone in ("setup", "update"):
        assert (
            subprocess.run([fusion, gone], capture_output=True, check=False).returncode
            == 2
        )

    again = ensure(env)
    assert again.returncode == 0 and again.stdout.strip() == fusion
    assert "Installing" not in again.stderr


def test_an_older_fusion_is_upgraded(tmp_path: Path, release: Path) -> None:
    env = sandbox(tmp_path, release)
    old = tmp_path / "path" / "fusion"
    old.write_text("#!/bin/sh\necho 'fusion 1.4.0'\n")
    old.chmod(0o755)
    run = ensure(env)
    assert run.returncode == 0, run.stderr
    assert "fusion 1.4.0 is older" in run.stderr
    assert run.stdout.strip() == str(tmp_path / "bin" / "fusion")


def test_a_newer_fusion_is_kept(tmp_path: Path, release: Path) -> None:
    env = sandbox(tmp_path, release)
    newer = tmp_path / "path" / "fusion"
    newer.write_text("#!/bin/sh\necho 'fusion 99.0.0'\n")
    newer.chmod(0o755)
    run = ensure(env)
    assert run.returncode == 0 and run.stdout.strip() == str(newer)


def test_offline_exits_3_with_the_command(tmp_path: Path) -> None:
    run = ensure(sandbox(tmp_path, tmp_path / "unreachable.git"))
    assert run.returncode == 3
    assert (
        f'tool install --force "git+{PUBLIC}@fusion-v{VERSION}#subdirectory=cli/fusion"'
        in run.stderr
    )


def test_a_missing_release_tag_is_named(tmp_path: Path, release: Path) -> None:
    untagged = tmp_path / "untagged.git"
    env = {**os.environ, **GIT, "GIT_CONFIG_GLOBAL": os.devnull}
    git("clone", "-q", "--bare", str(release), str(untagged), cwd=tmp_path, env=env)
    git("tag", "-d", f"fusion-v{VERSION}", cwd=untagged, env=env)
    run = ensure(sandbox(tmp_path, untagged))
    assert run.returncode == 1
    assert f"Release tag fusion-v{VERSION} is not on {PUBLIC}" in run.stderr


def test_the_docs_pin_the_current_release() -> None:
    docs = [
        REPO / "cli" / "fusion" / "README.md",
        REPO / "dev" / "fusion" / "docs" / "GETTING-STARTED.md",
    ]
    for doc in docs:
        pins = set(re.findall(r"@fusion-v([0-9][^#\s\"]*)#", doc.read_text()))
        assert pins == {VERSION}, (
            f"{doc.relative_to(REPO)} pins {pins}, the plugin is {VERSION}"
        )
