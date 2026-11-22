# Step-by-Step Operations and Deployment Manual — Stratum-Python
### Stratum Sovereign Multi-Tenant Architecture — Isolation-by-Design Tooling Suite

> **«Aislamiento por diseño, no por disciplina»** — *(“Isolation by design, not by discipline”)*  
>
> *Stratum is a sovereign reference architecture and engineering toolkit designed to operate multiple organizations or isolated applications using Linux kernel network namespaces, `DOCKER-USER` firewall rules, and an unattended CLI control plane. Architectural isolation reduces lateral risk and does not constitute a guarantee of outcome.*

**Component:** Web Applications, APIs & Microservices Workload (Python 3.12+ / FastAPI / Django / Celery — Tier 3)  
**Revision:** 3.0.0  
**License:** Apache License, Version 2.0 (Apache-2.0)  
**Copyright:** Sandra Gabriela Puerto Torres (SGPT) / Isora Cloud Group  
**Contact & Support:** `contact@isora.com.co` | [https://stratum.isora.com.co](https://stratum.isora.com.co)

---

## Table of Contents
1. [Introduction & Scenario Selection](#1-introduction--scenario-selection)
2. [Prerequisites](#2-prerequisites)
3. [Step 1: Database Provisioning (Standard Scenarios)](#3-step-1-database-provisioning-standard-scenarios)
4. [Step 2: Environment Configuration (`.env`)](#4-step-2-environment-configuration-env)
5. [Step 3: Deployment Across the 5 Explicit Profiles](#5-step-3-deployment-across-the-5-explicit-profiles)
6. [Step 4: Route Publication (`multi-org` & `unique-org`)](#6-step-4-route-publication-multi-org--unique-org)
7. [Step 5: Health Verification, Celery Worker & Valkey 8.1 ACL Probes](#7-step-5-health-verification-celery-worker--valkey-81-acl-probes)
8. [Framework Integration & Migrations](#8-framework-integration--migrations)
9. [Valkey 8.1 Migration & Backup Procedures](#9-valkey-81-migration--backup-procedures)
10. [Troubleshooting Guide](#10-troubleshooting-guide)

---

## 1. Introduction & Scenario Selection

`stratum-python` runs exclusively through explicit Docker Compose profiles (zero unprofiled services; legacy `all` removed):

1. **`multi-org`** *(+ optional `multi-org-worker`)*: Multi-tenant deployment inside `stratum_${TENANT_ORG}_internal`, sharing `stratum-core` database via `stratum-database-nginx:5432` and the organization's Valkey instance (`valkey:6379`).
2. **`multi-org-dedicated`**: Multi-tenant ingress via `stratum_${TENANT_ORG}_internal`, with dedicated `postgres:16-alpine` (`scram-sha-256`), `valkey:8.1-alpine` (ACL), and `worker` confined inside `app_internal` (`internal: true`).
3. **`unique-org`**: Mono-organization deployment inside `stratum_applications` (`app-${APP_PROJECT}` alias), reaching shared `stratum-core` DB via `stratum-apps-gatekeeper` (`stratum-database-nginx:5432`). `CACHE_PASSWORD` may be left empty if no Valkey broker is used.
4. **`unique-org-dedicated`**: Mono-organization ingress via `stratum_applications` (`app-${APP_PROJECT}`), with dedicated `postgres`, `valkey`, and `worker` confined inside `app_internal` (`internal: true`).
5. **`standalone`**: Local staging/development confining `worker`, `postgres`, and `valkey` strictly inside `app_internal` (`internal: true`), while attaching `app-standalone` (`./src:/app/src:ro`) to `app_internal` + `standalone_local` (`enable_icc=false`) so Docker binds `127.0.0.1:${APP_LOCAL_PORT}:8000`.

---

## 2. Prerequisites

* **Docker Engine 24.0+** and **Docker Compose v2.20+**.
* **For `multi-org` / `multi-org-dedicated`:** `stratum-core` (`dmz/`, `database/`) and `stratum-org` (`--profile multi-org`, plus `--profile cache` if using org Valkey) running.
* **For `unique-org` / `unique-org-dedicated`:** `stratum-core/gateway/` running with `--profile unique-org` (creating `stratum_applications`).
* **Optional Outbound Access:** Only if external APIs/SMTP are required, `stratum-core/scripts/init-core-networks.sh` + `stratum-firewall.sh` must have created `stratum_outbound`.

---

## 3. Step 1: Database Provisioning (Standard Scenarios)

For `multi-org` or `unique-org` (shared `stratum-core` PostgreSQL):

```bash
stratum db create <TENANT_ORG> <APP_PROJECT> --engine postgres
```

`stratum-cli` provisions a least-privilege per-service role and database:
* Database (`DB_NAME`): `<TENANT_ORG>_<APP_PROJECT>` (e.g., `acme_python`)
* User (`DB_USER`): `<TENANT_ORG>_<APP_PROJECT>`
* Password (`DB_PASSWORD`): `<generated_secure_password>`

*(Skip this step in `multi-org-dedicated`, `unique-org-dedicated`, and `standalone`, where the dedicated `postgres` container initializes `DB_NAME` / `DB_USER` / `DB_PASSWORD` automatically with `scram-sha-256`.)*

---

## 4. Step 2: Environment Configuration (`.env`)

```bash
cp .env.example .env && chmod 600 .env
nano .env
```

Minimal `.env` contract:
```ini
APP_PROJECT=python
TENANT_ORG=acme
APP_PORT=8000
APP_LOCAL_PORT=8000
TZ=UTC
APP_ENV=production

DB_CONNECTION=pgsql
DB_HOST=stratum-database-nginx
DB_PORT=5432
DB_NAME=acme_python
DB_USER=acme_python
DB_PASSWORD=replace_with_secure_postgres_password
DB_SSLMODE=prefer

CACHE_HOST=valkey
CACHE_PORT=6379
CACHE_PASSWORD=replace_with_secure_valkey_password
```

*(In `unique-org` without Valkey, set `CACHE_PASSWORD=` empty. In `*-dedicated` and `standalone`, Compose automatically overrides `DB_HOST=postgres` and `CACHE_HOST=valkey`.)*

---

## 5. Step 3: Deployment Across the 5 Explicit Profiles

```bash
# Multi-Org (standard + optional Celery worker)
docker compose --profile multi-org up -d --build
docker compose --profile multi-org --profile multi-org-worker up -d --build

# Multi-Org Dedicated (app + worker + dedicated postgres + dedicated valkey)
docker compose --profile multi-org-dedicated up -d --build

# Unique-Org (standard)
docker compose --profile unique-org up -d --build

# Unique-Org Dedicated (app + worker + dedicated postgres + dedicated valkey)
docker compose --profile unique-org-dedicated up -d --build

# Standalone (local development/staging)
docker compose --profile standalone up -d --build
```

### Enabling Optional Outbound Internet Egress (Production Web Service Only)

```bash
docker compose -f docker-compose.yml -f docker-compose.outbound.yml --profile unique-org up -d
```
> [!IMPORTANT]
> `docker-compose.outbound.yml` attaches **only** the production web service (`app-*`) to `stratum_outbound`. Workers, PostgreSQL, and Valkey never attach to `stratum_outbound`. Never combine `outbound` with `standalone`.

---

## 6. Step 4: Route Publication (`multi-org` & `unique-org`)

* **In `multi-org` / `multi-org-dedicated`:**
  ```bash
  stratum route add <TENANT_ORG> <APP_PROJECT> -d api.example.com -t stratum-app-<TENANT_ORG>-<APP_PROJECT>:8000
  ```
* **In `unique-org` / `unique-org-dedicated` (NPM → `stratum-apps-gatekeeper:8080`):**
  Configure an NPM Proxy Host forwarding to `stratum-apps-gatekeeper:8080` with Custom Nginx headers:
  ```nginx
  proxy_set_header X-Stratum-Upstream "app-${APP_PROJECT}";
  proxy_set_header X-Stratum-Port "8000";
  ```

---

## 7. Step 5: Health Verification, Celery Worker & Valkey 8.1 ACL Probes

```bash
# Inspect container status
docker compose --profile standalone ps

# Probe FastAPI endpoints inside the running web service
docker compose --profile standalone exec app-standalone curl -fsS http://127.0.0.1:8000/
docker compose --profile standalone exec app-standalone curl -fsS http://127.0.0.1:8000/health
docker compose --profile standalone exec app-standalone curl -fsS http://127.0.0.1:8000/ready

# Verify Celery worker ping over Valkey 8.1 RESP broker
docker compose --profile standalone exec worker celery -A main.celery_app inspect ping --timeout=5

# Verify Valkey 8.1 ACLs (PING succeeds via REDISCLI_AUTH; CONFIG/MODULE denied)
docker compose --profile standalone exec valkey sh -c 'REDISCLI_AUTH="$VALKEY_PASSWORD" valkey-cli ping'
docker compose --profile standalone exec valkey sh -c 'REDISCLI_AUTH="$VALKEY_PASSWORD" valkey-cli CONFIG GET maxmemory'
```

*(Note: `valkey-cli` consumes `REDISCLI_AUTH` strictly for RESP client compatibility while `VALKEYCLI_AUTH` is ignored by upstream Valkey 8.1.)*

---

## 8. Framework Integration & Migrations

```bash
# Alembic migrations (replace <app-service> with app-multi-org, app-unique-org, etc.)
docker compose --profile multi-org-dedicated exec app-multi-org-dedicated alembic upgrade head

# Django migrations
docker compose --profile multi-org-dedicated exec app-multi-org-dedicated python manage.py migrate
```

---

## 9. Valkey 8.1 Migration & Backup Procedures

### Mandatory Queue Drain Before Migrating from Redis to Valkey 8.1
1. Pause incoming jobs / scale down producers.
2. Allow active Celery workers (`worker` / `worker-multi-org`) to finish all pending tasks (`celery -A main.celery_app inspect active` empty).
3. Stop legacy Redis containers, deploy Valkey 8.1, and restart application & worker containers.

### Relational Database Backup (`*-dedicated` / `standalone`)
```bash
docker compose --profile standalone exec postgres pg_dump -U "${DB_USER}" -d "${DB_NAME}" > backup_python.sql
```
*(Valkey runs with `--save "" --appendonly no` and `read_only: true` as ephemeral cache/queue memory per ADR-0005; do not invoke `BGSAVE`.)*

---

## 10. Troubleshooting Guide

| Symptom | Probable Cause | Recommended Resolution |
|---|---|---|
| **`network stratum_applications declared as external, but could not be found`** | `stratum-core/gateway/` not started with `--profile unique-org` | Run `docker compose --profile unique-org up -d` inside `stratum-core/gateway/` first. |
| **`ERROR: CACHE_PASSWORD must be set in .env for dedicated Valkey`** | `CACHE_PASSWORD` empty while running `*-dedicated` or `standalone` | Set a strong `CACHE_PASSWORD` in `.env` (optional only in standard `unique-org`). |
| **`NOPERM User default has no permissions to run 'config\|get'`** | Expected Valkey 8.1 ACL hardening | Administrative commands (`CONFIG`, `MODULE`, `DEBUG`, `SHUTDOWN`, `SAVE`, `BGSAVE`) are blocked by `/tmp/users.acl`. |
| **`/docs` returns `404 Not Found`** | Running with `APP_ENV=production` | Expected security control (`PY-03`). Set `APP_ENV=development` locally if OpenAPI UI is needed. |
| **Loopback `127.0.0.1:8000` unreachable in `standalone`** | `standalone_local` bridge not attached or container unhealthy | Verify `docker compose --profile standalone ps` and `docker port stratum-app-python-standalone` show `127.0.0.1:8000->8000/tcp`. |
