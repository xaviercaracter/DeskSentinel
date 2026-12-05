---
title: DeskSentinel
emoji: __SHIELD__
colorFrom: blue
colorTo: gray
sdk: gradio
sdk_version: 6.33.0
python_version: "3.11"
app_file: app.py
suggested_hardware: cpu-basic
pinned: false
license: mit
short_description: Phishing email triage with a DistilBERT classifier
__MODELS_YAML__
---

# DeskSentinel (tools-only demo)

Paste a reported email and get a verdict (phishing, suspicious or legitimate), the indicators behind it, and a draft note for the analyst.

This Space runs two things and nothing else:

- a DistilBERT classifier fine-tuned on a public phishing dataset, and
- plain-Python checks on the links (IP-address hosts, `@` tricks, lookalike characters, shorteners, risky TLDs) and the headers (From / Return-Path / Reply-To mismatches, SPF, DKIM and DMARC results).

There is **no LLM** here. The full project also has a Qwen2.5-7B agent that runs locally through Ollama, but a free CPU Space can't run a 7B model, so it isn't part of this demo.

## What to expect

- A phishing score of 0.5 or above is "phishing". Below that it's "legitimate", unless the URL or header checks find a strong signal, which makes it "suspicious". That override rule is a rule of thumb that hasn't been measured.
- On the held-out test split of the training dataset (1,752 emails) the classifier scored precision 0.9817, recall 0.9832 and F1 0.9824, at the same 0.5 threshold. Those numbers come from [`eval/results/classifier_test.md`](https://github.com/xaviercaracter/DeskSentinel/blob/main/eval/results/classifier_test.md) in the repo.
- The test split comes from the same dataset as the training data. That dataset is older, mixes general spam into the "phishing" class, and has bodies only, so the header checks aren't covered by any number. Expect worse results on current phishing or your own mail.
- The score is not a calibrated probability: some false positives in the test run scored above 0.99.
- Nothing you paste is fetched, opened or stored by the app. Don't paste real mail you aren't allowed to share anyway.

Code, training and evaluation scripts, and the dataset notes: <https://github.com/xaviercaracter/DeskSentinel>