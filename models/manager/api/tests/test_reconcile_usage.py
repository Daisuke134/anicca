"""Offline comparison of separately captured responses and Manager meter events."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from models.manager.api import server, usage_meter


class ReconciliationTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ledger = Path(directory.name) / "events.jsonl"
        self.responses = Path(directory.name) / "responses.jsonl"
        self.rows = []
        for i in (1, 2):
            row = {"id": f"chatcmpl-{i:032x}", "model": "manager-v1",
                   "customer": f"key_{i:016x}",
                   "usage": {"prompt_tokens": 4, "completion_tokens": 3, "total_tokens": 7}}
            self.rows.append(row)
            usage_meter.record(self.ledger, request_id=row["id"], customer=row["customer"],
                               model=row["model"], prompt_tokens=4, completion_tokens=3, latency_ms=1)
        self.write_rows(self.responses, reversed(self.rows))

    def write_rows(self, path, rows):
        path.write_text("".join(json.dumps(row) + "\n" for row in rows))

    def check_cli(self, code):
        before = self.ledger.read_bytes()
        run = subprocess.run([sys.executable, "-m", "models.manager.api.reconcile_usage",
                              "--responses", str(self.responses), "--ledger", str(self.ledger)],
                             text=True, capture_output=True)
        self.assertEqual(run.returncode, code, run.stderr)
        self.assertEqual(self.ledger.read_bytes(), before)
        self.assertEqual(run.stderr, "")
        for private in ("chatcmpl-", "key_", "private-content"):
            self.assertNotIn(private, run.stdout)
        return json.loads(run.stdout)

    def test_order_independent_token_totals(self):
        report = self.check_cli(0)
        self.assertEqual(report["status"], "matched")
        self.assertEqual(report["matched"], 2)
        self.assertEqual(report["matched_tokens"], 14)

    def test_equal_counts_cannot_hide_missing_and_extra_event(self):
        self.rows[0]["id"] = "chatcmpl-" + "f" * 32
        self.write_rows(self.responses, self.rows)
        report = self.check_cli(2)
        self.assertEqual((report["missing_events"], report["unexpected_events"]), (1, 1))
        self.assertEqual(report["matched"], 1)

    def test_same_totals_wrong_customer_model_or_token_split(self):
        self.rows[0]["customer"], self.rows[1]["customer"] = self.rows[1]["customer"], self.rows[0]["customer"]
        self.rows[0]["model"] = "manager-prior"
        self.rows[1]["usage"].update(prompt_tokens=3, completion_tokens=4)
        self.write_rows(self.responses, self.rows)
        report = self.check_cli(2)
        self.assertEqual(report["matched"], 0)
        self.assertEqual(report["mismatches"], {"customer": 2, "model": 1,
                                               "prompt_tokens": 1, "completion_tokens": 1})

    def test_duplicate_on_either_side_is_blocking(self):
        for path, name in ((self.responses, "duplicate_responses"), (self.ledger, "duplicate_events")):
            content = path.read_text()
            path.write_text(content + content.splitlines()[0] + "\n")
            self.assertEqual(self.check_cli(2)[name], 1)
            path.write_text(content)

    def test_empty_missing_malformed_or_private_inputs_never_pass(self):
        self.responses.unlink()
        self.assertEqual(self.check_cli(2)["status"], "invalid_input")
        for content in ("", "{private-content", '{"id":1,"id":2}', "[]", "null"):
            self.responses.write_text(content)
            self.check_cli(2)
        for bad in ({"customer": "anonymous"}, {"content": "private-content"},
                    {"usage": {**self.rows[0]["usage"], "total_tokens": 8}}):
            self.write_rows(self.responses, [{**self.rows[0], **bad}, self.rows[1]])
            self.assertEqual(self.check_cli(2)["status"], "invalid_input")

    def test_empty_interval_is_inconclusive_and_invalid_row_has_safe_location(self):
        events = self.ledger.read_text()
        self.ledger.write_text("")
        self.responses.write_text("")
        self.assertEqual(self.check_cli(2)["status"], "blocked")
        self.write_rows(self.responses, self.rows)
        self.ledger.write_text(events + '{"private-content":')
        self.assertEqual(self.check_cli(2), {"status": "invalid_input", "source": "ledger", "line": 3})
        self.ledger.write_text(events)
        self.responses.write_text(self.responses.read_text().replace('{"id":', '{"id":"invalid","id":', 1))
        self.assertEqual(self.check_cli(2), {"status": "invalid_input", "source": "responses", "line": 1})

    def test_missing_or_invalid_event_timestamp_never_passes(self):
        first, second = map(json.loads, self.ledger.read_text().splitlines())
        del first["timestamp"]
        for row in (first, {**first, "timestamp": False}, {**first, "timestamp": -1}):
            self.write_rows(self.ledger, [row, second])
            self.assertEqual(self.check_cli(2)["status"], "invalid_input")

    def test_invalid_event_kind_unit_or_tokens_never_pass(self):
        events = list(map(json.loads, self.ledger.read_text().splitlines()))
        for bad in ({"value": True}, {"value": 2}, {"prompt_tokens": -1}, {"completion_tokens": 3.0}):
            self.write_rows(self.ledger, [{**events[0], "payload": {**events[0]["payload"], **bad}}, events[1]])
            self.assertEqual(self.check_cli(2)["status"], "invalid_input")
        self.write_rows(self.ledger, [{**events[0], "event_name": "other"}, events[1]])
        self.assertEqual(self.check_cli(2)["status"], "invalid_input")

    def test_two_local_customers_only_successes_generate_charges(self):
        self.ledger.unlink()
        keys = ["client-one", "client-two"]
        hashes = [hashlib.sha256(k.encode()).hexdigest() for k in keys]
        settings = {"MANAGER_KEY_SHA256": ",".join(hashes), "MANAGER_USAGE_LOG": str(self.ledger),
                    "MANAGER_REQUESTS_PER_MINUTE": "1"}
        decision = {"personal_history": {"recency": 2},
                    "candidates": [{"intervention_id": "no_send", "arm": "none"}]}
        body = {"model": "manager-prior", "messages": [{"role": "user", "content": json.dumps(decision)}]}
        receipts = []
        with patch.dict(os.environ, settings), TestClient(server.create_metered_app()) as client:
            url = "/v1/chat/completions"
            self.assertEqual(client.post(url, json=body).status_code, 401)
            for key, digest in zip(keys, hashes):
                headers = {"Authorization": "Bearer " + key}
                response = client.post(url, headers=headers, json=body)
                self.assertEqual(response.status_code, 200)
                data = response.json()
                receipts.append({"customer": "key_" + digest[:16], **{k: data[k] for k in ("id", "model", "usage")}})
                self.assertEqual(client.post(url, headers=headers, json=body).status_code, 429)
                self.assertEqual(client.get("/v1/usage", headers=headers).json()["requests"], 1)
        self.write_rows(self.responses, receipts)
        report = self.check_cli(0)
        self.assertEqual((report["matched"], report["matched_tokens"]), (2, 0))
