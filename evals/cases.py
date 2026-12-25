"""Loads the golden evaluation cases."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from konverge_agent.observability import Outcome

GOLDEN_PATH = Path(__file__).with_name("golden_cases.yaml")


class EvalCase(BaseModel):
    id: str
    question: str
    expected_skill: str | None
    expected_outcome: Outcome
    must_include: list[str] = Field(default_factory=list)
    expected_output: str | None = None


def load_cases(path: Path = GOLDEN_PATH) -> list[EvalCase]:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [EvalCase.model_validate(item) for item in raw]
