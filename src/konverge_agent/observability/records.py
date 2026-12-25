"""What gets recorded about each request."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Outcome(StrEnum):
    ANSWERED = "answered"
    OUT_OF_SCOPE = "out_of_scope"
    BLOCKED_INPUT = "blocked_input"
    BLOCKED_OUTPUT = "blocked_output"
    ERROR = "error"


class InteractionRecord(BaseModel):
    request_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    question: str
    answer: str
    outcome: Outcome
    skill: str | None = None
    tools_used: list[str] = Field(default_factory=list)
    guardrail: str | None = None
    latency_ms: float = 0.0
