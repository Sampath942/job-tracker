# syntax=docker/dockerfile:1

# Both stages must use the same Python image: the virtual environment built
# in the first stage links to this exact interpreter.
ARG PYTHON_IMAGE=python:3.14-slim-bookworm

# ---------------------------------------------------------------------------
# Builder: install the locked production dependencies into /app/.venv
# ---------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS builder

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# Only the dependency files are needed here, so code changes don't
# invalidate this (slow) layer.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev --no-install-project

# ---------------------------------------------------------------------------
# Runtime: just the interpreter, the virtual environment and the app code
# ---------------------------------------------------------------------------
FROM ${PYTHON_IMAGE} AS runtime

RUN groupadd --system app \
    && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

COPY main.py alembic.ini ./
COPY alembic ./alembic
COPY internal ./internal

ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Cloud hosts handle HTTPS in a proxy and forward plain HTTP. Trusting the
# proxy's headers keeps the app's redirects on https://. The proxy's address is
# not fixed, hence "*"; this is fine while nothing relies on the client's IP.
ENV FORWARDED_ALLOW_IPS="*"

USER app

EXPOSE 8000

# Configuration comes from environment variables, listed in .env.example (no
# .env file is copied into the image). Hosts such as Render and Cloud Run choose
# the port through PORT. "exec" lets uvicorn receive the stop signal directly.
CMD ["sh", "-c", "exec uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
