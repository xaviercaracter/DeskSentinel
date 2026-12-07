# DeskSentinel

[![Tests](https://github.com/xaviercaracter/DeskSentinel/actions/workflows/tests.yml/badge.svg)](https://github.com/xaviercaracter/DeskSentinel/actions/workflows/tests.yml)

DeskSentinel is a phishing triage tool for IT helpdesks. You paste in a reported email and it returns a verdict (phishing, suspicious, or legitimate), the indicators behind it, and a draft note for the analyst.

The problem is volume. Helpdesks get a steady stream of "is this email real?" tickets, and most of them can be sorted with the same few checks: does the link go where it says, do the sender headers line up, does the text read like a known phishing pattern. DeskSentinel runs those checks automatically so a person only has to look at the cases that are actually unclear.

v1 runs locally on a single consumer GPU (built and tested on an RTX 4060 8GB). There is no public demo yet.

## Architecture

```mermaid
flowchart LR
    A[Raw email<br/>headers + body] --> B[Gradio UI<br/>desksentinel/app.py]
    B --> C[Agent<br/>smolagents CodeAgent<br/>Qwen2.5-7B via Ollama]
    C --> D[URL checker<br/>tools/url_checker.py]
    C --> E[Header parser<br/>tools/header_parser.py]
    C --> F[DistilBERT classifier<br/>models/distilbert-phish]
    C --> G[KB retrieval<br/>tools/kb_search.py<br/>data/kb/]
    D --> C
    E --> C
    F --> C
    G --> C
    C --> H[Verdict, indicators,<br/>explanation, draft response]
    H --> B
```

- **URL checker** (`desksentinel/tools/url_checker.py`): plain Python rules for IP-address hosts, `@` redirect tricks, punycode and lookalike characters, URL shorteners, and risky TLDs. It only parses strings and never opens a link.
- **Header parser** (`desksentinel/tools/header_parser.py`): uses the standard library email parser to compare From, Return-Path and Reply-To domains, and reads SPF, DKIM and DMARC results from Authentication-Results.
- **DistilBERT classifier** (`desksentinel/classifier.py`): `distilbert-base-uncased` fine-tuned on a public phishing dataset. Weights are saved to `models/distilbert-phish/` and are not committed.
- **KB retrieval** (`desksentinel/tools/kb_search.py`): embeds the notes in `data/kb/` with `all-MiniLM-L6-v2` and returns the closest chunks. Right now the KB is one file of CISA-style indicators (4 chunks), so this is more of a lookup than real retrieval.
- **Agent** (`desksentinel/agent.py`): a smolagents CodeAgent driven by `qwen2.5:7b` running in Ollama. It calls the tools above, weighs what they return, and writes the answer as JSON.
- **UI** (`desksentinel/app.py`): a small Gradio page with an email box and a Triage button.

## Setup (Windows 11)

These are the steps used on the dev machine. You need an NVIDIA GPU with recent drivers for the GPU path. Everything also runs on CPU, just much more slowly.

1. Install Python 3.11:

   ```powershell
   winget install --id Python.Python.3.11 -e --scope user
   ```

   If `python` opens the Microsoft Store, either turn off the `python.exe` alias under Settings > Apps > Advanced app settings > App execution aliases, or make sure `%LOCALAPPDATA%\Programs\Python\Python311` comes before `WindowsApps` in your PATH.

2. Create a virtual environment in the repo:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   ```

3. Install PyTorch with CUDA. It comes from PyTorch's own package index, so it's installed separately from the rest:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu124
   .\.venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.is_available())"
   ```

   The second line should print `True`. Tested with `torch 2.6.0+cu124`.

4. Install the remaining dependencies:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   `requirements.txt` is pinned to the versions the numbers below were produced with. torch is pinned too, but PyPI's Windows wheel is CPU-only, so keep the CUDA install from step 3 if you want the GPU.

5. Install Ollama and pull the model (about 4.7 GB):

   ```powershell
   winget install --id Ollama.Ollama -e
   ollama pull qwen2.5:7b
   ollama list
   ```

   If `ollama` isn't found in an existing terminal, open a new one or use `%LOCALAPPDATA%\Programs\Ollama\ollama.exe`. To point the agent at a different model, set `DESKSENTINEL_LLM`.

6. Build the dataset splits and train the classifier (about 3 minutes on an RTX 4060):

   ```powershell
   .\.venv\Scripts\python.exe -m desksentinel.data
   .\.venv\Scripts\python.exe -m desksentinel.classifier
   ```

7. Run the evaluations:

   ```powershell
   .\.venv\Scripts\python.exe -m eval.evaluate_classifier
   .\.venv\Scripts\python.exe -m eval.triage_latency --n 20
   ```

   The second command needs Ollama running and takes around 10 minutes.

8. Run the UI, then open the local URL Gradio prints:

   ```powershell
   .\.venv\Scripts\python.exe -m desksentinel.app
   ```

9. Run the tests (no GPU or models needed):

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   ```

## Results

Every number below is copied from the files in [`eval/results/`](eval/results/). You can rerun them with the commands in step 7.

**Dataset:** [`zefang-liu/phishing-email-dataset`](https://huggingface.co/datasets/zefang-liu/phishing-email-dataset), revision `34085a032c123ca237f314a01a67909cdea35e34`, license LGPL-3.0. It's a copy of the Kaggle "Phishing Email Detection" set. After removing empty rows, duplicates and one row with conflicting labels, 17,513 of 18,650 rows remain. They're split 80/10/10 with seed 42: 14,009 train, 1,752 val, 1,752 test. The test split is used only for the final numbers. Details are in [`data/DATASET.md`](data/DATASET.md), and the split hashes are in [`data/split_manifest.json`](data/split_manifest.json).

### Classifier on the held-out test split

From [`eval/results/classifier_test.md`](eval/results/classifier_test.md). 1,752 emails (654 phishing, 1,098 legitimate). Phishing is the positive class, and FPR is the share of legitimate emails that got flagged.

| Model | Precision | Recall | F1 | FPR | Accuracy | FP | FN |
|---|---|---|---|---|---|---|---|
| DistilBERT (fine-tuned) | 0.9817 | 0.9832 | 0.9824 | 0.0109 | 0.9869 | 12 | 11 |
| Heuristic baseline (URL rules + phrases) | 0.8182 | 0.0963 | 0.1724 | 0.0128 | 0.6547 | 14 | 591 |

Confusion matrix for DistilBERT:

| | Predicted legitimate | Predicted phishing |
|---|---|---|
| Actually legitimate | 1086 | 12 |
| Actually phishing | 11 | 643 |

Latency, one email per call with tokenization included, over 200 test emails on an RTX 4060: mean 4.6 ms, p50 4.6 ms, p95 7.0 ms, max 11.8 ms.

The rule-only baseline rarely flags anything. Most phishing in this dataset doesn't contain the URL tricks or stock phrases it looks for, which is why the learned classifier matters.

### End-to-end agent triage

From [`eval/results/triage_e2e.md`](eval/results/triage_e2e.md). The full agent (Qwen2.5-7B in Ollama, up to 6 steps) on 20 test emails, 10 phishing and 10 legitimate. With only 20 emails these are rough numbers.

- Latency per email: mean 29.9 s, p50 24.5 s, p95 48.7 s, max 61.6 s.
- Errors or timeouts: 0 of 20.
- Answers that came back as valid JSON: 9 of 20.
- Verdicts: 4 phishing, 13 suspicious, 3 legitimate.

| Scoring | Precision | Recall | F1 | FPR | Accuracy |
|---|---|---|---|---|---|
| Only "phishing" counts as a catch | 1.000 | 0.400 | 0.571 | 0.000 | 0.700 |
| "Suspicious" also counts | 0.588 | 1.000 | 0.741 | 0.700 | 0.650 |

So the agent hedges. It almost never calls something phishing when it isn't, but it labels most emails "suspicious", including 7 of the 10 legitimate ones. Right now the classifier on its own is a better triage signal than the agent's verdict.

## Tools-only mode (no LLM)

`desksentinel/triage.py` runs the DistilBERT classifier plus the URL and header checks without Ollama or the 7B model. Start the UI in that mode with:

```powershell
$env:DESKSENTINEL_MODE = "tools"
.\.venv\Scripts\python.exe -m desksentinel.app
```

- A phishing score of 0.5 or above is "phishing", the same threshold as the classifier numbers above. Below that it's "legitimate", unless the URL or header checks found a strong signal (one URL scoring 3 or more, or two or more header flags), in which case it's "suspicious". That override rule is a rule of thumb and hasn't been measured.
- The UI shows the classifier's raw phishing score, not a confidence percentage. It isn't a calibrated probability: some of the false positives in the failure cases above scored over 0.99.
- The classifier is loaded from `models/distilbert-phish`, or from `DESKSENTINEL_MODEL_DIR`, or from the Hub repo named in `DESKSENTINEL_MODEL_REPO`. With none of those, triage still runs on the URL and header checks and says the classifier wasn't loaded.
- Agent mode is still the default (`DESKSENTINEL_MODE=agent`).

## Docker

The image runs the tools-only app (DistilBERT classifier plus the URL and header checks) on CPU. It doesn't need Ollama or the 7B model.

> **Not built yet.** Docker isn't installed on the dev machine, so the image itself is untested. What I did run: `python -m desksentinel.app` with the same environment variables the image sets, which came up on a local port and answered requests, and the pinned `requirements-app.txt` resolves for Linux and Python 3.11. If the build breaks for you, that's a bug in this section.

Build and run, with the weights mounted. PowerShell on Windows:

```powershell
docker build -t desksentinel:cpu .
docker run --rm -p 7860:7860 -v "${PWD}\models\distilbert-phish:/app/models/distilbert-phish:ro" desksentinel:cpu
```

In `cmd.exe` use `%cd%` instead of `${PWD}`. On Linux or macOS use `$(pwd)/models/distilbert-phish`. Then open <http://localhost:7860>. `docker compose up --build` does the same thing using `docker-compose.yml`.

**Getting the classifier in.** Weights aren't in git, so pick one:

1. **Mount** `models/distilbert-phish` at `/app/models/distilbert-phish`, as above.
2. **Bake it in.** Copy the four weight and tokenizer files into `model-bake/distilbert-phish/` before building (see `model-bake/README.md`). That adds about 270 MB to the image, so keep that image local.
3. **Hub repo.** Set `DESKSENTINEL_MODEL_REPO=your-user/your-model-repo`. The app downloads it on first start. There's no such repo yet.

With none of these, the container still starts and triages on the URL and header checks alone, and the result says the classifier wasn't loaded.

**With Ollama (agent mode).** This builds the same image plus smolagents and sentence-transformers and points it at an Ollama server on the host:

```powershell
docker compose --profile agent up --build agent
```

The agent is on <http://localhost:7861>. It needs Ollama running on the host with `qwen2.5:7b` pulled, and reaches it at `host.docker.internal:11434`. If the connection is refused, start Ollama with `OLLAMA_HOST=0.0.0.0`. Mount the classifier here too: without it the agent falls back to downloading a large zero-shot model. Agent mode in the container is untested.

Settings, all environment variables: `DESKSENTINEL_MODE` (`tools` in the image, `agent` otherwise), `DESKSENTINEL_MODEL_DIR`, `DESKSENTINEL_MODEL_REPO`, `DESKSENTINEL_LLM`, `OLLAMA_BASE_URL`.

The image is CPU only and there's no GPU path. The 4.6 ms classifier latency in the results above was measured on the GPU; I haven't measured it on CPU.

## Hugging Face Space

`space/` holds a tools-only demo meant for a Hugging Face Space: the classifier plus the URL and header checks, with no LLM and no Ollama. **It isn't published and no weights have been uploaded.** The Space has to be created and pushed by hand.

Build the folder to push (this writes `space-build/`, which is gitignored, and doesn't touch the Hub):

```powershell
.\.venv\Scripts\python.exe space\make_space.py --model-repo your-user/your-model-repo
```

Use `--with-weights` instead to copy `models/distilbert-phish` into the folder, or `--no-model` for a URL-and-header-only Space. The folder has `app.py`, `README.md` with the Space metadata (Gradio SDK 6.33.0, Python 3.11, `suggested_hardware: cpu-basic`), a CPU-torch `requirements.txt`, and only the `desksentinel` modules the demo imports. Nothing from smolagents, Ollama or the KB goes in, and the tests check that.

To publish it:

1. Make a model repo and upload `config.json`, `model.safetensors`, `tokenizer.json` and `tokenizer_config.json` from `models/distilbert-phish`. The Space's `preload_from_hub` can't read private repos, so it has to be public. The training data is LGPL-3.0, so decide the model's license before uploading.
2. Create a Space with the Gradio SDK. **Check the plan first:** the Hub docs currently say Gradio and Docker Spaces need a paid plan to create (PRO for a personal account), and only static Spaces are free.
3. Run `make_space.py` with your model repo, and push the contents of `space-build/` to the Space repo.

I haven't run it on a real Space. I did run the built folder on its own, with the local weights, from a different directory with only that folder on the path, and it served the UI and returned verdicts. It shares `desksentinel/app.py` with the full app, which is why the UI there is the same.

## Sample input and output

This is the built-in test email from `desksentinel/agent.py` (synthetic), run through the agent on the dev machine:

```text
Subject: Urgent: verify your account

Click https://bit.ly/xyz123 to verify now.
```

The output, as returned:

```json
{
  "verdict": "suspicious",
  "confidence": 60,
  "indicators": ["urgent language", "click to verify"],
  "explanation": "The email contains urgent language and a click-to-verify link, which are common in phishing attempts. However, the URL is not flagged as suspicious.",
  "suggested_response": "Please be cautious when clicking on links in emails, especially those requesting urgent actions. Verify the legitimacy of the link by visiting the official website directly."
}
```

The run took about 21 seconds. It also shows one of the problems listed below: the URL checker does flag `bit.ly` as a shortener, but the agent's explanation says the URL wasn't flagged.

## Limitations

- **Noisy, older labels.** The dataset mixes general spam (loan offers, stock pumps, pharmacy ads) into the "phishing" class. Much of the "legitimate" side is early-2000s mailing list and corporate email. The classifier is partly learning "spam vs. not spam."
- **In-distribution numbers only.** The test split comes from the same dataset as training. Accuracy on current phishing, or on a particular company's inbox, hasn't been measured and will probably be lower.
- **Bodies only.** The dataset has no headers, so the header parser isn't covered by any of the numbers above. In at least one eval run the agent made up example headers and analyzed those.
- **The agent is slow and unreliable.** It takes about 30 s per email on average, returns valid JSON less than half the time, and over-flags legitimate mail as suspicious. It also doesn't always use what its tools report.
- **Tiny knowledge base.** Retrieval works over 4 chunks of notes, and its quality hasn't been measured.
- **Local GPU assumed.** The full agent needs Ollama and about 5 GB of VRAM. There is no public demo yet.

## Handling suspicious messages safely

- Don't open links or attachments from emails you're testing. DeskSentinel never fetches URLs; the URL checker only reads the text.
- Use public or synthetic data. Don't paste real user mail into eval sets or commit it to the repo.
- Report excerpts go through `eval/sanitize.py`, which redacts URLs, email addresses, phone numbers and long digit strings, then truncates the text. It doesn't catch everything (street addresses get through), so review excerpts before sharing them.
- `.env`, model weights and the dataset split files are gitignored.

## Project layout

```
desksentinel/
  app.py               Gradio UI (agent or tools-only mode)
  triage.py            no-LLM triage: classifier + URL/header checks
  render.py            formats a triage result for the UI
  agent.py             smolagents agent, Ollama wiring, triage_email()
  classifier.py        DistilBERT fine-tuning
  data.py              dataset download, cleaning, seeded splits
  tools/
    url_checker.py     URL rules
    header_parser.py   header checks
    kb_search.py       KB retrieval
data/
  kb/                  knowledge base notes
  DATASET.md           dataset source, license, handling
  split_manifest.json  split sizes and hashes
eval/
  evaluate_classifier.py   test-split metrics, baseline, latency, failure cases
  triage_latency.py        end-to-end agent run on a small sample
  metrics.py, sanitize.py, baseline.py
  results/             committed reports
tests/                 pytest tests (tools, metrics, splits, sanitizer)
Dockerfile, docker-compose.yml   container for the tools-only app
space/                 Hugging Face Space template and builder (make_space.py)
requirements-app.txt, requirements-agent.txt   what the image installs
model-bake/            optional: drop weights here to bake them into the image
```

## Roadmap

1. **Prompt and JSON hardening.** Use structured output for the agent's final answer, tell it when to use "suspicious", and feed the classifier score in directly. Then rerun the 20-email eval and work toward a bigger one.
2. **Hugging Face Space demo.** The tools-only Space is built from `space/` (see above) but not published yet. It needs a model repo on the Hub and a plan that allows a Gradio Space.
3. **Better data.** Add a recent, cleaner phishing set and an out-of-distribution test set, and grow the knowledge base enough that retrieval can be measured.

## License

The code is MIT licensed, see [`LICENSE`](LICENSE). The training data is a separate matter: `zefang-liu/phishing-email-dataset` is LGPL-3.0, and this repo does not redistribute it. `data/splits/` is gitignored, and `python -m desksentinel.data` downloads the dataset from the Hub at the pinned revision.
