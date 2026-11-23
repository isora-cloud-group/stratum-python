# Changelog — Stratum-Python (Python Enterprise Workload)

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [3.1.0] - 2026-11-22

### Added
- **Three Exclusive Modes & Mode-Scoped Workers (`ADR-0006`):** Refactored `docker-compose.yml` to `delegated` (`app-delegated`, `delegated-worker`), `isolated` (`app-isolated`, `isolated-worker`, dedicated `postgres` + `valkey`), and `test` (`app-test` loopback `127.0.0.1:${APP_LOCAL_PORT:-8000}:8000`, `test-worker`). Updated `docker-compose.outbound.yml` with explicit `profiles:` on `app-delegated` / `app-isolated`.
- **Valkey 8.1 Prefix-Scoped ACLs & Celery Confinement (`src/main.py`):** Added `CACHE_USER` (`REDIS_USERNAME`) and `CACHE_PREFIX` (`REDIS_PREFIX`) authentication/prefixing, Celery `broker_transport_options={"global_keyprefix": CACHE_PREFIX}`, `result_backend_transport_options`, `worker_enable_remote_control=False`, `worker_send_task_events=False`, and worker flags `--without-gossip --without-mingle --without-heartbeat`. Dedicated `valkey` enforces `user default off`, `user healthcheck -@all +ping`, and prefix-scoped app ACL rules.
- **1:1 Env Parity & Runtime Test Coverage:** Updated `.env.example` (`APP_TEST_NETWORK`, `CACHE_USER`, `CACHE_PREFIX`, `VALKEY_HEALTHCHECK_PASSWORD`, `PYTHON_IMAGE_TAG=3.1.0`), added `AUDITORIA*.md` to `.gitignore`, updated `tests/test_api.py` and `.github/workflows/ci.yml` (`actionlint`, `test` smoke test + Celery task ping over Valkey ACLs).

### Removed
- Retired legacy profiles (`multi-org*`, `unique-org*`, `standalone`, `all`), `stratum_applications`, and `STRATUM_APPLICATIONS_NETWORK`.

---

## [3.0.0] - 2026-11-22

### Added
- **5-Scenario Explicit Compose Profiles (`docker-compose.yml`):**
  * Replaced unprofiled `app` and legacy `all` profile with explicit profiles across all services: `multi-org` (`+ multi-org-worker`), `multi-org-dedicated`, `unique-org`, `unique-org-dedicated`, and `standalone`.
  * Consolidated shared definitions under YAML anchors (`x-defaults`, `x-app-common`, `x-worker-common`).
- **Private Dedicated App Network (`app_internal`):**
  * Added `stratum_${APP_PROJECT:-python}_internal` (`driver: bridge`, `internal: true`, `enable_ipv6: false`) isolating dedicated `postgres`, `valkey`, and `worker` containers away from shared `tenant_network` and `stratum_applications`.
- **Optional Outbound Override (`docker-compose.outbound.yml`):**
  * Added opt-in override (off by default) attaching exclusively production web services (`app-multi-org`, `app-unique-org`, `app-multi-org-dedicated`, `app-unique-org-dedicated`) to `stratum_outbound` (`external: true`).
- **Supply Chain & Governance Tooling:**
  * Added `.dockerignore`, `renovate.json`, `THIRD-PARTY-NOTICES.md`, `tests/__init__.py`, and expanded `.github/workflows/ci.yml` with `actionlint`, `hadolint`, `gitleaks`, `trivy`, 5-profile + outbound Compose validation matrix, `pytest` unit tests, and live stack smoke tests.

### Changed
- **Valkey 8.1 Migration (BSD-3-Clause, ADR-0005):**
  * Replaced `redis:7-alpine` with `valkey/valkey:8.1-alpine` running as non-root `user: "999:1000"`, `read_only: true`, `--aclfile /tmp/users.acl` (`chmod 600`) disabling `ACL`, `CONFIG`, `MODULE`, `DEBUG`, `SHUTDOWN`, `SAVE`, `BGSAVE`, `BGREWRITEAOF`, `REPLICAOF`, and `SLAVEOF`, `--maxmemory-policy allkeys-lru`, `REDISCLI_AUTH` healthcheck, and `VALKEY_MAXMEMORY=192mb` safely below `VALKEY_MEM_LIMIT=256M`.
- **PostgreSQL 16 Hardening:**
  * Enforced `password_encryption=scram-sha-256`, `POSTGRES_INITDB_ARGS`, `read_only: true`, `cap_drop: [ALL]`, and `tmpfs` `/tmp` + `/var/run/postgresql` on dedicated `postgres`.
