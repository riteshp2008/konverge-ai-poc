"""Runs guardrails in order and stops at the first block."""

from __future__ import annotations

from collections.abc import Sequence

from konverge_agent.agent import AgentResult
from konverge_agent.guardrails.base import GuardrailVerdict, InputGuardrail, OutputGuardrail

PASSED = GuardrailVerdict.allow("all")


class GuardrailPipeline:
    """Ordered input and output guardrails. Cheapest checks should come first."""

    def __init__(
        self,
        input_guards: Sequence[InputGuardrail],
        output_guards: Sequence[OutputGuardrail],
    ) -> None:
        self._input_guards = tuple(input_guards)
        self._output_guards = tuple(output_guards)

    def check_input(self, question: str) -> GuardrailVerdict:
        for guard in self._input_guards:
            if not (verdict := guard.check(question)).allowed:
                return verdict
        return PASSED

    def check_output(self, result: AgentResult) -> GuardrailVerdict:
        for guard in self._output_guards:
            if not (verdict := guard.check(result)).allowed:
                return verdict
        return PASSED
