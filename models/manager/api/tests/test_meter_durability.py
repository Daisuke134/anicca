"""R-18 local filesystem fault injection; no live requests or credentials."""
import errno
import fcntl
import hashlib
import json
import multiprocessing
import os
from pathlib import Path
import resource
import signal
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from models.manager.api import server, usage_meter as meter


def append(path, identifier):
    return meter.record(path, customer="demo", model="manager-prior", prompt_tokens=0,
                        completion_tokens=0, request_id=identifier, latency_ms=1)


def limited(path):
    # Real short write and EFBIG, without filling any disk. Only this child is limited.
    signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
    n = path.stat().st_size + 17
    resource.setrlimit(resource.RLIMIT_FSIZE, (n, n))
    try:
        append(path, "failed")
    except OSError as error:
        if error.errno == errno.EFBIG:
            return
        raise
    raise AssertionError("file size limit not enforced")


def crash(path):
    # Synthetic torn record is made durable before the process exits with the lock held.
    with path.open("ab", buffering=0) as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(b'{"event_name":"ma')
        os.fsync(f.fileno())
        os._exit(37)


def produce(path, index, barrier):
    barrier.wait(timeout=30)
    for i in range(50):
        append(path, f"{index}-{i}")


class MeterDurability(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'events.jsonl'
        append(self.path, 'first')
        self.initial = self.path.read_bytes()
        self.ctx = multiprocessing.get_context("fork")

    def child(self, target, rc):
        p = self.ctx.Process(target=target, args=(self.path,))
        p.start()
        p.join(15)
        if p.is_alive():
            p.kill()
            p.join()
        self.assertEqual(p.exitcode, rc)

    def test_os_short_write_retains_original_prefix(self):
        self.child(limited, 0)
        self.assertEqual(self.path.read_bytes(), self.initial)
        append(self.path, 'after')
        self.assertEqual(meter.summarize(self.path, customer='demo')['requests'], 2)

    def test_sync_failure_no_success_and_no_new_event(self):
        with patch("os.fsync", side_effect=[OSError(errno.EIO, "I/O failure"), None]):
            with self.assertRaises(OSError):
                append(self.path, 'uncommitted')
        self.assertEqual(self.path.read_bytes(), self.initial)

    def test_directory_sync_failure_reverts_failed_event(self):
        with patch("os.fsync", side_effect=[None, OSError(errno.EIO, "I/O failure"), None]):
            with self.assertRaises(OSError):
                append(self.path, 'failed')
        self.assertEqual(self.path.read_bytes(), self.initial)

    def test_real_append_syncs_file_and_directory(self):
        import stat
        calls = []
        sync = os.fsync

        def observe(fd):
            calls.append(stat.S_ISDIR(os.fstat(fd).st_mode))
            # A different file description must not see an uncommitted record.
            with self.path.open("rb") as reader:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(reader, fcntl.LOCK_SH | fcntl.LOCK_NB)
            sync(fd)

        with patch("os.fsync", side_effect=observe):
            append(self.path, 'durable')
        self.assertEqual(calls, [False, True])

    def test_crashed_writer_blocks_new_success(self):
        self.child(crash, 37)
        damaged = self.path.read_bytes()
        with self.assertRaises(OSError):
            append(self.path, "after")
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_unterminated_json_not_counted_as_commit(self):
        self.path.write_bytes(self.initial[:-1])
        with self.assertRaises(OSError):
            meter.summarize(self.path, customer='demo')

    def test_torn_ledger_does_not_return_success_with_unreadable_usage(self):
        self.child(crash, 37)
        self.check_unavailable()

    def test_busy_ledger_releases_requests_and_recovers(self):
        from threading import Timer
        with self.path.open("rb") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX)
            # Release even if a regression makes the server wait indefinitely.
            rescue = Timer(5, fcntl.flock, args=(holder, fcntl.LOCK_UN))
            rescue.start()
            try:
                self.check_unavailable()
            finally:
                rescue.cancel()
                rescue.join()
        append(self.path, "after-release")
        self.assertEqual(meter.summarize(self.path, customer="demo")["requests"], 2)

    def check_unavailable(self):
        damaged = self.path.read_bytes()
        config = dict(MANAGER_USAGE_LOG=str(self.path),
                      MANAGER_KEY_SHA256=hashlib.sha256(b"demo").hexdigest())
        auth = {"Authorization": "Bearer demo"}
        decision = {"personal_history":{"recency":2},
                    "candidates":[{"intervention_id":"no_send","arm":"none"}]}
        body = {"model":"manager-prior",
                "messages":[{"role":"user","content":json.dumps(decision)}]}
        with patch.dict(os.environ, config):
            client = TestClient(server.create_metered_app(), raise_server_exceptions=False)
            post = client.post("/v1/chat/completions", headers=auth, json=body)
            get = client.get("/v1/usage", headers=auth)
        self.assertEqual(post.status_code, 503)
        self.assertEqual(get.status_code, 503)
        for response in (post, get):
            self.assertEqual(response.json()["error"]["type"], "UsageUnavailable")
            self.assertNotIn(str(self.path), response.text)
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_four_writers_exact_identifiers(self):
        ready = self.ctx.Barrier(4)
        jobs = [self.ctx.Process(target=produce, args=(self.path, j, ready)) for j in range(4)]
        for job in jobs:
            job.start()
        for job in jobs:
            job.join(60)
            if job.is_alive():
                job.kill()
                job.join()
            self.assertEqual(job.exitcode, 0)
        ids = [json.loads(x)["identifier"] for x in self.path.read_bytes().splitlines()]
        self.assertCountEqual(ids, ["first"]+[f"{w}-{i}" for w in range(4) for i in range(50)])
