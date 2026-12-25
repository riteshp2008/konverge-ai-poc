"""Aggregates interaction records into dashboard metrics."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from statistics import fmean, quantiles

from pydantic import BaseModel

from konverge_agent.observability.records import InteractionRecord, Outcome


class MetricsSummary(BaseModel):
    total_requests: int
    outcomes: dict[str, int]
    skills: dict[str, int]
    tools: dict[str, int]
    guardrails_triggered: dict[str, int]
    avg_latency_ms: float
    p95_latency_ms: float


_BLOCKED = {Outcome.BLOCKED_INPUT, Outcome.BLOCKED_OUTPUT}


def summarize(records: Sequence[InteractionRecord]) -> MetricsSummary:
    latencies = [r.latency_ms for r in records]
    return MetricsSummary(
        total_requests=len(records),
        outcomes=dict(Counter(r.outcome.value for r in records)),
        skills=dict(Counter(r.skill for r in records if r.skill)),
        tools=dict(Counter(tool for r in records for tool in r.tools_used)),
        guardrails_triggered=dict(
            Counter(r.guardrail for r in records if r.outcome in _BLOCKED and r.guardrail)
        ),
        avg_latency_ms=round(fmean(latencies), 1) if latencies else 0.0,
        p95_latency_ms=_p95(latencies),
    )


def _p95(values: list[float]) -> float:
    if len(values) < 2:
        return round(values[0], 1) if values else 0.0
    return round(quantiles(values, n=20, method="inclusive")[-1], 1)
