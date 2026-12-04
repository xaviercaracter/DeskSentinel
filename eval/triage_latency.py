"""End-to-end triage over a small, fixed sample of test emails.

    python -m eval.triage_latency --n 20

Needs Ollama running with the model in DESKSENTINEL_LLM (default qwen2.5:7b).
The dataset has bodies only, so each email is sent as a body with a
placeholder subject. Writes eval/results/triage_e2e.{json,md}.
"""
from __future__ import annotations

import argparse
import json
import random
import time

from desksentinel.data import ROOT, load_split
from eval.metrics import binary_metrics, latency_stats
from eval.sanitize import sanitize

RESULTS_DIR = ROOT / "eval" / "results"


def pick_sample(rows, n, seed=7):
    rng = random.Random(seed)
    phish = [r for r in rows if r["label"] == 1]
    legit = [r for r in rows if r["label"] == 0]
    sample = rng.sample(phish, n // 2) + rng.sample(legit, n - n // 2)
    rng.shuffle(sample)
    return sample


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    args = ap.parse_args()

    from desksentinel import agent

    rows = pick_sample(load_split("test"), args.n)
    # warm up model loads so the first email isn't charged for them
    agent._kb()
    agent._classifier()

    records, times = [], []
    for i, r in enumerate(rows):
        raw = f"Subject: (none)\n\n{r['text'][:3500]}"
        start = time.perf_counter()
        error = None
        try:
            out = agent.triage_email(raw)
        except Exception as e:  # keep going, log it
            out, error = {}, f"{type(e).__name__}: {str(e)[:200]}"
        ms = (time.perf_counter() - start) * 1000
        times.append(ms)
        verdict = str(out.get("verdict", "error")).lower() if not error else "error"
        parsed = not error and "agent output was not valid JSON" not in out.get("indicators", [])
        records.append({"i": i, "label": r["label"], "verdict": verdict, "parsed_json": bool(parsed),
                        "ms": round(ms, 1), "error": error, "excerpt": sanitize(r["text"], 160)})
        print(f"{i+1}/{len(rows)} label={r['label']} verdict={verdict} {ms/1000:.1f}s", flush=True)

    y = [r["label"] for r in records]
    strict = [1 if r["verdict"] == "phishing" else 0 for r in records]
    lenient = [1 if r["verdict"] in ("phishing", "suspicious") else 0 for r in records]
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "llm": agent.LLM_MODEL,
        "n": len(records),
        "latency": latency_stats(times),
        "parsed_json": sum(r["parsed_json"] for r in records),
        "errors": sum(1 for r in records if r["error"]),
        "verdicts": {v: sum(1 for r in records if r["verdict"] == v) for v in sorted({r["verdict"] for r in records})},
        "metrics_phishing_only": binary_metrics(y, strict),
        "metrics_suspicious_counts_as_phishing": binary_metrics(y, lenient),
        "records": records,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "triage_e2e.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")

    lat = report["latency"]
    s, l = report["metrics_phishing_only"], report["metrics_suspicious_counts_as_phishing"]
    md = [
        "# End-to-end triage sample",
        "",
        f"- {report['n']} test emails ({sum(y)} phishing / {len(y) - sum(y)} legitimate), seed 7",
        f"- LLM: `{report['llm']}` via Ollama, smolagents CodeAgent, max 6 steps",
        f"- Run at {report['generated_at']}",
        "- Bodies only (no headers in this dataset), so the header tool has nothing to work with.",
        "",
        f"Latency per email: mean {lat['mean_ms']/1000:.1f} s, p50 {lat['p50_ms']/1000:.1f} s, "
        f"p95 {lat['p95_ms']/1000:.1f} s, max {lat['max_ms']/1000:.1f} s.",
        "",
        f"Valid JSON answers: {report['parsed_json']}/{report['n']}. Errors: {report['errors']}. Verdicts: {report['verdicts']}.",
        "",
        "| Scoring | Precision | Recall | F1 | FPR | Accuracy |",
        "|---|---|---|---|---|---|",
        f"| Only \"phishing\" counts | {s['precision']:.3f} | {s['recall']:.3f} | {s['f1']:.3f} | {s['false_positive_rate']:.3f} | {s['accuracy']:.3f} |",
        f"| \"suspicious\" also counts | {l['precision']:.3f} | {l['recall']:.3f} | {l['f1']:.3f} | {l['false_positive_rate']:.3f} | {l['accuracy']:.3f} |",
        "",
        "With 20 emails, these are rough numbers, not a benchmark.",
        "",
        "| # | Label | Verdict | Seconds | Excerpt |",
        "|---|---|---|---|---|",
    ]
    md += [f"| {r['i']} | {'phishing' if r['label'] else 'legitimate'} | {r['verdict']} | {r['ms']/1000:.1f} | {r['excerpt']} |"
           for r in records]
    (RESULTS_DIR / "triage_e2e.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: report[k] for k in ("latency", "parsed_json", "errors", "verdicts")}, indent=2))


if __name__ == "__main__":
    main()
