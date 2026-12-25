"""DeepEval judge that reuses the project's Bedrock-hosted LangChain chat model."""

from __future__ import annotations

import json
import re
from typing import Any

from deepeval.models import DeepEvalBaseLLM
from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from konverge_agent.llm.messages import message_text

_JSON_OBJECT = re.compile(r"\{.*\}", re.DOTALL)


class LangChainJudge(DeepEvalBaseLLM):
    """Adapts any LangChain chat model to DeepEval's judge interface."""

    def __init__(self, chat_model: BaseChatModel, name: str) -> None:
        self._chat_model = chat_model
        self._name = name
        super().__init__(model=name)

    def load_model(self, *args: Any, **kwargs: Any) -> BaseChatModel:
        return self._chat_model

    def get_model_name(self, *args: Any, **kwargs: Any) -> str:
        return self._name

    def generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        reply = message_text(self._chat_model.invoke(self._with_schema(prompt, schema)))
        return self._parse(reply, schema)

    async def a_generate(self, prompt: str, schema: type[BaseModel] | None = None) -> Any:
        reply = message_text(await self._chat_model.ainvoke(self._with_schema(prompt, schema)))
        return self._parse(reply, schema)

    @staticmethod
    def _with_schema(prompt: str, schema: type[BaseModel] | None) -> str:
        if schema is None:
            return prompt
        return (
            f"{prompt}\n\nRespond with ONLY a JSON object matching this JSON schema:\n"
            f"{json.dumps(schema.model_json_schema())}"
        )

    @staticmethod
    def _parse(reply: str, schema: type[BaseModel] | None) -> Any:
        if schema is None:
            return reply
        match = _JSON_OBJECT.search(reply)
        return schema.model_validate_json(match.group(0) if match else reply)
