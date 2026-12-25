"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from konverge_agent.data import EntityRepository

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = REPO_ROOT / "data" / "entities.csv"
SKILLS_DIR = REPO_ROOT / "skills"


@pytest.fixture(scope="session")
def repository() -> EntityRepository:
    return EntityRepository.from_csv(DATA_PATH)
