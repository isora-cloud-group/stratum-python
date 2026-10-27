# Manual de Operación y Despliegue Paso a Paso — Stratum-Python
### Stratum Sovereign Multi-Tenant Architecture — Isolation-by-Design Tooling Suite

> **«Aislamiento por diseño, no por disciplina»**  
> *(“Isolation by design, not by discipline”)*
>
> *Stratum es una arquitectura de referencia y un conjunto de herramientas para operar múltiples organizaciones (inquilinos) sobre una misma infraestructura, con aislamiento de red por organización y un plano de control administrativo en línea de comandos. Está diseñada para reducir la dependencia de la disciplina operativa en el aislamiento entre inquilinos, y no constituye garantía de resultado.*

**Componente:** Carga de Trabajo de Aplicación Web y APIs (Python 3.12+ / FastAPI / Django — Tier 3)  
**Versión:** 1.0.0  
**Licencia:** Apache License, Version 2.0 (Apache-2.0)  
**Titularidad:** Sandra Gabriela Puerto Torres / Isora Cloud Group  
**Contacto y Soporte:** `contact@isora.com.co` | [https://sandrapuerto.com](https://sandrapuerto.com)

---

## 📋 Tabla de Contenidos
1. [Introducción y Rol en la Arquitectura](#1-introducción-y-rol-en-la-arquitectura)
2. [Requisitos Previos Indispensables](#2-requisitos-previos-indispensables)
3. [Paso 1: Aprovisionar Base de Datos con Stratum-CLI](#3-paso-1-aprovisionar-base-de-datos-con-stratum-cli)
4. [Paso 2: Configuración del Archivo .env](#4-paso-2-configuración-del-archivo-env)
5. [Paso 3: Construcción y Despliegue](#5-paso-3-construcción-y-despliegue)
6. [Paso 4: Publicación de la Ruta L7 en la Isla Organizacional](#6-paso-4-publicación-de-la-ruta-l7-en-la-isla-organizacional)
7. [Paso 5: Verificación de Salud](#7-paso-5-verificación-de-salud)
8. [Integración con Celery y Tareas en Segundo Plano](#8-integración-con-celery-y-tareas-en-segundo-plano)
9. [Resolución de Problemas Frecuentes (Troubleshooting)](#9-resolución-de-problemas-frecuentes-troubleshooting)

---

## 1. Introducción y Rol en la Arquitectura

`stratum-python` implementa el patrón de **Carga de Trabajo Consumidora (Tier 3)** optimizada para APIs de alto rendimiento con FastAPI/Uvicorn o frameworks como Django y Flask.

```
                  [stratum-org Router (Nginx L7)]
                                 │
  ┌──────────────────────────────┴─────────────────────────────┐
  │ Red Interna: stratum_<org>_internal                        │
  │                                                            │
  │  ┌──────────────────────────┐    ┌──────────────────────┐  │
  │  │ stratum-app-<org>-python │    │ Redis Soberano       │  │
  │  │ (Python 3.12 + Gunicorn) │◄──►│ (Caché / Celery Bus) │  │
  │  └─────────────┬────────────┘    └──────────────────────┘  │
  │                │                                           │
  │                ▼ Conecta a: stratum-database-nginx:5432    │
  │  [Enrutado vía Split-Horizon hacia PostgreSQL en DMZ]      │
  └────────────────────────────────────────────────────────────┘
```

---

## 2. Requisitos Previos Indispensables

1. **Stratum-Core en Ejecución:** Capa de datos PostgreSQL activa.
2. **Isla Organizacional Activa:** Red privada `stratum_${TENANT_ORG}_internal` desplegada.

---

## 3. Paso 1: Aprovisionar Base de Datos con Stratum-CLI

```bash
stratum db create <TENANT_ORG> python-api --engine postgres
```

---

## 4. Paso 2: Configuración del Archivo .env

```bash
cp .env.example .env
nano .env
```

---

## 5. Paso 3: Construcción y Despliegue

```bash
# Validar sintaxis
### Modo A: Producción Soberana en Stratum (Recomendado)
En producción, Python se conecta automáticamente al Redis soberano provisto por `stratum-org` y a la base de datos del Core:

```bash
docker compose up -d --build
```

*(Si utiliza una imagen pre-compilada desde un registro CI/CD, defina `PYTHON_IMAGE=ghcr.io/org/app:v1` en su `.env` y ejecute `docker compose up -d` sin `--build`).*

### Modo B: Staging / Pruebas Locales Autónomas (`--profile standalone`)
Si desea probar el servicio en su máquina local sin la isla `stratum-org`:
1. Descomente la sección `ports:` en `docker-compose.yml` (`- "8000:8000"`).
2. Ejecute con el perfil `standalone` (levanta un Redis local exclusivo):
```bash
docker compose --profile standalone up -d --build
```

---

## 6. Paso 4: Publicación de la Ruta L7 en la Isla Organizacional

```bash
stratum route add <TENANT_ORG> python-api stratum-app-<TENANT_ORG>-python:8000 --domain api.<TENANT_ORG>.example.com
```

---

## 7. Paso 5: Verificación de Salud

```bash
# Probar endpoint de salud
docker compose exec app curl -s http://127.0.0.1:8000/health
# Salida esperada: {"status":"UP","tenant":"<TENANT_ORG>", ...}

# Probar endpoint de diagnóstico
docker compose exec app curl -s http://127.0.0.1:8000/api/ping
```

---

## 8. Integración con Celery y Tareas en Segundo Plano

El contenedor local de Redis puede ser consumido por Celery configurando en su código de Python:
```python
CELERY_BROKER_URL = f"redis://:{os.getenv('REDIS_PASSWORD')}@redis:6379/0"
CELERY_RESULT_BACKEND = f"redis://:{os.getenv('REDIS_PASSWORD')}@redis:6379/1"
```

---

## 9. Resolución de Problemas Frecuentes (Troubleshooting)

### Error: `could not translate host name "stratum-database-nginx" to address`
* **Solución:** Verifique que el contenedor esté adjunto a `stratum_${TENANT_ORG}_internal` y que el enrutador de frontera de la isla esté en ejecución.
