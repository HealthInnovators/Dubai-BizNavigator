# Optimized multi-stage Dockerfile for Scheduled UAE Regulatory Monitoring Workers
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY config ./config
RUN uv sync --frozen --no-dev

FROM python:3.12-slim AS runner

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    LANGSMITH_TRACING=false \
    LANGSMITH_OTEL_ENABLED=false

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /bin/bash monitoruser

COPY --from=builder --chown=monitoruser:monitoruser /app/.venv /app/.venv
COPY --from=builder --chown=monitoruser:monitoruser /app/app /app/app
COPY --from=builder --chown=monitoruser:monitoruser /app/config /app/config
COPY --from=builder --chown=monitoruser:monitoruser /app/pyproject.toml /app/pyproject.toml

USER monitoruser

HEALTHCHECK --interval=60s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import os, time; st=os.stat('/tmp/dbn_worker_heartbeat'); assert time.time()-st.st_mtime < 86400" || exit 1

CMD ["python", "-m", "app.workers.runner", "--task", "regulatory_monitor", "--loop"]
