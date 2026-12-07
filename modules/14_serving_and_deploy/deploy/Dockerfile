# syntax=docker/dockerfile:1
#
# TEMPLATE for the "Acme Support Assistant" service (README section 9 explains every line).
# Assumed repo layout:  pyproject.toml, uv.lock, src/ask_service/{__init__,app,main}.py
# NOT built or run while writing this course (no docker here): check the pinned tags yourself.

# ---------- stage 1: build the virtualenv -------------------------------------------------
FROM python:3.12-slim-bookworm AS builder

# uv, copied from its official image. Pin an exact tag (and check it exists) -- never :latest.
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Dependencies first: this layer is rebuilt only when pyproject.toml or uv.lock change.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Then the code. --no-editable installs the project INTO the venv, so stage 2 needs only .venv.
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable

# ---------- stage 2: the small image that actually ships -----------------------------------
FROM python:3.12-slim-bookworm AS runtime

# An unprivileged user: a bug in the app should not be root inside the container.
RUN groupadd --system app \
    && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
COPY --from=builder /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER app
EXPOSE 8000

# slim images have no curl: use Python itself. /healthz never calls Claude (liveness only).
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"]

# Secrets (ANTHROPIC_API_KEY, SERVICE_API_KEYS) arrive as RUNTIME environment variables.
# --proxy-headers: trust X-Forwarded-* from the load balancer. No --reload in production.
CMD ["uvicorn", "ask_service.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
