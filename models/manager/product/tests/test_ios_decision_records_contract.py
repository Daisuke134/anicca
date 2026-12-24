"""Contract test: the iOS app's v2 decision-record bodies (anicca#9758, P2-1).

The fixture holds the exact JSON that V13/DecisionRecorder.swift sends to
POST /manager/decision-records. If the app or the server changes shape, this
breaks first. It also pins the root cause found on 2026-12-11: the v13 app's
old /manager/outcomes path sent event names the server never accepts, so no
real outcome reached Manager.
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product.decision_records import ingest
from models.manager.product.export_cases import export_journal_cases
from models.manager.product.http_api import router
from models.manager.product.interventions import EVENTS

FIXTURE = json.loads((Path(__file__).parent / 'fixtures' / 'ios_v13_decision_records.json').read_text())
T_AFTER_WINDOW = 1765300000.0 + 7 * 24 * 3600


class IOSDecisionRecordContractTest(unittest.TestCase):
    def _journal(self, directory, bodies):
        path = Path(directory) / 'records.jsonl'
        for body in bodies:
            ingest(path, 'pseudonymous-owner', body)
        return path

    def test_chat_case_is_accepted_and_counts_as_one_real_case(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._journal(d, [FIXTURE['chat_decision'], *FIXTURE['events']])
            out = export_journal_cases(path, now=T_AFTER_WINDOW)
        self.assertEqual(out['counts']['real_cases'], 1)
        self.assertEqual(out['counts']['synthetic_cases'], 0)
        case = out['cases'][0]
        self.assertEqual(case['surface'], 'chat')
        self.assertEqual(case['policy_mode'], 'deterministic')
        self.assertEqual(case['proximal_engagement'], 1.0)
        self.assertFalse(case['is_synthetic'])

    def test_push_reminder_case_is_accepted_and_delivered(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._journal(d, [FIXTURE['push_decision'], *FIXTURE['push_events']])
            out = export_journal_cases(path, now=T_AFTER_WINDOW)
        self.assertEqual(out['counts']['real_cases'], 1)
        case = out['cases'][0]
        self.assertEqual(case['surface'], 'push')
        self.assertFalse(case['is_synthetic'])

    def test_strict_readout_recognizes_uuidv4_numeric_groups_and_withdrawals(self):
        for prefix in ("chat-", "anicca-dm", "anicca-de"):
            with self.subTest(prefix=prefix), tempfile.TemporaryDirectory() as d:
                key = "chat_decision" if prefix == "chat-" else "push_decision"
                value = prefix + "43163A9D-2334-4533-8456-678B61AA1312"
                decision, withdrawal = json.loads(json.dumps([FIXTURE[key], FIXTURE["consent_revoked"]]))
                for body in (decision, withdrawal):
                    body["record"].update(case_id=value, delivery_id=value)
                path = self._journal(d, [decision])
                before = export_journal_cases(path, now=T_AFTER_WINDOW, require_decisions=True)
                self.assertEqual(before["counts"]["real_cases"], 1)
                self._journal(d, [withdrawal])
                after = export_journal_cases(path, now=T_AFTER_WINDOW, require_decisions=True)
                self.assertEqual(after["counts"]["real_cases"], 0)
                self.assertEqual(after["counts"]["excluded_no_consent"], 1)

    def test_uuidv4_exception_only_covers_exact_v13_ids(self):
        for key, value in [
            ("case_id", "anicca-dx43163A9D-2334-4533-8456-678B61AA1312"),
            ("delivery_id", "anicca-de43163A9D-2334-3533-8456-678B61AA1312"),
            ("case_id", "anicca-dm43163A9D-2334-4533-7456-678B61AA1312"),
            ("backend", "chat-43163A9D-2334-4533-8456-678B61AA1312"),
        ]:
            body = json.loads(json.dumps(FIXTURE["push_decision"]))
            body["record"][key] = value
            with self.subTest(key=key, value=value), tempfile.TemporaryDirectory() as d:
                with self.assertRaisesRegex(ValueError, "pii"):
                    self._journal(d, [body])

    def test_replay_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            bodies = [FIXTURE['chat_decision'], *FIXTURE['events']]
            path = self._journal(d, bodies + bodies)
            lines = path.read_text().splitlines()
        self.assertEqual(len(lines), len(bodies))

    def test_consent_revoked_excludes_the_case(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._journal(d, [FIXTURE['chat_decision'], *FIXTURE['events'], FIXTURE['consent_revoked']])
            out = export_journal_cases(path, now=T_AFTER_WINDOW)
        self.assertEqual(out['counts']['real_cases'], 0)
        self.assertEqual(out['counts']['excluded_no_consent'], 1)

    def test_research_consent_off_is_never_a_real_case(self):
        body = json.loads(json.dumps(FIXTURE['chat_decision']))
        body['record']['consent']['research_data'] = False
        with tempfile.TemporaryDirectory() as d:
            path = self._journal(d, [body])
            out = export_journal_cases(path, now=T_AFTER_WINDOW)
        self.assertEqual(out['counts']['real_cases'], 0)

    def test_message_text_is_rejected(self):
        body = json.loads(json.dumps(FIXTURE['chat_decision']))
        body['record_id'] = '6' * 64
        body['record']['text'] = 'what the person wrote'
        with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
            self._journal(d, [body])

    def test_http_route_pseudonymizes_owner(self):
        with tempfile.TemporaryDirectory() as d:
            store = Path(d) / 'store'

            async def authenticate(request):
                return 'guest-account-subject'
            app = FastAPI()
            app.include_router(router(SimpleNamespace(path=store), authenticate, bytes(32)))
            with TestClient(app) as client:
                for body in [FIXTURE['chat_decision'], *FIXTURE['events']]:
                    self.assertEqual(client.post('/manager/decision-records', json=body).status_code, 200)
            rows = [json.loads(x) for x in Path(str(store) + '.decision-records.jsonl').read_text().splitlines()]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r['person_id'] != 'guest-account-subject' and len(r['person_id']) == 64 for r in rows))

    def test_old_v13_outcome_event_names_are_not_accepted_by_observations(self):
        # Root cause pinned: ChatView sent 'delivered' and 'goal_done' to /manager/outcomes.
        self.assertNotIn('delivered', EVENTS)
        self.assertNotIn('goal_done', EVENTS)


if __name__ == '__main__':
    unittest.main()
