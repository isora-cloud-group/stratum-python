"""
=============================================================================
STRATUM-PYTHON — Sovereign Enterprise Microservice Starter
Repository: stratum-python
Isolation by design, not by discipline.
=============================================================================
"""

import logging
import os
import time
from typing import Any, Dict
from urllib.parse import quote_plus

from fastapi import FastAPI, Response, status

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

logger = logging.getLogger("stratum.python")

APP_PROJECT = os.getenv("APP_PROJECT", "python")
TENANT_ORG = os.getenv("TENANT_ORG", "tenant")
APP_ENV = os.getenv("APP_ENV", "production")
IS_PRODUCTION = APP_ENV.strip().lower() == "production"

DB_HOST = os.getenv("DB_HOST", "stratum-database-nginx")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME") or os.getenv("DB_DATABASE") or f"{TENANT_ORG}_{APP_PROJECT}"
DB_USER = os.getenv("DB_USER") or os.getenv("DB_USERNAME") or f"{TENANT_ORG}_{APP_PROJECT}"
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_SSLMODE = os.getenv("DB_SSLMODE", "prefer")

# Valkey 8.1 RESP2/RESP3 configuration (reads uniform CACHE_* with REDIS_* fallback)
CACHE_HOST = os.getenv("CACHE_HOST") or os.getenv("REDIS_HOST") or "valkey"
CACHE_PORT = int(os.getenv("CACHE_PORT") or os.getenv("REDIS_PORT") or "6379")
CACHE_USER = os.getenv("CACHE_USER") or os.getenv("REDIS_USERNAME") or ""
CACHE_PASSWORD = os.getenv("CACHE_PASSWORD") or os.getenv("REDIS_PASSWORD") or ""
CACHE_PREFIX = os.getenv("CACHE_PREFIX") or os.getenv("REDIS_PREFIX") or ""

# Nominative compatibility aliases for downstream modules
DB_DATABASE = DB_NAME
DB_USERNAME = DB_USER
REDIS_HOST = CACHE_HOST
REDIS_PORT = CACHE_PORT
REDIS_USERNAME = CACHE_USER
REDIS_PASSWORD = CACHE_PASSWORD
REDIS_PREFIX = CACHE_PREFIX

app = FastAPI(
    title="Stratum Python Sovereign Workload",
    description="Enterprise Python 3.12+ runtime for Stratum Multi-Tenant Architecture",
    version="3.1.0",
    docs_url=None if IS_PRODUCTION else "/docs",
    redoc_url=None if IS_PRODUCTION else "/redoc",
    openapi_url=None if IS_PRODUCTION else "/openapi.json",
)

START_TIME = time.time()


def build_celery_broker_url() -> str:
    """Builds an RFC-3986 encoded RESP broker URI with ACL user/password for Valkey / Celery."""
    user = quote_plus(CACHE_USER) if CACHE_USER else ""
    pw = quote_plus(CACHE_PASSWORD) if CACHE_PASSWORD else ""
    if user or pw:
        return f"redis://{user}:{pw}@{CACHE_HOST}:{CACHE_PORT}/0"
    return f"redis://{CACHE_HOST}:{CACHE_PORT}/0"


# Background Celery application initialization for worker containers
# Configured for Valkey 8.1 prefix-scoped ACLs (disabled pidbox gossip/mingle/remote control)
if HAS_CELERY and Celery is not None:
    broker_url = build_celery_broker_url()
    transport_opts: Dict[str, Any] = {"global_keyprefix": CACHE_PREFIX} if CACHE_PREFIX else {}
    celery_app = Celery("main", broker=broker_url, backend=broker_url)
    celery_app.conf.update(
        task_serializer="json",
        accept_content=["json"],
        result_serializer="json",
        timezone=os.getenv("TZ", "UTC"),
        enable_utc=True,
        worker_enable_remote_control=False,
        worker_send_task_events=False,
        broker_transport_options=transport_opts,
        result_backend_transport_options=transport_opts,
    )

    @celery_app.task(name="main.ping")
    def celery_ping():
        return "pong"
else:
    celery_app = None


