"""Helpers for reading LangChain messages regardless of content-block shape."""

from __future__ import annotations

from langchain_core.messages import BaseMessage


def message_text(message: BaseMessage) -> str:
    """Concatenate the plain-text blocks of a message, ignoring reasoning/tool blocks.

    Bedrock-hosted reasoning models (e.g. gpt-oss) return a list of content blocks,
    one of which is the hidden reasoning; only ``text`` blocks are user-facing.
    """
    content = message.content
    if isinstance(content, str):
        return content.strip()
    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict) and block.get("type") == "text":
            parts.append(str(block.get("text", "")))
    return "".join(parts).strip()
