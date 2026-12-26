import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from konverge_agent.api.app import create_app
from konverge_agent.config import Settings
from konverge_agent.container import build_container
from konverge_agent.observability import InteractionRecord, LoggingSink, Outcome
from tests.conftest import DATA_PATH, SKILLS_DIR
from tests.fakes import ScriptedChatModel


@pytest.fixture
def secured_client() -> Iterator[TestClient]:
    settings = Settings(
        data_path=DATA_PATH,
        skills_dir=SKILLS_DIR,
        metrics_log_path=None,
        api_key=SecretStr("s3cret"),
    )
    app = create_app(lambda: build_container(settings, model=ScriptedChatModel()))
    with TestClient(app) as client:
        yield client


def test_health_is_public(secured_client: TestClient) -> None:
    assert secured_client.get("/health").status_code == 200


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong"}])
def test_v1_requires_valid_key(secured_client: TestClient, headers: dict[str, str]) -> None:
    assert secured_client.get("/v1/skills", headers=headers).status_code == 401


def test_v1_accepts_valid_key(secured_client: TestClient) -> None:
    response = secured_client.get("/v1/skills", headers={"X-API-Key": "s3cret"})
    assert response.status_code == 200


def test_blank_env_values_disable_optional_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KONVERGE_API_KEY", "")
    monkeypatch.setenv("KONVERGE_METRICS_LOG_PATH", "")
    settings = Settings()
    assert settings.api_key is None
    assert settings.metrics_log_path is None


def test_logging_sink_emits_json(caplog: pytest.LogCaptureFixture) -> None:
    record = InteractionRecord(request_id="r1", question="q", answer="a", outcome=Outcome.ANSWERED)
    with caplog.at_level(logging.INFO, logger="konverge_agent.interactions"):
        LoggingSink().write(record)
    assert '"request_id":"r1"' in caplog.text


def test_openapi_declares_api_key_scheme(secured_client: TestClient) -> None:
    schema = secured_client.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["APIKeyHeader"] == {
        "type": "apiKey",
        "in": "header",
        "name": "X-API-Key",
    }
