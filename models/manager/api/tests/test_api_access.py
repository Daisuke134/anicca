"""R-18 protected API entry point. No network, real model weights or payments."""
import hashlib
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from models.manager.api import server


class MeteredAccessTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "ledger.jsonl"
        config = patch.dict(os.environ, {
            "MANAGER_USAGE_LOG": str(self.path),
            "MANAGER_KEY_SHA256": ",".join(hashlib.sha256(k).hexdigest() for k in (b"first", b"second")),
            "MANAGER_REQUESTS_PER_MINUTE": "1",
        })
        config.start()
        self.addCleanup(config.stop)
        self.client = TestClient(server.create_metered_app())

    def chat(self, key="first"):
        data = {
            "personal_history": {"recency": 2},
            "candidates": [{"intervention_id": "no_send", "arm": "none"}],
        }
        return self.client.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer " + key},
            json={"model": "manager-prior", "messages": [{"role": "user", "content": json.dumps(data)}]},
        )

    def test_config_required(self):
        for field, value in [
            ("MANAGER_KEY_SHA256", ""),
            ("MANAGER_KEY_SHA256", "plain-text-key"),
            ("MANAGER_USAGE_LOG", ""),
            ("MANAGER_REQUESTS_PER_MINUTE", "0"),
            ("MANAGER_REQUESTS_PER_MINUTE", "invalid"),
        ]:
            with self.subTest(field=field, value=value), patch.dict(os.environ, {field: value}):
                with self.assertRaises(ValueError):
                    server.create_metered_app()

    def test_private_routes_and_public_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        for path in ("/v1/models", "/v1/usage"):
            self.assertEqual(self.client.get(path).status_code, 401)
            self.assertEqual(self.client.get(path, headers={"Authorization": "Basic first"}).status_code, 401)
            duplicate = [("Authorization", "Bearer first"), ("Authorization", "Bearer second")]
            self.assertEqual(self.client.get(path, headers=duplicate).status_code, 401)
            self.assertEqual(self.client.get(path, headers={"Authorization": "bearer first"}).status_code, 200)
        self.assertEqual(self.chat("unknown").status_code, 401)
        for route in ("generate", "intervene", "decisions", "score"):
            response = self.client.post("/v1/" + route, headers={"Authorization": "Bearer first"})
            self.assertEqual(response.status_code, 404)
        self.assertFalse(self.path.exists())

    def test_only_accepted_completions_reach_each_customers_ledger(self):
        self.assertEqual(self.chat().status_code, 200)
        refused = self.chat()
        self.assertEqual(refused.status_code, 429)
        self.assertEqual(refused.json()["error"]["code"], 429)
        self.assertIn("retry-after", refused.headers)
        self.assertEqual(self.chat("second").status_code, 200)
        for key in ("first", "second"):
            usage = self.client.get("/v1/usage", headers={"Authorization": "Bearer " + key})
            self.assertEqual(usage.json()["requests"], 1)
            self.assertNotIn(key, self.path.read_text())
        self.assertEqual(len(self.path.read_text().splitlines()), 2)

    def test_window_reopens_after_sixty_seconds(self):
        with patch("models.manager.api.access.time_ns", side_effect=[0, 59_900_000_000, 60_000_000_000]):
            self.assertEqual(self.chat().status_code, 200)
            self.assertEqual(self.chat().status_code, 429)
            self.assertEqual(self.chat().status_code, 200)

    def test_invalid_completion_uses_quota_without_billing(self):
        bad = self.client.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer first"},
            json={"model": "missing-model", "messages": []},
        )
        self.assertEqual(bad.status_code, 404)
        self.assertEqual(self.chat().status_code, 429)
        self.assertFalse(self.path.exists())

    def test_concurrent_requests_share_one_quota(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            codes = list(pool.map(lambda _: self.chat().status_code, range(6)))
        self.assertEqual(sorted(codes), [200] + [429] * 5)
        self.assertEqual(len(self.path.read_text().splitlines()), 1)

    def test_missing_ledger_config_never_serves_unmetered(self):
        os.environ.pop("MANAGER_USAGE_LOG")
        self.assertEqual(self.chat().status_code, 503)
        self.assertFalse(self.path.exists())
