"""Gradio UI: paste an email, get a verdict.

Two modes, picked with DESKSENTINEL_MODE or build_demo(mode):

  agent  the smolagents + Ollama agent (needs Ollama and the 7B model). Default.
  tools  no LLM: DistilBERT classifier plus the URL and header checks.
         This is what the Docker image and the Hugging Face Space run.
"""
from __future__ import annotations

import os

import gradio as gr

from desksentinel.render import format_result

DEMO_EMAIL = """From: IT Support <it-support@yourcompany.com>
Reply-To: helpdesk@yourcompany-support.net
Subject: URGENT: Password expires today

Your password expires in 24 hours. Click here to keep your account active:
http://yourcompany-secure-login.tk/reset

- IT Department
"""

MODES = ("agent", "tools")

INTROS = {
    "agent": ("# DeskSentinel\n"
              "Paste a suspicious email below. The agent checks headers, URLs, a fine-tuned "
              "classifier and a small knowledge base, then gives a verdict and a draft reply. "
              "It runs a local 7B model through Ollama, so expect it to take about 30 seconds."),
    "tools": ("# DeskSentinel (tools-only)\n"
              "Paste a suspicious email below. A fine-tuned DistilBERT classifier and the URL and "
              "header checks give a verdict and a draft reply. There is no LLM in this mode. "
              "The classifier was trained on an older public dataset, so treat the result as a "
              "first pass, not a final answer."),
}


def run_triage(raw_email: str, mode: str) -> dict:
    raw_email = raw_email or DEMO_EMAIL
    if mode == "agent":
        from desksentinel.agent import triage_email  # pulls in smolagents; only needed here

        return triage_email(raw_email)
    from desksentinel.triage import quick_triage

    return quick_triage(raw_email)


def build_demo(mode: str | None = None) -> gr.Blocks:
    mode = mode or os.environ.get("DESKSENTINEL_MODE", "agent")
    if mode not in MODES:
        raise ValueError(f"DESKSENTINEL_MODE must be one of {MODES}, got {mode!r}")

    def triage(raw_email: str):
        return format_result(run_triage(raw_email, mode))

    with gr.Blocks(title="DeskSentinel: phishing triage") as demo:
        gr.Markdown(INTROS[mode])
        email_in = gr.Textbox(label="Raw email (headers + body)", lines=14,
                              placeholder="Paste the full email source here...", value=DEMO_EMAIL)
        go = gr.Button("Triage", variant="primary")
        verdict_out = gr.Markdown(label="Verdict")
        response_out = gr.Textbox(label="Suggested response", lines=8)
        go.click(triage, inputs=email_in, outputs=[verdict_out, response_out], api_name="triage")
    return demo


if __name__ == "__main__":
    build_demo().launch()