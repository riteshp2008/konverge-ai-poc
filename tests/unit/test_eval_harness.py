"""Offline checks for the eval harness itself (no Bedrock calls)."""

from pydantic import BaseModel

from evals.cases import load_cases
from evals.judge import LangChainJudge
from konverge_agent.skills import load_skills
from tests.conftest import SKILLS_DIR
from tests.fakes import ScriptedChatModel, text


class Verdict(BaseModel):
    score: int
    reason: str


def test_golden_cases_reference_real_skills() -> None:
    skills = {s.name: s for s in load_skills(SKILLS_DIR)}
    cases = load_cases()
    assert len({c.id for c in cases}) == len(cases)
    for case in cases:
        if case.expected_skill is not None:
            assert skills[case.expected_skill].acceptance_criteria
            assert case.expected_output


def test_judge_returns_plain_text() -> None:
    judge = LangChainJudge(ScriptedChatModel(script=[text("hello")]), name="fake")
    assert judge.generate("prompt") == "hello"
    assert judge.get_model_name() == "fake"


def test_judge_parses_json_into_schema() -> None:
    model = ScriptedChatModel(script=[text('Sure:\n```json\n{"score": 8, "reason": "ok"}\n```')])
    result = LangChainJudge(model, name="fake").generate("rate", schema=Verdict)
    assert result == Verdict(score=8, reason="ok")
    assert "JSON schema" in model.calls[0][0].content
