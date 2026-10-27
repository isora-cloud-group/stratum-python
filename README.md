# Stratum-Python · Enterprise Workload Architecture
*(Python 3.12+ · FastAPI / Django / Celery)*

> *"Isolation by design, not by discipline."*
>
> 📖 **[Manual de Operación y Despliegue Paso a Paso](docs/MANUAL_DE_USO.md)**

[![Platform](https://img.shields.io/badge/Platform-Stratum%20Core%20v2.0-4f46e5?style=for-the-badge&logo=docker&logoColor=white)](#1-overview)
[![Author](https://img.shields.io/badge/Author-Sandra%20Puerto%20%7C%20Isora-f59e0b?style=for-the-badge&logo=linkedin&logoColor=white)](https://stratum.isora.com.co)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Production%20Ready-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Security](https://img.shields.io/badge/Security-Cap--Drop%20%7C%20No--New--Privileges-emerald?style=for-the-badge)](SECURITY.md)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg?style=for-the-badge)](LICENSE)

**Product Suite:** Stratum Sovereign Multi-Tenant Architecture  
**Repository:** `stratum-python` *(python-stratum)*  
**Component:** `consumer-workload`  
**Pattern:** Stratum Sovereign Consumer (Tier 3)  
**Revision:** 1.0.0  
**Status:** Production  

---

## 1. Overview

`stratum-python` provides an enterprise-ready, code-agnostic container environment and runtime for **Python (3.12+ / 4+ / latest)** applications (FastAPI, Django, Flask, Celery) engineered to operate as a **pure Tier 3 Consumer Workload** within the **Stratum-Core Organization Island Architecture**.

> **Separation of Concerns:** Stratum does not dictate application frameworks or maintain third-party Python package versions. Your development team or CI/CD pipeline places or clones the application code directly into `src/`. If `src/requirements.txt` is present, it is automatically installed into an isolated virtual environment. Stratum handles container hardening, signal management via Tini, non-root execution (`appuser`), zero-trust network boundaries, database connectivity, and sovereign in-memory caching.

### Architectural Invariants
* **Code-Agnostic & Zero Maintenance:** The Python runtime image tag is parameterized via `PYTHON_IMAGE_TAG` in `.env` (supports `3.12-slim`, `3.13-slim`, `4-slim`, `latest`), preventing runtime obsolescence.
* **Zero Host Ports:** No published ports (`ports:` is empty). All inbound traffic arrives via the organization frontier Nginx router.
* **Internal Network Confinement:** Connected strictly to `stratum_${TENANT_ORG}_internal` (`external: true`). Zero access to `stratum_dmz`.
* **Split-Horizon Relational Persistence:** Connects to PostgreSQL via `stratum-database-nginx:5432` with connection pooling.
* **Sovereign Local Cache & Task Queue:** Dedicated Redis 7 container for caching, sessions, and Celery background workers (ADR-0003).
* **Container Hardening:** Runs as unprivileged user `appuser`, Tini process manager, `cap_drop: [ALL]`, `no-new-privileges: true`.

---

## 2. Quick Start

```bash
# 1. Provision database for your tenant using Stratum-CLI
stratum db create acme python-api --engine postgres

# 2. Configure environment
cp .env.example .env
nano .env

# 3. Start the workload
docker compose up -d --build

# 4. Expose route through the organization router
stratum route add acme python-api stratum-app-acme-python:8000 --domain api.acme.example.com
```

---

## 3. License & Authorship
- **Author & Copyright:** Sandra Gabriela Puerto Torres / Isora Cloud Group
- **License:** Apache License, Version 2.0 (Apache-2.0)
