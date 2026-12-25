from pathlib import Path

import pytest

from konverge_agent.domain import SkillDefinitionError
from konverge_agent.skills import (
    Skill,
    SkillRegistry,
    extract_acceptance_criteria,
    load_skill,
    load_skills,
)
from tests.conftest import SKILLS_DIR

ALL_TOOLS = {"search_entities", "get_closest_parent", "get_ownership_chain", "get_entity_profile"}


def _skill(name: str, tools: tuple[str, ...] = ()) -> Skill:
    return Skill(name=name, description="d", instructions="i", tools=tools)


def test_loads_every_skill_file() -> None:
    names = {s.name for s in load_skills(SKILLS_DIR)}
    assert names == {"closest_parent", "ultimate_parent", "entity_profile"}


def test_skill_fields_parsed() -> None:
    skill = load_skill(SKILLS_DIR / "closest_parent.md")
    assert "direct" in skill.description
    assert skill.tools == ("search_entities", "get_closest_parent")
    assert len(skill.examples) == 3
    assert skill.instructions.startswith("# Closest parent")
    assert any("grandparent" in c for c in skill.acceptance_criteria)


def test_acceptance_criteria_stop_at_next_heading() -> None:
    body = "# T\n## Acceptance criteria\n- one\n* two\n## Other\n- not me\n"
    assert extract_acceptance_criteria(body) == ("one", "two")
    assert extract_acceptance_criteria("# no criteria") == ()


def test_invalid_skill_name_rejected(tmp_path: Path) -> None:
    path = tmp_path / "Bad Name.md"
    path.write_text("---\ndescription: x\n---\nbody", encoding="utf-8")
    with pytest.raises(SkillDefinitionError, match="Invalid skill"):
        load_skill(path)


def test_missing_directory_rejected(tmp_path: Path) -> None:
    with pytest.raises(SkillDefinitionError):
        load_skills(tmp_path / "nope")


def test_registry_validates_tools() -> None:
    with pytest.raises(SkillDefinitionError, match="unknown tools"):
        SkillRegistry([_skill("a", ("ghost_tool",))], ALL_TOOLS)


def test_registry_rejects_duplicates_and_empty() -> None:
    with pytest.raises(SkillDefinitionError, match="Duplicate"):
        SkillRegistry([_skill("a"), _skill("a")], ALL_TOOLS)
    with pytest.raises(SkillDefinitionError, match="At least one"):
        SkillRegistry([], ALL_TOOLS)


def test_registry_lookup() -> None:
    registry = SkillRegistry(load_skills(SKILLS_DIR), ALL_TOOLS)
    assert len(registry) == 3
    assert registry.get("closest_parent") is not None
    assert registry.get("missing") is None
