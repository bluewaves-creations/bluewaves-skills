#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""C72's verdict from trigger_eval transcripts: each run's loaded skills, read from
stream-json Skill tool calls; a query passes when its owner (or, with no owner, none of
the house's skills) loads, and no other house skill does, in at least 2 of 3 runs.

    uv run read_boundary.py <queries.json> <transcripts dir> [...more pairs]
"""

import json
import re
import sys
from pathlib import Path

SKILL = re.compile(
    r'"name"\s*:\s*"Skill"\s*,\s*"input"\s*:\s*\{\s*"skill"\s*:\s*"(?:([\w-]+):)?([\w-]+)"'
)
# the three marketplaces' plugins: a skill of anyone else loading is no house ambiguity
HOUSE = {
    "craftsman", "fusion", "griffe-studio", "brands", "image-studio", "video-studio",
    "audio-studio", "web-factory", "research", "skill-workshop", "publishing",
    "house-style", "7flows",
}  # fmt: skip


def loaded(transcript: Path) -> set[str]:
    """House plugin skills by name; a skill with no plugin prefix (a copy in
    ~/.claude/skills or the project) as `bare:<name>`, which never equals an owner:
    a stray copy fails the run instead of passing as the plugin's."""
    text = transcript.read_text(encoding="utf-8", errors="replace")
    return {
        skill if plugin else f"bare:{skill}"
        for plugin, skill in SKILL.findall(text)
        if plugin in HOUSE or not plugin
    }


def main(argv: list[str]) -> int:
    failed = 0
    for queries, runs in zip(argv[::2], argv[1::2], strict=True):
        for q in json.loads(Path(queries).read_text(encoding="utf-8")):
            owner, seen = q["owner"], []
            for t in sorted(Path(runs).glob(f"{q['id']}-run*.txt")):
                skills = loaded(t)
                seen.append(skills == ({owner} if owner else set()))
                print(f"  {q['id']} {t.stem[-4:]}: {sorted(skills) or '-'}")
            ok = len(seen) >= 3 and sum(seen) >= 2
            failed += not ok
            print(
                f"{'PASS' if ok else 'FAIL'} {q['id']} owner={owner} {sum(seen)}/{len(seen)}"
            )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
