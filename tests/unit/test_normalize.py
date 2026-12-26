from konverge_agent.data import EntityRepository
from konverge_agent.llm.normalize import normalize_text
from tests.fakes import ScriptedChatModel, text, tool_call
from tests.unit.test_skill_agent import _agent


def test_dash_and_space_lookalikes_become_ascii() -> None:
    assert normalize_text("E\u2011BLK\u2010FA\u00a0and E\u2212X") == "E-BLK-FA and E-X"
    assert normalize_text("plain — prose") == "plain — prose"  # em dash is left alone


def test_agent_answers_are_normalized(repository: EntityRepository) -> None:
    model = ScriptedChatModel(
        script=[
            tool_call("get_closest_parent", entity="E-BLK-IVV"),
            text("Parent: E\u2011BLK\u2011FA"),
        ]
    )
    result = _agent(repository, model, "closest_parent").run("q")
    assert result.answer == "Parent: E-BLK-FA"
