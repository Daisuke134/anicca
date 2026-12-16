"""R-18: per-request usage metering for the OpenAI-compatible Manager API."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from models.manager.api import server, usage_meter

DECISION = {
    "personal_history": {"recency": 2},
    "candidates": [
        {"intervention_id": "breath_reset", "arm": "womens_email"},
        {"intervention_id": "no_send", "arm": "none"},
    ],
    "policy_mode": "stochastic",
    "seed": 42,
}


class MeterUnitTest(unittest.TestCase):
    def test_customer_id_is_a_hash_never_the_raw_key(self):
        cid = usage_meter.customer_id("Bearer sk-secret-123")
        self.assertTrue(cid.startswith("key_"))
        self.assertNotIn("sk-secret-123", cid)
        self.assertEqual(cid, usage_meter.customer_id("Bearer sk-secret-123"))
        self.assertEqual(usage_meter.customer_id(None), "anonymous")

    def test_record_and_summarize_round_trip(self):
        path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        usage_meter.record(path, customer="key_a", model="manager-prior", prompt_tokens=0,
                           completion_tokens=0, request_id="r1", latency_ms=5)
        usage_meter.record(path, customer="key_a", model="manager-v1", prompt_tokens=10,
                           completion_tokens=4, request_id="r2", latency_ms=50)
        usage_meter.record(path, customer="key_b", model="manager-v1", prompt_tokens=3,
                           completion_tokens=1, request_id="r3", latency_ms=40)
        ev = json.loads(path.read_text().splitlines()[0])
        self.assertEqual(ev["event_name"], "manager_api_requests")
        self.assertEqual(ev["identifier"], "r1")
        self.assertEqual(ev["payload"]["value"], 1)
        s = usage_meter.summarize(path, customer="key_a")
        self.assertEqual(s["requests"], 2)
        self.assertEqual(s["total_tokens"], 14)
        self.assertEqual(s["by_model"]["manager-v1"]["requests"], 1)

    def test_summarize_missing_file_is_zero(self):
        s = usage_meter.summarize(Path(tempfile.mkdtemp()) / "none.jsonl", customer="key_a")
        self.assertEqual(s["requests"], 0)

    def test_summarize_applies_refunds_and_ignores_orphan_refunds(self):
        path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        usage_meter.record(path, customer="key_a", model="manager-v1", prompt_tokens=10,
                           completion_tokens=5, request_id="r1", latency_ms=20)
        usage_meter.record(path, customer="key_a", model="manager-v1", prompt_tokens=8,
                           completion_tokens=2, request_id="r2", latency_ms=15)
        usage_meter.record_refund(path, customer="key_a", request_id="r2", reason="upstream_timeout")
        # Orphan refund for non-existent request_id is ignored for billable deduction
        usage_meter.record_refund(path, customer="key_a", request_id="r_unknown", reason="typo")

        s = usage_meter.summarize(path, customer="key_a")
        self.assertEqual(s["requests"], 2)
        self.assertEqual(s["refunded_requests"], 1)
        self.assertEqual(s["billable_requests"], 1)
        self.assertEqual(s["total_tokens"], 25)

    def test_summarize_rejects_duplicate_completion_fail_closed(self):
        path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        usage_meter.record(path, customer="key_a", model="manager-v1", prompt_tokens=10,
                           completion_tokens=5, request_id="r1", latency_ms=20)
        usage_meter.record(path, customer="key_a", model="manager-v1", prompt_tokens=10,
                           completion_tokens=5, request_id="r1", latency_ms=22)
        with self.assertRaisesRegex(ValueError, "Duplicate completion"):
            usage_meter.summarize(path, customer="key_a")

    def test_reconcile_usage_catches_missing_unexpected_and_refunded_billing(self):
        path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        usage_meter.record(path, customer="key_a", model="manager-prior", prompt_tokens=0,
                           completion_tokens=0, request_id="r1", latency_ms=5)
        usage_meter.record(path, customer="key_a", model="manager-prior", prompt_tokens=0,
                           completion_tokens=0, request_id="r2", latency_ms=5)
        usage_meter.record(path, customer="key_a", model="manager-prior", prompt_tokens=0,
                           completion_tokens=0, request_id="r3", latency_ms=5)
        usage_meter.record_refund(path, customer="key_a", request_id="r3", reason="customer_credit")

        ok = usage_meter.reconcile_usage(path, customer="key_a", billed_request_ids=["r1", "r2"])
        self.assertTrue(ok["reconciled"])
        self.assertEqual(ok["net_billable_requests"], 2)
        self.assertEqual(ok["missing_in_billing"], [])
        self.assertEqual(ok["unexpected_in_billing"], [])
        self.assertEqual(ok["refunded_but_billed"], [])

        bad = usage_meter.reconcile_usage(path, customer="key_a", billed_request_ids=["r1", "r3", "r_ghost"])
        self.assertFalse(bad["reconciled"])
        self.assertEqual(bad["missing_in_billing"], ["r2"])
        self.assertEqual(bad["unexpected_in_billing"], ["r_ghost"])
        self.assertEqual(bad["refunded_but_billed"], ["r3"])


class ServerMeteringTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        self.env = mock.patch.dict(os.environ, {"MANAGER_USAGE_LOG": str(self.path)})
        self.env.start()
        self.client = TestClient(server.app)

    def tearDown(self):
        self.env.stop()

    def _chat(self, key):
        return self.client.post(
            "/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": "manager-prior", "messages": [{"role": "user", "content": json.dumps(DECISION)}]},
        )

    def test_each_successful_completion_is_metered_once_per_key(self):
        self.assertEqual(self._chat("k1").status_code, 200)
        self.assertEqual(self._chat("k1").status_code, 200)
        self.assertEqual(self._chat("k2").status_code, 200)
        lines = self.path.read_text().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertNotIn("k1", self.path.read_text().replace("key_", ""))
        r = self.client.get("/v1/usage", headers={"Authorization": "Bearer k1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["requests"], 2)

    def test_errors_are_not_metered(self):
        r = self.client.post("/v1/chat/completions", headers={"Authorization": "Bearer k1"},
                             json={"model": "nope", "messages": [{"role": "user", "content": "hi"}]})
        self.assertEqual(r.status_code, 404)
        self.assertFalse(self.path.exists())

    def test_metering_is_off_without_the_env_var(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("MANAGER_USAGE_LOG", None)
            self.assertEqual(self._chat("k1").status_code, 200)
            self.assertEqual(self.client.get("/v1/usage").status_code, 404)
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
