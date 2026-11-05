# Stratum-Python · Enterprise Workload Architecture
*(Python 3.12+ · FastAPI / Django / Flask / Celery Microservices)*

> *"Isolation by design, not by discipline."*
>
> 📖 **[Manual de Operación y Despliegue Paso a Paso](docs/MANUAL_DE_USO.md)**

[![Platform](https://img.shields.io/badge/Platform-Stratum%20Core%20v2.0-4f46e5?style=for-the-badge&logo=docker&logoColor=white)](https://github.com/isora-cloud-group/stratum-core)
[![Architect & copyright holder](https://img.shields.io/badge/Architect%20%26%20copyright%20holder-Sandra%20Gabriela%20Puerto%20Torres-f59e0b?style=for-the-badge)](https://www.linkedin.com/in/sandra-puerto/)
[![Distributor](https://img.shields.io/badge/Distributor-Isora%20Cloud%20Group-0ea5e9?style=for-the-badge)](https://isora.com.co)
[![Implementation](https://img.shields.io/badge/Implementation-Google%20Antigravity%20AI-6366f1?style=for-the-badge)](https://stratum.isora.com.co)
[![Security](https://img.shields.io/badge/Security-Zero%20Host%20Ports%20%7C%20Cap--Drop-emerald?style=for-the-badge)](SECURITY.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg?style=for-the-badge)](LICENSE)

**Product Suite:** Stratum Sovereign Multi-Tenant Architecture  
**Repository:** `stratum-python` *(python-stratum)*  
**Component:** `consumer-workload`  
**Pattern:** Stratum Sovereign Consumer (Tier 3)  
**Revision:** 2.0.0  
**Status:** Production (Unattended & Scalable)  

---

## 1. Overview

`stratum-python` provides an enterprise-ready, code-agnostic container environment and high-performance runtime for **Python (3.12+ / 3.13+ / latest)** applications (FastAPI, Django, Flask, Celery) engineered to operate as a **pure Tier 3 Consumer Workload** within the **Stratum-Core Organization Island Architecture**.

It strictly enforces topological isolation and senior production invariants:
* **Zero Host Ports:** No network ports are published to host physical interfaces (`0.0.0.0` or `127.0.0.1`) in production. Ingress arrives exclusively through the Organization Boundary Router (`stratum-org`).
* **Isolated Workload Network:** Operates exclusively inside `stratum_${TENANT_ORG}_internal` (`external: true`). Zero direct network route to `stratum_dmz`.
* **Split-Horizon Persistence:** Connects to PostgreSQL 16 via the Layer 4 persistence proxy (`stratum-database-nginx`) without exposing real database IP addresses.
* **Dual Operational Modes:**
  * **Production Mode:** Consumes shared persistence from `stratum-core` and sovereign memory cache from `stratum-org`.
  * **Standalone Mode (`--profile standalone`):** Emulates persistence locally with dedicated PostgreSQL 16 and Redis 7 containers for developer testing and isolated staging environments (identical to the architecture pattern in `stratum-overleaf`).
* **Multi-Stage Lean Build:** Multi-stage Dockerfile compiling wheels in a builder stage and executing in a stripped runner container without build compilers or root privileges.
* **Non-Root Sandboxing:** Executes under unprivileged `appuser` (UID 1000:1000) with Tini init signal forwarding and full Linux capability dropping (`cap_drop: [ALL]`).
* **Decoupled Asynchronous Processing:** Supports an optional, dedicated `worker` container for Celery or RQ background queues (`--profile worker`).

---

## 2. Architecture & Confinement Topology

### 2.1. Mode A: Production Island Integration (Recommended)

In production, Python operates as a pure consumer workload. Ingress is terminated by the organization boundary router, database queries are proxied blindly across the DMZ, and caching utilizes the dedicated sovereign Redis:

```mermaid
flowchart TD
    subgraph Host ["Host Server (Zero Host Ports - 0.0.0.0 Unbound)"]
        subgraph DMZ_NET ["Perimeter Network: stratum_dmz"]
            GW["stratum-core / gateway<br/>(Nginx Proxy Manager)"]
            CORE_PROXY["stratum-core / database<br/>(L4 Stream Proxy :5432)"]
        end

        subgraph DB_NET ["Persistence Subnet: stratum_database_internal (internal: true)"]
            POSTGRES["PostgreSQL 16 Engine"]
        end

        subgraph ORG_ISLAND ["Tenant Island: stratum_${TENANT_ORG}_internal (internal: true)"]
            ORG_ROUTER["stratum-org-nginx<br/>(Boundary Router & L4 Proxy)"]
            ORG_REDIS["stratum-org-redis<br/>(Dedicated Redis 7)"]
            
            subgraph PYTHON_STACK ["Workload: stratum-python (Tier 3)"]
                PY_APP["stratum-app-${TENANT_ORG}-python<br/>(FastAPI / Uvicorn / Gunicorn)"]
                PY_WORKER["stratum-app-${TENANT_ORG}-python-worker<br/>(Celery / RQ Background Worker)"]
            end
        end
    end

    GW -->|"Ingress HTTP / WebSockets"| ORG_ROUTER
    ORG_ROUTER -->|"Forward HTTP :8000"| PY_APP
    PY_APP -->|"Cache, Sessions & Task Bus :6379"| ORG_REDIS
    PY_WORKER -->|"Consume Tasks :6379"| ORG_REDIS
    PY_APP -->|"Split-Horizon SQL :5432"| ORG_ROUTER
    PY_WORKER -->|"Split-Horizon SQL :5432"| ORG_ROUTER
    ORG_ROUTER -->|"Forward across DMZ"| CORE_PROXY
    CORE_PROXY -->|"Commit Query"| POSTGRES
```

### 2.2. Mode B: Standalone Autonomous Deployment (`--profile standalone`)

For developer testing, CI pipelines, or local staging without `stratum-core` or `stratum-org`:

```mermaid
flowchart TD
    subgraph Local_Host ["Local Workstation / Staging Host"]
        subgraph STANDALONE_NET ["Isolated Network: stratum_${TENANT_ORG}_internal"]
            STANDALONE_APP["stratum-app-${TENANT_ORG}-python<br/>(FastAPI / Uvicorn)"]
            STANDALONE_WORKER["stratum-app-${TENANT_ORG}-python-worker<br/>(Celery Worker)"]
            STANDALONE_DB["stratum-app-${TENANT_ORG}-python-postgres-standalone<br/>(PostgreSQL 16 Dedicated)"]
            STANDALONE_REDIS["stratum-app-${TENANT_ORG}-python-redis-standalone<br/>(Redis 7 Dedicated)"]
        end
    end

    DEV_USER["Developer / QA Client"] -->|"Direct HTTP :8000 (Dev Ports)"| STANDALONE_APP
    STANDALONE_APP -->|"Local SQL :5432"| STANDALONE_DB
    STANDALONE_APP -->|"Cache & Locking :6379"| STANDALONE_REDIS
    STANDALONE_WORKER -->|"Task Queue :6379"| STANDALONE_REDIS
    STANDALONE_WORKER -->|"Local SQL :5432"| STANDALONE_DB
```

### 2.3. Sequential Request & Task Flow

```mermaid
sequenceDiagram
    participant C as HTTP Client
    participant R as Boundary Router (stratum-org)
    participant APP as Python App (FastAPI)
    participant REDIS as Sovereign Redis
    participant WORKER as Celery Worker
    participant DB as PostgreSQL 16

    C->>R: 1. Request POST /api/v1/jobs
    R->>APP: Forward HTTP request (:8000)
    APP->>DB: Query metadata & user auth
    DB-->>APP: Data validated
    APP->>REDIS: Dispatch async task to celery queue
    REDIS-->>APP: Task queued (task_id)
    APP-->>R: HTTP 202 Accepted (task_id)
    R-->>C: 2. Response returned to client
    Note over REDIS,WORKER: Asynchronous Processing
    REDIS->>WORKER: Pop task from queue
    WORKER->>DB: Commit background batch processing
```

---

## 3. Workload Services Specification

| Service | Container Name | Role | Base Image | Wire Protocol / Port |
|:---|:---|:---|:---|:---|
| `app` | `stratum-app-${TENANT_ORG}-python` | Primary Python web/API service | Built from `Dockerfile` (`python:3.12-slim`) | HTTP :8000 (Internal to `stratum_${TENANT_ORG}_internal`) |
| `worker` | `stratum-app-${TENANT_ORG}-python-worker` | Celery / RQ background queue consumer *(Profile: `worker`)* | Built from `Dockerfile` | Internal process |
| `postgres` | `stratum-app-${TENANT_ORG}-python-postgres-standalone` | Standalone Relational Database *(Profile: `standalone`)* | `postgres:16-alpine` | TCP :5432 (Internal to `stratum_${TENANT_ORG}_internal`) |
| `redis` | `stratum-app-${TENANT_ORG}-python-redis-standalone` | Standalone In-Memory Engine *(Profile: `standalone`)* | `redis:7-alpine` | TCP :6379 (Internal to `stratum_${TENANT_ORG}_internal`) |

---

## 4. Configuration & User Empowerment via `.env`

Every feature and policy is controllable from the environment file. Users never need to modify compose descriptors:

| Variable | Default Value | Description |
|:---|:---|:---|
| `TENANT_ORG` | `tenant` | Tenant organization identifier (determines network & container naming). |
| `TZ` | `UTC` | International timezone (e.g., `UTC`, `America/New_York`, `Europe/London`, `Asia/Tokyo`). |
| `APP_ENV` | `production` | Execution environment (`production`, `staging`, `development`). |
| `PYTHON_IMAGE_TAG` | `3.12-slim` | Base Python image tag (e.g., `3.12-slim`, `3.13-slim`, `latest`). |
| `PYTHON_ENTRYPOINT` | `uvicorn main:app --host 0.0.0.0 --port 8000` | Command executed by the primary web application container. |
| `PYTHON_WORKER_ENTRYPOINT` | `celery -A main worker --loglevel=info` | Command executed by the background worker container. |
| `DB_HOST` | `stratum-database-nginx` | Hostname of relational database (`stratum-database-nginx` in prod; `postgres` in standalone). |
| `DB_PORT` | `5432` | PostgreSQL database port. |
| `DB_DATABASE` | `tenant_db` | PostgreSQL database name. |
| `DB_USERNAME` | `tenant_user` | PostgreSQL database user. |
| `DB_PASSWORD` | *(required)* | PostgreSQL database password. |
| `DB_SSLMODE` | `prefer` | SSL negotiation mode (`disable`, `prefer`, `require`). |
| `REDIS_HOST` | `redis` | Redis in-memory cache host (`stratum-org-${TENANT_ORG}-redis` or `redis`). |
| `REDIS_PASSWORD` | *(required)* | Redis authentication password. |
| `REDIS_MAXMEMORY` | `256mb` | Maximum memory allocation for standalone Redis instance. |
| `REDIS_MAXMEMORY_POLICY` | `volatile-lru` | Key eviction policy protecting active locks and queues. |
| `PYTHON_CPU_LIMIT` | `2.0` | Maximum CPU cores allocated to application container. |
| `PYTHON_MEM_LIMIT` | `512M` | Maximum RAM allocated to application container. |
| `PYTHON_PIDS_LIMIT` | `200` | Maximum allowable processes/threads preventing fork bombs. |
| `PYTHON_TMPFS_SIZE` | `256m` | Size of in-memory volatile scratch disk mounted at `/tmp`. |
| `PYTHON_HOST_PORT` | `8000` | Port bound to localhost strictly for local standalone development. |

---

## 5. Quick Start

### 5.1. Mode A: Production Deployment (Stratum Island Integration)

1. **Aprovisionar la Base de Datos con Stratum-CLI:**
   ```bash
   stratum db create <TENANT_ORG> python-api --engine postgres
   ```

2. **Configurar el Archivo de Entorno:**
   ```bash
   cp .env.example .env
   nano .env
   ```
   Ajuste `TENANT_ORG`, `DB_PASSWORD` y `REDIS_PASSWORD`.

3. **Iniciar los Servicios:**
   ```bash
   docker compose build app
   docker compose up -d
   ```

4. **Publicar la Ruta en la Isla Organizacional:**
   ```bash
   stratum route add <TENANT_ORG> python-api -d api.example.com -t stratum-app-<TENANT_ORG>-python:8000
   ```

### 5.2. Mode B: Standalone Staging / Pruebas Locales Autónomas (`--profile standalone`)

Para ejecutar Python de forma independiente en un entorno local o servidor de pruebas sin dependencias de `stratum-core`:

1. **Crear la red del inquilino (si no existe):**
   ```bash
   docker network create stratum_tenant_internal
   ```

2. **Configurar variables:**
   ```bash
   cp .env.example .env
   ```
   *(Opcional: descomente `# ports: - "${PYTHON_HOST_PORT:-8000}:8000"` en `docker-compose.yml` para acceder vía localhost:8000).*

3. **Iniciar con el perfil Standalone:**
   ```bash
   docker compose --profile standalone up -d --build
   ```

4. **Verificar el estado:**
   ```bash
   docker compose ps
   ```
   Confirmará que `app`, `postgres` y `redis` se encuentran en ejecución.

---

## 6. Senior Hardening & Scalability Baseline

* **Multi-Stage Builder Sandboxing:** El código de producción se ejecuta en una imagen sin compiladores (`gcc`, `make`, `build-essential`), eliminando herramientas de ataque en caso de intrusión.
* **Unprivileged Execution:** Se ejecuta bajo el usuario `appuser` (UID 1000) con entorno virtual en `/opt/venv`.
* **Signal Forwarding via Tini:** El supervisor `tini` captura y retransmite señales POSIX (`SIGTERM`), permitiendo a Uvicorn y Gunicorn drenar conexiones activas sin terminación forzada por timeout de Docker.
* **Volatile RAM Scratch Space:** Montaje `tmpfs` en `/tmp` (256 MB) con `nosuid,nodev,exec` para almacenamiento volátil sin desgaste en almacenamiento persistente.
* **Kernel Sandboxing:**
  * `no-new-privileges: true` forzado en todos los contenedores.
  * Todas las capacidades Linux eliminadas (`cap_drop: [ALL]`).
  * `pids: 200` limitando creación de procesos y mitigando ataques de denegación de servicio (*fork bombs*).

---

## 7. Authorship, Governance and License

* **Conceived & Designed:** **Sandra Gabriela Puerto Torres (SGPT)** ([LinkedIn](https://www.linkedin.com/in/sandra-puerto/) · [GitHub](https://github.com/sandra-puerto))
* **Commercial Distribution:** **Isora Cloud Group (ICG)** ([isora.com.co](https://isora.com.co))
* **Implementation:** Agentic Engineering with **Google Antigravity AI**
* **License:** Apache License, Version 2.0 (Apache-2.0).
