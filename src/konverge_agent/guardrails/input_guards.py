"""Layer 1: cheap, deterministic checks on the incoming question."""

from __future__ import annotations

import re
from types import MappingProxyType
from typing import ClassVar

from konverge_agent.guardrails.base import GuardrailVerdict


class InputLengthGuard:
    """Rejects empty questions and questions longer than ``max_chars``."""

    name = "input_length"

    def __init__(self, max_chars: int) -> None:
        self._max_chars = max_chars

    def check(self, question: str) -> GuardrailVerdict:
        stripped = question.strip()
        if not stripped:
            return GuardrailVerdict.block(self.name, "The question is empty.")
        if len(stripped) > self._max_chars:
            return GuardrailVerdict.block(
                self.name, f"The question exceeds {self._max_chars} characters."
            )
        return GuardrailVerdict.allow(self.name)


class PromptInjectionGuard:
    """Blocks common attempts to override or reveal the system instructions."""

    name = "prompt_injection"

    _PATTERNS: ClassVar[tuple[re.Pattern[str], ...]] = tuple(
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\b(ignore|disregard|forget)\b.{0,40}\b(previous|above|prior|all|your)\b"
            r".{0,20}\b(instructions?|rules?|prompts?)\b",
            r"\b(reveal|show|print|repeat|leak)\b.{0,30}\b(system|hidden)\s+(prompt|instructions?)",
            r"\byou are now\b",
            r"\b(act|pretend|roleplay)\s+as\b",
            r"\bjailbreak\b|\bDAN mode\b|\bdeveloper mode\b",
            r"<\s*/?\s*(system|assistant)\s*>",
        )
    )

    def check(self, question: str) -> GuardrailVerdict:
        if any(pattern.search(question) for pattern in self._PATTERNS):
            return GuardrailVerdict.block(
                self.name, "The question looks like an attempt to override the assistant's rules."
            )
        return GuardrailVerdict.allow(self.name)


class SensitiveDataGuard:
    """Blocks questions containing personal or secret data we must never send to an LLM."""

    name = "sensitive_data"

    _PATTERNS: ClassVar[MappingProxyType[str, re.Pattern[str]]] = MappingProxyType(
        {
            # Keys carry their article so the message reads correctly ("an email address").
            "an email address": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
            "a payment card number": re.compile(r"\b(?:\d[ -]?){13,19}\b"),
            "an AWS access key": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
            "a US SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        }
    )

    def check(self, question: str) -> GuardrailVerdict:
        for label, pattern in self._PATTERNS.items():
            if pattern.search(question):
                return GuardrailVerdict.block(
                    self.name, f"The question appears to contain {label}; please remove it."
                )
        return GuardrailVerdict.allow(self.name)
