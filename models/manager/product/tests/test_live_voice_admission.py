"""Local disk and competing SQLite connections for Live voice admission.

All monetary units, accounts, and provider sessions are synthetic fixtures.
No external service or runtime configuration is invoked.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import multiprocessing
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import threading
import unittest

from models.manager.product.live_voice_admission import LiveVoiceAdmission, VoiceBudget
from models.manager.product.live_voice_broker import CONSENT_VERSION, VoiceError
from models.manager.product.live_voice_consent import LiveVoiceConsentStore

A, B, C = ('a' * 64, 'b' * 64, 'c' * 64)
POLICY = VoiceBudget(account_microusd=10, global_microusd=20, attempt_microusd=10)


class LiveVoiceAdmissionTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'manager.sqlite'
        self.now = 100
        self.consent = LiveVoiceConsentStore(self.connect)
        self.admission = LiveVoiceAdmission(self.connect, POLICY, now=lambda: self.now)

    def connect(self):
        return sqlite3.connect(self.path, timeout=4)

    def grant(self, owner):
        curr = self.consent.read(owner)
        return self.consent.change(owner, CONSENT_VERSION, True, curr['revision'])

    def deny(self, status, fn, *args):
        with self.assertRaises(VoiceError) as result:
            fn(*args)
        self.assertEqual(result.exception.status, status)

    def reserve(self, owner):
        return self.admission.reserve(owner, CONSENT_VERSION, 60)

    def reopen(self):
        return LiveVoiceAdmission(self.connect, POLICY, now=lambda: self.now)

    def test_missing_consent_and_unknown_terms_never_reserve(self):
        self.deny(403, self.reserve, A)
        self.grant(A)
        self.deny(403, self.admission.reserve, A, 'generic-ai', 60)
        self.deny(503, self.admission.reserve, A, CONSENT_VERSION, 61)
        self.deny(503, LiveVoiceAdmission, self.connect, None)

    def test_competing_workers_cannot_double_reserve_the_same_owner(self):
        self.grant(A)
        gate = threading.Barrier(2, timeout=5)
        def race():
            worker = self.reopen()
            gate.wait()
            try:
                return worker.reserve(A, CONSENT_VERSION, 60)
            except VoiceError as error:
                return error.status
        with ThreadPoolExecutor(max_workers=2) as pool:
            actual = [pool.submit(race) for _ in range(2)]
            actual = [f.result(timeout=10) for f in actual]
        accepted = [a for a in actual if a != 429]
        self.assertEqual(len(accepted), 1)
        self.assertEqual(actual.count(429), 1)
        self.assertTrue(self.reopen().begin(accepted[0]))
        self.assertFalse(self.reopen().begin(accepted[0]))

    def test_global_admission_uses_funded_worst_case_and_no_policy_drift(self):
        for owner in (A, B, C):
            self.grant(owner)
        self.reserve(A)
        self.reserve(B)
        self.deny(429, self.reserve, C)
        self.deny(503, LiveVoiceAdmission, self.connect, VoiceBudget(10, 30, 10))

    def test_revocation_is_durable_after_reopen_and_only_affected_session_is_queued(self):
        a, b = self.grant(A), self.grant(B)
        l_a, l_b = self.reserve(A), self.reserve(B)
        self.assertTrue(self.admission.begin(l_a))
        self.assertTrue(self.admission.begin(l_b))
        self.admission.record_provider(l_a, 'fixture-session-a')
        self.admission.record_provider(l_b, 'fixture-session-b')
        self.consent.change(A, CONSENT_VERSION, False, a['revision'])
        with closing(self.connect()) as db:
            row = db.execute('SELECT state,reason FROM live_voice_reservation WHERE reference=?',
                             (l_a.reference,)).fetchone()
            self.assertEqual(row, ('stop_needed', 'consent_changed'))  # No scan required.
        self.grant(A)  # A newer grant must not resuscitate a previous session.
        reopened = self.reopen()
        pending = reopened.pending()
        self.assertEqual([(r.reference, r.provider_id, r.reason) for r in pending],
                         [(l_a.reference, 'fixture-session-a', 'consent_changed')])
        self.assertEqual(reopened.pending(), self.reopen().pending())
        self.assertTrue(self.path.is_file())

    def test_revoke_reserved_before_begin_is_safe_to_release_without_provider(self):
        grant = self.grant(A)
        lease = self.reserve(A)
        self.consent.change(A, CONSENT_VERSION, False, grant['revision'])
        self.assertFalse(self.reopen().begin(lease))
        self.assertEqual(self.reopen().pending(), [])
        self.grant(A)
        self.assertNotEqual(self.reserve(A).reference, lease.reference)

    def test_expired_start_unknown_retains_budget_and_late_id_routes_to_exact_stop(self):
        self.grant(A)
        lease = self.reserve(A)
        self.assertTrue(self.admission.begin(lease))
        self.now = 161
        self.assertEqual([(r.reference, r.provider_id, r.reason) for r in self.reopen().pending()],
                         [(lease.reference, None, 'deadline')])
        self.deny(429, self.reserve, A)
        self.reopen().record_provider(lease, 'fixture-late-session')
        self.assertEqual([(r.reference, r.provider_id, r.reason) for r in self.reopen().pending()],
                         [(lease.reference, 'fixture-late-session', 'deadline')])
        self.deny(429, self.reserve, A)

    @unittest.skipUnless('fork' in multiprocessing.get_all_start_methods(), 'independent file-backed worker requires fork')
    def test_an_independent_process_reopens_the_persisted_stop_work(self):
        grant = self.grant(A)
        lease = self.reserve(A)
        self.assertTrue(self.admission.begin(lease))
        self.admission.record_provider(lease, 'fixture-session-reopened')
        self.consent.change(A, CONSENT_VERSION, False, grant['revision'])
        context = multiprocessing.get_context('fork')
        recv, send = context.Pipe(duplex=False)
        def load_work():
            with send:
                rows = self.reopen().pending()
                send.send((os.getpid(), [(r.reference, r.provider_id, r.reason) for r in rows]))
        worker = context.Process(target=load_work)
        worker.start()
        send.close()
        try:
            with recv:
                self.assertTrue(recv.poll(10))
                pid, actual = recv.recv()
            worker.join(10)
            self.assertEqual(worker.exitcode, 0)
            self.assertNotEqual(pid, os.getpid())
            self.assertEqual(actual, [(lease.reference, 'fixture-session-reopened', 'consent_changed')])
        finally:
            if worker.is_alive():
                worker.terminate()
                worker.join(5)
