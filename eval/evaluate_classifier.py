"""Evaluate the fine-tuned classifier on the held-out test split.

    python -m eval.evaluate_classifier

Writes eval/results/classifier_test.json and eval/results/classifier_test.md.
"""
from __future__ import annotations

import argparse
import json
import platform
import random
import subprocess
import time
from pathlib import Path

from desksentinel.data import DATASET_ID, DATASET_LICENSE, DATASET_REVISION, MANIFEST_PATH, ROOT, load_split
from eval.baseline import heuristic_predict
from eval.metrics import binary_metrics, latency_stats
from eval.sanitize import sanitize

DEFAULT_MODEL = ROOT / "models" / "distilbert-phish"
RESULTS_DIR = ROOT / "eval" / "results"


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def predict(model, tok, texts, device, max_len, batch_size):
    import torch

    probs = []
    model.eval()
    with torch.inference_mode():
        for i in range(0, len(texts), batch_size):
            enc = tok(texts[i:i + batch_size], truncation=True, max_length=max_len,
                      padding=True, return_tensors="pt").to(device)
            logits = model(**enc).logits.float()
            probs += torch.softmax(logits, dim=-1)[:, 1].tolist()
    return probs


def measure_latency(model, tok, texts, device, max_len, warmup=10):
    """One email at a time, tokenization included, like a single request."""
    import torch

    def one(text):
        enc = tok(text, truncation=True, max_length=max_len, return_tensors="pt").to(device)
        model(**enc)
        if device == "cuda":
            torch.cuda.synchronize()

    times = []
    with torch.inference_mode():
        for t in texts[:warmup]:
            one(t)
        for t in texts:
            start = time.perf_counter()
            one(t)
            times.append((time.perf_counter() - start) * 1000)
    return latency_stats(times)


def failure_cases(rows, probs, preds, k):
    fps = [(p, r) for r, p, y in zip(rows, probs, preds) if r["label"] == 0 and y == 1]
    fns = [(p, r) for r, p, y in zip(rows, probs, preds) if r["label"] == 1 and y == 0]
    fps.sort(key=lambda x: -x[0])
    fns.sort(key=lambda x: x[0])
    fmt = lambda items: [{"p_phishing": round(p, 4), "excerpt": sanitize(r["text"])} for p, r in items[:k]]
    return {"false_positives": fmt(fps), "false_negatives": fmt(fns)}


def fmt_metrics_row(name, m):
    c = m["confusion"]
    return (f"| {name} | {m['precision']:.4f} | {m['recall']:.4f} | {m['f1']:.4f} | "
            f"{m['false_positive_rate']:.4f} | {m['accuracy']:.4f} | {c['fp']} | {c['fn']} |")


def write_markdown(report, path):
    clf, base, lat = report["classifier"], report["baseline"], report["latency"]
    c = clf["confusion"]
    lines = [
        "# Classifier eval: held-out test split",
        "",
        f"- Dataset: `{report['dataset']['id']}` @ `{report['dataset']['revision'][:12]}` ({report['dataset']['license']})",
        f"- Test rows: {clf['n']} ({report['dataset']['test_phishing']} phishing / {report['dataset']['test_legitimate']} legitimate)",
        f"- Model: `{report['model']['path']}` (DistilBERT, max_len {report['model']['max_len']})",
        f"- Device: {report['env']['device']}, torch {report['env']['torch']}, transformers {report['env']['transformers']}",
        f"- Code commit: `{report['env']['git_commit']}`, run at {report['generated_at']}",
        "",
        "Phishing is the positive class. FPR = legitimate emails flagged as phishing.",
        "",
        "| Model | Precision | Recall | F1 | FPR | Accuracy | FP | FN |",
        "|---|---|---|---|---|---|---|---|",
        fmt_metrics_row("DistilBERT (fine-tuned)", clf),
        fmt_metrics_row("Heuristic baseline (URL rules + phrases)", base),
        "",
        "## Confusion matrix (DistilBERT)",
        "",
        "| | Predicted legitimate | Predicted phishing |",
        "|---|---|---|",
        f"| Actually legitimate | {c['tn']} | {c['fp']} |",
        f"| Actually phishing | {c['fn']} | {c['tp']} |",
        "",
        "## Latency (one email per call, tokenization included)",
        "",
        f"{lat['n']} test emails on {report['env']['device']}: mean {lat['mean_ms']:.1f} ms, "
        f"p50 {lat['p50_ms']:.1f} ms, p95 {lat['p95_ms']:.1f} ms, max {lat['max_ms']:.1f} ms.",
        "",
        "## Failure cases",
        "",
        "Excerpts are sanitized: URLs, addresses, phone numbers and long numbers are redacted, and the text is truncated.",
        "",
    ]
    for kind, title in (("false_positives", "False positives (legitimate, flagged)"),
                        ("false_negatives", "False negatives (phishing, missed)")):
        lines += [f"### {title}", ""]
        cases = report["failure_cases"][kind]
        if not cases:
            lines += ["None.", ""]
            continue
        lines += ["| p(phishing) | Excerpt |", "|---|---|"]
        lines += [f"| {x['p_phishing']:.3f} | {x['excerpt']} |" for x in cases]
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(DEFAULT_MODEL))
    ap.add_argument("--split", default="test")
    ap.add_argument("--max-len", type=int, default=256)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--latency-samples", type=int, default=200)
    ap.add_argument("--failure-cases", type=int, default=5)
    args = ap.parse_args()

    import torch
    import transformers
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    rows = load_split(args.split)
    texts = [r["text"] for r in rows]
    labels = [r["label"] for r in rows]

    tok = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(args.model).to(device)

    probs = predict(model, tok, texts, device, args.max_len, args.batch_size)
    preds = [int(p >= 0.5) for p in probs]
    base_preds = [heuristic_predict(t) for t in texts]

    sample = random.Random(0).sample(texts, min(args.latency_samples, len(texts)))
    latency = measure_latency(model, tok, sample, device, args.max_len)

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    split_info = manifest["splits"][args.split]
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S %z"),
        "dataset": {
            "id": DATASET_ID, "revision": DATASET_REVISION, "license": DATASET_LICENSE,
            "split": args.split, "split_sha256": split_info["sha256"],
            "test_phishing": split_info["phishing"], "test_legitimate": split_info["legitimate"],
        },
        "model": {"path": Path(args.model).relative_to(ROOT).as_posix() if Path(args.model).is_relative_to(ROOT) else args.model,
                  "max_len": args.max_len, "threshold": 0.5},
        "env": {
            "device": torch.cuda.get_device_name(0) if device == "cuda" else platform.processor() or "cpu",
            "torch": torch.__version__, "transformers": transformers.__version__,
            "python": platform.python_version(), "git_commit": git_commit(),
        },
        "classifier": binary_metrics(labels, preds),
        "baseline": binary_metrics(labels, base_preds),
        "latency": latency,
        "failure_cases": failure_cases(rows, probs, preds, args.failure_cases),
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "classifier_test.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_markdown(report, RESULTS_DIR / "classifier_test.md")
    print(json.dumps({k: report[k] for k in ("classifier", "baseline", "latency")}, indent=2))


if __name__ == "__main__":
    main()
