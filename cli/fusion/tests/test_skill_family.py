"""The skill-family structure gate — duplication + agentskills.io compliance.

Dynamic discovery: validates every plugins/fusion/skills/<name>/ that exists, so
the gate holds for every skill without edits; the four bucket skills carry the card.
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SKILLS_DIR = REPO_ROOT / "plugins" / "fusion" / "skills"
FRONTMATTER_WHITELIST = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def skill_dirs():
    return sorted(
        p for p in SKILLS_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
    )


def parse_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path}: no frontmatter block"
    end = text.index("\n---", 4)
    import yaml

    fm = yaml.safe_load(text[4:end])
    assert isinstance(fm, dict), f"{path}: frontmatter is not a mapping"
    return fm


def test_at_least_one_skill_exists():
    assert skill_dirs(), "plugins/fusion/skills/ holds no skill directories"


@pytest.mark.parametrize("skill", skill_dirs(), ids=lambda p: p.name)
def test_frontmatter_compliance(skill):
    fm = parse_frontmatter(skill / "SKILL.md")
    unknown = set(fm) - FRONTMATTER_WHITELIST
    assert not unknown, f"non-standard frontmatter fields: {unknown}"
    assert fm["name"] == skill.name, "name must equal directory name"
    assert NAME_RE.match(fm["name"]), "name must be lowercase-hyphenated"
    assert len(fm["name"]) <= 64
    assert fm["description"].strip(), "description required"
    assert len(fm["description"]) <= 1024
    if "compatibility" in fm:
        assert len(fm["compatibility"]) <= 500


@pytest.mark.parametrize("skill", skill_dirs(), ids=lambda p: p.name)
def test_body_size(skill):
    lines = (skill / "SKILL.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 500, f"SKILL.md is {len(lines)} lines (limit 500)"


CARD = "references/fusion-conventions.md"


@pytest.mark.parametrize("skill", skill_dirs(), ids=lambda p: p.name)
def test_carries_conventions_card_exactly_when_it_reads_it(skill):
    # A bucket skill reads the card; fusion-converter works outside buckets and
    # carries none, so no skill ships a card it never opens.
    reads = CARD in (skill / "SKILL.md").read_text(encoding="utf-8")
    carries = (skill / CARD).is_file()
    assert carries == reads, (
        f"{skill.name}: reads the card: {reads}, carries it: {carries}"
    )


def test_the_four_bucket_skills_read_the_card():
    readers = [
        s.name
        for s in skill_dirs()
        if CARD in (s / "SKILL.md").read_text(encoding="utf-8")
    ]
    assert readers == [
        "fusion-analyst",
        "fusion-intake",
        "fusion-librarian",
        "fusion-planner",
    ]


def test_conventions_cards_byte_identical():
    # Discovered independently of SKILL.md so the gate holds from Task 1,
    # when the canonical card exists before any SKILL.md does.
    cards = sorted(SKILLS_DIR.glob("*/references/fusion-conventions.md"))
    assert cards, "no conventions cards found"
    reference = cards[0].read_bytes()
    for card in cards[1:]:
        assert card.read_bytes() == reference, (
            f"{card} differs from {cards[0]} — the convention travels "
            "byte-identical or not at all"
        )


@pytest.mark.parametrize("skill", skill_dirs(), ids=lambda p: p.name)
def test_no_personal_paths(skill):
    for path in sorted(skill.rglob("*")):
        if path.is_file() and path.suffix in (".md", ".py"):
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "/Users/" not in text and "bertrand" not in text.lower(), (
                f"{path}: personal path or name leaked"
            )
