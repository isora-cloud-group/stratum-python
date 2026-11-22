# Stratum-Python · Enterprise Workload Architecture
*(Python 3.12+ · FastAPI / Django / Flask / Celery Microservices)*

> **«Aislamiento por diseño, no por disciplina»** — *(“Isolation by design, not by discipline”)*  
>  
> 📖 **[Step-by-Step Operations and Deployment Manual](docs/MANUAL_DE_USO.md)** · 📜 **[Third-Party Notices (Licenses & Redis® Fair Use)](THIRD-PARTY-NOTICES.md)**

[![Platform](https://img.shields.io/badge/Platform-Stratum%20Core%20v3.0-4f46e5?style=for-the-badge&logo=docker&logoColor=white)](https://github.com/isora-cloud-group/stratum-core)
[![Architect & copyright holder](https://img.shields.io/badge/Architect%20%26%20copyright%20holder-Sandra%20Gabriela%20Puerto%20Torres%20(SGPT)-f59e0b?style=for-the-badge)](https://www.linkedin.com/in/sandra-puerto/)
[![Distributor](https://img.shields.io/badge/Distributor-Isora%20Cloud%20Group-0ea5e9?style=for-the-badge)](https://isora.com.co)
[![Implementation](https://img.shields.io/badge/Implementation-Google%20Antigravity%20AI%20%C2%B7%20DeepSeek-6366f1?style=for-the-badge)](https://stratum.isora.com.co)
[![Cache](https://img.shields.io/badge/Cache-Valkey%208.1%20ACL%20(BSD--3)-dc2626?style=for-the-badge&logo=linux&logoColor=white)](#4-valkey-81-migration--queue-drain-notice)
[![Security](https://img.shields.io/badge/Security-Zero%20Public%20Ports%20%7C%20read__only-emerald?style=for-the-badge)](SECURITY.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg?style=for-the-badge)](LICENSE)

**Product Suite:** Stratum Sovereign Multi-Tenant Architecture  
**Repository:** `stratum-python` *(python-stratum)*  
**Component:** `consumer-workload`  
**Pattern:** Stratum Sovereign Consumer (Tier 3)  
**Revision:** 3.0.0  
**Status:** Production (Unattended & Scalable)  

---

## 1. Overview

`stratum-python` provides an enterprise-ready, code-agnostic container environment and hardened runtime for **Python 3.12+** applications (FastAPI, Django, Flask, Celery) operating as a **Tier 3 Consumer Workload** within the **Stratum Sovereign Multi-Tenant Architecture**.

Isolation across scenarios is enforced through **Linux kernel network namespaces (`internal: true`, `enable_ipv6: false`), netfilter `DOCKER-USER` firewall chains (in `stratum-core`), and immutable container hardening** (not physical hardware separation):

* **Zero Public Ports (`0.0.0.0` / `::` prohibited, ADR-0007):** Production workloads publish zero host ports. Loopback binding (`127.0.0.1:${APP_LOCAL_PORT}:8000`) is permitted solely in `--profile standalone` for local development.
* **Explicit 5-Scenario Profiles (Zero Unprofiled Services):** Every service in `docker-compose.yml` declares an explicit `profiles:` list (`multi-org`, `multi-org-dedicated`, `unique-org`, `unique-org-dedicated`, `standalone`, plus `multi-org-worker`). Legacy profile `all` is removed.
* **Immutable Hardened Runtime (`read_only: true`):** Multi-stage Dockerfile (`python:3.12-slim`) compiles wheels in a builder stage and executes as non-root `appuser` (`1000:1000`) with `read_only: true`, `cap_drop: [ALL]`, `no-new-privileges:true`, `noexec` `tmpfs /tmp`, and `memswap_limit`. Production containers carry immutable code built into `/app/src` (no `:rw` host bind mount).
* **Valkey 8.1 ACL Broker (`BSD-3-Clause`, ADR-0005):** Dedicated profiles provision `valkey/valkey:8.1-alpine` running as `999:1000`, `read_only: true`, and `--aclfile /tmp/users.acl` (`0600`) disabling high-risk admin commands (`ACL`, `CONFIG`, `MODULE`, `DEBUG`, `SHUTDOWN`, `SAVE`, `BGSAVE`, `BGREWRITEAOF`, `REPLICAOF`, `SLAVEOF`).
* **Optional Outbound Override (`docker-compose.outbound.yml`):** Off by default. When external HTTP/HTTPS APIs or SMTP are explicitly justified, attaches **only** the production web service to `stratum_outbound` (`external: true`).

---

## 2. Five Deployment Scenarios & Service Matrix

| Profile (`--profile ...`) | Services Started | Network Attachment(s) | Persistence & Broker Targets |
|---|---|---|---|
| **`multi-org`** *(+ optional `multi-org-worker`)* | `app-multi-org` *(+ `worker-multi-org`)* | `tenant_network` (`stratum_${TENANT_ORG}_internal`, `external: true`) | Shared DB via `stratum-database-nginx:5432` + org Valkey `valkey:6379` |
| **`multi-org-dedicated`** | `app-multi-org-dedicated`, `worker`, `postgres`, `valkey` | Web: `tenant_network` + `app_internal` (`internal: true`)<br>`worker`, `postgres`, `valkey`: **`app_internal` ONLY** | Dedicated `postgres:5432` (`scram-sha-256`) + dedicated `valkey:6379` (ACL) |
| **`unique-org`** | `app-unique-org` | `stratum_applications` (`external: true`, alias `app-${APP_PROJECT}`) | Shared DB via `stratum-database-nginx:5432` *(gatekeeper)*; `CACHE_PASSWORD` optional |
| **`unique-org-dedicated`** | `app-unique-org-dedicated`, `worker`, `postgres`, `valkey` | Web: `stratum_applications` (alias `app-${APP_PROJECT}`) + `app_internal` (`internal: true`)<br>`worker`, `postgres`, `valkey`: **`app_internal` ONLY** | Dedicated `postgres:5432` (`scram-sha-256`) + dedicated `valkey:6379` (ACL) |
| **`standalone`** | `app-standalone`, `worker`, `postgres`, `valkey` | All confined to `app_internal` (`internal: true`, `enable_ipv6: false`) | Dedicated `postgres:5432` + `valkey:6379`; `app-standalone` binds `127.0.0.1:${APP_LOCAL_PORT}:8000` & `./src:/app/src:ro` |

---

## 3. Architecture & Confinement Topology

### 3.1 Multi-Org & Unique-Org Topologies (Standard vs. Dedicated)

```mermaid
flowchart TB
    subgraph MultiOrg ["Multi-Org Scenarios (Per-Organization Island)"]
        ORG_RTR["stratum-org-nginx<br/>(Boundary L7 + L4 DB Egress)"]
        TENANT_NET(("stratum_${TENANT_ORG}_internal<br/>internal: true"))
        APP_MO["app-multi-org<br/>(:8000)"]
        W_MO["worker-multi-org<br/>(profile: multi-org-worker)"]
        APP_MOD["app-multi-org-dedicated<br/>(Dual-Homed Web)"]
    end

    subgraph UniqueOrg ["Unique-Org Scenarios (Mono-Organization)"]
        GK["stratum-apps-gatekeeper<br/>(:8080 allow DMZ | :5432 L4)"]
        APPS_NET(("stratum_applications<br/>internal: true"))
        APP_UO["app-unique-org<br/>(alias: app-${APP_PROJECT}:8000)"]
        APP_UOD["app-unique-org-dedicated<br/>(Dual-Homed Web)"]
    end

    subgraph AppInternal ["Dedicated Private Segment: app_internal (internal: true, ipv6=false)"]
        W_DED["worker (Celery)"]
        PG_DED[("postgres:16-alpine<br/>scram-sha-256")]
        VK_DED[("valkey:8.1-alpine<br/>user 999:1000, --aclfile")]
    end

    ORG_RTR --> TENANT_NET
    TENANT_NET --> APP_MO
    TENANT_NET --> W_MO
    TENANT_NET --> APP_MOD

    GK --> APPS_NET
    APPS_NET --> APP_UO
    APPS_NET --> APP_UOD

    APP_MOD --> AppInternal
    APP_UOD --> AppInternal
    AppInternal --> W_DED
    AppInternal --> PG_DED
    AppInternal --> VK_DED
```

---

## 4. Valkey 8.1 Migration & Queue Drain Notice

> [!WARNING]
> **Mandatory Queue Drain Before Migrating from Legacy Redis to Valkey 8.1:**  
> Stratum executes Valkey in volatile memory-only mode (`--save "" --appendonly no`, per ADR-0003 / ADR-0005). When upgrading an existing deployment from Redis to `valkey/valkey:8.1-alpine`, **drain all active Celery queues and finish in-flight background tasks before stopping Redis and starting Valkey**.

### Nominative Trademark Notice (Redis®)
References to `redis://`, `redis-py` (`src/requirements.txt`), `REDISCLI_AUTH`, the `redis` network compatibility alias, and fallback environment variables (`REDIS_HOST`, `REDIS_PORT`, `REDIS_PASSWORD`) are retained **strictly in a nominative, descriptive sense** for **RESP2/RESP3 wire-protocol compatibility** with Valkey 8.1.

---

## 5. Uniform Environment Contract (`.env.example`)

All Tier 3 workloads share a standardized `.env` schema:

| Variable | Default | Description |
|---|---|---|
| `APP_PROJECT` | `python` | Application slug (produces alias `app-${APP_PROJECT}` in `unique-org*`). |
| `TENANT_ORG` | `tenant` | Organization slug (required in `multi-org*`; optional slug in `unique-org*`/`standalone`). |
| `APP_PORT` | `8000` | Internal application listening port. |
| `APP_LOCAL_PORT` | `8000` | Loopback port bound strictly to `127.0.0.1` in `standalone` only. |
| `TENANT_NETWORK` | *(derived)* | Overrides `stratum_${TENANT_ORG}_internal` (`external: true`). |
| `APP_INTERNAL_NETWORK` | *(derived)* | Overrides `stratum_${APP_PROJECT}_internal` (`internal: true`). |
| `STRATUM_APPLICATIONS_NETWORK` | `stratum_applications` | Shared `unique-org` applications network (`external: true`). |
| `STRATUM_OUTBOUND_NETWORK` | `stratum_outbound` | Optional egress network used only with `docker-compose.outbound.yml`. |
| `DB_CONNECTION` / `DB_HOST` / `DB_PORT` | `pgsql` / `stratum-database-nginx` / `5432` | Database coordinates (`postgres:5432` automatically in `*-dedicated`/`standalone`). |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_SSLMODE` | `tenant_python` / `tenant_python` / *(required)* / `prefer` | Uniform PostgreSQL credential contract (`src/main.py` also supports legacy `DB_DATABASE`/`DB_USERNAME`). |
| `CACHE_HOST` / `CACHE_PORT` / `CACHE_PASSWORD` | `valkey` / `6379` / *(optional in `unique-org`)* | Uniform Valkey 8.1 contract (`src/main.py` also supports legacy `REDIS_*`). |
| `PYTHON_IMAGE` / `PYTHON_IMAGE_TAG` / `PYTHON_BASE_TAG` | `stratum-python` / `3.12-slim` / `3.12-slim` | Pinned application and base image tags (no `:latest`). |
| `POSTGRES_IMAGE` / `POSTGRES_VERSION` | `postgres` / `16-alpine` | Pinned PostgreSQL image and tag. |
| `STRATUM_CACHE_IMAGE` / `STRATUM_CACHE_VERSION` | `valkey/valkey` / `8.1-alpine` | Pinned Valkey image and tag. |

---

## 6. Quick Start

### 6.1 Production (`multi-org`, `multi-org-dedicated`, `unique-org`, `unique-org-dedicated`)

```bash
# 1. Configure hardened environment
cp .env.example .env && chmod 600 .env
# Edit APP_PROJECT, TENANT_ORG, DB_*, CACHE_PASSWORD

# 2. Build immutable image and launch selected profile
docker compose --profile multi-org up -d --build
# Or: --profile multi-org-dedicated
# Or: --profile unique-org
# Or: --profile unique-org-dedicated
# Optional Celery worker in multi-org:
docker compose --profile multi-org --profile multi-org-worker up -d

# Optional outbound internet egress (production web service ONLY; never standalone):
docker compose -f docker-compose.yml -f docker-compose.outbound.yml --profile unique-org up -d
```

### 6.2 Standalone Development (`--profile standalone`)

```bash
cp .env.example .env && chmod 600 .env
docker compose --profile standalone up -d --build
docker compose --profile standalone ps
docker compose --profile standalone exec app-standalone curl -fsS http://127.0.0.1:8000/health
```

> [!NOTE]
> Because `app_internal` sets `internal: true` (zero accidental internet egress), Docker Engine suppresses host port forwarding on containers connected solely to an `internal: true` network. Use `docker compose --profile standalone exec app-standalone curl http://127.0.0.1:8000/health` for internal probes inside the confined bridge.

---

## 7. Security Hardening & Shared Responsibility

* **Shared Responsibility (`multi-org` / `unique-org` standard):** Workloads within the same `stratum_${TENANT_ORG}_internal` or `stratum_applications` bridge share a Linux network namespace segment. Stratum provides cross-organization isolation, `DOCKER-USER` egress firewalling (in `stratum-core`), and per-container sandboxing; **operators assume shared responsibility for intra-network lateral risk** and should deploy **`multi-org-dedicated`** or **`unique-org-dedicated`** with dedicated per-service credentials (`<org>_<service>`) for sensitive applications.
* **Production Info Hygiene:** `src/main.py` disables `/docs`, `/redoc`, and `/openapi.json` when `APP_ENV=production`, strips internal hostnames/exceptions from `/health` HTTP responses, and URL-encodes `CACHE_PASSWORD` via `urllib.parse.quote_plus` in Celery broker URIs.

---

## 8. Authorship, Governance and License

* **Conceived, Designed & Copyrighted:** **Sandra Gabriela Puerto Torres (SGPT)** ([LinkedIn](https://www.linkedin.com/in/sandra-puerto/) · [GitHub](https://github.com/sandra-puerto))
* **Commercial Distribution:** **Isora Cloud Group (ICG)** ([isora.com.co](https://isora.com.co))
* **AI Engineering:** **Google Antigravity AI** (lead agentic architecture & v3.0 hardening) · **DeepSeek** (initial v1 synthesis)
* **License:** Apache License, Version 2.0 ([Apache-2.0](LICENSE)). See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) for upstream container and dependency licenses.
