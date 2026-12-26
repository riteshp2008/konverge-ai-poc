"""The agent loop: route to a skill, then let the model call that skill's tools."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import BaseTool

from konverge_agent.agent.prompts import build_skill_prompt
from konverge_agent.agent.router import SkillRouter
from konverge_agent.agent.tool_executor import ToolCallRecord, ToolExecutor
from konverge_agent.llm.messages import message_text
from konverge_agent.llm.normalize import normalize_text
from konverge_agent.skills import Skill, SkillRegistry

OUT_OF_SCOPE_ANSWER = (
    "I can only answer questions about the legal-entity hierarchy, such as an entity's "
    "closest parent, its ultimate parent, or its profile."
)
STEP_LIMIT_ANSWER = "I could not complete this request within the allowed number of steps."


@dataclass(frozen=True, slots=True)
class AgentResult:
    answer: str
    skill: str | None
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    steps: int = 0

    @property
    def in_scope(self) -> bool:
        return self.skill is not None


class Agent(Protocol):
    """Anything that turns a question into an ``AgentResult``."""

    def run(self, question: str) -> AgentResult: ...


class SkillAgent:
    """Coordinates routing and the tool-calling loop. Holds no request state."""

    def __init__(
        self,
        model: BaseChatModel,
        router: SkillRouter,
        registry: SkillRegistry,
        tools: Sequence[BaseTool],
        max_steps: int = 5,
    ) -> None:
        self._model = model
        self._router = router
        self._registry = registry
        self._tools = {tool.name: tool for tool in tools}
        self._max_steps = max_steps

    def run(self, question: str) -> AgentResult:
        decision = self._router.route(question)
        skill = self._registry.get(decision.skill) if decision.skill else None
        if skill is None:
            return AgentResult(answer=OUT_OF_SCOPE_ANSWER, skill=None)
        return self._run_skill(skill, question)

    def _run_skill(self, skill: Skill, question: str) -> AgentResult:
        skill_tools = [self._tools[name] for name in skill.tools]
        model = self._model.bind_tools(skill_tools) if skill_tools else self._model
        executor = ToolExecutor(skill_tools)
        messages: list[BaseMessage] = [
            SystemMessage(build_skill_prompt(skill)),
            HumanMessage(question),
        ]
        records: list[ToolCallRecord] = []

        for step in range(1, self._max_steps + 1):
            reply = model.invoke(messages)
            if not isinstance(reply, AIMessage) or not reply.tool_calls:
                answer = normalize_text(message_text(reply))
                return AgentResult(answer, skill.name, records, step)
            messages.append(reply)
            for call in reply.tool_calls:
                tool_message, record = executor.execute(call)
                messages.append(tool_message)
                records.append(record)

        return AgentResult(STEP_LIMIT_ANSWER, skill.name, records, self._max_steps)
