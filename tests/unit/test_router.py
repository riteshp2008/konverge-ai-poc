import pytest
from langchain_core.messages import AIMessage, SystemMessage

from konverge_agent.agent import LLMSkillRouter
from konverge_agent.skills import SkillRegistry, load_skills
from tests.conftest import SKILLS_DIR
from tests.fakes import ScriptedChatModel, text
from tests.unit.test_skills import ALL_TOOLS


@pytest.fixture
def registry() -> SkillRegistry:
    return SkillRegistry(load_skills(SKILLS_DIR), ALL_TOOLS)


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("closest_parent", "closest_parent"),
        ("  Ultimate_Parent\n", "ultimate_parent"),
        ("Skill: entity_profile.", "entity_profile"),
        ("none", None),
        ("I think weather_report", None),
        ("", None),
    ],
)
def test_parses_model_reply(registry: SkillRegistry, reply: str, expected: str | None) -> None:
    router = LLMSkillRouter(ScriptedChatModel(script=[text(reply)]), registry)
    assert router.route("q").skill == expected


def test_reads_text_blocks_and_ignores_reasoning(registry: SkillRegistry) -> None:
    reply = AIMessage(
        content=[
            {"type": "reasoning_content", "reasoning_content": {"text": "maybe entity_profile"}},
            {"type": "text", "text": "closest_parent"},
        ]
    )
    router = LLMSkillRouter(ScriptedChatModel(script=[reply]), registry)
    assert router.route("q").skill == "closest_parent"


def test_prompt_lists_every_skill_and_examples(registry: SkillRegistry) -> None:
    model = ScriptedChatModel(script=[text("none")])
    LLMSkillRouter(model, registry).route("hello")
    system = model.calls[0][0]
    assert isinstance(system, SystemMessage)
    for skill in registry:
        assert skill.name in system.content
        assert skill.examples[0] in system.content
