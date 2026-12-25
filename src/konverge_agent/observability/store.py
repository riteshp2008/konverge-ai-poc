"""Keeps recent interaction records and forwards them to optional sinks."""

from __future__ import annotations

import threading
from collections import deque
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

from konverge_agent.observability.records import InteractionRecord


class RecordSink(Protocol):
    def write(self, record: InteractionRecord) -> None: ...


class JsonlSink:
    """Appends one JSON line per record (durable audit log)."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, record: InteractionRecord) -> None:
        line = record.model_dump_json() + "\n"
        with self._lock, self._path.open("a", encoding="utf-8") as handle:
            handle.write(line)


class InteractionStore:
    """Thread-safe bounded buffer of the most recent interactions."""

    def __init__(self, capacity: int = 500, sinks: Iterable[RecordSink] = ()) -> None:
        self._records: deque[InteractionRecord] = deque(maxlen=capacity)
        self._sinks = tuple(sinks)
        self._lock = threading.Lock()

    def add(self, record: InteractionRecord) -> None:
        with self._lock:
            self._records.append(record)
        for sink in self._sinks:
            sink.write(record)

    def recent(self, limit: int | None = None) -> list[InteractionRecord]:
        """Most recent first."""
        with self._lock:
            records = list(reversed(self._records))
        return records if limit is None else records[:limit]
