"""R-18: per-key usage metering for the OpenAI-compatible Manager API.

Follows Stripe's usage-based billing practice: one meter event per billable
request, a unique identifier per event so a retried write never counts twice,
aggregation per customer, and no raw API key ever stored.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from models.manager.api import server
from models.manager.api.usage import UsageLedger, customer_id_for

DECISION = {
    "personal_history": {"recency": 2},
    "candidates": [
        {"intervention_id": "breath_reset", "arm": "womens_email"},
        {"intervention_id": "no_send", "arm": "none"},
    ],
    "policy_mode": "stochastic",
    "seed": 42,
}


class UsageLedgerTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        self.ledger = UsageLedger(self.path)

    def test_customer_id_never_contains_raw_key(self):
        cid = customer_id_for("Bearer sk-secret-123")
        self.assertTrue(cid.startswith("key_"))
        self.assertNotIn("secret", cid)
        self.assertEqual(cid, customer_id_for("Bearer sk-secret-123"))
        self.assertEqual(customer_id_for(None), "anonymous")

    def test_same_identifier_is_counted_once(self):
        e = dict(identifier="chatcmpl-1", customer="key_a", model="manager-prior", prompt_tokens=0, completion_tokens=0)
        self.assertTrue(self.ledger.record(**e))
        self.assertFalse(self.ledger.record(**e))
        self.assertEqual(self.ledger.summary("key_a")["data"][0]["requests"], 1)

    def test_summary_is_per_customer_and_per_model_and_persists(self):
        self.ledger.record(identifier="a", customer="key_a", model="manager-v1", prompt_tokens=10, completion_tokens=5)
        self.ledger.record(identifier="b", customer="key_a", model="manager-v1", prompt_tokens=3, completion_tokens=2)
        self.ledger.record(identifier="c", customer="key_b", model="manager-v1", prompt_tokens=99, completion_tokens=99)
        reopened = UsageLedger(self.path)
        row = reopened.summary("key_a")["data"][0]
        self.assertEqual((row["model"], row["requests"], row["input_tokens"], row["output_tokens"]), ("manager-v1", 2, 13, 7))
        self.assertFalse(reopened.record(identifier="a", customer="key_a", model="manager-v1", prompt_tokens=10, completion_tokens=5))

    def test_stripe_meter_events_shape(self):
        self.ledger.record(identifier="a", customer="key_a", model="manager-v1", prompt_tokens=10, completion_tokens=5)
        events = self.ledger.meter_events()
        self.assertEqual(
            sorted(e["event_name"] for e in events), ["manager_api_requests", "manager_api_tokens"]
        )
        tokens = next(e for e in events if e["event_name"] == "manager_api_tokens")
        self.assertEqual(tokens["payload"]["value"], "15")
        self.assertEqual(tokens["identifier"], "a:tokens")
        self.assertIsInstance(tokens["timestamp"], int)


class UsageEndpointTest(unittest.TestCase):
    def setUp(self):
        self.path = Path(tempfile.mkdtemp()) / "usage.jsonl"
        server.USAGE = UsageLedger(self.path)
        self.client = TestClient(server.app)

    def _chat(self, key):
        return self.client.post(
            "/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": "manager-prior", "messages": [{"role": "user", "content": json.dumps(DECISION)}]},
        )

    def test_chat_completion_is_metered_and_visible_only_to_its_key(self):
        self.assertEqual(self._chat("sk-alice").status_code, 200)
        self.assertEqual(self._chat("sk-alice").status_code, 200)
        self.assertEqual(self._chat("sk-bob").status_code, 200)
        alice = self.client.get("/v1/usage", headers={"Authorization": "Bearer sk-alice"}).json()
        self.assertEqual(alice["object"], "list")
        self.assertEqual(alice["data"][0]["model"], "manager-prior")
        self.assertEqual(alice["data"][0]["requests"], 2)
        self.assertNotIn("sk-alice", self.path.read_text())

    def test_failed_request_is_not_metered(self):
        resp = self.client.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer sk-alice"},
            json={"model": "manager-prior", "messages": [{"role": "user", "content": "not json"}]},
        )
        self.assertEqual(resp.status_code, 400)
        alice = self.client.get("/v1/usage", headers={"Authorization": "Bearer sk-alice"}).json()
        self.assertEqual(alice["data"], [])


if __name__ == "__main__":
    unittest.main()
