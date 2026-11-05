# Application Source Code Directory (src/)

This directory is intended to host the source code for your enterprise Python applications (FastAPI, Django, Flask, Celery, etc.) operating as a **Tier 3 Consumer Workload** within the Stratum Sovereign Multi-Tenant Architecture.

---

## 1. Usage Patterns

### Mode 1: Direct Repository Clone / CI/CD Pipeline
Your CI/CD pipeline or deployment automation checks out your application repository into this `src/` directory.

### Mode 2: Dependency Resolution
Place `requirements.txt` or `pyproject.toml` in `src/`. The container automatically installs dependencies into an isolated virtual environment (`/opt/venv`).

### Mode 3: Configurable Entrypoint
Configure the `PYTHON_ENTRYPOINT` variable in your `.env` file (e.g., `uvicorn main:app --host 0.0.0.0 --port 8000` or `gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app --bind 0.0.0.0:8000`).

---

## 2. Integrated Starter Probes

| Endpoint | Method | Description |
|:---|:---:|:---|
| `/` | `GET` | Service identity, revision, uptime, and tenant metadata. |
| `/health` | `GET` | Health check verifying database and Redis connectivity. |
| `/ready` | `GET` | Readiness probe for Layer 7 boundary routers. |
| `/docs` | `GET` | Interactive OpenAPI (Swagger) documentation (FastAPI mode). |
