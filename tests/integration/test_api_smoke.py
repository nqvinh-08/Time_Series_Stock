import importlib.util
import os
import unittest

HAS_API_DEPS = all(
    importlib.util.find_spec(pkg) is not None
    for pkg in ("fastapi", "httpx", "jwt")
)


class TestApiSmoke(unittest.TestCase):
    @unittest.skipUnless(HAS_API_DEPS, "fastapi/httpx/PyJWT required")
    def test_health_and_auth_guards(self):
        from fastapi.testclient import TestClient
        from api.main_api import app

        os.environ.setdefault("JWT_SECRET", "test-secret-key")
        client = TestClient(app)

        health = client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json(), {"status": "ok"})

        self.assertEqual(client.get("/stocks").status_code, 401)
        self.assertEqual(client.get("/symbols").status_code, 401)
        self.assertEqual(client.get("/forecasts/live").status_code, 401)


if __name__ == "__main__":
    unittest.main()
