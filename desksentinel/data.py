"""Load, clean, and split the phishing email dataset.

Source: zefang-liu/phishing-email-dataset on the Hugging Face Hub, a copy of
the Kaggle "Phishing Email Detection" dataset by Cyber Cop (LGPL-3.0).
See data/DATASET.md for details.

    python -m desksentinel.data      # writes data/splits/{train,val,test}.jsonl

The split files are gitignored. data/split_manifest.json (committed) records
row counts and sha256 hashes so the held-out test set can be checked.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from pathlib import Path

DATASET_ID = "zefang-liu/phishing-email-dataset"
DATASET_REVISION = "34085a032c123ca237f314a01a67909cdea35e34"
DATASET_LICENSE = "lgpl-3.0"
TEXT_COLUMN = "Email Text"
LABEL_COLUMN = "Email Type"
LABEL_MAP = {"Safe Email": 0, "Phishing Email": 1}
ID2LABEL = {0: "legitimate", 1: "phishing"}
SEED = 42
VAL_FRAC = 0.1
TEST_FRAC = 0.1

ROOT = Path(__file__).resolve().parent.parent
SPLIT_DIR = ROOT / "data" / "splits"
MANIFEST_PATH = ROOT / "data" / "split_manifest.json"


def normalize(text) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def clean_rows(texts, labels) -> list[dict]:
    """Drop empty rows and unknown labels, dedupe exact repeats (whitespace and
    case-insensitive) so nothing leaks between splits, and drop any text that
    shows up with both labels."""
    seen: dict[str, list] = {}
    order: list[str] = []
    for text, label in zip(texts, labels):
        if label not in LABEL_MAP:
            continue
        text = normalize(text)
        if not text:
            continue
        key = text.lower()
        y = LABEL_MAP[label]
        if key in seen:
            if seen[key][1] != y:
                seen[key][1] = None
            continue
        seen[key] = [text, y]
        order.append(key)
    return [{"text": seen[k][0], "label": seen[k][1]} for k in order if seen[k][1] is not None]


def stratified_split(rows, seed=SEED, val_frac=VAL_FRAC, test_frac=TEST_FRAC) -> dict[str, list]:
    rng = random.Random(seed)
    out = {"train": [], "val": [], "test": []}
    for y in (0, 1):
        group = [r for r in rows if r["label"] == y]
        rng.shuffle(group)
        n_test = round(len(group) * test_frac)
        n_val = round(len(group) * val_frac)
        out["test"] += group[:n_test]
        out["val"] += group[n_test:n_test + n_val]
        out["train"] += group[n_test + n_val:]
    for name in out:
        rng.shuffle(out[name])
    return out


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_splits(split_dir: Path = SPLIT_DIR) -> dict:
    from datasets import load_dataset

    ds = load_dataset(DATASET_ID, revision=DATASET_REVISION)["train"]
    rows = clean_rows(ds[TEXT_COLUMN], ds[LABEL_COLUMN])
    splits = stratified_split(rows)

    split_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "dataset": DATASET_ID,
        "revision": DATASET_REVISION,
        "license": DATASET_LICENSE,
        "raw_rows": len(ds),
        "clean_rows": len(rows),
        "seed": SEED,
        "fractions": {"train": 1 - VAL_FRAC - TEST_FRAC, "val": VAL_FRAC, "test": TEST_FRAC},
        "labels": ID2LABEL,
        "splits": {},
    }
    for name, items in splits.items():
        path = split_dir / f"{name}.jsonl"
        with path.open("w", encoding="utf-8", newline="\n") as f:
            for r in items:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        manifest["splits"][name] = {
            "rows": len(items),
            "phishing": sum(r["label"] for r in items),
            "legitimate": sum(1 for r in items if r["label"] == 0),
            "sha256": _sha256(path),
        }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def load_split(name: str, split_dir: Path = SPLIT_DIR, check_hash: bool = True) -> list[dict]:
    path = split_dir / f"{name}.jsonl"
    if not path.exists():
        raise SystemExit(f"{path} not found. Run `python -m desksentinel.data` first.")
    if check_hash and MANIFEST_PATH.exists():
        expected = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))["splits"][name]["sha256"]
        if _sha256(path) != expected:
            raise SystemExit(f"{path} doesn't match split_manifest.json. Rebuild the splits.")
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


if __name__ == "__main__":
    print(json.dumps(build_splits(), indent=2))
