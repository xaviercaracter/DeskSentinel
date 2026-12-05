"""Turn a triage result into the text the UI shows. Kept free of gradio so tests can import it."""
from __future__ import annotations


def format_result(result: dict) -> tuple[str, str]:
    """Return (summary_markdown, suggested_response)."""
    verdict = str(result.get("verdict", "suspicious")).upper()
    if "classifier_score" in result:
        head = f"## Verdict: {verdict} (classifier phishing score {result['classifier_score']:.3f})"
    elif "confidence" in result:
        head = f"## Verdict: {verdict} ({result['confidence']}% confidence)"
    else:
        head = f"## Verdict: {verdict}"
    indicators = result.get("indicators") or []
    summary = f"{head}\n\n{result.get('explanation', '')}\n\n### Indicators found\n"
    summary += "\n".join(f"- {i}" for i in indicators) or "- none"
    return summary, result.get("suggested_response", "")