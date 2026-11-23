# Application Source Code Directory (src/)

This directory hosts source code for enterprise Python applications (FastAPI, Django, Flask, Celery, etc.) operating as a **Tier 3 Consumer Workload** within the Stratum Sovereign Multi-Tenant Architecture.

---

## 1. Usage Patterns

### Mode 1: Immutable Build Copy (Production)
Production containers (`delegated`, `isolated`) bake `src/` into `/app/src` at image build time and run with `read_only: true` and zero host bind mounts.

### Mode 2: Local Read-Only Mount (`test`)
In `--profile test`, `./src:/app/src:ro` is mounted read-only into `app-test` so local code changes are reflected without allowing container processes to mutate host source files.

### Mode 3: Dependency Resolution & Entrypoints
Place runtime dependencies in `src/requirements.txt` (installed into `/opt/venv` in the multi-stage `Dockerfile`).
Configure `PYTHON_ENTRYPOINT` and `PYTHON_WORKER_ENTRYPOINT` in `.env` (default worker: `celery -A main.celery_app worker --without-gossip --without-mingle --without-heartbeat --loglevel=info`).

---

## 2. Integrated Starter Probes

| Endpoint | Method | Description |
|:---|:---:|:---|
| `/` | `GET` | Service identity, project, revision (`3.1.0`), uptime, and Valkey/PostgreSQL/Celery driver status. |
| `/health` | `GET` | Health check verifying PostgreSQL (`psycopg2`) and Valkey 8.1 (`RESP` client) connectivity (sanitized when `APP_ENV=production`). |
| `/ready` | `GET` | Readiness probe for Layer 7 `nginx-org-boundary` router upstreams. |
| `/docs` | `GET` | OpenAPI (Swagger) documentation (automatically disabled when `APP_ENV=production`). |
