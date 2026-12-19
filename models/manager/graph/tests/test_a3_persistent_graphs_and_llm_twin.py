"""TDD tests for A-3: SQLite zero-PII persistence for TemporalPersonalGraph &
SocialInfluenceGraph, LLMTwinGameMaster wiring in LiveWorldPipeline, and
twin-to-real calibration tied to sim_to_real_rsi.py.
"""
from __future__ import annotations

import http.server
import json
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from models.manager.graph.live_world_pipeline import (
    LiveWorldPipeline,
    MultiSurfaceEvent,
)
from models.manager.graph.personal_graph import TemporalPersonalGraph
from models.manager.graph.social_graph import SocialInfluenceGraph


class _MockManagerHandler(http.server.BaseHTTPRequestHandler):
    decisions: list[dict] = []

    def log_message(self, format, *args):  # noqa: A002
        return

    def do_POST(self):
        length = int(self.headers.get('Content-Length', '0'))
        body = json.loads(self.rfile.read(length).decode('utf-8'))
        if self.path == '/v1/intervene':
            cands = body['candidates']
            chosen = cands[0]['intervention_id']
            probs = {c['intervention_id']: round(1.0 / len(cands), 4) for c in cands}
            resp = {
                'chosen_intervention_id': chosen,
                'assigned_probability': probs[chosen],
                'candidate_probabilities': probs,
                'backend': body.get('backend', 'prior'),
            }
            payload = json.dumps(resp).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        if self.path == '/v1/decisions':
            self.__class__.decisions.append(body)
            payload = json.dumps({'ok': True, 'record_id': body['record_id']}).encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        self.send_response(404)
        self.end_headers()


