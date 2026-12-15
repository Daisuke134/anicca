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

    def assert_usage_unavailable(self, damaged):
        self.path.write_bytes(damaged)
        for key in ("first", "second"):
            response = self.client.get("/v1/usage", headers={"Authorization": "Bearer " + key})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["error"]["type"], "UsageUnavailable")
            self.assertNotIn(str(self.path), response.text)
            self.assertNotIn("private-fixture", response.text)
            self.assertNotIn("chatcmpl-", response.text)
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_usage_rejects_duplicate_completions_even_across_customers(self):
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.chat("second").status_code, 200)
        clean = self.path.read_bytes()
        first, second = clean.splitlines(keepends=True)
        self.assert_usage_unavailable(first + first + second)
        reused = second.replace(json.loads(second)["identifier"].encode(),
                                json.loads(first)["identifier"].encode())
        self.assert_usage_unavailable(first + reused)
        self.path.write_bytes(clean)
        for key in ("first", "second"):
            usage = self.client.get("/v1/usage", headers={"Authorization": "Bearer " + key})
            self.assertEqual(usage.json()["requests"], 1)
            self.assertEqual(usage.json()["total_tokens"], 0)

    def test_usage_rejects_invalid_complete_rows_before_a_valid_tail(self):
        self.assertEqual(self.chat().status_code, 200)
        self.assertEqual(self.chat("second").status_code, 200)
        first, tail = self.path.read_bytes().splitlines(keepends=True)
        self.assert_usage_unavailable(first[:-1] + b"\v" + tail)
        event = json.loads(first)
        for field, value in [
            ("value", True), ("value", 2), ("model", "private-fixture"),
            ("customer", None), ("prompt_tokens", -1), ("completion_tokens", 1.5),
            ("completion_tokens", False), ("latency_ms", -1), ("prompt_tokens", 1),
        ]:
            with self.subTest(field=field, value=value):
                invalid = event | {"payload": event["payload"] | {field: value}}
                self.assert_usage_unavailable(json.dumps(invalid).encode() + b"\n" + tail)
        for bad in [
            b"{}\n", b"null\n", b"[]\n",
            first.replace(b'"payload":', b'"payload": {}, "payload":'),
            first.replace(b'"value": 1', b'"value": 0, "value": 1'),
            first.replace(b'"prompt_tokens": 0, ', b''),
            first.replace(b'"manager_api_requests"', b'"other"'),
            first.replace(b'"identifier":', b'"unexpected":'),
            first.replace(b'"timestamp":', b'"unexpected":'),
            b'[' * 2000 + b']' * 2000 + b'\n',
        ]:
            with self.subTest(prefix=bad[:18]):
                self.assert_usage_unavailable(bad + tail)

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
