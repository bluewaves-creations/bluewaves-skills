"""Factory C17, C29: the CLI ships from the plugin's tag, and copies no skills.

The plugin's plugin.json is the one version; the CLI reads it at build time. Skills
install through the Claude Code marketplace or the Vercel CLI, never through `fusion`.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from fusion import __version__
from fusion.cli import main

REPO = Path(__file__).resolve().parents[3]
PLUGIN_JSON = REPO / "plugins" / "fusion" / ".claude-plugin" / "plugin.json"


def test_the_cli_version_is_the_plugins() -> None:
    assert __version__ == json.loads(PLUGIN_JSON.read_text())["version"]


@pytest.mark.parametrize("command", ["setup", "update"])
def test_no_command_copies_skills(
    command: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as stop:
        main([command])
    assert stop.value.code == 2
    assert "invalid choice" in capsys.readouterr().err


def test_the_wheel_carries_no_skills(tmp_path: Path) -> None:
    subprocess.run(
        [
            "uv",
            "build",
            "--wheel",
            "--out-dir",
            str(tmp_path),
            str(REPO / "cli" / "fusion"),
        ],
        check=True,
        capture_output=True,
    )
    [wheel] = tmp_path.glob("*.whl")
    names = subprocess.run(
        [sys.executable, "-m", "zipfile", "-l", str(wheel)],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    assert "_skills" not in names and "SKILL.md" not in names
