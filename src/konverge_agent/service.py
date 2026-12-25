"""Application service: the single entry point used by the API (and evals)."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable

from konverge_agent.agent import Agent, AgentResult
from konverge_agent.guardrails import GuardrailPipeline, GuardrailVerdict
from konverge_agent.observability import InteractionRecord, InteractionStore, Outcome

logger = logging.getLogger(__name__)

ERROR_ANSWER = "Sorry, something went wrong while answering. Please try again."


class AgentService:
    """Wraps the agent with guardrails and records every interaction."""

    def __init__(
        self,
        agent: Agent,
        guardrails: GuardrailPipeline,
        store: InteractionStore,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        self._agent = agent
        self._guardrails = guardrails
        self._store = store
        self._clock = clock

    def ask(self, question: str) -> InteractionRecord:
        started = self._clock()
        record = self._answer(question.strip(), request_id=uuid.uuid4().hex)
        record.latency_ms = round((self._clock() - started) * 1000, 1)
        self._store.add(record)
        return record

    def _answer(self, question: str, request_id: str) -> InteractionRecord:
        def make(outcome: Outcome, answer: str, **fields: object) -> InteractionRecord:
            return InteractionRecord.model_validate(
                {
                    "request_id": request_id,
                    "question": question,
                    "answer": answer,
                    "outcome": outcome,
                    **fields,
                }
            )

        if not (verdict := self._guardrails.check_input(question)).allowed:
            return make(Outcome.BLOCKED_INPUT, _blocked(verdict), guardrail=verdict.guard)

        try:
            result = self._agent.run(question)
        except Exception:
            logger.exception("Agent failed for request %s", request_id)
            return make(Outcome.ERROR, ERROR_ANSWER)

        trace = _trace(result)
        if not (verdict := self._guardrails.check_output(result)).allowed:
            return make(Outcome.BLOCKED_OUTPUT, _blocked(verdict), guardrail=verdict.guard, **trace)
        outcome = Outcome.ANSWERED if result.in_scope else Outcome.OUT_OF_SCOPE
        return make(outcome, result.answer, **trace)


def _blocked(verdict: GuardrailVerdict) -> str:
    return f"Request blocked by the '{verdict.guard}' guardrail: {verdict.reason}"


def _trace(result: AgentResult) -> dict[str, object]:
    return {"skill": result.skill, "tools_used": [call.name for call in result.tool_calls]}