- **Uniform Tier 3 Environment Contract (`.env.example` & `src/main.py`):**
  * Standardized `APP_PROJECT`, `TENANT_ORG`, `APP_PORT`, `APP_LOCAL_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSLMODE`, `CACHE_HOST`, `CACHE_PORT`, `CACHE_PASSWORD` with backward-compatible fallback in `src/main.py` for `DB_DATABASE`, `DB_USERNAME`, `REDIS_*`.
  * Pinned all images with zero `:latest` tags (`PYTHON_IMAGE=stratum-python`, `PYTHON_IMAGE_TAG=3.12-slim`, `PYTHON_BASE_TAG=3.12-slim`, `POSTGRES_IMAGE=postgres`, `POSTGRES_VERSION=16-alpine`, `STRATUM_CACHE_IMAGE=valkey/valkey`, `STRATUM_CACHE_VERSION=8.1-alpine`).
- **Documentation Alignment:**
  * Transitioned terminology from "Zero Host Ports" to **"Zero Public Ports"** (`ADR-0007`), documented Linux kernel network namespace + `DOCKER-USER` isolation, Shared Responsibility, and mandatory queue-drain instructions prior to Valkey migration.

### Fixed
- **Celery Worker Entrypoint & Dependencies (`PY-01`, `src/requirements.txt`):**
  * Fixed `PYTHON_WORKER_ENTRYPOINT` from `celery -A main worker` (which collided with FastAPI's `app` instance) to `celery -A main.celery_app worker --loglevel=info`.
  * Aligned `src/requirements.txt` (`redis>=6.4.0,<9.0.0`, `celery[redis]>=5.3.6,<6.0.0`) so Kombu 5.7+ RESP transport initializes cleanly against Valkey 8.1.
  * Added dedicated Celery/RQ `healthcheck:` on `x-worker-common` so workers no longer inherit HTTP `:8000/health`.
- **Security Hardening (`PY-02`, `PY-03`, `PY-05`):**
  * Enforced `read_only: true`, `memswap_limit`, and `noexec` `/tmp` across all `app-*` and `worker*` services; removed production `./src:/app/src:rw` bind mount (immutable build code in prod, `:ro` in `app-standalone`); removed duplicate `init: true` where `tini` entrypoint runs in `Dockerfile`.
  * Disabled `/docs`, `/redoc`, and `/openapi.json` when `APP_ENV=production`, sanitized `/health` error responses, and URL-encoded `CACHE_PASSWORD` via `urllib.parse.quote_plus` in Celery broker URIs.

---

## [2.0.0] - 2026-11-05

### Added
- **Full Parity with Stratum Sovereign Architecture v2.0:**
  * Upgraded workload from legacy v1.0.0 to enterprise Tier 3 standard.
- **Dual Operational Modes:**
  * **Production Mode:** Integrates directly with `stratum-org` boundary router and `stratum-core` PostgreSQL 16 L4 persistence proxy.
  * **Standalone Mode (`--profile standalone`):** Emulates persistence locally with dedicated PostgreSQL 16 (`postgres:16-alpine`) and Redis 7 (`redis:7-alpine`) containers with full network alias parity (`stratum-database-nginx`, `redis`).
- **Decoupled Asynchronous Worker (`worker`):**
  * Added optional dedicated background task service running Celery or RQ (`--profile worker`, `--profile all`).
- **Production Starter Application (`src/main.py`):**
  * Bundled resilient FastAPI starter with `/`, `/health`, and `/ready` endpoints verifying PostgreSQL and Redis connectivity, preventing startup crash loops when `src/` is first mounted.
- **Multi-Stage Container Hardening (`Dockerfile`):**
  * Isolated wheel compilation in `builder` stage; runtime container runs without compilers (`gcc`, `make`) to minimize attack surface.
  * Enforced non-root `appuser` (UID 1000) ownership of `/opt/venv` and `/app`.
  * Used `exec` in shell commands to ensure POSIX signals (`SIGTERM`) propagate directly from Tini to Python for graceful connection draining.
- **Volatile Storage & Sandboxing:**
  * Added in-memory volatile scratch disk (`tmpfs: /tmp`) mounted with `nosuid,nodev,exec`.
  * Enforced process creation quotas (`pids: 200`) to mitigate fork bombs.
- **Internationalization:**
  * Replaced hardcoded Colombia timezone with international standard `TZ=UTC`.
- **Automated Specification Validation:**
  * Integrated with platform-wide `tests/validate_specs.py` and GitHub Actions CI.
- **Comprehensive Documentation & Architecture Diagrams:**
  * Complete rewrite of `README.md` and `docs/MANUAL_DE_USO.md` with validated Mermaid architecture and sequence diagrams.

---

## [1.0.0] - 2026-10-27

### Added
- Initial release of the Stratum Python workload boilerplate.
