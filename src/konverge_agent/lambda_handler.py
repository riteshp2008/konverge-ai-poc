"""AWS Lambda entry point (API Gateway HTTP API -> ASGI via Mangum).

Mangum runs the ASGI lifespan on every invocation, so the container is built once
per execution environment (cold start) and reused by every request it serves.
"""

from __future__ import annotations

from mangum import Mangum

from konverge_agent.api.app import create_app
from konverge_agent.config import get_settings
from konverge_agent.container import build_container

_container = build_container(get_settings())

handler = Mangum(create_app(lambda: _container), lifespan="auto")
