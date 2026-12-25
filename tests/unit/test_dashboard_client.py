from typing import Any

import pytest
import requests

from konverge_agent.dashboard.client import AgentApiClient, ApiError


class FakeResponse:
    def __init__(self, payload: Any, status: int = 200) -> None:
        self._payload, self.status_code = payload, status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")

    def json(self) -> Any:
        return self._payload


def test_ask_posts_question(monkeypatch: pytest.MonkeyPatch) -> None:
    client = AgentApiClient("http://api/")
    seen: dict[str, Any] = {}

    def fake_request(method: str, url: str, **kwargs: Any) -> FakeResponse:
        seen.update(method=method, url=url, **kwargs)
        return FakeResponse({"answer": "ok"})

    monkeypatch.setattr(client._session, "request", fake_request)
    assert client.ask("hi") == {"answer": "ok"}
    assert seen["method"] == "POST"
    assert seen["url"] == "http://api/v1/ask"
    assert seen["json"] == {"question": "hi"}


def test_http_errors_become_api_error(monkeypatch: pytest.MonkeyPatch) -> None:
    client = AgentApiClient("http://api")
    monkeypatch.setattr(client._session, "request", lambda *a, **k: FakeResponse({}, 500))
    with pytest.raises(ApiError, match="/health"):
        client.health()
