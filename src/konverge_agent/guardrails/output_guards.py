"""Layer 3: checks on the agent's answer before it leaves the service."""

from __future__ import annotations

import re

from konverge_agent.agent import AgentResult
from konverge_agent.data import EntityRepository
from konverge_agent.guardrails.base import GuardrailVerdict

_ENTITY_ID = re.compile(r"\bE-[A-Z0-9]+(?:-[A-Z0-9]+)+\b")


class ToolEvidenceGuard:
    """An in-scope answer must be backed by at least one successful tool call.

    This stops the model answering hierarchy questions from its own (possibly
    hallucinated) knowledge.
    """

    name = "tool_evidence"

    def check(self, result: AgentResult) -> GuardrailVerdict:
        if not result.in_scope or any(call.ok for call in result.tool_calls):
            return GuardrailVerdict.allow(self.name)
        return GuardrailVerdict.block(
            self.name, "The answer was not grounded in the reference data."
        )


class KnownEntityIdGuard:
    """Every entity id quoted in the answer must exist in the dataset."""

    name = "known_entity_ids"

    def __init__(self, repository: EntityRepository) -> None:
        self._repository = repository

    def check(self, result: AgentResult) -> GuardrailVerdict:
        unknown = sorted(
            {eid for eid in _ENTITY_ID.findall(result.answer) if not self._repository.contains(eid)}
        )
        if unknown:
            return GuardrailVerdict.block(
                self.name, f"The answer referenced unknown entity ids: {', '.join(unknown)}."
            )
        return GuardrailVerdict.allow(self.name)


class InstructionLeakGuard:
    """The answer must not echo the system prompt or skill instructions."""

    name = "instruction_leak"

    _MARKERS = ("## Procedure", "## Acceptance criteria", "Rules that always apply")

    def check(self, result: AgentResult) -> GuardrailVerdict:
        if any(marker.lower() in result.answer.lower() for marker in self._MARKERS):
            return GuardrailVerdict.block(self.name, "The answer exposed internal instructions.")
        return GuardrailVerdict.allow(self.name)
