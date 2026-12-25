import json

import pytest
from langchain_core.tools import BaseTool

from konverge_agent.data import EntityRepository
from konverge_agent.hierarchy import EntityNameMatcher, HierarchyResolver
from konverge_agent.tools import EntityToolkit


@pytest.fixture
def tools(repository: EntityRepository) -> dict[str, BaseTool]:
    toolkit = EntityToolkit(HierarchyResolver(repository), EntityNameMatcher(repository))
    return {t.name: t for t in toolkit.tools()}


def _call(tool: BaseTool, **kwargs: str) -> dict:
    return json.loads(tool.invoke(kwargs))


def test_exposes_expected_tools(tools: dict[str, BaseTool]) -> None:
    assert set(tools) == {
        "search_entities",
        "get_closest_parent",
        "get_ownership_chain",
        "get_entity_profile",
    }


def test_closest_parent_by_name(tools: dict[str, BaseTool]) -> None:
    result = _call(tools["get_closest_parent"], entity="iShares Core S&P 500 ETF")
    assert result["entity"]["entity_id"] == "E-BLK-IVV"
    assert result["closest_parent"] == {
        "entity_id": "E-BLK-FA",
        "legal_name": "BlackRock Fund Advisors",
    }
    assert result["is_top_of_group"] is False


def test_closest_parent_of_root(tools: dict[str, BaseTool]) -> None:
    result = _call(tools["get_closest_parent"], entity="E-BLK-INC")
    assert result["closest_parent"] is None
    assert result["is_top_of_group"] is True


def test_unknown_entity_returns_error_payload(tools: dict[str, BaseTool]) -> None:
    result = _call(tools["get_closest_parent"], entity="Vanguard Group")
    assert "error" in result
    assert "candidates" in result


def test_ownership_chain(tools: dict[str, BaseTool]) -> None:
    result = _call(tools["get_ownership_chain"], entity="E-BLK-IVV")
    assert [e["entity_id"] for e in result["chain"]] == ["E-BLK-IVV", "E-BLK-FA", "E-BLK-INC"]
    assert result["ultimate_parent"]["legal_name"] == "BlackRock, Inc."


def test_entity_profile(tools: dict[str, BaseTool]) -> None:
    result = _call(tools["get_entity_profile"], entity="BlackRock, Inc.")
    assert result["entity"]["country"] == "United States"
    assert result["closest_parent"] is None
    assert {s["entity_id"] for s in result["subsidiaries"]} == {"E-BLK-FA", "E-BLK-LUX"}


def test_search(tools: dict[str, BaseTool]) -> None:
    result = _call(tools["search_entities"], query="luxembourg")
    assert result["matches"][0]["entity_id"] == "E-BLK-LUX"


def test_args_are_validated(tools: dict[str, BaseTool]) -> None:
    with pytest.raises(Exception, match="entity"):
        tools["get_closest_parent"].invoke({"entity": ""})
