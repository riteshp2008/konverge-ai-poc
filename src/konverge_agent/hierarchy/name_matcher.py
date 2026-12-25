"""Resolves free-text entity references (names, partial names, ids) to entities."""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from konverge_agent.data import EntityRepository
from konverge_agent.domain import Entity, EntityNotFoundError

_TOKEN = re.compile(r"[a-z0-9&]+")
# Legal-form suffixes and filler words carry no identifying signal.
_STOPWORDS = frozenset({"inc", "sa", "s", "a", "ltd", "llc", "plc", "the", "of", "co", "corp"})


@dataclass(frozen=True, slots=True)
class EntityMatch:
    entity: Entity
    score: float


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN.findall(text.lower()) if t not in _STOPWORDS}


class EntityNameMatcher:
    """Ranks entities by similarity to a query; exact ids always win."""

    def __init__(self, repository: EntityRepository, min_score: float = 0.45) -> None:
        self._repository = repository
        self._min_score = min_score

    def search(self, query: str, limit: int = 3) -> list[EntityMatch]:
        """Return up to ``limit`` matches scoring at least ``min_score``, best first."""
        query = query.strip()
        if not query:
            return []
        if self._repository.contains(query):
            return [EntityMatch(self._repository.get(query), 1.0)]
        scored = (EntityMatch(e, self._score(query, e.legal_name)) for e in self._repository)
        ranked = sorted(
            (m for m in scored if m.score >= self._min_score),
            key=lambda m: m.score,
            reverse=True,
        )
        return ranked[:limit]

    def best(self, query: str) -> Entity:
        """Return the single best match or raise ``EntityNotFoundError``."""
        matches = self.search(query, limit=1)
        if not matches:
            raise EntityNotFoundError(query)
        return matches[0].entity

    @staticmethod
    def _score(query: str, name: str) -> float:
        """Blend of token overlap (robust to word order) and character similarity."""
        query_tokens, name_tokens = _tokens(query), _tokens(name)
        if not query_tokens or not name_tokens:
            return 0.0
        overlap = len(query_tokens & name_tokens) / len(query_tokens | name_tokens)
        coverage = len(query_tokens & name_tokens) / len(query_tokens)
        chars = SequenceMatcher(None, query.lower(), name.lower()).ratio()
        return round(0.4 * coverage + 0.3 * overlap + 0.3 * chars, 4)
