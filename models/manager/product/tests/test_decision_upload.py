import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from models.manager.product.http_api import router


class UploadTest(unittest.TestCase):
    def test_offline_restart_online_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'store'
            queue = Path(directory) / 'queue.json'
            body = {'record_id': 'a' * 64, 'record': {
                'delivery_id': 'simulated-delivery-001', 'backend': 'local_rule',
                'fallback': True, 'decision_point_at': '2026-11-17T00:00:00Z',
                'candidate_ids': ['fixture-item'],
                'stimulus': {'message_id': 'fixture-item',
                             'assigned_probability': 0.125, 'policy_version': 'fixture-v1'}}}
            queue.write_text(json.dumps(body))
            # Actual connection refusal; durable queue is untouched.
            import httpx
            with self.assertRaises(httpx.ConnectError):
                httpx.post('http://127.0.0.1:1/manager/decision-records', json=body, trust_env=False)
            print('OFFLINE: connection refused; durable queue retained')
            async def authenticate(request):
                return 'synthetic-test-subject'
            app = FastAPI()
            app.include_router(router(SimpleNamespace(path=path), authenticate, bytes(32)))
            with TestClient(app) as client:
                pending = json.loads(queue.read_text())  # restart reload
                for _ in range(2):  # ACK lost, followed by replay
                    response = client.post('/manager/decision-records', json=pending)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json(), {'accepted': True, 'record_id': body['record_id']})
                queue.unlink()  # only after matching ACK
                invalid = dict(body, record_id='b' * 64, record=dict(body['record'], stimulus=dict(body['record']['stimulus'], assigned_probability=0)))
                self.assertEqual(client.post('/manager/decision-records', json=invalid).status_code, 422)
            lines = Path(str(path) + '.decision-records.jsonl').read_text().splitlines()
            self.assertEqual(len(lines), 1)
            row = json.loads(lines[0])
            self.assertEqual(row['delivery_id'], body['record']['delivery_id'])
            self.assertEqual(row['stimulus']['assigned_probability'], 0.125)
            print('ONLINE: HTTP 200 twice, matching ACK; store lines=1')
            print('STORE:', lines[0])


class StoreTest(unittest.TestCase):
    def test_concurrent_replays_and_fallback(self):
        from concurrent.futures import ThreadPoolExecutor
        from models.manager.product.decision_records import ingest
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'records.jsonl'
            body = {'record_id': 'b' * 64, 'record': {
                'delivery_id': 'fixture', 'backend': 'local_rule', 'fallback': False,
                'stimulus': {'assigned_probability': 0.3, 'message_id': 'item', 'policy_version': 'v1'}}}
            with ThreadPoolExecutor(max_workers=8) as workers:
                list(workers.map(lambda _: ingest(path, 'fixture-owner', body), range(20)))
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(len(rows), 1)
            self.assertTrue(rows[0]['fallback'])
            for index, event in enumerate(('shown', 'notification_opened', 'saved', 'skipped', 'thumbs_up', 'thumbs_down')):
                ingest(path, 'fixture-owner', {'record_id': str(index) * 64,
                       'record': {'delivery_id': 'fixture', 'event': event, 'observed_at': '2026-11-17T00:00:00Z'}})
            self.assertEqual(len(path.read_text().splitlines()), 7)