def check_database() -> Dict[str, Any]:
    if not HAS_PSYCOPG2 or not DB_PASSWORD:
        return {
            "status": "STANDBY",
            "engine": "postgresql",
            "detail": "psycopg2 not loaded or DB_PASSWORD unset",
        }
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            sslmode=DB_SSLMODE,
            connect_timeout=3,
        )
        conn.close()
        result: Dict[str, Any] = {"status": "CONNECTED", "engine": "postgresql"}
        if not IS_PRODUCTION:
            result["host"] = DB_HOST
            result["database"] = DB_NAME
        return result
    except Exception as exc:
        logger.warning("Database health check failed (%s)", type(exc).__name__)
        return {
            "status": "UNREACHABLE",
            "engine": "postgresql",
            "detail": "database connection failed",
        }


def check_cache() -> Dict[str, Any]:
    """Checks Valkey 8.1 connectivity via RESP2/RESP3 wire-protocol client."""
    if not HAS_REDIS or not CACHE_PASSWORD:
        return {
            "status": "STANDBY",
            "engine": "valkey",
            "protocol": "RESP (redis-py compatible)",
            "detail": "cache client not loaded or CACHE_PASSWORD unset",
        }
    try:
        client = redis.Redis(
            host=CACHE_HOST,
            port=CACHE_PORT,
            username=CACHE_USER or None,
            password=CACHE_PASSWORD,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
        client.ping()
        result: Dict[str, Any] = {
            "status": "CONNECTED",
            "engine": "valkey",
            "protocol": "RESP (redis-py compatible)",
        }
        if not IS_PRODUCTION:
            result["host"] = CACHE_HOST
            result["port"] = CACHE_PORT
        return result
    except Exception as exc:
        logger.warning("Cache health check failed (%s)", type(exc).__name__)
        return {
            "status": "UNREACHABLE",
            "engine": "valkey",
            "protocol": "RESP (redis-py compatible)",
            "detail": "cache connection failed",
        }


# Backward-compatible nominative alias
check_redis = check_cache


def check_celery() -> Dict[str, Any]:
    if not HAS_CELERY:
        return {
            "status": "STANDBY",
            "engine": "celery",
            "detail": "celery package not loaded",
        }
    if not CACHE_PASSWORD:
        return {
            "status": "STANDBY",
            "engine": "celery",
            "broker_engine": "valkey",
            "detail": "CACHE_PASSWORD unset",
        }
    result: Dict[str, Any] = {
        "status": "AVAILABLE",
        "engine": "celery",
        "broker_engine": "valkey",
    }
    if not IS_PRODUCTION:
        result["broker"] = f"{CACHE_HOST}:{CACHE_PORT}"
    return result


@app.get("/")
def root():
    return {
        "service": "stratum-python",
        "project": APP_PROJECT,
        "workload": "python-suite",
        "pattern": "Stratum Sovereign Consumer (Tier 3)",
        "version": "3.1.0",
        "status": "OPERATIONAL",
        "tenant": TENANT_ORG,
        "environment": APP_ENV,
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "slogan": "Isolation by design, not by discipline.",
        "components": {
            "database": HAS_PSYCOPG2,
            "cache": HAS_REDIS,
            "cache_engine": "valkey",
            "worker": HAS_CELERY,
        },
    }


@app.get("/health")
def health(response: Response):
    db_status = check_database()
    cache_status = check_cache()
    celery_status = check_celery()

    # In decoupled microservices or brokerless unique-org APIs, STANDBY is healthy
    is_healthy = db_status.get("status") in ["CONNECTED", "STANDBY"] and cache_status.get("status") in [
        "CONNECTED",
        "STANDBY",
    ]

    if not is_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "UP" if is_healthy else "DEGRADED",
        "project": APP_PROJECT,
        "tenant": TENANT_ORG,
        "environment": APP_ENV,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "components": {
            "database": db_status,
            "cache": cache_status,
            "worker": celery_status,
        },
    }


@app.get("/ready")
def ready():
    return {"status": "READY", "project": APP_PROJECT, "tenant": TENANT_ORG}
