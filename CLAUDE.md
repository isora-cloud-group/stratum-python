# CLAUDE.md — Stratum-Python Guidelines & Architecture Directives

> **«Aislamiento por diseño, no por disciplina»** — *(“Isolation by design, not by discipline”)*

## Repository Overview
`stratum-python` packages an enterprise-grade, hardened **Python 3.12+ (FastAPI / Django / Flask / Celery)** microservice suite for the **Stratum Sovereign Multi-Tenant Architecture**. It operates as an isolated **Consumer Workload (Tier 3)**.

## Architectural Constraints
1. **Network Boundary:**
   - Attached strictly to `stratum_${TENANT_ORG}_internal`.
   - Never exposes host ports in production; ingress is terminated at the organization Nginx router (`stratum-org`).
2. **Persistence & In-Memory Layer:**
   - **Production Mode:**
     * PostgreSQL: Relational persistence consumed via split-horizon proxy at `stratum-database-nginx:5432`.
     * Redis: In-memory cache & Celery task bus consumed via sovereign tenant Redis `redis:6379`.
   - **Standalone Mode (`--profile standalone`):**
     * Emulates persistence locally using dedicated PostgreSQL 16 and Redis 7 containers.
3. **Hardening & Performance:**
   - Multi-stage build eliminating compilers in runtime container.
   - Non-root `appuser` (UID 1000) execution with home directory in `/app`.
   - Tini process manager for signal forwarding and graceful shutdown.
   - Decoupled `worker` service for Celery background tasks (`--profile worker`).
   - `tmpfs` on `/tmp` for volatile operations.
   - Security constraints: `no-new-privileges: true`, `cap_drop: [ALL]`, and strict resource quotas (`pids: 200`).

## Validation Commands
```bash
# Validate Docker Compose configuration:
cp .env.example .env
docker compose config --quiet

# Build hardened Python image:
docker compose build app

# Start in production mode (requires stratum-org & stratum-core):
docker compose up -d

# Start in standalone mode (local development / testing):
docker compose --profile standalone up -d

# Check container health and status:
docker compose ps
docker compose logs -f app
```

## Attribution & Legal
- **Author & Platform Architecture:** Sandra Gabriela Puerto Torres / Isora Cloud Group
- **License:** Apache License, Version 2.0 (Apache-2.0)
- **Version:** 2.0.0
