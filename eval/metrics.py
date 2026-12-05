"""Plain-Python metric helpers so the numbers in eval reports are easy to check."""
from __future__ import annotations

import math


def confusion(y_true, y_pred) -> dict[str, int]:
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred have different lengths")
    c = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for t, p in zip(y_true, y_pred):
        if t == 1 and p == 1:
            c["tp"] += 1
        elif t == 0 and p == 1:
            c["fp"] += 1
        elif t == 0 and p == 0:
            c["tn"] += 1
        elif t == 1 and p == 0:
            c["fn"] += 1
        else:
            raise ValueError(f"labels must be 0 or 1, got {t!r}, {p!r}")
    return c


def _div(a: float, b: float) -> float:
    return a / b if b else 0.0


def binary_metrics(y_true, y_pred) -> dict:
    """Phishing (1) is the positive class. False-positive rate is the share of
    legitimate emails that got flagged."""
    c = confusion(y_true, y_pred)
    precision = _div(c["tp"], c["tp"] + c["fp"])
    recall = _div(c["tp"], c["tp"] + c["fn"])
    return {
        "n": len(y_true),
        "accuracy": _div(c["tp"] + c["tn"], len(y_true)),
        "precision": precision,
        "recall": recall,
        "f1": _div(2 * precision * recall, precision + recall),
        "false_positive_rate": _div(c["fp"], c["fp"] + c["tn"]),
        "false_negative_rate": _div(c["fn"], c["fn"] + c["tp"]),
        "confusion": c,
    }


def percentile(values, pct: float) -> float:
    """Nearest-rank percentile."""
    if not values:
        raise ValueError("no values")
    s = sorted(values)
    k = max(1, math.ceil(pct / 100 * len(s)))
    return s[k - 1]


def latency_stats(ms) -> dict:
    ms = list(ms)
    return {
        "n": len(ms),
        "mean_ms": sum(ms) / len(ms),
        "p50_ms": percentile(ms, 50),
        "p95_ms": percentile(ms, 95),
        "max_ms": max(ms),
    }
