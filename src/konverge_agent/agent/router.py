"""Chooses which skill should answer a question."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Protocol

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from konverge_agent.llm.messages import message_text
from konverge_agent.skills import SkillRegistry

NO_SKILL = "none"


@dataclass(frozen=True, slots=True)
class RouteDecision:
    skill: str | None
    raw: str = ""

    @property
    def matched(self) -> bool:
        return self.skill is not None


class SkillRouter(Protocol):
    def route(self, question: str) -> RouteDecision: ...


class LLMSkillRouter:
    """Asks the LLM to pick a skill name from the registry's catalogue.

    The model replies with a bare skill name, which keeps routing independent of
    provider-specific structured-output support. Anything that is not a known
    skill name is treated as "no skill" (out of scope).
    """

    def __init__(self, model: BaseChatModel, registry: SkillRegistry) -> None:
        self._model = model
        self._registry = registry
        self._system_prompt = self._build_system_prompt()

    def route(self, question: str) -> RouteDecision:
        reply = self._model.invoke([SystemMessage(self._system_prompt), HumanMessage(question)])
        raw = message_text(reply)
        return RouteDecision(skill=self._parse(raw), raw=raw)

    def _parse(self, raw: str) -> str | None:
        tokens: list[str] = re.findall(r"[a-z_]+", raw.lower())
        for token in tokens:
            if token == NO_SKILL:
                return None
            if self._registry.get(token) is not None:
                return token
        return None

    def _build_system_prompt(self) -> str:
        catalogue = "\n".join(
            f"- {skill.name}: {skill.description}\n"
            + "\n".join(f"    e.g. {example}" for example in skill.examples)
            for skill in self._registry
        )
        return (
            "You route questions about a corporate legal-entity hierarchy to exactly one skill.\n"
            f"Available skills:\n{catalogue}\n\n"
            f"Reply with ONLY the skill name. If no skill fits, reply with: {NO_SKILL}"
        )
