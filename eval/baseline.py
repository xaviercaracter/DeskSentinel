"""Rule-only baseline: the URL heuristics tool plus a short list of phrases
from the CISA notes in data/kb/. No ML. It's here so the classifier numbers
have something to be compared against.

Rules were written before looking at test results and haven't been tuned.
"""
from __future__ import annotations

from desksentinel.tools.url_checker import check_urls

PHRASES = (
    "verify your account", "confirm your account", "account suspended",
    "account has been suspended", "update your account", "click here",
    "click the link", "act now", "urgent", "immediately", "within 24 hours",
    "dear customer", "dear user", "password", "login", "log in",
    "bank account", "credit card", "social security", "wire transfer",
    "gift card", "you have won", "winner", "claim your", "limited time",
)

URL_SCORE_THRESHOLD = 2
PHRASE_THRESHOLD = 2


def phrase_hits(text: str) -> list[str]:
    low = (text or "").lower()
    return [p for p in PHRASES if p in low]


def heuristic_predict(text: str) -> int:
    urls = check_urls(text or "")
    worst = urls[0]["score"] if urls else 0
    return int(worst >= URL_SCORE_THRESHOLD or len(phrase_hits(text)) >= PHRASE_THRESHOLD)
