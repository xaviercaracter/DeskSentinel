"""Hugging Face Space entrypoint: tools-only, no LLM and no Ollama.

It runs the DistilBERT classifier plus the URL and header checks. space/make_space.py
copies this file, the desksentinel modules it needs, and the Space metadata into a
folder you can push to a Space repo.
"""
import os

# make_space.py replaces this with the Hub repo that holds the classifier. If it was
# left alone, the app looks for models/distilbert-phish next to this file instead.
MODEL_REPO = "__MODEL_REPO__"
if not MODEL_REPO.startswith("__"):
    os.environ.setdefault("DESKSENTINEL_MODEL_REPO", MODEL_REPO)

from desksentinel.app import build_demo  # noqa: E402  (after the environment is set)

demo = build_demo("tools")

if __name__ == "__main__":
    demo.launch()