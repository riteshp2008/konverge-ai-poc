import itertools

import pytest

from konverge_agent.data import EntityRepository
from konverge_agent.domain import Entity, EntityNotFoundError, HierarchyCycleError
from konverge_agent.hierarchy import EntityNameMatcher, HierarchyResolver


@pytest.fixture
def resolver(repository: EntityRepository) -> HierarchyResolver:
    return HierarchyResolver(repository)


@pytest.fixture
def matcher(repository: EntityRepository) -> EntityNameMatcher:
    return EntityNameMatcher(repository)


@pytest.mark.parametrize(
    ("child", "parent"),
    [
        ("E-BLK-IVV", "BlackRock Fund Advisors"),
        ("E-BLK-FA", "BlackRock, Inc."),
        ("E-BLK-LUX", "BlackRock, Inc."),
    ],
)
def test_closest_parent(resolver: HierarchyResolver, child: str, parent: str) -> None:
    result = resolver.closest_parent(child)
    assert result is not None
    assert result.legal_name == parent


def test_root_has_no_closest_parent(resolver: HierarchyResolver) -> None:
    assert resolver.closest_parent("E-BLK-INC") is None


def test_ownership_chain_walks_to_root(resolver: HierarchyResolver) -> None:
    chain = [e.entity_id for e in resolver.ownership_chain("E-BLK-IVV")]
    assert chain == ["E-BLK-IVV", "E-BLK-FA", "E-BLK-INC"]


def test_ultimate_parent_derived_when_column_blank(resolver: HierarchyResolver) -> None:
    assert resolver.ultimate_parent("E-BLK-IVV").entity_id == "E-BLK-INC"
    assert resolver.ultimate_parent("E-BLK-INC").entity_id == "E-BLK-INC"


def test_children(resolver: HierarchyResolver) -> None:
    ids = {e.entity_id for e in resolver.children("E-BLK-INC")}
    assert ids == {"E-BLK-FA", "E-BLK-LUX"}


def test_cycle_detected() -> None:
    def make(eid: str, parent: str) -> Entity:
        return Entity(
            entity_id=eid,
            legal_name=eid,
            country="",
            region_hq="",
            entity_type="",
            parent_id=parent,
            client_type="",
        )

    repo = EntityRepository([make("A", "B"), make("B", "A")])
    with pytest.raises(HierarchyCycleError):
        HierarchyResolver(repo).ownership_chain("A")


@pytest.mark.parametrize(
    ("query", "expected_id"),
    [
        ("iShares Core S&P 500 ETF", "E-BLK-IVV"),
        ("ishares s&p 500", "E-BLK-IVV"),
        ("BlackRock Luxembourg", "E-BLK-LUX"),
        ("blackrock fund advisors", "E-BLK-FA"),
        ("BlackRock Inc", "E-BLK-INC"),
        ("e-blk-fa", "E-BLK-FA"),
    ],
)
def test_matcher_resolves_names(matcher: EntityNameMatcher, query: str, expected_id: str) -> None:
    assert matcher.best(query).entity_id == expected_id


def test_matcher_rejects_unrelated_query(matcher: EntityNameMatcher) -> None:
    with pytest.raises(EntityNotFoundError):
        matcher.best("Vanguard Group")
    assert matcher.search("   ") == []


def test_matcher_ranks_best_first(matcher: EntityNameMatcher) -> None:
    matches = matcher.search("BlackRock", limit=4)
    assert matches
    assert all(a.score >= b.score for a, b in itertools.pairwise(matches))
