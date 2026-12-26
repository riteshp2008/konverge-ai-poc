"""Composition root: the only place that knows how the object graph is wired."""

from __future__ import annotations

from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from konverge_agent.agent import LLMSkillRouter, SkillAgent
from konverge_agent.config import Settings
from konverge_agent.data import EntityRepository
from konverge_agent.guardrails import (
    GuardrailPipeline,
    InputLengthGuard,
    InstructionLeakGuard,
    KnownEntityIdGuard,
    PromptInjectionGuard,
    SensitiveDataGuard,
    ToolEvidenceGuard,
)
from konverge_agent.hierarchy import EntityNameMatcher, HierarchyResolver
from konverge_agent.llm import create_chat_model
from konverge_agent.observability import InteractionStore, JsonlSink, LoggingSink, RecordSink
from konverge_agent.service import AgentService
from konverge_agent.skills import SkillRegistry, load_skills
from konverge_agent.tools import EntityToolkit


@dataclass(frozen=True, slots=True)
class Container:
    settings: Settings
    repository: EntityRepository
    registry: SkillRegistry
    store: InteractionStore
    service: AgentService


def build_container(settings: Settings, model: BaseChatModel | None = None) -> Container:
    """Build every component. Pass ``model`` to substitute the LLM (tests, evals)."""
    repository = EntityRepository.from_csv(settings.resolve(settings.data_path))
    tools = EntityToolkit(HierarchyResolver(repository), EntityNameMatcher(repository)).tools()
    registry = SkillRegistry(
        load_skills(settings.resolve(settings.skills_dir)), [tool.name for tool in tools]
    )
    chat_model = model or create_chat_model(settings)
    agent = SkillAgent(
        model=chat_model,
        router=LLMSkillRouter(chat_model, registry),
        registry=registry,
        tools=tools,
        max_steps=settings.max_agent_steps,
    )
    guardrails = GuardrailPipeline(
        input_guards=[
            InputLengthGuard(settings.max_input_chars),
            SensitiveDataGuard(),
            PromptInjectionGuard(),
        ],
        output_guards=[
            ToolEvidenceGuard(),
            KnownEntityIdGuard(repository),
            InstructionLeakGuard(),
        ],
    )
    sinks: list[RecordSink] = []
    if settings.metrics_log_path is not None:
        sinks.append(JsonlSink(settings.resolve(settings.metrics_log_path)))
    if settings.log_interactions:
        sinks.append(LoggingSink())
    store = InteractionStore(capacity=settings.metrics_buffer_size, sinks=sinks)
    return Container(
        settings=settings,
        repository=repository,
        registry=registry,
        store=store,
        service=AgentService(agent, guardrails, store),
    )
