# Step-by-Step Operations and Deployment Manual — Stratum-Python
### Stratum Sovereign Multi-Tenant Architecture — Isolation-by-Design Tooling Suite

> **"Isolation by design, not by discipline."**
>
> *Stratum is a sovereign reference architecture and engineering toolkit designed to operate multiple independent organizations on a single physical or virtual infrastructure, providing topological isolation across network namespaces and an unattended CLI-driven control plane.*

**Component:** Web Applications, APIs & Microservices Workload (Python 3.12+ / FastAPI / Django / Celery — Tier 3)  
**Revision:** 2.0.0  
**License:** Apache License, Version 2.0 (Apache-2.0)  
**Copyright:** Sandra Gabriela Puerto Torres / Isora Cloud Group  
**Contact & Support:** `contact@isora.com.co` | [https://stratum.isora.com.co](https://stratum.isora.com.co)

---

## 📋 Table of Contents
1. [Introduction and Architectural Role](#1-introduction-and-architectural-role)
2. [Unattended Operations and Scalability Guarantees](#2-unattended-operations-and-scalability-guarantees)
3. [Prerequisites and System Requirements](#3-prerequisites-and-system-requirements)
4. [Step 1: Database Provisioning via Stratum-CLI](#4-step-1-database-provisioning-via-stratum-cli)
5. [Step 2: Environment Configuration (.env)](#5-step-2-environment-configuration-env)
6. [Step 3: Production Deployment (Island Integration)](#6-step-3-production-deployment-island-integration)
7. [Step 4: Standalone Autonomous Testing (--profile standalone)](#7-step-4-standalone-autonomous-testing---profile-standalone)
8. [Step 5: Route Publication on Organization Island Router](#8-step-5-route-publication-on-organization-island-router)
9. [Step 6: Health Verification and Diagnostic Probes](#9-step-6-health-verification-and-diagnostic-probes)
10. [Asynchronous Processing with Celery and Background Workers](#10-asynchronous-processing-with-celery-and-background-workers)
11. [Framework Integration & Migrations (FastAPI, Django, Flask, Alembic)](#11-framework-integration--migrations-fastapi-django-flask-alembic)
12. [Backup and Disaster Recovery](#12-backup-and-disaster-recovery)
13. [Troubleshooting Guide](#13-troubleshooting-guide)

---

## 1. Introduction and Architectural Role

`stratum-python` implements the **Tier 3 Consumer Workload** pattern for enterprise Python workloads within the Stratum architecture. The workload operates within the tenant's private network overlay, publishes zero host ports, and consumes PostgreSQL through the Split-Horizon Layer 4 proxy (`stratum-database-nginx:5432`) and in-memory cache through dedicated sovereign Redis.

---

## 2. Unattended Operations and Scalability Guarantees

* **Zero Host Ports:** Container interfaces are strictly isolated to `stratum_${TENANT_ORG}_internal`.
* **Multi-Stage Build Security:** Executable images contain no build compilers, preventing post-exploitation privilege escalations.
* **Non-Root Sandboxing:** Runs under unprivileged user `appuser` (UID 1000) with `cap_drop: [ALL]` and `no-new-privileges: true`.
* **Signal Forwarding:** Uses `/usr/bin/tini` as PID 1 to capture and relay `SIGTERM` signals for zero-downtime rolling deploys.
* **Volatile Memory Scratch Space:** Mounts `tmpfs: /tmp` for fast ephemeral file handling without persistent disk I/O penalties.

---

## 3. Prerequisites and System Requirements

1. **Stratum-Core Active:** PostgreSQL cluster running in the data tier.
2. **Organization Island Network:** Private network `stratum_${TENANT_ORG}_internal` provisioned (`external: true`).
3. **Control Node CLI:** `stratum` command line utility available on the administration host.

---

## 4. Step 1: Database Provisioning via Stratum-CLI

Execute on the control node:

```bash
stratum db create <TENANT_ORG> python-api --engine postgres
```

The CLI will output the generated database credentials:
* Database: `<TENANT_ORG>_db`
* Username: `<TENANT_ORG>_user`
* Password: `<generated_secure_password>`

---

## 5. Step 2: Environment Configuration (.env)

Initialize the environment file from the template:

```bash
cp .env.example .env
nano .env
```

Configure essential parameters:
```ini
TENANT_ORG=acme
TZ=UTC
APP_ENV=production
PYTHON_ENTRYPOINT=uvicorn main:app --host 0.0.0.0 --port 8000
DB_HOST=stratum-database-nginx
DB_PORT=5432
DB_DATABASE=acme_db
DB_USERNAME=acme_user
DB_PASSWORD=your_database_password
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=your_sovereign_redis_password
```

---

## 6. Step 3: Production Deployment (Island Integration)

Build the hardened image and launch the container in detached mode:

```bash
docker compose build app
docker compose up -d
```

Verify that the container is healthy:
```bash
docker compose ps
```

---

## 7. Step 4: Standalone Autonomous Testing (`--profile standalone`)

For local workstations or isolated staging servers without Stratum Core:

```bash
# 1. Create tenant overlay network
docker network create stratum_acme_internal

# 2. Boot autonomous cluster (App + local Postgres 16 + local Redis 7)
docker compose --profile standalone up -d --build

# 3. Verify services
docker compose ps
```

---

## 8. Step 5: Route Publication on Organization Island Router

Publish the route in the organization boundary router:

```bash
stratum route add <TENANT_ORG> python-api -d api.example.com -t stratum-app-<TENANT_ORG>-python:8000
```

---

## 9. Step 6: Health Verification and Diagnostic Probes

Execute live diagnostics from within the tenant network:

```bash
# Root discovery probe
docker compose exec app curl -s http://127.0.0.1:8000/

# High-frequency health check
docker compose exec app curl -s http://127.0.0.1:8000/health

# Router readiness probe
docker compose exec app curl -s http://127.0.0.1:8000/ready
```

---

## 10. Asynchronous Processing with Celery and Background Workers

To activate decoupled queue processing:

```bash
# Start application and Celery worker
docker compose --profile worker up -d
```

The worker connects to the tenant's sovereign Redis instance for distributed task coordination.

---

## 11. Framework Integration & Migrations (FastAPI, Django, Flask, Alembic)

### Running Database Migrations (Alembic)
```bash
docker compose exec app alembic upgrade head
```

### Running Django Migrations
```bash
docker compose exec app python manage.py migrate
```

---

## 12. Backup and Disaster Recovery

### Relational Database Backup
```bash
docker compose --profile standalone exec postgres pg_dump -U acme_user -d acme_db > backup_acme.sql
```

### Sovereign Redis Snapshot
```bash
docker compose --profile standalone exec redis redis-cli -a "$REDIS_PASSWORD" BGSAVE
```

---

## 13. Troubleshooting Guide

| Symptom | Probable Cause | Recommended Resolution |
|:---|:---|:---|
| **`Connection refused: stratum-database-nginx:5432`** | Database proxy unreachable or offline. | In production, check `stratum-core`. In standalone, ensure `--profile standalone` is active. |
| **`WRONGPASS invalid username-password pair`** | Redis credential desynchronization. | Check `REDIS_PASSWORD` in `.env` and restart service. |
| **`CrashLoopBackOff: module 'main' has no attribute 'app'`** | Entrypoint points to missing FastAPI instance. | Adjust `PYTHON_ENTRYPOINT` in `.env` to match your module path. |
| **`Container health: unhealthy`** | Application failed to bind to port 8000 within start period. | Inspect logs with `docker compose logs app` for unhandled Python exceptions. |
