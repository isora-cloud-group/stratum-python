"""
=============================================================================
STRATUM-PYTHON — API Unit & Integration Tests
Repository: stratum-python
Isolation by design, not by discipline.
=============================================================================
"""

import os
import sys
import unittest
from unittest.mock import patch

# Ensure src is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Configure test environment variables before importing main
os.environ["TENANT_ORG"] = "test-tenant"
os.environ["APP_ENV"] = "testing"
os.environ["DB_PASSWORD"] = "test-password"
os.environ["REDIS_PASSWORD"] = "test-redis-password"

try:
    from fastapi.testclient import TestClient
    from src.main import app, check_database, check_redis, check_celery
    HAS_FASTAPI = True
except ImportError:
    HAS_FASTAPI = False


class TestStratumPythonAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not HAS_FASTAPI:
            raise unittest.SkipTest("FastAPI not installed in runtime environment")
        cls.client = TestClient(app)

    def test_root_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["service"], "stratum-python")
        self.assertEqual(data["workload"], "python-suite")
        self.assertEqual(data["version"], "2.0.0")
        self.assertEqual(data["status"], "OPERATIONAL")
        self.assertEqual(data["tenant"], "test-tenant")
        self.assertEqual(data["environment"], "testing")
        self.assertIn("uptime_seconds", data)
        self.assertEqual(data["slogan"], "Isolation by design, not by discipline.")
        self.assertIn("components", data)

    def test_ready_endpoint(self):
        response = self.client.get("/ready")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "READY")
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
        self.assertIn("worker", data["components"])

    @patch("src.main.HAS_PSYCOPG2", False)
    def test_database_check_without_driver(self):
        res = check_database()
        self.assertEqual(res["status"], "STANDBY")

    @patch("src.main.HAS_REDIS", False)
    def test_redis_check_without_driver(self):
        res = check_redis()
        self.assertEqual(res["status"], "STANDBY")

    @patch("src.main.HAS_CELERY", False)
    def test_celery_check_without_driver(self):
        res = check_celery()
        self.assertEqual(res["status"], "STANDBY")


if __name__ == "__main__":
    unittest.main()
