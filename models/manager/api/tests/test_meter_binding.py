"""R-18. Admitted requests must stay bound to their own ledger."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from models.manager.api import server


class MeterBindingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.original = Path(folder.name) / "original.jsonl"
        self.other = Path(folder.name) / "other.jsonl"
        self.alias = Path(folder.name) / "current.jsonl"
        self.alias.symlink_to(self.original)
        self.headers = {"Authorization": "Bearer binding-fixture"}
        config = patch.dict(os.environ, {
            "MANAGER_USAGE_LOG": str(self.alias),
            "MANAGER_KEY_SHA256": hashlib.sha256(b"binding-fixture").hexdigest(),
            "MANAGER_REQUESTS_PER_MINUTE": "4",
        })
        config.start()
        self.addCleanup(config.stop)
        self.client = TestClient(server.create_metered_app())
        self.addCleanup(self.client.close)

    def chat(self):
        decision = {"personal_history": {"recency": 2},
                    "candidates": [{"intervention_id": "no_send", "arm": "none"}]}
        return self.client.post("/v1/chat/completions", headers=self.headers, json={
            "model": "manager-prior", "messages": [{"role": "user", "content": json.dumps(decision)}],
        })

    def change_during_inference(self, replacement):
        infer = server._intervene

        def rotate(decision):
            if replacement is None:
                del os.environ["MANAGER_USAGE_LOG"]
            else:
                os.environ["MANAGER_USAGE_LOG"] = str(replacement)
            return infer(decision)

        with patch.object(server, "_intervene", side_effect=rotate):
            return self.chat()

    def test_removed_config_cannot_make_inflight_success_free(self):
        response = self.change_during_inference(None)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.original.exists())
        self.assertEqual(json.loads(self.original.read_text())["identifier"], response.json()["id"])
        self.assertEqual(self.chat().status_code, 503)

    def test_new_config_cannot_receive_another_ledgers_inflight_request(self):
        response = self.change_during_inference(self.other)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.other.exists())
        self.assertEqual(json.loads(self.original.read_text())["identifier"], response.json()["id"])
        self.assertEqual(self.client.get("/v1/usage", headers=self.headers).status_code, 503)

    def test_unavailable_original_ledger_never_falls_back_to_replacement(self):
        self.original.write_bytes(b"incomplete")
        response = self.change_during_inference(self.other)
        self.assertEqual(response.status_code, 503)
        self.assertFalse(self.other.exists())
        self.assertEqual(self.original.read_bytes(), b"incomplete")

    def test_retargeting_alias_cannot_mix_two_apps_usage_or_writes(self):
        self.assertEqual(self.chat().status_code, 200)
        self.alias.unlink()
        self.alias.symlink_to(self.other)
        with TestClient(server.create_metered_app()) as fresh:
            def count(client):
                return client.get("/v1/usage", headers=self.headers).json()["requests"]

            self.assertEqual(count(fresh), 0)
            self.assertEqual(count(self.client), 1)
            self.assertEqual(self.chat().status_code, 200)
            self.assertEqual(count(fresh), 0)
            self.assertEqual(count(self.client), 2)
