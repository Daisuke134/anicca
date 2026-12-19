"""Step 3 Real E2E test: Ontology + TemporalPersonalGraph + SocialInfluenceGraph +
AniccaWorld + live uvicorn FastAPI Manager API (/v1/intervene & /v1/decisions).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request

from models.manager.graph.live_world_pipeline import LiveWorldPipeline, MultiSurfaceEvent
from models.manager.ontology.taxonomy import SURFACES, validate_decision_taxonomy


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return int(s.getsockname()[1])


def _wait_health(base_url: str, timeout_s: float = 15.0) -> None:
    deadline = time.time() + timeout_s
    last_err = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f'{base_url}/health', timeout=1.0) as resp:
                if resp.status == 200:
                    return
        except Exception as exc:
            last_err = exc
            time.sleep(0.1)
    raise RuntimeError(f'Manager API failed to start at {base_url}: {last_err}')


class LiveWorldPipelineE2ETest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.journal_path = Path(cls._tmpdir.name) / 'step3_decisions.jsonl'
        cls.port = _free_port()
        cls.base_url = f'http://127.0.0.1:{cls.port}'
        env = os.environ.copy()
        env['MANAGER_DECISION_JOURNAL'] = str(cls.journal_path)
        env['PYTHONPATH'] = str(Path(__file__).resolve().parents[4])
        cls._proc = subprocess.Popen(
            [
                sys.executable,
                '-m',
                'uvicorn',
                'models.manager.api.server:app',
                '--host',
                '127.0.0.1',
                '--port',
                str(cls.port),
                '--log-level',
                'warning',
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        _wait_health(cls.base_url)

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, '_proc', None) is not None:
            cls._proc.terminate()
            try:
                cls._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls._proc.kill()
        if getattr(cls, '_tmpdir', None) is not None:
            cls._tmpdir.cleanup()

    def test_multi_surface_closed_loop_with_social_propagation_and_zero_pii(self) -> None:
        for live_surface in ('bluesky_stream', 'youtube_live', 'voice_stream', 'browser_aside'):
            self.assertIn(live_surface, SURFACES)
            self.assertTrue(
                validate_decision_taxonomy(
                    suffering_state='rumination',
                    surface=live_surface,
                    intervention='mindful_pause',
                    outcome_channel='participant_benefit',
                )['valid']
            )
        # Ontology v2 surface compatibility guard: breath_reset is rejected on public bluesky_stream
        self.assertFalse(
            validate_decision_taxonomy(
                suffering_state='rumination',
                surface='bluesky_stream',
                intervention='breath_reset',
                outcome_channel='participant_benefit',
            )['valid']
        )

        pipeline = LiveWorldPipeline(
            manager_base_url=self.base_url,
            owner='step3-e2e-test',
            backend='prior',
            shadow_mode=True,
        )
        # Wire directed social graph: catalyst -> target via information edge.
        catalyst_raw = 'catalyst.alice@example.com'
        target_raw = 'target.bob@example.com'
        pipeline.add_social_edge(catalyst_raw, target_raw, edge_type='information', weight=0.8)

        surfaces = ['chat', 'bluesky_stream', 'youtube_live', 'voice_stream']
        results = []
        for idx, surface in enumerate(surfaces):
            res = pipeline.process_event(
                MultiSurfaceEvent(
                    actor_id=target_raw,
                    catalyst_actor_id=catalyst_raw,
                    surface=surface,
                    suffering_state='rumination' if idx % 2 == 0 else 'overwhelm',
                    candidate_interventions=('mindful_pause', 'comedy_spark', 'no_send'),
                    hour_of_day=15,
                    is_synthetic=False,
                    seed=100 + idx,
                )
            )
            results.append(res)
            self.assertTrue(res.shadow_mode)
            self.assertLess(res.latency_ms, 2000.0)
            self.assertTrue(res.world_outcome.is_synthetic)
            self.assertGreater(res.world_outcome.indirect_propagated_signal, 0.0)
            self.assertTrue(res.journal_response['accepted'])

        # Synthetic pre-delivery rollouts must update sim_graph ONLY, never real_graph.
        real_summary_before = pipeline.get_real_personal_graph(target_raw).export_zero_pii_summary()
        sim_summary = pipeline.get_sim_personal_graph(target_raw).export_zero_pii_summary()
        self.assertEqual(real_summary_before['edge_count'], 0)
        self.assertEqual(sim_summary['edge_count'], len(surfaces))

        # Record a REAL human benefit outcome (is_synthetic=False) -> updates real_graph + journal.
        benefit_resp = pipeline.record_real_outcome(
            actor_id=target_raw,
            case_id=results[0].case_id,
            delivery_id=f'dlv-{results[0].record_id[:16]}',
            suffering_state='rumination',
            intervention='breath_reset',
            benefit_score=0.82,
            hours_ago=0.0,
        )
        self.assertTrue(benefit_resp['accepted'])
        real_summary_after = pipeline.get_real_personal_graph(target_raw).export_zero_pii_summary()
        self.assertEqual(real_summary_after['edge_count'], 1)
        self.assertAlmostEqual(
            real_summary_after['expected_benefits']['rumination::breath_reset'],
            0.82,
            places=5,
        )

        # Verify durable JSONL on disk has all 5 records and ZERO raw PII.
        raw_journal = self.journal_path.read_text(encoding='utf-8')
        lines = [json.loads(line) for line in raw_journal.splitlines() if line.strip()]
        self.assertGreaterEqual(len(lines), 5)
        self.assertNotIn(catalyst_raw, raw_journal)
        self.assertNotIn(target_raw, raw_journal)
        self.assertNotIn('example.com', raw_journal)

    def test_rejects_unknown_ontology_fail_closed(self) -> None:
        pipeline = LiveWorldPipeline(manager_base_url=self.base_url)
        with self.assertRaises(ValueError):
            pipeline.process_event(
                MultiSurfaceEvent(
                    actor_id='actor-fail-closed',
                    surface='unknown_surface',
                    suffering_state='rumination',
                    candidate_interventions=('breath_reset', 'no_send'),
                )
            )


    def test_real_mode_dispatches_to_live_http_actuator_and_logs_live_mode(self) -> None:
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        import threading

        dispatched: list[dict] = []

        class ActuatorHandler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:  # noqa: A002
                pass

            def do_POST(self) -> None:
                length = int(self.headers.get('Content-Length', '0'))
                payload = json.loads(self.rfile.read(length).decode('utf-8'))
                dispatched.append(payload)
                resp = json.dumps({'delivered': True, 'surface': payload['surface']}).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

        srv = ThreadingHTTPServer(('127.0.0.1', 0), ActuatorHandler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            actuator_url = f'http://127.0.0.1:{srv.server_address[1]}/dispatch'
            pipeline = LiveWorldPipeline(
                manager_base_url=self.base_url,
                owner='step6-real-mode-test',
                backend='prior',
                shadow_mode=False,
                live_actuator_url=actuator_url,
            )
            res = pipeline.process_event(
                MultiSurfaceEvent(
                    actor_id='real.user@example.com',
                    surface='bluesky_stream',
                    suffering_state='rumination',
                    candidate_interventions=('mindful_pause',),
                    policy_mode='stochastic',
                    is_synthetic=False,
                    seed=100,
                )
            )
            self.assertFalse(res.shadow_mode)
            self.assertTrue(res.dispatched_live)
            self.assertEqual(res.actuator_response['delivered'], True)
            self.assertEqual(len(dispatched), 1)
            self.assertEqual(dispatched[0]['execution_mode'], 'live')
            self.assertEqual(dispatched[0]['surface'], 'bluesky_stream')
            self.assertNotIn('real.user@example.com', json.dumps(dispatched))
        finally:
            srv.shutdown()
            srv.server_close()

if __name__ == '__main__':
    unittest.main()
