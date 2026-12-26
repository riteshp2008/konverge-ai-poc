"""Optional shared-secret authentication for the API."""

from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from konverge_agent.api.dependencies import ContainerDep

API_KEY_HEADER = "X-API-Key"

# Declared as a security scheme so Swagger UI shows an "Authorize" button.
_api_key_scheme = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)


def require_api_key(
    container: ContainerDep,
    x_api_key: Annotated[str | None, Security(_api_key_scheme)] = None,
) -> None:
    """Reject the request unless it carries the configured key (no-op when none is set)."""
    expected = container.settings.api_key
    if expected is None:
        return
    if x_api_key is None or not hmac.compare_digest(
        x_api_key.encode(), expected.get_secret_value().encode()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Missing or invalid {API_KEY_HEADER} header.",
        )
