# DeskSentinel: Gradio UI with the DistilBERT classifier and the URL/header checks.
# CPU only, no LLM by default. See the Docker section of the README.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_SERVER_PORT=7860 \
    GRADIO_ANALYTICS_ENABLED=False \
    HF_HOME=/home/app/.cache/huggingface \
    DESKSENTINEL_MODE=tools

RUN useradd --create-home --uid 1000 app
WORKDIR /app

# CPU torch comes from PyTorch's index, everything else from PyPI.
COPY requirements-app.txt requirements-agent.txt ./
RUN pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r requirements-app.txt

# Agent mode needs smolagents and sentence-transformers. Off by default.
ARG WITH_AGENT=0
RUN if [ "$WITH_AGENT" = "1" ]; then pip install -r requirements-agent.txt; fi

COPY desksentinel ./desksentinel
COPY data/kb ./data/kb

# Weights are not in git. Either mount them at /app/models/distilbert-phish, set
# DESKSENTINEL_MODEL_REPO to a Hub repo, or put distilbert-phish/ in model-bake/
# before building to bake it into the image (model-bake/README.md has the details).
COPY model-bake/ ./models/

RUN chown -R app:app /app
USER app

EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:7860/', timeout=3)"

CMD ["python", "-m", "desksentinel.app"]