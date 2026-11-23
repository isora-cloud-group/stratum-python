# Step-by-Step Operations and Deployment Manual — Stratum-Python
### Stratum Sovereign Multi-Tenant Architecture — v3.1.0

> **«Aislamiento por diseño, no por disciplina»** — *(“Isolation by design, not by discipline”)*  
>
> *Stratum is a sovereign reference architecture and engineering toolkit designed to operate organizations or isolated applications using Linux kernel network namespaces, `DOCKER-USER` firewall rules, and an unattended CLI control plane. Architectural isolation reduces lateral risk and does not constitute a guarantee of outcome.*

**Component:** Web Applications, APIs & Microservices Workload (Python 3.12+ / FastAPI / Django / Celery — Tier 3)  
**Revision:** 3.1.0  
**License:** Apache License, Version 2.0 (Apache-2.0)  
**Copyright:** Sandra Gabriela Puerto Torres (SGPT) / Isora Cloud Group  
**Contact & Support:** `contact@isora.com.co` | [https://stratum.isora.com.co](https://stratum.isora.com.co)

---

## Table of Contents
1. [Introduction & Mode Selection](#1-introduction--mode-selection)
2. [Prerequisites](#2-prerequisites)
3. [Step 1: Database & Valkey ACL Provisioning (`delegated`)](#3-step-1-database--valkey-acl-provisioning-delegated)
4. [Step 2: Environment Configuration (`.env`)](#4-step-2-environment-configuration-env)
5. [Step 3: Deployment Across the 3 Modes](#5-step-3-deployment-across-the-3-modes)
6. [Step 4: Route Publication (`delegated` & `isolated`)](#6-step-4-route-publication-delegated--isolated)
7. [Step 5: Health Verification, Celery ACL Worker & Valkey 8.1 Probes](#7-step-5-health-verification-celery-acl-worker--valkey-81-probes)
8. [Framework Integration & Migrations](#8-framework-integration--migrations)
9. [Valkey 8.1 Migration & Backup Procedures](#9-valkey-81-migration--backup-procedures)
10. [Troubleshooting Guide](#10-troubleshooting-guide)

---

## 1. Introduction & Mode Selection

Even for a single organization, deploy `stratum-org` first as the universal island unit. `stratum-python` enforces explicit Compose profiles across three exclusive modes:

1. **`delegated`** *(+ optional `delegated-worker`)*: Standard workload inside `stratum_${TENANT_ORG}_internal`, consuming central core PostgreSQL via `stratum-database-nginx:5432` and the organization's Valkey 8.1 instance (`valkey:6379`) via prefix-scoped ACL `<org>_<app>:`.
2. **`isolated`** *(+ optional `isolated-worker`)*: Tenant ingress via `stratum_${TENANT_ORG}_internal`, with dedicated `postgres:16-alpine` (`scram-sha-256`), `valkey:8.1-alpine` (ACL), and `worker-dedicated` confined strictly inside `app_internal` (`internal: true`).
3. **`test`** *(+ optional `test-worker`)*: Local staging/development/CI confining `worker-dedicated`, `postgres`, and `valkey` strictly inside `app_internal` (`internal: true`), while attaching `app-test` (`./src:/app/src:ro`) to `app_internal` + `test_local` (`enable_icc=false`) so Docker binds `127.0.0.1:${APP_LOCAL_PORT}:8000`.

---

## 2. Prerequisites

* **Docker Engine 24.0+** and **Docker Compose v2.20+**.
* **For `delegated` / `isolated`:** `stratum-core` (`dmz/`, `database/`, `gateway/`) and `stratum-org` (`stratum-org` + `tunnel/`) running for `TENANT_ORG`.
* **Optional Outbound Access:** Only if external APIs/SMTP are required, `stratum-core/scripts/init-core-networks.sh --with-outbound` + `stratum-firewall.sh apply` must have created `stratum_outbound`.

---

## 3. Step 1: Database & Valkey ACL Provisioning (`delegated`)

For `--profile delegated`:
```bash
stratum db create <TENANT_ORG> <APP_PROJECT> --engine postgres
stratum db create <TENANT_ORG> <APP_PROJECT> --engine valkey
```
*(Skip this step in `--profile isolated` and `--profile test`, where private `postgres` and `valkey` initialize their own credentials automatically inside `app_internal`—just set a distinct `VALKEY_HEALTHCHECK_PASSWORD`.)*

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
CACHE_USER=acme_python
CACHE_PASSWORD=replace_with_secure_valkey_password
CACHE_PREFIX=acme_python:
VALKEY_HEALTHCHECK_PASSWORD=replace_with_distinct_healthcheck_password
```

---

## 5. Step 3: Deployment Across the 3 Modes

```bash
# Delegated (standard + optional Celery worker)
docker compose --profile delegated up -d --build
docker compose --profile delegated --profile delegated-worker up -d --build

# Isolated (dedicated postgres + valkey + optional worker)
docker compose --profile isolated up -d --build
docker compose --profile isolated --profile isolated-worker up -d --build

# Test (local development/CI — 127.0.0.1:8000)
docker compose --profile test --profile test-worker up -d --build
```

### Enabling Optional Outbound Internet Egress (`delegated` / `isolated` Web Only)
```bash
docker compose -f docker-compose.yml -f docker-compose.outbound.yml --profile delegated up -d
```
Never combine `outbound` with `test` mode, workers, or database/Valkey containers.

---

## 6. Step 4: Route Publication (`delegated` & `isolated`)

```bash
stratum route add <TENANT_ORG> <APP_PROJECT> -d api.example.com -t stratum-app-<TENANT_ORG>-<APP_PROJECT>-delegated:8000
```
*(In `isolated`, use target `stratum-app-<TENANT_ORG>-<APP_PROJECT>-isolated:8000` or alias `app-${APP_PROJECT}:8000`.)*

---

## 7. Step 5: Health Verification, Celery ACL Worker & Valkey 8.1 Probes

```bash
docker compose --profile test ps
docker compose --profile test exec app-test curl -fsS http://127.0.0.1:8000/
docker compose --profile test exec app-test curl -fsS http://127.0.0.1:8000/health
docker compose --profile test exec app-test curl -fsS http://127.0.0.1:8000/ready

# Verify Celery task roundtrip over prefix-scoped Valkey broker
docker compose --profile test --profile test-worker exec worker-dedicated \
  python -c "import main; print(main.celery_ping.apply_async().get(timeout=10))"

# Verify Valkey 8.1 ACLs
docker compose --profile test exec valkey sh -c 'REDISCLI_AUTH="$VALKEY_HEALTHCHECK_PASSWORD" valkey-cli --user healthcheck ping'
docker compose --profile test exec valkey sh -c 'REDISCLI_AUTH="$VALKEY_APP_PASSWORD" valkey-cli --user "$VALKEY_APP_USER" CONFIG GET maxmemory'
```
> **Note on Celery Events & Flower:** Because prefix-scoped ACLs restrict unprefixed `celery.pidbox` channels, `worker_enable_remote_control=False`, `worker_send_task_events=False`, and `--without-gossip --without-mingle --without-heartbeat` are enabled by default. Interactive `celery inspect` control or **Flower** monitoring requires running `--profile isolated`.

---

## 8. Framework Integration & Migrations

```bash
# Alembic migrations
docker compose --profile delegated exec app-delegated alembic upgrade head

# Django migrations
docker compose --profile delegated exec app-delegated python manage.py migrate
```

---

## 9. Valkey 8.1 Migration & Backup Procedures

1. Pause incoming jobs and let workers drain all active queues before switching from Redis to Valkey.
2. PostgreSQL backups (`isolated`/`test`):
   ```bash
   docker compose --profile isolated exec postgres pg_dump -U "${DB_USER}" -d "${DB_NAME}" > backup_python.sql
   ```
   *(Valkey runs ephemerally with `--save "" --appendonly no`.)*

---

## 10. Troubleshooting Guide

| Symptom | Probable Cause | Recommended Resolution |
|---|---|---|
| **`network stratum_<org>_internal declared as external, but could not be found`** | `stratum-org` not started | Start `stratum-org` first for `delegated`/`isolated`, or use `--profile test`. |
| **`NOPERM No permissions to access a key`** | Celery or app client wrote unprefixed key or lacked `global_keyprefix` | Ensure `CACHE_USER`/`CACHE_PREFIX` match Valkey ACL and `--without-gossip --without-mingle --without-heartbeat` are set. |
| **`NOPERM` on `CONFIG GET`** | Expected Valkey 8.1 ACL hardening | Administrative commands remain blocked for app ACL users. |
| **`/docs` returns `404 Not Found`** | Running with `APP_ENV=production` | Expected security control (`PY-03`). Set `APP_ENV=development` locally if OpenAPI UI is needed. |
