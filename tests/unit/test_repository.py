from pathlib import Path

import pytest

from konverge_agent.data import EntityRepository
from konverge_agent.domain import DatasetError, Entity, EntityNotFoundError


def _entity(entity_id: str, parent_id: str | None = None) -> Entity:
    return Entity(
        entity_id=entity_id,
        legal_name=f"Name {entity_id}",
        country="X",
        region_hq="Y",
        entity_type="Group",
        parent_id=parent_id,
        client_type="Z",
    )


def test_loads_all_rows_from_csv(repository: EntityRepository) -> None:
    assert len(repository) == 4
    assert repository.get("E-BLK-IVV").legal_name == "iShares Core S&P 500 ETF"


def test_blank_parent_cells_become_none(repository: EntityRepository) -> None:
    root = repository.get("E-BLK-INC")
    assert root.parent_id is None
    assert root.is_root


def test_lookup_is_case_insensitive_and_trims(repository: EntityRepository) -> None:
    assert repository.get("  e-blk-fa ").entity_id == "E-BLK-FA"
    assert repository.contains("e-blk-lux")


def test_unknown_id_raises(repository: EntityRepository) -> None:
    with pytest.raises(EntityNotFoundError):
        repository.get("E-NOPE")


def test_duplicate_ids_rejected() -> None:
    with pytest.raises(DatasetError, match="Duplicate"):
        EntityRepository([_entity("A"), _entity("A")])


def test_dangling_parent_reference_rejected() -> None:
    with pytest.raises(DatasetError, match="unknown entity"):
        EntityRepository([_entity("A", parent_id="MISSING")])


def test_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(DatasetError, match="not found"):
        EntityRepository.from_csv(tmp_path / "absent.csv")


def test_malformed_csv_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.csv"
    bad.write_text("entity_id,legal_name\n,\n", encoding="utf-8")
    with pytest.raises(DatasetError, match="Malformed"):
        EntityRepository.from_csv(bad)
