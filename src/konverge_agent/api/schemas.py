"""HTTP request/response contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field

from konverge_agent.observability import InteractionRecord, MetricsSummary, Outcome


class AskRequest(BaseModel):
    # Generous transport limit; the input-length guardrail enforces the business limit.
    question: str = Field(max_length=10_000, examples=["Who is the parent of E-BLK-IVV?"])


class AskResponse(BaseModel):
    request_id: str
    answer: str
    outcome: Outcome
    skill: str | None
    tools_used: list[str]
    guardrail: str | None
    latency_ms: float

    @classmethod
    def from_record(cls, record: InteractionRecord) -> AskResponse:
        return cls.model_validate(record.model_dump())


class SkillInfo(BaseModel):
    name: str
    description: str
    tools: list[str]
    examples: list[str]
    acceptance_criteria: list[str]


class EntityInfo(BaseModel):
    entity_id: str
    legal_name: str
    country: str
    region_hq: str
    entity_type: str
    parent_id: str | None
    client_type: str


class MetricsResponse(BaseModel):
    summary: MetricsSummary
    recent: list[InteractionRecord]


class HealthResponse(BaseModel):
    status: str
    model_id: str
    skills: int
    entities: int
