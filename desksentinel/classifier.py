"""Fine-tune DistilBERT as a phishing classifier.

    python -m desksentinel.data          # build the fixed splits once
    python -m desksentinel.classifier    # train on train, pick the best epoch on val

Weights go to models/distilbert-phish/ (gitignored). The test split isn't
touched here. Run eval/evaluate_classifier.py for test numbers.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from desksentinel.data import DATASET_ID, ID2LABEL, ROOT, SEED, load_split

BASE_MODEL = "distilbert-base-uncased"
OUTPUT_DIR = ROOT / "models" / "distilbert-phish"
CHECKPOINT_DIR = ROOT / "models" / "_checkpoints"
MAX_LEN = 256
EPOCHS = 2
LR = 3e-5
BATCH_SIZE = 32


def main() -> None:
    import numpy as np
    import torch
    from datasets import Dataset
    from sklearn.metrics import precision_recall_fscore_support
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        Trainer,
        TrainingArguments,
    )

    train = Dataset.from_list(load_split("train"))
    val = Dataset.from_list(load_split("val"))

    tok = AutoTokenizer.from_pretrained(BASE_MODEL)

    def tokenize(batch):
        return tok(batch["text"], truncation=True, max_length=MAX_LEN)

    train = train.map(tokenize, batched=True, remove_columns=["text"]).rename_column("label", "labels")
    val = val.map(tokenize, batched=True, remove_columns=["text"]).rename_column("label", "labels")

    model = AutoModelForSequenceClassification.from_pretrained(
        BASE_MODEL,
        num_labels=2,
        id2label=ID2LABEL,
        label2id={v: k for k, v in ID2LABEL.items()},
    )

    def metrics(eval_pred):
        logits, labels = eval_pred
        preds = np.argmax(logits, axis=1)
        p, r, f, _ = precision_recall_fscore_support(labels, preds, average="binary", zero_division=0)
        return {"precision": p, "recall": r, "f1": f}

    args = TrainingArguments(
        output_dir=str(CHECKPOINT_DIR),
        num_train_epochs=EPOCHS,
        learning_rate=LR,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=64,
        weight_decay=0.01,
        warmup_steps=0.06,  # a float < 1 is a ratio in transformers 5
        fp16=torch.cuda.is_available(),
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=1,
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        logging_steps=50,
        report_to="none",
        seed=SEED,
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train,
        eval_dataset=val,
        data_collator=DataCollatorWithPadding(tok),
        compute_metrics=metrics,
    )
    start = time.perf_counter()
    trainer.train()
    train_seconds = time.perf_counter() - start
    val_metrics = trainer.evaluate()
    print(val_metrics)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    trainer.save_model(str(OUTPUT_DIR))
    tok.save_pretrained(str(OUTPUT_DIR))
    info = {
        "base_model": BASE_MODEL,
        "dataset": DATASET_ID,
        "max_len": MAX_LEN,
        "epochs": EPOCHS,
        "learning_rate": LR,
        "batch_size": BATCH_SIZE,
        "fp16": bool(torch.cuda.is_available()),
        "device": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "train_rows": len(train),
        "val_rows": len(val),
        "train_seconds": round(train_seconds, 1),
        "val_metrics": val_metrics,
    }
    (OUTPUT_DIR / "train_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"Saved to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
