# /// script
# requires-python = ">=3.12"
# dependencies = ["tiktoken>=0.12", "pyyaml>=6"]
# ///
"""Craftsman's always-on budget (its C10, factory C12): the constitution template plus
the nine skill descriptions an agent loads every session, ≤ 2000 tokens on both the
o200k and cl100k tokenizers. Exit 1 when either is over.

Skills are counted as Claude Code lists a plugin's skills, the longest form an agent sees:
`- craftsman:craftsman-plan: <description>`. A Vercel install lists them flat, shorter.
"""

import sys
from pathlib import Path

import tiktoken
import yaml

BUDGET = 2000
PLUGIN = Path(__file__).resolve().parents[2] / "plugins" / "craftsman"
TEMPLATE = PLUGIN / "skills" / "craftsman-init" / "references" / "AGENTS.template.md"


def always_on() -> str:
    descriptions = []
    for skill in sorted((PLUGIN / "skills").glob("*/SKILL.md")):
        front = skill.read_text(encoding="utf-8").split("---\n")[1]
        meta = yaml.safe_load(front)
        descriptions.append(f"- {PLUGIN.name}:{meta['name']}: {meta['description']}")
    return TEMPLATE.read_text(encoding="utf-8") + "\n".join(descriptions)


def main() -> int:
    text = always_on()
    over = False
    for name in ("o200k_base", "cl100k_base"):
        count = len(tiktoken.get_encoding(name).encode(text))
        over |= count > BUDGET
        print(f"{name}: {count} / {BUDGET}")
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
