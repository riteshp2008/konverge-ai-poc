"""Parses skill Markdown files (YAML front matter + Markdown body) into ``Skill`` objects."""

from __future__ import annotations

import re
from pathlib import Path

import frontmatter
from pydantic import ValidationError

from konverge_agent.domain import SkillDefinitionError
from konverge_agent.skills.skill import Skill

_CRITERIA_HEADING = re.compile(r"^##\s+acceptance criteria\s*$", re.IGNORECASE | re.MULTILINE)
_NEXT_HEADING = re.compile(r"^#{1,2}\s+", re.MULTILINE)
_BULLET = re.compile(r"^\s*[-*]\s+(.+?)\s*$", re.MULTILINE)


def extract_acceptance_criteria(body: str) -> tuple[str, ...]:
    """Return the bullet items under the ``## Acceptance criteria`` heading."""
    heading = _CRITERIA_HEADING.search(body)
    if heading is None:
        return ()
    section = body[heading.end() :]
    if (next_heading := _NEXT_HEADING.search(section)) is not None:
        section = section[: next_heading.start()]
    return tuple(_BULLET.findall(section))


def load_skill(path: Path) -> Skill:
    """Parse one skill file."""
    try:
        post = frontmatter.load(str(path))
    except Exception as exc:  # malformed YAML surfaces as various exception types
        raise SkillDefinitionError(f"Cannot parse {path.name}: {exc}") from exc
    body = post.content.strip()
    try:
        return Skill.model_validate(
            {
                "name": post.metadata.get("name", path.stem),
                "description": post.metadata.get("description", ""),
                "tools": post.metadata.get("tools", ()),
                "examples": post.metadata.get("examples", ()),
                "instructions": body,
                "acceptance_criteria": extract_acceptance_criteria(body),
            }
        )
    except ValidationError as exc:
        raise SkillDefinitionError(f"Invalid skill {path.name}: {exc}") from exc


def load_skills(directory: Path) -> list[Skill]:
    """Parse every ``*.md`` file in ``directory`` (sorted for determinism)."""
    if not directory.is_dir():
        raise SkillDefinitionError(f"Skills directory not found: {directory}")
    return [load_skill(path) for path in sorted(directory.glob("*.md"))]
