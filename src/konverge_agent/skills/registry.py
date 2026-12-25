"""Holds the set of available skills."""

from __future__ import annotations

from collections.abc import Iterable, Iterator

from konverge_agent.domain import SkillDefinitionError
from konverge_agent.skills.skill import Skill


class SkillRegistry:
    """Name-indexed collection of skills, validated against the tools that exist."""

    def __init__(self, skills: Iterable[Skill], available_tools: Iterable[str]) -> None:
        tools = set(available_tools)
        self._skills: dict[str, Skill] = {}
        for skill in skills:
            if skill.name in self._skills:
                raise SkillDefinitionError(f"Duplicate skill name '{skill.name}'.")
            if unknown := set(skill.tools) - tools:
                raise SkillDefinitionError(
                    f"Skill '{skill.name}' references unknown tools: {sorted(unknown)}"
                )
            self._skills[skill.name] = skill
        if not self._skills:
            raise SkillDefinitionError("At least one skill must be defined.")

    def get(self, name: str) -> Skill | None:
        return self._skills.get(name)

    @property
    def names(self) -> list[str]:
        return list(self._skills)

    def __iter__(self) -> Iterator[Skill]:
        return iter(self._skills.values())

    def __len__(self) -> int:
        return len(self._skills)
