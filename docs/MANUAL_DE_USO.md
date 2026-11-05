# Manual de Operación y Despliegue Paso a Paso — Stratum-Python
### Stratum Sovereign Multi-Tenant Architecture — Isolation-by-Design Tooling Suite

> **«Aislamiento por diseño, no por disciplina»**  
> *(“Isolation by design, not by discipline”)*
>
> *Stratum es una arquitectura de referencia soberana y un conjunto de herramientas de ingeniería de contenedores para operar múltiples organizaciones independientes sobre una misma infraestructura física o virtual, con aislamiento topológico en namespaces de red y un plano de control administrativo desatendido.*

**Componente:** Carga de Trabajo de Aplicación Web, APIs y Microservicios (Python 3.12+ / FastAPI / Django / Celery — Tier 3)  
**Versión:** 2.0.0  
**Licencia:** Apache License, Version 2.0 (Apache-2.0)  
**Titularidad:** Sandra Gabriela Puerto Torres / Isora Cloud Group  
**Contacto y Soporte:** `contact@isora.com.co` | [https://stratum.isora.com.co](https://stratum.isora.com.co)

---

## 📋 Tabla de Contenidos
1. [Introducción y Rol en la Arquitectura](#1-introducción-y-rol-en-la-arquitectura)
2. [Garantías de Operación Desatendida y Escalabilidad](#2-garantías-de-operación-desatendida-y-escalabilidad)
3. [Requisitos Previos Indispensables](#3-requisitos-previos-indispensables)
4. [Paso 1: Aprovisionar Base de Datos con Stratum-CLI](#4-paso-1-aprovisionar-base-de-datos-con-stratum-cli)
5. [Paso 2: Configuración del Archivo .env](#5-paso-2-configuración-del-archivo-env)
6. [Paso 3: Despliegue en Modo Producción (Integración con la Isla)](#6-paso-3-despliegue-en-modo-producción-integración-con-la-isla)
7. [Paso 4: Despliegue en Modo Standalone (Pruebas Locales Autónomas)](#7-paso-4-despliegue-en-modo-standalone-pruebas-locales-autónomas)
8. [Paso 5: Publicación de Rutas en la Isla Organizacional (Nginx L7)](#8-paso-5-publicación-de-rutas-en-la-isla-organizacional-nginx-l7)
9. [Paso 6: Verificación de Salud y Endpoints de Diagnóstico](#9-paso-6-verificación-de-salud-y-endpoints-de-diagnóstico)
10. [Procesamiento Asíncrono con Celery y Background Workers](#10-procesamiento-asíncrono-con-celery-y-background-workers)
11. [Guía para Frameworks y Migraciones (FastAPI, Django, Flask, Alembic)](#11-guía-para-frameworks-y-migraciones-fastapi-django-flask-alembic)
12. [Copias de Seguridad y Recuperación](#12-copias-de-seguridad-y-recuperación)
13. [Resolución de Problemas Frecuentes (Troubleshooting)](#13-resolución-de-problemas-frecuentes-troubleshooting)

---

## 1. Introducción y Rol en la Arquitectura

`stratum-python` implementa el patrón de **Carga de Trabajo Consumidora (Tier 3)** optimizada para alojar APIs REST, microservicios asíncronos y backends web en Python (FastAPI, Uvicorn, Django, Gunicorn, Flask) en un esquema de aislamiento multi-inquilino estricto:

```mermaid
flowchart TD
    subgraph Host ["Servidor Host (Zero Host Ports - 0.0.0.0 sin enlaces)"]
        subgraph DMZ_NET ["Red Perimetral: stratum_dmz"]
            GW["stratum-core / gateway<br/>(Nginx Proxy Manager)"]
            CORE_PROXY["stratum-core / database<br/>(L4 Stream Proxy :5432)"]
        end

        subgraph DB_NET ["Subred Persistencia: stratum_database_internal (internal: true)"]
            POSTGRES["PostgreSQL 16 Engine"]
        end

        subgraph ORG_ISLAND ["Isla de Inquilino: stratum_${TENANT_ORG}_internal (internal: true)"]
            ORG_ROUTER["stratum-org-nginx<br/>(Router de Frontera L7 & Proxy L4)"]
            ORG_REDIS["stratum-org-redis<br/>(Redis 7 Soberano Dedicado)"]
            
            subgraph PYTHON_STACK ["Workload: stratum-python (Tier 3)"]
                PY_APP["stratum-app-${TENANT_ORG}-python<br/>(FastAPI / Uvicorn :8000)"]
                PY_WORKER["stratum-app-${TENANT_ORG}-python-worker<br/>(Celery Worker Daemon)"]
            end
        end
    end

    GW -->|"Ingreso Web / APIs"| ORG_ROUTER
    ORG_ROUTER -->|"Despacho HTTP :8000"| PY_APP
    PY_APP -->|"Caché, Sesiones y Bus de Tareas :6379"| ORG_REDIS
    PY_WORKER -->|"Consumo de Tareas :6379"| ORG_REDIS
    PY_APP -->|"Conexión SQL :5432 Split-Horizon"| ORG_ROUTER
    PY_WORKER -->|"Conexión SQL :5432 Split-Horizon"| ORG_ROUTER
    ORG_ROUTER -->|"Túnel por DMZ"| CORE_PROXY
    CORE_PROXY -->|"Transacción"| POSTGRES
```

---

## 2. Garantías de Operación Desatendida y Escalabilidad

1. **Gestión Robusta de Señales con Tini (Graceful Shutdown):**
   El contenedor ejecuta [`tini`](https://github.com/krallin/tini) como proceso `PID 1`. Esto garantiza que las señales de terminación (`SIGTERM`) enviadas por Docker durante despliegues o reinicios se propaguen directamente hacia los procesos hijos de Uvicorn/Gunicorn, permitiendo drenar conexiones HTTP activas y cerrar sesiones de base de datos limpiamente sin interrupciones abruptas.

2. **Aislamiento Multi-Etapa sin Compiladores en Producción:**
   El `Dockerfile` compila dependencias y extensiones C en la etapa `builder`. La imagen final `runner` contiene exclusivamente el entorno virtual empaquetado y bibliotecas compartidas (`libpq5`), eliminando herramientas de compilación (`gcc`, `make`) y reduciendo drásticamente la superficie de ataque.

3. **Ejecución No Privilegiada (`appuser`):**
   La aplicación se ejecuta de forma nativa bajo el usuario sin privilegios `appuser` (UID 1000) con entorno virtual en `/opt/venv`, forzando `no-new-privileges: true` y eliminando todas las capacidades Linux (`cap_drop: [ALL]`).

4. **Almacenamiento Temporal Volátil en RAM (`tmpfs`):**
   Se monta un disco en memoria volátil en `/tmp` (256 MB) con `nosuid,nodev,exec` para la gestión rápida de archivos temporales y descargas sin degradar el disco de almacenamiento persistente.

5. **Protección Anti-Bifurcación (Fork Bomb Mitigation):**
   Se impone un límite estricto de procesos por contenedor (`pids: 200`) a través de Cgroups v2 para prevenir denegaciones de servicio accidentales en procesos asíncronos recursivos.

---

## 3. Requisitos Previos Indispensables

Antes de iniciar el despliegue en producción, compruebe que el servidor host cuenta con:
1. **Stratum-Core en Ejecución:** Clúster de base de datos (`PostgreSQL 16`), proxy L4 y la red `stratum_dmz` activos.
2. **Isla Organizacional Activa (`stratum-org`):** La red privada `stratum_${TENANT_ORG}_internal` y su router Nginx de frontera deben estar en funcionamiento.
   ```bash
   # Comprobar la existencia de la red del inquilino (ej: org 'acme')
   docker network ls --filter "name=stratum_acme_internal"
   ```
3. **Stratum-CLI Instalado:** Para el aprovisionamiento automatizado y seguro de credenciales y rutas.

---

## 4. Paso 1: Aprovisionar Base de Datos con Stratum-CLI

En la terminal del servidor host, cree la base de datos y el usuario dedicado para la aplicación Python:

```bash
stratum db create <TENANT_ORG> python-api --engine postgres
```

El comando generará una contraseña criptográfica segura y mostrará los parámetros de conexión requeridos:
* **Host:** `stratum-database-nginx`
* **Base de datos:** `<TENANT_ORG>_db`
* **Usuario:** `<TENANT_ORG>_user`
* **Contraseña:** `[CLAVE_GENERADA]`

---

## 5. Paso 2: Configuración del Archivo .env

Cree el archivo `.env` a partir de la plantilla provista:

```bash
cp .env.example .env
nano .env
```

Ajuste los valores correspondientes al inquilino con parámetros internacionales:

```ini
# Identificador de la organización
TENANT_ORG=acme
TZ=UTC
APP_ENV=production
PORT=8000

# Punto de entrada de la aplicación
PYTHON_IMAGE_TAG=3.12-slim
PYTHON_ENTRYPOINT="uvicorn main:app --host 0.0.0.0 --port 8000"

# Persistencia relacional (obtenida del comando stratum db create)
DB_HOST=stratum-database-nginx
DB_PORT=5432
DB_DATABASE=acme_db
DB_USERNAME=acme_user
DB_PASSWORD=ContrasenaGeneradaPorStratumCli
DB_SSLMODE=prefer

# Caché en memoria (Redis soberano de la isla stratum-org)
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=ContrasenaRedisDeLaIslaOrganizacional

# Límites de cómputo
PYTHON_CPU_LIMIT=2.0
PYTHON_MEM_LIMIT=512M
PYTHON_PIDS_LIMIT=200
```

---

## 6. Paso 3: Despliegue en Modo Producción (Integración con la Isla)

En el modo producción, el microservicio se integra a la infraestructura de `stratum-org` y `stratum-core`:

```bash
# Construir la imagen con entorno virtual optimizado
docker compose build app

# Levantar los servicios de la aplicación
docker compose up -d
```

Monitoree el arranque y la salud del servicio:
```bash
docker compose logs -f app
```

---

## 7. Paso 4: Despliegue en Modo Standalone (Pruebas Locales Autónomas)

Si un desarrollador o ingeniero de QA desea probar la API en su estación de trabajo o servidor local sin dependencias de `stratum-core` ni `stratum-org`:

```mermaid
flowchart TD
    subgraph Staging_Host ["Host de Pruebas / Estación Local"]
        subgraph STANDALONE_ISLAND ["Red Interna: stratum_tenant_internal"]
            ST_APP["stratum-app-tenant-python<br/>(FastAPI / Uvicorn :8000)"]
            ST_WORKER["stratum-app-tenant-python-worker<br/>(Celery Worker)"]
            ST_DB["stratum-app-tenant-python-postgres-standalone<br/>(PostgreSQL 16)"]
            ST_REDIS["stratum-app-tenant-python-redis-standalone<br/>(Redis 7)"]
        end
    end

    DEV["Navegador / Cliente Local"] -->|"Acceso Directo :8000"| ST_APP
    ST_APP -->|"Conexión SQL :5432"| ST_DB
    ST_APP -->|"Caché y Colas :6379"| ST_REDIS
    ST_WORKER -->|"Cola de Tareas :6379"| ST_REDIS
    ST_WORKER -->|"Conexión SQL :5432"| ST_DB
```

### Pasos de Despliegue Standalone:
1. **Crear la red del inquilino (si no existe):**
   ```bash
   docker network create stratum_tenant_internal
   ```
2. **Habilitar puerto local (opcional):**  
   Descomente la línea de puertos en `docker-compose.yml` (`- "${PYTHON_HOST_PORT:-8000}:8000"`).
3. **Ejecutar con el perfil `standalone`:**
   ```bash
   docker compose --profile standalone up -d --build
   ```
   Este modo levantará automáticamente los contenedores dedicados `postgres` y `redis` locales con alias de red totalmente compatibles (`stratum-database-nginx` y `redis`).

### Verificación de Estado en Standalone:
```bash
docker compose ps
```
Confirmará 3 o 4 contenedores en estado `Up` o `healthy`:
* `stratum-app-<org>-python`
* `stratum-app-<org>-python-postgres-standalone`
* `stratum-app-<org>-python-redis-standalone`
* *(Opcional)* `stratum-app-<org>-python-worker`

---

## 8. Paso 5: Publicación de Rutas en la Isla Organizacional (Nginx L7)

Para exponer la API hacia el exterior o aplicaciones cliente a través del router perimetral Nginx de `stratum-org`:

```bash
stratum route add <TENANT_ORG> python-api -d api.example.com -t stratum-app-<TENANT_ORG>-python:8000
```

Recargue la configuración del router:
```bash
stratum route reload <TENANT_ORG>
```

---

## 9. Paso 6: Verificación de Salud y Endpoints de Diagnóstico

### 1. Comprobar estado de los contenedores
```bash
docker compose ps
```

### 2. Probar endpoint de estado en vivo
```bash
docker compose exec app curl -s http://127.0.0.1:8000/
```
Salida esperada:
```json
{
  "service": "stratum-python",
  "workload": "python-suite",
  "version": "2.0.0",
  "status": "OPERATIONAL",
  "tenant": "<TENANT_ORG>"
}
```

### 3. Probar endpoint de diagnóstico y salud profunda
```bash
docker compose exec app curl -s http://127.0.0.1:8000/health
```
Salida esperada:
```json
{
  "status": "UP",
  "tenant": "<TENANT_ORG>",
  "components": {
    "database": { "status": "CONNECTED" },
    "cache": { "status": "CONNECTED" }
  }
}
```

---

## 10. Procesamiento Asíncrono con Celery y Background Workers

Para tareas de larga duración (envío de correos, procesamiento de archivos, cálculos pesados), levante el contenedor dedicado `worker`:

```bash
docker compose --profile worker up -d
```

### Ejemplo de Configuración en Código Python (`src/worker.py`):
```python
import os
from celery import Celery

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

broker_url = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0"
backend_url = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/1"

celery_app = Celery("tasks", broker=broker_url, backend=backend_url)

@celery_app.task
def process_data(payload):
    # Lógica de procesamiento en background
    return {"status": "SUCCESS"}
```

---

## 11. Guía para Frameworks y Migraciones (FastAPI, Django, Flask, Alembic)

### Ejecutar Migraciones de Base de Datos
* **Con Alembic (FastAPI / SQLAlchemy):**
  ```bash
  docker compose exec app alembic upgrade head
  ```
* **Con Django:**
  ```bash
  docker compose exec app python manage.py migrate
  ```

### Instalar Nuevas Dependencias en Desarrollo
Agregue la librería a `src/requirements.txt` y ejecute:
```bash
docker compose exec app pip install -r /app/src/requirements.txt
```

---

## 12. Copias de Seguridad y Recuperación

### Respaldo de Base de Datos
Utilice la CLI oficial de Stratum:
```bash
stratum backup <TENANT_ORG> python-api -e postgres
```

---

## 13. Resolución de Problemas Frecuentes (Troubleshooting)

### Error: `could not translate host name "stratum-database-nginx" to address`
* **Causa:** El contenedor no está adjunto a la red `stratum_${TENANT_ORG}_internal` o el router de frontera está apagado.
* **Solución:** Verifique la red con `docker network inspect stratum_<org>_internal`.

### Error: `Connection refused` en Redis
* **Causa:** La contraseña de Redis en `.env` no coincide con la configurada en la isla.
* **Solución:** Verifique `REDIS_PASSWORD` en `.env` y el estado del contenedor `redis`.

### La aplicación no detecta cambios en el código
* **Solución:** Verifique que el volumen `- ./src:/app/src:rw` esté activo y que el servidor se ejecute con `--reload` durante el desarrollo local:
  ```bash
  PYTHON_ENTRYPOINT="uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
  ```
