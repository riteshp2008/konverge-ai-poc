"""FastAPI application factory.

Run with: ``uvicorn konverge_agent.api.app:app --reload``
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI

from konverge_agent import __version__
from konverge_agent.api.routes import public_router, v1_router
from konverge_agent.config import get_settings
from konverge_agent.container import Container, build_container


def _default_container() -> Container:
    return build_container(get_settings())


def create_app(container_factory: Callable[[], Container] = _default_container) -> FastAPI:
    """Build the app; the container is created at startup, not at import time."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logging.basicConfig(level=logging.INFO)
        app.state.container = container_factory()
        yield

    app = FastAPI(
        title="Konverge Skill Agent",
        version=__version__,
        description="Routes entity-hierarchy questions to Markdown-defined skills.",
        lifespan=lifespan,
    )
    app.include_router(public_router)
    app.include_router(v1_router)
    return app


app = create_app()
