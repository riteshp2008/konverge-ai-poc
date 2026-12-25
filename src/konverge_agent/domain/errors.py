"""Domain-level exceptions."""


class KonvergeError(Exception):
    """Base class for all application errors."""


class EntityNotFoundError(KonvergeError):
    """Raised when no entity matches an id or name."""

    def __init__(self, reference: str) -> None:
        super().__init__(f"No entity found matching '{reference}'.")
        self.reference = reference


class HierarchyCycleError(KonvergeError):
    """Raised when parent links form a cycle (corrupt data)."""

    def __init__(self, entity_id: str) -> None:
        super().__init__(f"Cycle detected in the ownership chain of '{entity_id}'.")
        self.entity_id = entity_id


class DatasetError(KonvergeError):
    """Raised when the entity dataset is missing or malformed."""


class SkillDefinitionError(KonvergeError):
    """Raised when a skill Markdown file is invalid."""
