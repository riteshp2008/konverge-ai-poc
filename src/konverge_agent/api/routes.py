"""HTTP endpoints. Thin: translate HTTP <-> service calls, nothing else."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from starlette.concurrency import run_in_threadpool

from konverge_agent.api.dependencies import ContainerDep
from konverge_agent.api.schemas import (
    AskRequest,
    AskResponse,
    EntityInfo,
    HealthResponse,
    MetricsResponse,
    SkillInfo,
)
from konverge_agent.api.security import require_api_key
from konverge_agent.observability import summarize

public_router = APIRouter()
# Everything under /v1 is protected by the optional API key.
v1_router = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])


@public_router.get("/health", response_model=HealthResponse, tags=["ops"])
def health(container: ContainerDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        model_id=container.settings.bedrock_model_id,
        skills=len(container.registry),
        entities=len(container.repository),
    )


@v1_router.post("/ask", response_model=AskResponse, tags=["agent"])
async def ask(body: AskRequest, container: ContainerDep) -> AskResponse:
    # The LLM client is blocking; keep the event loop free.
    record = await run_in_threadpool(container.service.ask, body.question)
    return AskResponse.from_record(record)


@v1_router.get("/skills", response_model=list[SkillInfo], tags=["agent"])
def list_skills(container: ContainerDep) -> list[SkillInfo]:
    return [SkillInfo.model_validate(skill.model_dump()) for skill in container.registry]


@v1_router.get("/entities", response_model=list[EntityInfo], tags=["data"])
def list_entities(container: ContainerDep) -> list[EntityInfo]:
    return [EntityInfo.model_validate(e.model_dump()) for e in container.repository]


@v1_router.get("/metrics", response_model=MetricsResponse, tags=["ops"])
def metrics(
    container: ContainerDep, recent: Annotated[int, Query(ge=0, le=500)] = 50
) -> MetricsResponse:
    records = container.store.recent()
    return MetricsResponse(summary=summarize(records), recent=records[:recent])
