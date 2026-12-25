import json
from pathlib import Path

from konverge_agent.observability import (
    InteractionRecord,
    InteractionStore,
    JsonlSink,
    Outcome,
    summarize,
)


def _record(i: int, outcome: Outcome = Outcome.ANSWERED, **kw) -> InteractionRecord:
    return InteractionRecord(
        request_id=f"r{i}", question="q", answer="a", outcome=outcome, latency_ms=float(i), **kw
    )


def test_store_is_bounded_and_most_recent_first() -> None:
    store = InteractionStore(capacity=3)
    for i in range(5):
        store.add(_record(i))
    assert [r.request_id for r in store.recent()] == ["r4", "r3", "r2"]
    assert [r.request_id for r in store.recent(limit=1)] == ["r4"]


def test_jsonl_sink_appends(tmp_path: Path) -> None:
    path = tmp_path / "logs" / "out.jsonl"
    store = InteractionStore(sinks=[JsonlSink(path)])
    store.add(_record(1))
    store.add(_record(2))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["request_id"] for line in lines] == ["r1", "r2"]


def test_summarize() -> None:
    records = [
        _record(10, skill="closest_parent", tools_used=["get_closest_parent"]),
        _record(20, skill="closest_parent", tools_used=["search_entities", "get_closest_parent"]),
        _record(30, Outcome.BLOCKED_INPUT, guardrail="prompt_injection"),
        _record(40, Outcome.OUT_OF_SCOPE),
    ]
    summary = summarize(records)
    assert summary.total_requests == 4
    assert summary.outcomes == {"answered": 2, "blocked_input": 1, "out_of_scope": 1}
    assert summary.skills == {"closest_parent": 2}
    assert summary.tools == {"get_closest_parent": 2, "search_entities": 1}
    assert summary.guardrails_triggered == {"prompt_injection": 1}
    assert summary.avg_latency_ms == 25.0
    assert 30.0 < summary.p95_latency_ms <= 40.0


def test_summarize_empty_and_single() -> None:
    assert summarize([]).avg_latency_ms == 0.0
    assert summarize([_record(7)]).p95_latency_ms == 7.0
