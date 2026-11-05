"""
=============================================================================
STRATUM-PYTHON — Sovereign Enterprise Microservice Starter
Repository: stratum-python
Isolation by design, not by discipline.
=============================================================================
"""

import os
import sys
import time
from typing import Dict, Any
from fastapi import FastAPI, Response, status
from fastapi.responses import JSONResponse

# Optional integrations with graceful fallback
try:
    import psycopg2
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False

try:
    import redis
    HAS_REDIS = True
except ImportError:
    HAS_REDIS = False

try:
    from celery import Celery
    HAS_CELERY = True
except ImportError:
    HAS_CELERY = False
    Celery = None

app = FastAPI(
    title="Stratum Python Sovereign Workload",
    description="Enterprise Python 3.12+ runtime for Stratum Multi-Tenant Architecture",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

TENANT_ORG = os.getenv("TENANT_ORG", "tenant")
APP_ENV = os.getenv("APP_ENV", "production")
DB_HOST = os.getenv("DB_HOST", "stratum-database-nginx")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_DATABASE = os.getenv("DB_DATABASE", f"{TENANT_ORG}_db")
DB_USERNAME = os.getenv("DB_USERNAME", f"{TENANT_ORG}_user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_SSLMODE = os.getenv("DB_SSLMODE", "prefer")

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

START_TIME = time.time()

# Background Celery application initialization for worker containers
if HAS_CELERY and Celery is not None:
    broker_url = f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/0" if REDIS_PASSWORD else f"redis://{REDIS_HOST}:{REDIS_PORT}/0"
    celery_app = Celery("main", broker=broker_url, backend=broker_url)
    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone=os.getenv("TZ", "UTC"),
        enable_utc=True,
    )

    @celery_app.task(name="main.ping")
    def celery_ping():
        return "pong"
else:
    celery_app = None


def check_database() -> Dict[str, Any]:
    if not HAS_PSYCOPG2 or not DB_PASSWORD:
        return {"status": "STANDBY", "detail": "psycopg2 not loaded or DB_PASSWORD unset"}
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_DATABASE,
            user=DB_USERNAME,
            password=DB_PASSWORD,
            sslmode=DB_SSLMODE,
            connect_timeout=3
        )
        conn.close()
        return {"status": "CONNECTED", "host": DB_HOST, "database": DB_DATABASE}
    except Exception as exc:
        return {"status": "UNREACHABLE", "error": str(exc).split("\n")[0]}


def check_redis() -> Dict[str, Any]:
    if not HAS_REDIS or not REDIS_PASSWORD:
        return {"status": "STANDBY", "detail": "redis-py not loaded or REDIS_PASSWORD unset"}
    try:
        r = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            password=REDIS_PASSWORD,
            socket_connect_timeout=2,
            socket_timeout=2
        )
        r.ping()
        return {"status": "CONNECTED", "host": REDIS_HOST, "port": REDIS_PORT}
    except Exception as exc:
        return {"status": "UNREACHABLE", "error": str(exc).split("\n")[0]}


def check_celery() -> Dict[str, Any]:
    if not HAS_CELERY:
        return {"status": "STANDBY", "detail": "celery package not loaded"}
    return {"status": "AVAILABLE", "broker": f"{REDIS_HOST}:{REDIS_PORT}"}


@app.get("/")
def root():
    return {
        "service": "stratum-python",
        "workload": "python-suite",
        "pattern": "Stratum Sovereign Consumer (Tier 3)",
        "version": "2.0.0",
        "status": "OPERATIONAL",
        "tenant": TENANT_ORG,
        "environment": APP_ENV,
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "slogan": "Isolation by design, not by discipline.",
        "components": {
            "database": HAS_PSYCOPG2,
            "cache": HAS_REDIS,
            "worker": HAS_CELERY
        }
    }


@app.get("/health")
def health(response: Response):
    db_status = check_database()
    redis_status = check_redis()
    celery_status = check_celery()

    # In decoupled microservices, database/redis initialization might occur asynchronously
    is_healthy = db_status.get("status") in ["CONNECTED", "STANDBY"] and \
                 redis_status.get("status") in ["CONNECTED", "STANDBY"]

    if not is_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "UP" if is_healthy else "DEGRADED",
        "tenant": TENANT_ORG,
        "environment": APP_ENV,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "components": {
            "database": db_status,
            "cache": redis_status,
            "worker": celery_status
        }
    }


@app.get("/ready")
def ready():
    return {"status": "READY", "tenant": TENANT_ORG}
