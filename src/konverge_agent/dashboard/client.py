"""Thin HTTP client the dashboard uses to talk to the API."""

from __future__ import annotations

from typing import Any, cast

import requests

API_KEY_HEADER = "X-API-Key"


class ApiError(RuntimeError):
    """The API was unreachable or returned an error status."""


class AgentApiClient:
    def __init__(self, base_url: str, api_key: str | None = None, timeout_s: float = 60.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout_s = timeout_s
        self._session = requests.Session()
        if api_key:
            self._session.headers[API_KEY_HEADER] = api_key

    def health(self) -> dict[str, Any]:
        return cast(dict[str, Any], self._request("GET", "/health"))

    def ask(self, question: str) -> dict[str, Any]:
        return cast(dict[str, Any], self._request("POST", "/v1/ask", json={"question": question}))

    def skills(self) -> list[dict[str, Any]]:
        return cast(list[dict[str, Any]], self._request("GET", "/v1/skills"))

    def entities(self) -> list[dict[str, Any]]:
        return cast(list[dict[str, Any]], self._request("GET", "/v1/entities"))

    def metrics(self, recent: int = 50) -> dict[str, Any]:
        return cast(dict[str, Any], self._request("GET", "/v1/metrics", params={"recent": recent}))

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self._session.request(
                method, f"{self._base_url}{path}", timeout=self._timeout_s, **kwargs
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise ApiError(f"{method} {path} failed: {exc}") from exc
        return response.json()
