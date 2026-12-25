"""Executes tool calls requested by the model and records what happened."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from langchain_core.messages import ToolCall, ToolMessage
from langchain_core.tools import BaseTool


@dataclass(frozen=True, slots=True)
class ToolCallRecord:
    name: str
    args: dict[str, Any]
    output: str
    ok: bool


def _error(message: str) -> str:
    return json.dumps({"error": message})


class ToolExecutor:
    """Runs only the tools it was given; unknown tool names become error results."""

    def __init__(self, tools: Iterable[BaseTool]) -> None:
        self._tools = {tool.name: tool for tool in tools}

    def execute(self, call: ToolCall) -> tuple[ToolMessage, ToolCallRecord]:
        name, args = call["name"], dict(call.get("args") or {})
        tool = self._tools.get(name)
        if tool is None:
            output, ok = _error(f"Tool '{name}' is not available for this skill."), False
        else:
            try:
                output, ok = str(tool.invoke(args)), True
            except Exception as exc:  # tool failures are reported back to the model
                output, ok = _error(f"{type(exc).__name__}: {exc}"), False
        message = ToolMessage(content=output, tool_call_id=call.get("id") or name, name=name)
        return message, ToolCallRecord(name=name, args=args, output=output, ok=ok)
