"""The legal-entity domain model."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Entity(BaseModel):
    """A single legal entity in a corporate hierarchy (one row of the dataset)."""

    model_config = ConfigDict(frozen=True)

    entity_id: str = Field(min_length=1)
    legal_name: str = Field(min_length=1)
    country: str
    region_hq: str
    entity_type: str
    parent_id: str | None = None
    ultimate_parent_id: str | None = None
    client_type: str

    @field_validator("parent_id", "ultimate_parent_id", mode="before")
    @classmethod
    def _blank_to_none(cls, value: object) -> object:
        """Treat empty / whitespace cells as "no parent"."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def is_root(self) -> bool:
        """True when the entity has no parent (top of its group)."""
        return self.parent_id is None
