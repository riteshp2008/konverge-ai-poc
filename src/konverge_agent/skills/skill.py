"""The skill value object."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Skill(BaseModel):
    """A capability defined in Markdown: when to use it, how to answer, how it is judged."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    description: str = Field(min_length=1)
    tools: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    instructions: str = Field(min_length=1)
    acceptance_criteria: tuple[str, ...] = ()
