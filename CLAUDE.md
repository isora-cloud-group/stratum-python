# CLAUDE.md — Stratum-Python Guidelines & Architecture Directives

> **«Aislamiento por diseño, no por disciplina»** — *(“Isolation by design, not by discipline”)*

## Repository Overview
`stratum-python` provides an enterprise-ready boilerplate for **Python 3.12+ (FastAPI / Django / Celery)** workloads operating as a pure **Tier 3 Consumer Workload** inside the **Stratum Sovereign Multi-Tenant Architecture**.

## Architectural Constraints
1. **Network Boundary:**
   - Attached strictly to `stratum_${TENANT_ORG}_internal`.
   - Never exposes host ports; ingress is terminated at the organization Nginx router.
2. **Persistence & Cache:**
   - PostgreSQL: Connected via Split-Horizon proxy `stratum-database-nginx:5432`.
   - Redis: Dedicated sovereign local container (`redis:6379`) for caching and Celery queues.
3. **Container Hardening:**
   - Multi-stage build on Python 3.12-slim.
   - Non-root user execution (`appuser`).
   - Tini init process.
   - `cap_drop: [ALL]`, `no-new-privileges: true`.

## Attribution & Legal
- **Author & Copyright:** Sandra Gabriela Puerto Torres / Isora Cloud Group
- **License:** Apache License, Version 2.0 (Apache-2.0)
- **Version:** 1.0.0
