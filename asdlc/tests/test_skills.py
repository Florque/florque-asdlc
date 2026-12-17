"""The role skills are checked mechanically: layout, links, command style, and no skill-pack operations."""

import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
ROLE_SKILLS = sorted(p.parent for p in SKILLS.glob("asdlc-*/SKILL.md"))
FORBIDDEN = re.compile(r"bmad-|_bmad|\b(Winston|Sofia|Amelia|Sally|John|Mary|Bob)\b")


def _frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert m, "missing frontmatter"
    fields = {}
    for line in m.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def test_there_are_role_skills():
    assert len(ROLE_SKILLS) == 7


@pytest.mark.parametrize("skill", ROLE_SKILLS, ids=lambda p: p.name)
def test_frontmatter_matches_directory(skill):
    fields = _frontmatter((skill / "SKILL.md").read_text())
    assert fields["name"] == skill.name
    assert fields["description"]


@pytest.mark.parametrize("skill", ROLE_SKILLS, ids=lambda p: p.name)
def test_references_linked_from_skill_exist(skill):
    text = (skill / "SKILL.md").read_text()
    for ref in re.findall(r"skills/(asdlc-[\w-]+/references/[\w./-]+\.md)", text):
        assert (SKILLS / ref).is_file(), f"{skill.name} links {ref} which does not exist"
    local = re.sub(r"skills/asdlc-[\w-]+/references/[\w./-]+\.md", "", text)  # cross-skill links handled above
    for ref in re.findall(r"(references/[\w./-]+\.md)", local):
        assert (skill / ref).is_file(), f"{skill.name} links {ref} which does not exist"


@pytest.mark.parametrize("skill", ROLE_SKILLS, ids=lambda p: p.name)
def test_commands_go_through_the_asdlc_wrapper(skill):
    for path in skill.rglob("*.md"):
        for line in path.read_text().splitlines():
            stripped = line.strip()
            if stripped.startswith(("asdlc ", "memory-engine ")) or re.search(r"[`$]\s*(asdlc|memory-engine)\s", stripped):
                pytest.fail(f"{path.relative_to(SKILLS)}: use scripts/asdlc, not a bare command: {stripped}")


def test_no_skill_pack_operations_or_personas():
    for path in SKILLS.rglob("*.md"):
        if path.name == "SOURCES.md":
            continue  # attribution names the projects; it must not carry their operations
        match = FORBIDDEN.search(path.read_text())
        assert match is None, f"{path.relative_to(SKILLS)} contains {match.group(0)!r}"


ROLES_ONLY = [p for p in ROLE_SKILLS if p.name not in ("asdlc-workflow", "asdlc-observe")]


@pytest.mark.parametrize("skill", ROLES_ONLY, ids=lambda p: p.name)
def test_role_skill_stays_short(skill):
    assert len((skill / "SKILL.md").read_text().splitlines()) <= 60
