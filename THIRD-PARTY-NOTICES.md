# Third-Party Notices & Upstream Container Licenses — Stratum-Python

> **Informational Notice — Not Legal Advice:**  
> Stratum-Python (the infrastructure orchestration, Dockerfile, Compose definitions, starter probes, and documentation created by **Sandra Gabriela Puerto Torres (SGPT)** / **Isora Cloud Group**) is distributed under the **Apache License, Version 2.0 (Apache-2.0)**. When building or deploying `stratum-python`, operators pull and execute upstream third-party base images, database/cache images, and Python packages under each upstream project's own license terms.  
>  
> This inventory summarizes declared upstream licenses for planning and transparency **without offering legal opinions**. Before offering any Stratum deployment as a hosted or commercial managed service to external third parties, review all dependencies and any flagged ecosystem components with qualified intellectual property counsel.

---

## 1. Container Images Orchestrated by `stratum-python`

| Image / Project | Role in `stratum-python` | Upstream License | Commercial Deployment Notes |
| :--- | :--- | :--- | :--- |
| **`python:3.12-slim`** | Multi-stage build and hardened runtime base image | **PSF License 2.0** *(on Debian Slim userland)* | Permissive language license; underlying Debian packages carry mixed GPL/LGPL/MIT/BSD licenses. |
| **`valkey/valkey:8.1-alpine`** | Dedicated in-memory cache & Celery broker (`*-dedicated`, `standalone`) | **BSD-3-Clause** (Linux Foundation) | Permissive OSI license. Replaces source-available Redis >= 7.4 (RSALv2/SSPLv1/AGPLv3). Retain upstream copyright and BSD-3-Clause notices. |
| **`postgres:16-alpine`** | Dedicated relational persistence (`*-dedicated`, `standalone`) | **PostgreSQL License** (Permissive, MIT/BSD-style) | Permissive OSI license. Retain upstream copyright notice. |

---

## 2. Core Python Runtime Packages (`src/requirements.txt`)

| Package | Role | Upstream License | Notes |
| :--- | :--- | :--- | :--- |
| **`fastapi` / `starlette` / `pydantic`** | ASGI REST API framework and data validation | **MIT** / **BSD-3-Clause** | Permissive OSI licenses. |
| **`uvicorn`** | High-performance ASGI application server | **BSD-3-Clause** | Permissive OSI license. |
| **`celery` / `kombu` / `billiard` / `amqp`** | Distributed asynchronous task worker & AMQP/RESP transport | **BSD-3-Clause** | Permissive OSI license. |
| **`redis`** (`redis-py`) | RESP2/RESP3 wire-protocol client connecting to Valkey 8.1 | **MIT** | Permissive OSI license (client library, distinct from Redis server >= 7.4 licensing). |
| **`psycopg2-binary`** | PostgreSQL DB-API 2.0 adapter (`libpq` wheel) | **LGPL-3.0** *(with OpenSSL/PostgreSQL linking exceptions)* | Dynamically linked wheel; review LGPL-3.0 notice/redistribution terms if distributing modified binary wheels or frozen images. |

---

## 3. Related Stratum Ecosystem Upstream Licenses (Context)

When `stratum-python` operates alongside `stratum-core` or `stratum-org` in `multi-org` / `unique-org`, see the central [`stratum-core/THIRD-PARTY-NOTICES.md`](../stratum-core/THIRD-PARTY-NOTICES.md) for ecosystem-wide notices (including **`mongo:8.0` [SSPL v1 — `[LEGAL-REVIEW-REQUIRED — HIGH]`]**, **`nextcloud:31-apache` [AGPL-3.0]**, and **`sharelatex/sharelatex:5.5.0` [AGPL-3.0]**).

---

## 4. Nominative Trademark Fair Use Notice

All references to third-party trademarks (including **Redis®**, which is cited strictly in a nominative sense when documenting historical architecture ADRs, migration drain notices, network compatibility aliases such as `redis`, `redis://` URIs, `REDISCLI_AUTH`, or **RESP2/RESP3** wire-protocol clients such as `redis-py`) remain the exclusive property of their respective trademark owners and do not imply endorsement, sponsorship, or affiliation.
