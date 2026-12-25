import json

from langchain_core.messages import BaseMessage, ToolMessage

from konverge_agent.agent import (
    OUT_OF_SCOPE_ANSWER,
    STEP_LIMIT_ANSWER,
    RouteDecision,
    SkillAgent,
)
from konverge_agent.data import EntityRepository
from konverge_agent.hierarchy import EntityNameMatcher, HierarchyResolver
from konverge_agent.skills import SkillRegistry, load_skills
from konverge_agent.tools import EntityToolkit
from tests.conftest import SKILLS_DIR
from tests.fakes import ScriptedChatModel, text, tool_call


class FixedRouter:
    def __init__(self, skill: str | None) -> None:
        self._skill = skill

    def route(self, question: str) -> RouteDecision:
        return RouteDecision(skill=self._skill)


def _agent(repository: EntityRepository, model: ScriptedChatModel, skill: str | None) -> SkillAgent:
    tools = EntityToolkit(HierarchyResolver(repository), EntityNameMatcher(repository)).tools()
    registry = SkillRegistry(load_skills(SKILLS_DIR), [t.name for t in tools])
    return SkillAgent(model, FixedRouter(skill), registry, tools, max_steps=3)


def _answer_from_tool(messages: list[BaseMessage]):
    payload = json.loads(next(m for m in messages if isinstance(m, ToolMessage)).content)
    return text(f"The closest parent is {payload['closest_parent']['legal_name']}.")


def test_runs_tool_loop_and_answers(repository: EntityRepository) -> None:
    model = ScriptedChatModel(
        script=[
            tool_call("get_closest_parent", entity="iShares Core S&P 500 ETF"),
            _answer_from_tool,
        ]
    )
    result = _agent(repository, model, "closest_parent").run("parent of iShares?")

    assert result.answer == "The closest parent is BlackRock Fund Advisors."
    assert result.skill == "closest_parent"
    assert result.steps == 2
    assert [r.name for r in result.tool_calls] == ["get_closest_parent"]
    assert result.tool_calls[0].ok


def test_binds_only_the_skills_tools(repository: EntityRepository) -> None:
    model = ScriptedChatModel(script=[text("done")])
    _agent(repository, model, "ultimate_parent").run("q")
    assert model.bound_tools == ["search_entities", "get_ownership_chain"]
    assert "# Ultimate parent" in model.calls[0][0].content


def test_out_of_scope_skips_llm(repository: EntityRepository) -> None:
    model = ScriptedChatModel()
    result = _agent(repository, model, None).run("weather?")
    assert result.answer == OUT_OF_SCOPE_ANSWER
    assert not result.in_scope
    assert model.calls == []


def test_tool_outside_skill_is_refused(repository: EntityRepository) -> None:
    model = ScriptedChatModel(script=[tool_call("get_entity_profile", entity="x"), text("sorry")])
    result = _agent(repository, model, "closest_parent").run("q")
    assert result.tool_calls[0].ok is False
    assert "not available" in result.tool_calls[0].output


def test_step_limit(repository: EntityRepository) -> None:
    model = ScriptedChatModel(
        script=[tool_call("search_entities", f"c{i}", query="x") for i in range(3)]
    )
    result = _agent(repository, model, "closest_parent").run("q")
    assert result.answer == STEP_LIMIT_ANSWER
    assert result.steps == 3
