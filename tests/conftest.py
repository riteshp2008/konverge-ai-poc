"""Shared pytest fixtures."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from konverge_agent.config import Settings
from konverge_agent.data import EntityRepository

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = REPO_ROOT / "data" / "entities.csv"
SKILLS_DIR = REPO_ROOT / "skills"


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests hermetic: ignore the developer's `.env` and any KONVERGE_* variables."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name in [n for n in os.environ if n.upper().startswith("KONVERGE_")]:
        monkeypatch.delenv(name)


@pytest.fixture(scope="session")
def repository() -> EntityRepository:
    return EntityRepository.from_csv(DATA_PATH)