class SummaryTest(unittest.TestCase):
    def _v2_decision(self, delivery_id, *, is_synthetic=False, research_data=True):
        return {
            'schema_version': 'v2',
            'case_id': f'case-{delivery_id}',
            'surface': 'push',
            'decision_point_at': 1797120000.0,
            'available': True,
            'consent': {
                'simulation': True,
                'research_data': research_data,
                'consent_version': '2026-12',
            },
            'personal_history': {
                'persona_version': 'v1',
                'history_hash': 'h' * 16,
                'prior_turns_count': 2,
            },
            'treatment_assigned': True,
            'delivery_id': delivery_id,
            'policy_mode': 'stochastic',
            'assigned_probability': 0.5,
            'candidate_ids': ['nudge-1', 'no_send'],
            'candidate_probabilities': {'nudge-1': 0.5, 'no_send': 0.5},
            'chosen_action_id': 'nudge-1',
            'intervention_type': 'micro_nudge',
            'policy_version': 'manager-v1',
            'backend': 'manager-v1',
            'fallback': False,
            'is_synthetic': is_synthetic,
        }

    def test_summary_separates_real_and_synthetic_and_honors_revocation(self):
        from models.manager.product.decision_records import ingest, summarize
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'store'
            journal = Path(str(path) + '.decision-records.jsonl')

            # Empty journal returns clean zeros
            empty = summarize(journal)
            self.assertEqual(empty['real_decisions_total'], 0)
            self.assertEqual(empty['real_outcomes_measured'], 0)
            self.assertIsNone(empty['real_suffering_reduced_rate'])

            # 1) Synthetic v2 decision + outcome -> must be excluded
            ingest(journal, 'syn-user', {'record_id': '1' * 64, 'record': self._v2_decision('d-syn', is_synthetic=True)})
            ingest(journal, 'syn-user', {'record_id': '2' * 64, 'record': {
                'schema_version': 'v2', 'case_id': 'case-d-syn', 'delivery_id': 'd-syn',
                'event': 'thumbs_up', 'observed_at': 1797120060.0, 'is_synthetic': True,
            }})

            # 2) Real consented user A: 1 engagement only (thumbs_up), 1 reduced (benefit_score=0.8), 1 not reduced (benefit_score=0.2)
            ingest(journal, 'real-a', {'record_id': '3' * 64, 'record': self._v2_decision('d-a1', is_synthetic=False)})
            ingest(journal, 'real-a', {'record_id': '4' * 64, 'record': {
                'schema_version': 'v2', 'case_id': 'case-d-a1', 'delivery_id': 'd-a1',
                'event': 'thumbs_up', 'observed_at': 1797120100.0,
            }})
            ingest(journal, 'real-a', {'record_id': '5' * 64, 'record': self._v2_decision('d-a2', is_synthetic=False)})
            ingest(journal, 'real-a', {'record_id': '6' * 64, 'record': {
                'schema_version': 'v2', 'case_id': 'case-d-a2', 'delivery_id': 'd-a2',
                'event': 'benefit_check', 'is_synthetic': False, 'benefit_score': 0.8, 'observed_at': 1797120200.0,
            }})
            ingest(journal, 'real-a', {'record_id': '7' * 64, 'record': self._v2_decision('d-a3', is_synthetic=False)})
            ingest(journal, 'real-a', {'record_id': '8' * 64, 'record': {
                'schema_version': 'v2', 'case_id': 'case-d-a3', 'delivery_id': 'd-a3',
                'event': 'benefit_check', 'is_synthetic': False, 'benefit_score': 0.2, 'observed_at': 1797120300.0,
            }})

            # 3) Real user B who later revokes consent -> must be excluded
            ingest(journal, 'real-b', {'record_id': '9' * 64, 'record': self._v2_decision('d-b1', is_synthetic=False)})
            ingest(journal, 'real-b', {'record_id': 'a' * 64, 'record': {
                'schema_version': 'v2', 'case_id': 'case-d-b1', 'delivery_id': 'd-b1',
                'event': 'thumbs_up', 'observed_at': 1797120400.0,
            }})
            ingest(journal, 'real-b', {'record_id': 'b' * 64, 'record': {
                'schema_version': 'v2', 'case_id': 'case-d-b1',
                'event': 'consent_revoked', 'observed_at': 1797120500.0,
            }})

            async def authenticate(request):
                return 'summary-reader'
            app = FastAPI()
            app.include_router(router(SimpleNamespace(path=path), authenticate, bytes(32)))
            with TestClient(app) as client:
                resp = client.get('/manager/decision-records/summary')
                self.assertEqual(resp.status_code, 200)
                data = resp.json()

            self.assertEqual(data['real_decisions_total'], 3)
            self.assertEqual(data['real_outcomes_measured'], 2)
            self.assertEqual(data['real_suffering_reduced_count'], 1)
            self.assertAlmostEqual(data['real_suffering_reduced_rate'], 0.5, places=4)
            self.assertEqual(data['real_unique_people_measured'], 1)
            self.assertEqual(data['real_unique_people_reduced'], 1)
            self.assertEqual(data['synthetic_excluded_count'], 2)
            self.assertEqual(data['revoked_excluded_count'], 3)


if __name__ == '__main__':
    unittest.main()
