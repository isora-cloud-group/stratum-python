"""
=============================================================================
STRATUM-PYTHON — API Unit & Integration Tests
Repository: stratum-python
Isolation by design, not by discipline.
=============================================================================
"""

import importlib
import os
import sys
import unittest
from unittest.mock import patch

# Ensure repository root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Configure test environment variables using the uniform Stratum v3.1.0 contract
os.environ["APP_PROJECT"] = "python-test"
os.environ["TENANT_ORG"] = "test-tenant"
os.environ["APP_ENV"] = "testing"
os.environ["DB_NAME"] = "test_tenant_python"
os.environ["DB_USER"] = "test_tenant_python"
os.environ["DB_PASSWORD"] = "test-password"
os.environ["CACHE_HOST"] = "valkey"
os.environ["CACHE_PORT"] = "6379"
os.environ["CACHE_USER"] = "test-tenant_python-test"
os.environ["CACHE_PASSWORD"] = "test-valkey-password"
os.environ["CACHE_PREFIX"] = "test-tenant_python-test:"

try:
    from fastapi.testclient import TestClient
    import src.main as main_mod

    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False
    main_mod = None


class TestStratumPythonAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not HAS_FASTAPI:
            raise unittest.SkipTest("FastAPI not installed in runtime environment")
        cls.client = TestClient(main_mod.app)

    def tearDown(self):
        if HAS_FASTAPI:
            os.environ["APP_PROJECT"] = "python-test"
            os.environ["TENANT_ORG"] = "test-tenant"
            os.environ["APP_ENV"] = "testing"
            os.environ["DB_NAME"] = "test_tenant_python"
            os.environ["DB_USER"] = "test_tenant_python"
            os.environ["DB_PASSWORD"] = "test-password"
            os.environ["CACHE_HOST"] = "valkey"
            os.environ["CACHE_PORT"] = "6379"
            os.environ["CACHE_USER"] = "test-tenant_python-test"
            os.environ["CACHE_PASSWORD"] = "test-valkey-password"
            os.environ["CACHE_PREFIX"] = "test-tenant_python-test:"
            for legacy_var in (
                "DB_DATABASE",
                "DB_USERNAME",
                "REDIS_HOST",
                "REDIS_PORT",
                "REDIS_USERNAME",
                "REDIS_PASSWORD",
                "REDIS_PREFIX",
            ):
                os.environ.pop(legacy_var, None)
            importlib.reload(main_mod)

    def test_root_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["service"], "stratum-python")
        self.assertEqual(data["project"], "python-test")
        self.assertEqual(data["workload"], "python-suite")
        self.assertEqual(data["version"], "3.1.0")
        self.assertEqual(data["status"], "OPERATIONAL")
        self.assertEqual(data["tenant"], "test-tenant")
        self.assertEqual(data["environment"], "testing")
        self.assertIn("uptime_seconds", data)
        self.assertEqual(data["slogan"], "Isolation by design, not by discipline.")
        self.assertEqual(data["components"]["cache_engine"], "valkey")

    def test_ready_endpoint(self):
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "READY")
        self.assertEqual(data["project"], "python-test")
        self.assertEqual(data["tenant"], "test-tenant")

    def test_health_endpoint_response_structure(self):
        response = self.client.get("/health")
        self.assertIn(response.status_code, [200, 503])
        data = response.json()
        self.assertIn("status", data)
        self.assertEqual(data["tenant"], "test-tenant")
        self.assertIn("components", data)
        self.assertIn("database", data["components"])
        self.assertIn("cache", data["components"])
        self.assertEqual(data["components"]["cache"]["engine"], "valkey")
        self.assertIn("RESP", data["components"]["cache"]["protocol"])
        self.assertIn("worker", data["components"])

    def test_legacy_env_fallback_support(self):
        for key in (
            "DB_NAME",
            "DB_USER",
            "CACHE_HOST",
            "CACHE_PORT",
            "CACHE_USER",
            "CACHE_PASSWORD",
            "CACHE_PREFIX",
        ):
            os.environ.pop(key, None)
        os.environ["DB_DATABASE"] = "legacy_db"
        os.environ["DB_USERNAME"] = "legacy_user"
        os.environ["REDIS_HOST"] = "legacy-redis"
        os.environ["REDIS_PORT"] = "6380"
        os.environ["REDIS_USERNAME"] = "legacy_acl_user"
        os.environ["REDIS_PASSWORD"] = "legacy-secret"
        os.environ["REDIS_PREFIX"] = "legacy_prefix:"
        reloaded = importlib.reload(main_mod)
        self.assertEqual(reloaded.DB_NAME, "legacy_db")
        self.assertEqual(reloaded.DB_USER, "legacy_user")
        self.assertEqual(reloaded.CACHE_HOST, "legacy-redis")
        self.assertEqual(reloaded.CACHE_PORT, 6380)
        self.assertEqual(reloaded.CACHE_USER, "legacy_acl_user")
        self.assertEqual(reloaded.CACHE_PASSWORD, "legacy-secret")
        self.assertEqual(reloaded.CACHE_PREFIX, "legacy_prefix:")

    def test_standby_when_credentials_unset(self):
        os.environ["DB_PASSWORD"] = ""
        os.environ["CACHE_PASSWORD"] = ""
        reloaded = importlib.reload(main_mod)
        client = TestClient(reloaded.app)
        res = client.get("/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["status"], "UP")
        self.assertEqual(body["components"]["cache"]["status"], "STANDBY")
        self.assertEqual(body["components"]["cache"]["engine"], "valkey")
        self.assertEqual(body["components"]["worker"]["status"], "STANDBY")

    def test_celery_broker_url_and_acl_prefix_config(self):
        os.environ["CACHE_USER"] = "acme_py"
        os.environ["CACHE_PASSWORD"] = "p@ss:w/ord#1?"
        os.environ["CACHE_PREFIX"] = "acme_py:"
        reloaded = importlib.reload(main_mod)
        uri = reloaded.build_celery_broker_url()
        self.assertIn("p%40ss%3Aw%2Ford%231%3F", uri)
        self.assertTrue(uri.startswith("redis://acme_py:"))
        self.assertIsNotNone(reloaded.celery_app)
        self.assertFalse(reloaded.celery_app.conf.worker_enable_remote_control)
        self.assertFalse(reloaded.celery_app.conf.worker_send_task_events)
        self.assertEqual(
            reloaded.celery_app.conf.broker_transport_options.get("global_keyprefix"),
            "acme_py:",
        )
        self.assertEqual(reloaded.celery_ping(), "pong")

        # Without username fallback
        os.environ["CACHE_USER"] = ""
        reloaded2 = importlib.reload(main_mod)
        self.assertTrue(reloaded2.build_celery_broker_url().startswith("redis://:"))

    def test_production_hides_docs_and_sanitizes_health_errors(self):
        os.environ["APP_ENV"] = "production"
        os.environ["DB_HOST"] = "internal-secret-host"
        reloaded = importlib.reload(main_mod)
        prod_client = TestClient(reloaded.app)
        self.assertEqual(prod_client.get("/docs").status_code, 404)
        self.assertEqual(prod_client.get("/redoc").status_code, 404)
        with patch.object(reloaded, "HAS_PSYCOPG2", True), patch.object(
            reloaded.psycopg2, "connect", side_effect=RuntimeError("password=secret host=10.0.0.5")
        ):
            db_res = reloaded.check_database()
        self.assertEqual(db_res["status"], "UNREACHABLE")
        self.assertNotIn("host", db_res)
        self.assertNotIn("10.0.0.5", str(db_res))
        self.assertNotIn("secret", str(db_res))

    def test_database_check_without_driver(self):
        with patch.object(main_mod, "HAS_PSYCOPG2", False):
            res = main_mod.check_database()
        self.assertEqual(res["status"], "STANDBY")

    def test_cache_check_without_driver(self):
        with patch.object(main_mod, "HAS_REDIS", False):
            res = main_mod.check_cache()
        self.assertEqual(res["status"], "STANDBY")
        self.assertEqual(res["engine"], "valkey")

    def test_celery_check_without_driver(self):
        with patch.object(main_mod, "HAS_CELERY", False):
            res = main_mod.check_celery()
        self.assertEqual(res["status"], "STANDBY")


if __name__ == "__main__":
    unittest.main()
