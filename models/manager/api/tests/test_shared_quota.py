"""R-18 offline admission tests. One SQLite file, no external network or billing."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from models.manager.api import server
from models.manager.api.access import Access

TOKEN = "offline-quota-fixture-A"
DIGEST = hashlib.sha256(TOKEN.encode()).hexdigest()
SECOND = 1_000_000_000


def chat(client, model="manager-prior"):
    data = {"personal_history": {"recency": 2},
            "candidates": [{"intervention_id": "no_send", "arm": "none"}]}
    return client.post("/v1/chat/completions", headers={"Authorization": "Bearer " + TOKEN},
                       json={"model": model, "messages": [{"role": "user", "content": json.dumps(data)}]})


def wait_before_request(barrier):
    # Pass a process-shared barrier at spawn time, not through a pool queue.
    global ready
    ready = barrier


ready = None


def worker():
    with TestClient(server.create_metered_app()) as client:
        if ready is not None:
            ready.wait()
        response = chat(client)
        return os.getpid(), response.status_code, response.headers.get("Retry-After")


class SharedQuotaTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.log = Path(tmp.name) / "private" / "usage.jsonl"
        self.database = Path(str(self.log) + ".quota.sqlite3")
        env = patch.dict(os.environ, MANAGER_USAGE_LOG=str(self.log), MANAGER_KEY_SHA256=DIGEST,
                         MANAGER_REQUESTS_PER_MINUTE="1")
        env.start()
        self.addCleanup(env.stop)

    def test_independent_processes_share_one_window_then_restart(self):
        os.environ["MANAGER_REQUESTS_PER_MINUTE"] = "2"
        ctx = multiprocessing.get_context("spawn")
        barrier = ctx.Barrier(4, timeout=30)
        with ProcessPoolExecutor(max_workers=4, mp_context=ctx,
                                 initializer=wait_before_request, initargs=(barrier,)) as pool:
            jobs = [pool.submit(worker) for _ in range(4)]
            responses = [job.result(timeout=45) for job in jobs]
        self.assertEqual(len({pid for pid, _, _ in responses}), 4)
        self.assertEqual(sorted(code for _, code, _ in responses), [200, 200, 429, 429])
        with ProcessPoolExecutor(max_workers=1, mp_context=ctx) as restarted:
            _, code, retry = restarted.submit(worker).result(timeout=45)
        self.assertEqual(code, 429)
        self.assertTrue(1 <= int(retry) <= 60)
        events = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(len(events), 2)
        self.assertEqual(len({e["identifier"] for e in events}), 2)

    def test_invalid_attempt_survives_restart_without_becoming_usage(self):
        with TestClient(server.create_metered_app()) as client:
            self.assertEqual(chat(client, "unknown-model").status_code, 404)
        with TestClient(server.create_metered_app()) as client:
            self.assertEqual(chat(client).status_code, 429)
            usage = client.get("/v1/usage", headers={"Authorization": "Bearer " + TOKEN})
            self.assertEqual(usage.json()["requests"], 0)
        self.assertFalse(self.log.exists())

    def test_distinct_ledgers_and_no_credentials_in_storage(self):
        self.assertEqual(Access().retry_after(DIGEST), 0)
        with patch.dict(os.environ, MANAGER_USAGE_LOG=str(self.log.with_name("other.jsonl"))):
            self.assertEqual(Access().retry_after(DIGEST), 0)
        self.assertGreater(Access().retry_after(DIGEST), 0)
        self.assertFalse(self.log.exists())
        raw = self.database.read_bytes()
        self.assertNotIn(TOKEN.encode(), raw)
        self.assertNotIn(DIGEST.encode(), raw)
        self.assertEqual(self.database.stat().st_mode & 0o077, 0)

    def test_rolling_window_reduced_limit_and_exact_retry_after(self):
        os.environ["MANAGER_REQUESTS_PER_MINUTE"] = "2"
        with patch("models.manager.api.access.time_ns", side_effect=[
            0, 10 * SECOND, 10 * SECOND + 1, 60 * SECOND, 70 * SECOND - 1, 70 * SECOND
        ]):
            self.assertEqual(Access().retry_after(DIGEST), 0)
            self.assertEqual(Access().retry_after(DIGEST), 0)
            self.assertEqual(Access().retry_after(DIGEST), 50)
            os.environ["MANAGER_REQUESTS_PER_MINUTE"] = "1"
            self.assertEqual(Access().retry_after(DIGEST), 10)
            self.assertEqual(Access().retry_after(DIGEST), 1)
            self.assertEqual(Access().retry_after(DIGEST), 0)

    def test_missing_database_fails_before_charging(self):
        with TestClient(server.create_metered_app()) as client:
            self.database.unlink(missing_ok=True)
            unavailable = chat(client)
            self.assertEqual(unavailable.status_code, 503)
            self.assertEqual(unavailable.json()["error"]["code"], 503)
            self.assertNotIn(self.database.name, unavailable.text)
        self.assertFalse(self.log.exists())
        self.assertFalse(self.database.exists())

    def test_busy_database_refuses_then_recovers_without_spending_a_slot(self):
        with TestClient(server.create_metered_app()) as client:
            blocker = sqlite3.connect(self.database)
            try:
                blocker.execute("BEGIN IMMEDIATE")
                self.assertEqual(chat(client).status_code, 503)
                self.assertFalse(self.log.exists())
            finally:
                blocker.close()
            self.assertEqual(chat(client).status_code, 200)
            self.assertEqual(chat(client).status_code, 429)
            self.assertEqual(len(self.log.read_text().splitlines()), 1)

    def test_exit_immediately_after_reservation_does_not_reopen_quota(self):
        subprocess.run([sys.executable, "-B", "-c", """
import os
from models.manager.api.access import Access
wait = Access().retry_after(os.environ["MANAGER_KEY_SHA256"])
os._exit(1 if wait else 0)
"""], check=True, timeout=10)
        self.assertGreater(Access().retry_after(DIGEST), 0)
        self.assertFalse(self.log.exists())

    def test_corrupt_database_blocks_startup(self):
        self.database.parent.mkdir()
        self.database.write_bytes(b"not a SQLite file")
        with self.assertRaises(sqlite3.DatabaseError):
            server.create_metered_app()
