"""Walks parent links to answer ownership questions exactly."""

from __future__ import annotations

from konverge_agent.data import EntityRepository
from konverge_agent.domain import Entity, HierarchyCycleError


class HierarchyResolver:
    """Answers "who owns whom" questions over an ``EntityRepository``."""

    def __init__(self, repository: EntityRepository) -> None:
        self._repository = repository

    def closest_parent(self, entity_id: str) -> Entity | None:
        """The direct parent of the entity, or ``None`` if it is a root."""
        entity = self._repository.get(entity_id)
        if entity.parent_id is None:
            return None
        return self._repository.get(entity.parent_id)

    def ownership_chain(self, entity_id: str) -> list[Entity]:
        """The entity followed by each ancestor up to the root (inclusive)."""
        chain = [self._repository.get(entity_id)]
        seen = {chain[0].entity_id}
        while (parent_id := chain[-1].parent_id) is not None:
            if parent_id in seen:
                raise HierarchyCycleError(entity_id)
            seen.add(parent_id)
            chain.append(self._repository.get(parent_id))
        return chain

    def ultimate_parent(self, entity_id: str) -> Entity:
        """The top-most ancestor.

        Uses the dataset's ``ultimate_parent_id`` when populated, otherwise derives it
        by walking the chain (the column is blank in the provided data).
        """
        entity = self._repository.get(entity_id)
        if entity.ultimate_parent_id is not None:
            return self._repository.get(entity.ultimate_parent_id)
        return self.ownership_chain(entity_id)[-1]

    def children(self, entity_id: str) -> list[Entity]:
        """Entities whose direct parent is ``entity_id``."""
        parent = self._repository.get(entity_id)
        return [e for e in self._repository if e.parent_id == parent.entity_id]
