"""Redact and truncate email text before it goes into a report."""
from __future__ import annotations

import re

_PATTERNS = [
    (re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE), "[URL]"),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[EMAIL]"),
    (re.compile(r"\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|info|biz|ru|cn|tk|xyz|top)\b", re.IGNORECASE), "[DOMAIN]"),
    (re.compile(r"(?:\+?\d[\d\s().-]{8,}\d)"), "[PHONE]"),
    (re.compile(r"\b\d{5,}\b"), "[NUM]"),
]


def sanitize(text: str, max_chars: int = 240) -> str:
    out = re.sub(r"\s+", " ", str(text or "")).strip()
    for pattern, repl in _PATTERNS:
        out = pattern.sub(repl, out)
    if len(out) > max_chars:
        out = out[:max_chars].rstrip() + " ..."
    return out.replace("|", "/")
