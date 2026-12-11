# Image for the `sentiment` service: CPU-only torch, transformers and feedparser.
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /uvx /bin/

# HF_HOME points at a named volume so the model is downloaded once and survives rebuilds.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/models

WORKDIR /app

# uv.lock resolves torch to the CPU wheel index on Linux, so no CUDA libraries are pulled.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --group sentiment

COPY . .

VOLUME ["/models"]
CMD ["sh", "-c", "exec rq worker --url \"$REDIS_URL\" sentiment"]
