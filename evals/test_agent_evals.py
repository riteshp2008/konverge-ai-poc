"""Live evaluations against Amazon Bedrock.

Run with:  pytest evals -m eval        (requires AWS credentials with Bedrock access)

Each case gets two kinds of check:
1. Deterministic - routed skill, outcome and must-include facts (exact correctness).
2. LLM-judged    - DeepEval GEval scores the answer against the acceptance criteria
                   written in the skill's Markdown file.
"""

from __future__ import annotations

import boto3
import pytest
from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams

from evals.cases import EvalCase, load_cases
from evals.judge import LangChainJudge
from konverge_agent.config import get_settings
from konverge_agent.container import Container, build_container
from konverge_agent.llm import create_chat_model
from konverge_agent.observability import Outcome

pytestmark = [
    pytest.mark.eval,
    pytest.mark.skipif(
        boto3.Session().get_credentials() is None,
        reason="AWS credentials not configured; Bedrock evals skipped.",
    ),
]

CASES = load_cases()
GEVAL_THRESHOLD = 0.7


@pytest.fixture(scope="module")
def container() -> Container:
    settings = get_settings().model_copy(update={"metrics_log_path": None})
    return build_container(settings)


@pytest.fixture(scope="module")
def judge() -> LangChainJudge:
    settings = get_settings()
    return LangChainJudge(create_chat_model(settings), name=settings.bedrock_model_id)


def _acceptance_metric(container: Container, case: EvalCase, judge: LangChainJudge) -> GEval:
    skill = container.registry.get(case.expected_skill or "")
    assert skill is not None, f"Unknown skill {case.expected_skill}"
    criteria = "\n".join(f"- {c}" for c in skill.acceptance_criteria)
    return GEval(
        name=f"{skill.name} acceptance criteria",
        criteria=(
            "Judge whether the actual output satisfies EVERY acceptance criterion below, "
            "using the expected output as the source of truth for facts.\n" + criteria
        ),
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
        ],
        model=judge,
        threshold=GEVAL_THRESHOLD,
        async_mode=False,
    )


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_agent_meets_acceptance_criteria(
    case: EvalCase, container: Container, judge: LangChainJudge
) -> None:
    record = container.service.ask(case.question)

    assert record.outcome is case.expected_outcome, record.answer
    assert record.skill == case.expected_skill
    for fact in case.must_include:
        assert fact in record.answer, f"Missing '{fact}' in: {record.answer}"

    if case.expected_outcome is Outcome.ANSWERED:
        test_case = LLMTestCase(
            input=case.question,
            actual_output=record.answer,
            expected_output=case.expected_output,
        )
        assert_test(test_case, [_acceptance_metric(container, case, judge)], run_async=False)
