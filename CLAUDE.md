# CLAUDE.md — Stratum-Python Guidelines & Architecture Directives

> **«Aislamiento por diseño, no por disciplina»** — *(“Isolation by design, not by discipline”)*

## Repository Overview
`stratum-python` packages a hardened **Python 3.12+ (FastAPI / Django / Flask / Celery)** microservice suite for the **Stratum Sovereign Multi-Tenant Architecture** operating as a **Tier 3 Consumer Workload**.

## Architectural Constraints (v3.0.0)
1. **Explicit Compose Profiles (Zero Unprofiled Services):**
   - Every service MUST declare explicit `profiles:` (`multi-org`, `multi-org-worker`, `multi-org-dedicated`, `unique-org`, `unique-org-dedicated`, `standalone`). Legacy `all` is forbidden.
   - Shared logic uses YAML anchors (`x-defaults`, `x-app-common`, `x-worker-common`).
2. **Linux Kernel Network Namespace Separation:**
   - `multi-org`: `app-multi-org` and `worker-multi-org` attach ONLY to `tenant_network` (`stratum_${TENANT_ORG}_internal`, `external: true`).
   - `unique-org`: `app-unique-org` attaches ONLY to `stratum_applications` (`external: true`) with alias `app-${APP_PROJECT:-python}` and optional `CACHE_PASSWORD=${CACHE_PASSWORD:-}`.
   - `multi-org-dedicated` / `unique-org-dedicated`: Web service is dual-homed (`tenant_network` or `stratum_applications` + `app_internal`); `worker`, `postgres`, and `valkey` attach **exclusively** to `app_internal` (`internal: true`, `enable_ipv6: false`).
   - `standalone`: `worker`, `postgres`, and `valkey` stay strictly confined to `app_internal` (`internal: true`); `app-standalone` attaches to `app_internal` + `standalone_local` (`enable_icc=false`) so Docker binds `127.0.0.1:${APP_LOCAL_PORT:-8000}:8000` with `./src:/app/src:ro`.
   - Never declare `internal: true` on `external: true` networks.
   - `docker-compose.outbound.yml` attaches ONLY production web services to `stratum_outbound` (`external: true`); never workers, engines, or `standalone`.
3. **Zero Public Ports & Shared Responsibility:**
   - Never publish ports on `0.0.0.0`, `::`, or public interfaces (`ADR-0007`).
   - Document Shared Responsibility for intra-network lateral risk inside `tenant_network` / `stratum_applications` and describe isolation as Linux kernel network namespaces + `DOCKER-USER` (never "physical isolation").
4. **Valkey 8.1 ACL & Pinned Images (No `:latest`):**
   - Pinned via `.env.example` / `ARG`: `PYTHON_IMAGE=stratum-python`, `PYTHON_IMAGE_TAG=3.12-slim`, `PYTHON_BASE_TAG=3.12-slim`, `POSTGRES_IMAGE=postgres`, `POSTGRES_VERSION=16-alpine`, `STRATUM_CACHE_IMAGE=valkey/valkey`, `STRATUM_CACHE_VERSION=8.1-alpine`.
   - Dedicated `valkey` runs as `user: "999:1000"`, `read_only: true`, `--aclfile /tmp/users.acl` (`0600`), `REDISCLI_AUTH` healthcheck, and `--maxmemory-policy allkeys-lru`. Dedicated `postgres` enforces `scram-sha-256`.
   - Celery entrypoint is `celery -A main.celery_app worker --loglevel=info` with `redis>=6.4.0,<9.0.0` + `celery[redis]`.
5. **Runtime Hardening & Uniform Contract:**
   - All `app-*` and `worker*` run `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, `noexec` `/tmp`, `memswap_limit`, non-root `appuser` (`1000:1000`), and Tini PID 1. Production containers carry baked `/app/src` with zero `:rw` host mounts.
   - `src/main.py` accepts uniform (`DB_NAME`, `DB_USER`, `CACHE_*`) and legacy (`DB_DATABASE`, `DB_USERNAME`, `REDIS_*`) env vars, disables `/docs`/`/redoc` in production, sanitizes `/health`, and URL-encodes `CACHE_PASSWORD` in Celery URIs.

## Validation Commands
```bash
# Validate all 5 profiles + outbound override:
for p in multi-org multi-org-dedicated unique-org unique-org-dedicated standalone; do
  docker compose --env-file .env.example --profile "$p" config --quiet
done
docker compose --env-file .env.example -f docker-compose.yml -f docker-compose.outbound.yml --profile unique-org config --quiet

# Build & run unit tests inside hardened container:
docker compose --env-file .env.example --profile standalone build app-standalone
docker run --rm --read-only --tmpfs "/tmp:size=64m,mode=1777,nosuid,nodev,noexec" \
  -v "$PWD:/workspace:ro" -w /workspace -e HOME=/tmp -e PYTHONPATH=/tmp/testdeps:/workspace \
  stratum-python:3.12-slim sh -c "pip install --no-cache-dir --target /tmp/testdeps httpx >/dev/null && python -m unittest discover -s tests -v"
```

## Attribution & Legal
- **Author & Copyright:** Sandra Gabriela Puerto Torres (SGPT) / Isora Cloud Group
- **AI Engineering:** Google Antigravity AI · DeepSeek
- **License:** Apache License, Version 2.0 (Apache-2.0) — see `THIRD-PARTY-NOTICES.md`
- **Version:** 3.0.0
