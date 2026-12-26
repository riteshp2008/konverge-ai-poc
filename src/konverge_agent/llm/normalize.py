"""Normalises model output so downstream checks see canonical text."""

from __future__ import annotations

# Hyphen/dash look-alikes models emit inside identifiers (e.g. U+2011 NON-BREAKING HYPHEN).
_DASHES = str.maketrans(dict.fromkeys("\u2010\u2011\u2012\u2013\u2212\ufe63\uff0d", "-"))
_SPACES = str.maketrans(dict.fromkeys("\u00a0\u202f\u2007", " "))


def normalize_text(text: str) -> str:
    """Map dash and space look-alikes to ASCII so ids like E-BLK-FA match exactly."""
    return text.translate(_DASHES).translate(_SPACES)
