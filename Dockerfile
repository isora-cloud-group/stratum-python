# ==============================================================================
# STRATUM-PYTHON — Agnostic Workload Container Builder
# Hardened for Stratum Sovereign Multi-Tenant Architecture
# ==============================================================================
# Stratum provides the container runtime, hardening, and network boundary.
# Application code and dependencies are placed into src/ by the developer or CI/CD.

ARG PYTHON_IMAGE_TAG=3.12-slim
FROM python:${PYTHON_IMAGE_TAG} AS runner
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    curl \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Create unprivileged application user
RUN groupadd -g 1000 appuser && \
    useradd -u 1000 -g appuser -s /bin/false appuser

# Set up isolated virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

# Copy application source code from src/
COPY --chown=appuser:appuser src/ ./src/

# Install dependencies if developer provided requirements.txt in src/
RUN if [ -f src/requirements.txt ]; then \
        pip install --no-cache-dir --upgrade pip && \
        pip install --no-cache-dir -r src/requirements.txt; \
    fi

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://127.0.0.1:8000/health || curl -f http://127.0.0.1:8000/ || exit 0

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["sh", "-c", "if [ -n \"$PYTHON_ENTRYPOINT\" ]; then cd src && $PYTHON_ENTRYPOINT; elif [ -f src/main.py ]; then cd src && python main.py; else echo '[Stratum-Python] Waiting for application code in src/...' && tail -f /dev/null; fi"]
