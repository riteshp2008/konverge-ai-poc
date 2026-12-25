"""Domain models and errors (no I/O, no framework dependencies)."""

from konverge_agent.domain.entity import Entity
from konverge_agent.domain.errors import (
    DatasetError,
    EntityNotFoundError,
    HierarchyCycleError,
    KonvergeError,
    SkillDefinitionError,
)

__all__ = [
    "DatasetError",
    "Entity",
    "EntityNotFoundError",
    "HierarchyCycleError",
    "KonvergeError",
    "SkillDefinitionError",
]
