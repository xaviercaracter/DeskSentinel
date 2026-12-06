"""Triage without an LLM: the DistilBERT classifier plus the URL and header checks.

This is the path the Docker image and the Hugging Face Space run, so nothing
here imports smolagents, Ollama or the knowledge base.

The classifier is optional. It is loaded from DESKSENTINEL_MODEL_DIR (default
models/distilbert-phish) or, failing that, from the Hub repo named in
DESKSENTINEL_MODEL_REPO. If neither is available, triage still runs on the URL
and header checks and says the classifier wasn't loaded.

The rules below are simple and untuned. The 0.5 threshold is the one behind the
numbers in eval/results/classifier_test.md; the "strong signal" rule is a rule
of thumb that hasn't been measured.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from .tools.header_parser import get_body_text, parse_headers
from .tools.url_checker import check_urls

ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = Path(os.environ.get("DESKSENTINEL_MODEL_DIR") or ROOT / "models" / "distilbert-phish")
MODEL_REPO = os.environ.get("DESKSENTINEL_MODEL_REPO", "")

THRESHOLD = 0.5          # phishing score at or above this counts as phishing
STRONG_URL_SCORE = 3     # a single URL this suspicious is a strong signal
STRONG_HEADER_FLAGS = 2  # so are this many header flags together
MAX_INPUT_CHARS = 4000
MAX_CLASSIFIER_CHARS = 2000

RESPONSES = {
    "phishing": "Don't click links or open attachments. Report it to the security team, "
                "and delete it once they've confirmed.",
    "suspicious": "Hold off on links and attachments. Check with the sender through a "
                  "channel you already trust, and send it to the security team to look at.",
    "legitimate": "The automated checks found no strong signs of phishing. If something "
                  "still feels off, check with the sender directly before acting on it.",
    "unknown": "The classifier wasn't available and no URL or header checks fired, so this "
               "is unverified. Have an analyst take a look.",
}


@lru_cache(maxsize=1)
def load_classifier():
    """Return (predict, source). predict(text) -> phishing score in [0, 1].

    If no classifier can be loaded, predict is None and source says why.
    """
    if (MODEL_DIR / "config.json").is_file():
        source = str(MODEL_DIR)
    elif MODEL_REPO:
        source = MODEL_REPO
    else:
        return None, f"no model found at {MODEL_DIR} and DESKSENTINEL_MODEL_REPO is not set"
    try:
        from transformers import pipeline

        pipe = pipeline("text-classification", model=source, truncation=True,
                        max_length=256, top_k=None)
    except Exception as e:
        detail = " ".join(str(e).split())[:200]
        return None, f"could not load {source}: {type(e).__name__}: {detail}"

    def predict(text: str) -> float:
        out = pipe(text)
        if out and isinstance(out[0], list):
            out = out[0]
        return float({r["label"]: r["score"] for r in out}.get("phishing", 0.0))

    return predict, source


def quick_triage(raw_email: str, predict=None) -> dict:
    """Return verdict, indicators, explanation and suggested_response.

    Pass `predict` to use your own scorer (the tests do); otherwise the
    classifier from load_classifier() is used if there is one.
    """
    source = ""
    if predict is None:
        predict, source = load_classifier()

    raw = (raw_email or "")[:MAX_INPUT_CHARS]
    headers = parse_headers(raw)
    body = get_body_text(raw).strip() or raw.strip()
    urls = [u for u in check_urls(raw) if u["score"] >= 2]

    indicators = [f"header: {f}" for f in headers["flags"]]
    indicators += [f"url: {u['host']} ({', '.join(u['flags'])})" for u in urls]
    strong = (any(u["score"] >= STRONG_URL_SCORE for u in urls)
              or len(headers["flags"]) >= STRONG_HEADER_FLAGS)

    score = predict(body[:MAX_CLASSIFIER_CHARS]) if predict and body else None
    if score is not None:
        score = round(score, 4)  # so the explanation and the UI show the same number

    if score is None:
        verdict = "suspicious" if indicators else "unknown"
        why = source or "no text to classify"
        explanation = f"Classifier not used ({why}). Verdict is from the URL and header checks only."
    else:
        verdict = "phishing" if score >= THRESHOLD else "legitimate"
        explanation = f"DistilBERT phishing score {score:.3f} (flagged at {THRESHOLD} or above)."
        if verdict == "legitimate" and strong:
            verdict = "suspicious"
            explanation += " The URL or header checks found strong signals, so it's marked suspicious anyway."
        explanation += (" The model was trained on email bodies from an older public dataset,"
                        " so treat this as a first pass.")

    result = {
        "verdict": verdict,
        "indicators": indicators,
        "explanation": explanation,
        "suggested_response": RESPONSES[verdict],
        "mode": "tools-only",
    }
    if score is not None:
        result["classifier_score"] = score
    return result