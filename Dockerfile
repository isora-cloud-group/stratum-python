# ==============================================================================
# STRATUM-PYTHON — Agnostic Enterprise Workload Container Builder
# Hardened for Stratum Sovereign Multi-Tenant Architecture
# ==============================================================================
#
# Component ......... python-workload
# Function .......... Multi-stage hardened Python runtime with unprivileged
#                     execution, signal forwarding via Tini, non-root virtualenv,
#                     and immutable rootfs compatibility.
# Revision .......... 3.0.0
# Status ............ Production
# ==============================================================================

ARG PYTHON_BASE_TAG=3.12-slim

# ------------------------------------------------------------------------------
# Stage 1: Build Dependencies & Compile Wheels
# ------------------------------------------------------------------------------
FROM python:${PYTHON_BASE_TAG} AS builder

WORKDIR /build

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# hadolint ignore=DL3013
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# Install core baseline packages (FastAPI, Uvicorn, psycopg2, redis RESP client, Celery)
COPY src/requirements.txt /build/src/requirements.txt
RUN pip install --no-cache-dir -r /build/src/requirements.txt

# ------------------------------------------------------------------------------
# Stage 2: Hardened Runtime Container
# ------------------------------------------------------------------------------
FROM python:${PYTHON_BASE_TAG} AS runner

WORKDIR /app/src

ENV DEBIAN_FRONTEND=noninteractive \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_PORT=8000 \
    PORT=8000 \
    TZ=UTC

# Install runtime dependencies and Tini process supervisor
# hadolint ignore=DL3008
RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    curl \
    libpq5 \
    procps \
    && rm -rf /var/lib/apt/lists/*

# Create unprivileged application user with explicit home directory
RUN groupadd -g 1000 appuser && \
    useradd -u 1000 -g appuser -d /app -s /bin/bash appuser

# Copy isolated virtual environment and immutable application source code
COPY --from=builder --chown=appuser:appuser /opt/venv /opt/venv
COPY --chown=appuser:appuser src/ /app/src/

RUN chown appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f -s "http://127.0.0.1:${APP_PORT:-8000}/health" || curl -f -s "http://127.0.0.1:${APP_PORT:-8000}/" || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["sh", "-c", "if [ -n \"$PYTHON_ENTRYPOINT\" ]; then exec $PYTHON_ENTRYPOINT; elif [ -f /app/src/main.py ]; then exec uvicorn main:app --host 0.0.0.0 --port \"${APP_PORT:-8000}\"; else echo '[Stratum-Python] Waiting for application code in /app/src/...' && exec tail -f /dev/null; fi"]
