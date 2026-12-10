"""Superpowers TDD integration tests for T-A3: FastAPI Spec-1 v2 ingest + Spec-3 selector wiring."""
import os
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient

from models.manager.api import server


class ManagerApiV2WiringTest(unittest.TestCase):
    def test_intervene_uses_spec3_stochastic_selector_with_bounded_propensity(self):
        client = TestClient(server.app)
        resp = client.post(
            '/v1/intervene',
            json={
                'personal_history': {'recency': 2},
                'candidates': [
                    {'intervention_id': 'breath_reset', 'arm': 'womens_email'},
                    {'intervention_id': 'no_send', 'arm': 'none'},
                ],
                'backend': 'prior',
                'policy_mode': 'stochastic',
                'seed': 42,
            },
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['policy_mode'], 'stochastic')
        self.assertGreaterEqual(data['assigned_probability'], 0.05)
        self.assertLessEqual(data['assigned_probability'], 0.95)
        self.assertIn('treatment_assigned', data)
        self.assertIn('candidate_probabilities', data)

    def test_decisions_v2_ingest_accepts_clean_payload_and_rejects_pii(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal_path = Path(tmp) / 'decisions.jsonl'
            old_path = os.environ.get('MANAGER_DECISION_JOURNAL')
            os.environ['MANAGER_DECISION_JOURNAL'] = str(journal_path)
            try:
                client = TestClient(server.app)
                clean_body = {
                    'owner': 'twin_anon_001',
                    'record_id': 'a' * 64,
                    'record': {
                        'schema_version': 'v2',
                        'case_id': 'case-001',
                        'delivery_id': 'deliv-001',
                        'surface': 'chat',
                        'decision_point_at': 1765370000.0,
                        'available': True,
                        'consent': {
                            'simulation': True,
                            'research_data': True,
                            'consent_version': '2026-12-10',
                        },
                        'personal_history': {
                            'persona_version': 'v1',
                            'history_hash': 'h' * 32,
                            'prior_turns_count': 4,
                        },
                        'treatment_assigned': True,
                        'assigned_probability': 0.72,
                        'policy_mode': 'stochastic',
                        'policy_version': 'manager-v2',
                        'intervention_type': 'breath_reset',
                        'candidate_ids': ['breath_reset', 'no_send'],
                        'candidate_probabilities': {'breath_reset': 0.72, 'no_send': 0.28},
                        'chosen_action_id': 'breath_reset',
                        'backend': 'prior',
                        'fallback': True,
                        'is_synthetic': False,
                    },
                }
                ok = client.post('/v1/decisions', json=clean_body)
                self.assertEqual(ok.status_code, 200, ok.text)
                self.assertTrue(ok.json()['accepted'])

                pii_body = {
                    'owner': 'twin_anon_001',
                    'record_id': 'b' * 64,
                    'record': {
                        **clean_body['record'],
                        'delivery_id': 'alice@example.com',
                    },
                }
                bad = client.post('/v1/decisions', json=pii_body)
                self.assertEqual(bad.status_code, 400)
            finally:
                if old_path is None:
                    os.environ.pop('MANAGER_DECISION_JOURNAL', None)
                else:
                    os.environ['MANAGER_DECISION_JOURNAL'] = old_path


if __name__ == '__main__':
    unittest.main()
