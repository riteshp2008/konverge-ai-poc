"""Exact, deterministic tools the LLM calls instead of guessing hierarchy facts."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field

from konverge_agent.domain import Entity, EntityNotFoundError
from konverge_agent.hierarchy import EntityNameMatcher, HierarchyResolver


class EntityReference(BaseModel):
    entity: str = Field(
        min_length=1,
        max_length=200,
        description="Entity legal name (full or partial) or entity id, e.g. 'E-BLK-FA'.",
    )


class SearchQuery(BaseModel):
    query: str = Field(min_length=1, max_length=200, description="Free-text entity name.")


def _summary(entity: Entity) -> dict[str, str]:
    return {"entity_id": entity.entity_id, "legal_name": entity.legal_name}


def _to_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)


class EntityToolkit:
    """Builds the LangChain tools; every tool returns a JSON string."""

    def __init__(self, resolver: HierarchyResolver, matcher: EntityNameMatcher) -> None:
        self._resolver = resolver
        self._matcher = matcher

    def tools(self) -> list[BaseTool]:
        return [
            StructuredTool.from_function(
                func=self.search_entities,
                name="search_entities",
                description="Find entities whose legal name resembles the query.",
                args_schema=SearchQuery,
            ),
            StructuredTool.from_function(
                func=self.get_closest_parent,
                name="get_closest_parent",
                description="Return the direct (closest) parent company of an entity.",
                args_schema=EntityReference,
            ),
            StructuredTool.from_function(
                func=self.get_ownership_chain,
                name="get_ownership_chain",
                description="Return the chain from an entity up to its ultimate parent.",
                args_schema=EntityReference,
            ),
            StructuredTool.from_function(
                func=self.get_entity_profile,
                name="get_entity_profile",
                description="Return an entity's attributes, direct parent and subsidiaries.",
                args_schema=EntityReference,
            ),
        ]

    # --- tool implementations -------------------------------------------------------

    def search_entities(self, query: str) -> str:
        matches = self._matcher.search(query, limit=3)
        return _to_json(
            {"query": query, "matches": [_summary(m.entity) | {"score": m.score} for m in matches]}
        )

    def get_closest_parent(self, entity: str) -> str:
        return self._guarded(entity, self._closest_parent_payload)

    def get_ownership_chain(self, entity: str) -> str:
        return self._guarded(entity, self._chain_payload)

    def get_entity_profile(self, entity: str) -> str:
        return self._guarded(entity, self._profile_payload)

    # --- payload builders -----------------------------------------------------------

    def _closest_parent_payload(self, target: Entity) -> dict[str, Any]:
        parent = self._resolver.closest_parent(target.entity_id)
        return {
            "entity": _summary(target),
            "closest_parent": _summary(parent) if parent else None,
            "is_top_of_group": parent is None,
        }

    def _chain_payload(self, target: Entity) -> dict[str, Any]:
        chain = self._resolver.ownership_chain(target.entity_id)
        return {
            "entity": _summary(target),
            "chain": [_summary(e) for e in chain],
            "ultimate_parent": _summary(chain[-1]),
            "is_top_of_group": len(chain) == 1,
        }

    def _profile_payload(self, target: Entity) -> dict[str, Any]:
        parent = self._resolver.closest_parent(target.entity_id)
        return {
            "entity": target.model_dump(exclude={"parent_id", "ultimate_parent_id"}),
            "closest_parent": _summary(parent) if parent else None,
            "subsidiaries": [_summary(c) for c in self._resolver.children(target.entity_id)],
        }

    def _guarded(self, reference: str, build: Callable[[Entity], dict[str, Any]]) -> str:
        """Resolve the reference, build the payload, and turn misses into tool output."""
        try:
            target = self._matcher.best(reference)
        except EntityNotFoundError:
            candidates = [_summary(m.entity) for m in self._matcher.search(reference, limit=3)]
            return _to_json(
                {"error": f"No entity found matching '{reference}'.", "candidates": candidates}
            )
        return _to_json(build(target))
