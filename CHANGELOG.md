# Changelog — Stratum-Python (Python Enterprise Workload)

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