class TestA3PersistentGraphsAndLLMTwin(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / 'anicca_graphs.sqlite'

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_personal_graph_sqlite_persistence_and_lane_isolation(self):
        g_real = TemporalPersonalGraph(
            half_life_hours=24.0,
            sqlite_path=self.db_path,
            actor_hash='actor_hash_001',
            lane='real',
        )
        g_sim = TemporalPersonalGraph(
            half_life_hours=24.0,
            sqlite_path=self.db_path,
            actor_hash='actor_hash_001',
            lane='sim',
        )
        g_real.record_transition(state='rumination', intervention='breath_reset', benefit=0.82, hours_ago=1.0)
        g_sim.record_transition(state='rumination', intervention='breath_reset', benefit=0.10, hours_ago=1.0)

        # Reload from SQLite and verify real vs sim lanes never mix.
        g_real_reloaded = TemporalPersonalGraph(
            half_life_hours=24.0,
            sqlite_path=self.db_path,
            actor_hash='actor_hash_001',
            lane='real',
        )
        g_sim_reloaded = TemporalPersonalGraph(
            half_life_hours=24.0,
            sqlite_path=self.db_path,
            actor_hash='actor_hash_001',
            lane='sim',
        )
        self.assertAlmostEqual(g_real_reloaded.expected_benefit('rumination', 'breath_reset'), 0.82, places=6)
        self.assertAlmostEqual(g_sim_reloaded.expected_benefit('rumination', 'breath_reset'), 0.10, places=6)

        # Consent withdrawal deletes actor data from SQLite.
        deleted = g_real_reloaded.delete_actor_data()
        self.assertGreaterEqual(deleted, 1)
        g_after_delete = TemporalPersonalGraph(
            half_life_hours=24.0,
            sqlite_path=self.db_path,
            actor_hash='actor_hash_001',
            lane='real',
        )
        self.assertEqual(g_after_delete.export_zero_pii_summary()['edge_count'], 0)

    def test_social_graph_sqlite_persistence_and_delete(self):
        sg = SocialInfluenceGraph(sqlite_path=self.db_path)
        sg.add_node('h_a', prior_belief=0.2)
        sg.add_node('h_b', prior_belief=0.1)
        sg.add_edge('h_a', 'h_b', edge_type='information', weight=0.8)
        before = sg.propagate(seed_adoption={'h_a': 0.9}, steps=2)

        sg_reloaded = SocialInfluenceGraph(sqlite_path=self.db_path)
        after = sg_reloaded.propagate(seed_adoption={'h_a': 0.9}, steps=2)
        self.assertAlmostEqual(before['h_b'], after['h_b'], places=6)
        self.assertEqual(sg_reloaded.export_zero_pii_summary()['edge_count'], 1)

        removed = sg_reloaded.delete_node_data('h_a')
        self.assertGreaterEqual(removed, 2)
        sg_after = SocialInfluenceGraph(sqlite_path=self.db_path)
        self.assertEqual(sg_after.export_zero_pii_summary()['edge_count'], 0)

    def test_live_world_pipeline_llm_twin_persistence_and_rsi_calibration(self):
        _MockManagerHandler.decisions = []
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _MockManagerHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base_url = f'http://127.0.0.1:{port}'

            # Fail closed when use_llm_twin=True without a responder.
            with self.assertRaises(ValueError):
                LiveWorldPipeline(
                    manager_base_url=base_url,
                    graph_db_path=self.db_path,
                    use_llm_twin=True,
                    twin_responder=None,
                )

            calls: list[dict] = []

            def fake_llm_responder(prompt: str, meta: dict) -> dict:
                calls.append({'prompt': prompt, 'meta': dict(meta)})
                return {
                    'response_text': 'Took a breath and stepped back from the thread.',
                    'clinging_after': 0.35,
                    'intrusiveness': 0.12,
                }

            pipe = LiveWorldPipeline(
                manager_base_url=base_url,
                graph_db_path=self.db_path,
                use_llm_twin=True,
                twin_responder=fake_llm_responder,
                twin_model_id='osim-8b',
            )
            pipe.add_social_edge('alice@example.com', 'bob@example.com', edge_type='information', weight=0.7)

            res1 = pipe.process_event(
                MultiSurfaceEvent(
                    actor_id='alice@example.com',
                    surface='chat',
                    suffering_state='rumination',
                    candidate_interventions=('breath_reset', 'no_send'),
                    is_synthetic=False,
                )
            )
            self.assertEqual(len(calls), 1)
            self.assertGreater(res1.world_outcome.benefit_delta, 0.0)
            self.assertEqual(res1.sim_graph_summary['edge_count'], 1)
            self.assertEqual(res1.real_graph_summary['edge_count'], 0)

            # Record a real outcome and verify SQLite zero-PII persistence across restart.
            pipe.record_real_outcome(
                actor_id='alice@example.com',
                case_id=res1.case_id,
                delivery_id=f'dlv-{res1.record_id[:16]}',
                suffering_state='rumination',
                intervention=res1.chosen_intervention,
                benefit_score=0.72,
            )

            # Verify raw email string NEVER appears anywhere in the SQLite file.
            raw_bytes = self.db_path.read_bytes()
            self.assertNotIn(b'alice@example.com', raw_bytes)
            self.assertNotIn(b'bob@example.com', raw_bytes)

            # Restart pipeline on same SQLite DB and verify real graph + social edges survive.
            pipe2 = LiveWorldPipeline(
                manager_base_url=base_url,
                graph_db_path=self.db_path,
                use_llm_twin=True,
                twin_responder=fake_llm_responder,
                twin_model_id='osim-8b',
            )
            reloaded_real = pipe2.get_real_personal_graph('alice@example.com')
            self.assertAlmostEqual(
                reloaded_real.expected_benefit('rumination', res1.chosen_intervention),
                0.72,
                places=6,
            )
            self.assertEqual(pipe2.social_graph.export_zero_pii_summary()['edge_count'], 1)

            # Calibration audit with 1 real case must fail closed (<50 cases).
            cal_early = pipe.run_sim_to_real_calibration(kl_drift=0.02)
            self.assertEqual(cal_early['real_cases'], 1)
            self.assertFalse(cal_early['medium_slow_rsi_allowed'])
            self.assertEqual(cal_early['blocker'], 'need_at_least_50_real_cases_have_1')

            # Record 49 more real calibrated pairs -> reaches 50 -> medium_slow_rsi_allowed=True.
            for idx in range(49):
                ev_res = pipe.process_event(
                    MultiSurfaceEvent(
                        actor_id=f'user-{idx}@example.com',
                        surface='chat',
                        suffering_state='rumination',
                        candidate_interventions=('breath_reset', 'no_send'),
                        is_synthetic=False,
                        seed=100 + idx,
                    )
                )
                sim_pred = max(0.0, min(1.0, ev_res.world_outcome.benefit_delta))
                pipe.record_real_outcome(
                    actor_id=f'user-{idx}@example.com',
                    case_id=ev_res.case_id,
                    delivery_id=f'dlv-{ev_res.record_id[:16]}',
                    suffering_state='rumination',
                    intervention=ev_res.chosen_intervention,
                    benefit_score=sim_pred,
                )

            cal_ready = pipe.run_sim_to_real_calibration(kl_drift=0.02)
            self.assertEqual(cal_ready['real_cases'], 50)
            self.assertTrue(cal_ready['medium_slow_rsi_allowed'])
            self.assertIsNone(cal_ready['blocker'])
            self.assertLessEqual(cal_ready['real_mae'], 0.15)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == '__main__':
    unittest.main()
