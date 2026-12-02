# syntax=docker/dockerfile:1
# Multi-stage build: "builder" installs deps with uv; the final image only gets the .venv + code.

# ---------- 1. builder ----------
FROM python:3.14-slim AS builder

# uv binary from its official image (no pip install needed)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Install dependencies FIRST, using only the lock files. This layer is cached and only
# rebuilt when pyproject.toml / uv.lock change (like COPY package*.json + npm ci).
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

# Then the app code (changes often, so it comes last)
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

# ---------- 2. runtime ----------
FROM python:3.14-slim

# Don't run as root inside the container
RUN useradd --create-home --uid 1000 appuser
WORKDIR /app
COPY --from=builder --chown=appuser:appuser /app /app

# Use the venv's python/uvicorn/alembic without "activate"
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

USER appuser
EXPOSE 8000

# Run migrations, then start the server.
# --proxy-headers: trust X-Forwarded-For from a load balancer (real client IP for rate limits).
# Several worker processes in production: add --workers 4 (or run several containers).
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
