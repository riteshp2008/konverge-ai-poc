"""Read-only access to the entity dataset."""

from __future__ import annotations

import csv
from collections.abc import Iterable, Iterator
from pathlib import Path

from pydantic import ValidationError

from konverge_agent.domain import DatasetError, Entity, EntityNotFoundError


class EntityRepository:
    """In-memory, id-indexed store of entities. Its only job is storage and lookup by id."""

    def __init__(self, entities: Iterable[Entity]) -> None:
        self._by_id: dict[str, Entity] = {}
        for entity in entities:
            if entity.entity_id in self._by_id:
                raise DatasetError(f"Duplicate entity_id '{entity.entity_id}'.")
            self._by_id[entity.entity_id] = entity
        self._validate_parent_links()

    @classmethod
    def from_csv(cls, path: Path) -> EntityRepository:
        """Load entities from a CSV file whose header matches the ``Entity`` fields."""
        if not path.is_file():
            raise DatasetError(f"Dataset not found: {path}")
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        try:
            return cls(Entity.model_validate(row) for row in rows)
        except ValidationError as exc:
            raise DatasetError(f"Malformed dataset {path}: {exc}") from exc

    def get(self, entity_id: str) -> Entity:
        """Return the entity with ``entity_id`` (case-insensitive) or raise."""
        entity = self._by_id.get(entity_id.strip().upper())
        if entity is None:
            raise EntityNotFoundError(entity_id)
        return entity

    def contains(self, entity_id: str) -> bool:
        return entity_id.strip().upper() in self._by_id

    def all(self) -> list[Entity]:
        return list(self._by_id.values())

    def __iter__(self) -> Iterator[Entity]:
        return iter(self._by_id.values())

    def __len__(self) -> int:
        return len(self._by_id)

    def _validate_parent_links(self) -> None:
        for entity in self._by_id.values():
            for ref in (entity.parent_id, entity.ultimate_parent_id):
                if ref is not None and ref not in self._by_id:
                    raise DatasetError(
                        f"Entity '{entity.entity_id}' references unknown entity '{ref}'."
                    )
