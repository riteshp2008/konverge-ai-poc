"""Guardrail contracts shared by every layer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from konverge_agent.agent import AgentResult


@dataclass(frozen=True, slots=True)
class GuardrailVerdict:
    allowed: bool
    guard: str
    reason: str = ""

    @classmethod
    def allow(cls, guard: str) -> GuardrailVerdict:
        return cls(allowed=True, guard=guard)

    @classmethod
    def block(cls, guard: str, reason: str) -> GuardrailVerdict:
        return cls(allowed=False, guard=guard, reason=reason)


class InputGuardrail(Protocol):
    """Inspects the user's question before any LLM call."""

    name: str

    def check(self, question: str) -> GuardrailVerdict: ...


class OutputGuardrail(Protocol):
    """Inspects the agent's answer before it is returned to the user."""

    name: str

    def check(self, result: AgentResult) -> GuardrailVerdict: ...
