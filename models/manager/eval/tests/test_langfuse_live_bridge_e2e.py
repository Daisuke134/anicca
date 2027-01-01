"""Isolated compatibility test: Langfuse protocol stub + local uvicorn Manager API.
This is neither a Langfuse deployment nor production participant evidence.
"""
from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

from models.manager.api import usage_meter
from models.manager.eval.langfuse_live_bridge import (
    _trace_id_for_case,
    build_decision_otlp_batch,
    build_step4_readout,
    post_otlp_traces,
    record_human_annotation,
)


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


def _post_json(url: str, payload: dict, headers: dict | None = None) -> dict:
    hdrs = {'Content-Type': 'application/json'}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers=hdrs,
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=5.0) as resp:
        return json.loads(resp.read().decode('utf-8'))


class _LangfuseCollector:
    """Real local HTTP server mimicking self-hosted Langfuse OTLP & Scores endpoints."""

    def __init__(self) -> None:
        self.received_traces: list[dict] = []
        self.received_scores: list[dict] = []
        self.auth_headers: list[str] = []
        collector = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:  # noqa: A002
                pass

            def do_POST(self) -> None:
                length = int(self.headers.get('Content-Length', '0'))
                body = json.loads(self.rfile.read(length).decode('utf-8'))
                collector.auth_headers.append(self.headers.get('Authorization', ''))
                if self.path == '/api/public/otel/v1/traces':
                    collector.received_traces.append(body)
                    self._send_json(200, {'status': 'ok'})
                elif self.path == '/api/public/scores':
                    keys = {'id', 'traceId', 'name', 'value', 'timestamp', 'dataType', 'source'}
                    if not isinstance(body, list) or len(body) != 1 or not isinstance(body[0], dict) or set(body[0]) != keys:
                        self._send_json(400, {'error': 'invalid_v4_score_batch'})
                        return
                    collector.received_scores.extend(body)
                    self._send_json(202, {'message': 'Accepted'})
                else:
                    self._send_json(404, {'error': 'not_found'})

            def _send_json(self, code: int, obj: dict) -> None:
                raw = json.dumps(obj).encode('utf-8')
                self.send_response(code)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.port = self.server.server_address[1]
        self.base_url = f'http://127.0.0.1:{self.port}'
        self._thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


class LangfuseLiveBridgeE2ETest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.journal_path = Path(cls._tmpdir.name) / 'step4_decisions.jsonl'
        cls.usage_path = Path(cls._tmpdir.name) / 'step4_usage.jsonl'
        cls.langfuse = _LangfuseCollector()

        cls.api_port = _free_port()
        cls.api_url = f'http://127.0.0.1:{cls.api_port}'
        env = os.environ.copy()
        env['MANAGER_DECISION_JOURNAL'] = str(cls.journal_path)
        env['MANAGER_USAGE_LOG'] = str(cls.usage_path)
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
                str(cls.api_port),
                '--log-level',
                'warning',
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        _wait_health(cls.api_url)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.langfuse.close()
        if getattr(cls, '_proc', None) is not None:
            cls._proc.terminate()
            try:
                cls._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls._proc.kill()
        if getattr(cls, '_tmpdir', None) is not None:
            cls._tmpdir.cleanup()

    def _post_decision(self, *, owner: str, case_id: str, treated: bool, is_synthetic: bool, surface: str) -> str | None:
        delivery_id = f'dlv-{case_id}' if treated else None
        record_id = hashlib.sha256(f'{owner}:{case_id}'.encode('utf-8')).hexdigest()
        resp = _post_json(
            f'{self.api_url}/v1/decisions',
            {
                'owner': owner,
                'record_id': record_id,
                'record': {
                    'schema_version': 'v2',
                    'case_id': case_id,
                    'surface': surface,
                    'decision_point_at': time.time() - 5.0,
                    'available': True,
                    'consent': {'simulation': True, 'research_data': True, 'consent_version': 'v2'},
                    'personal_history': {
                        'persona_version': 'v1',
                        'history_hash': hashlib.sha256(owner.encode()).hexdigest()[:32],
                        'prior_turns_count': 1,
                    },
                    'treatment_assigned': treated,
                    'delivery_id': delivery_id,
                    'policy_mode': 'stochastic',
                    'assigned_probability': 0.5,
                    'candidate_ids': ['breath_reset', 'no_send'],
                    'candidate_probabilities': {'breath_reset': 0.5, 'no_send': 0.5},
                    'chosen_action_id': 'breath_reset' if treated else 'no_send',
                    'intervention_type': 'breath_reset' if treated else 'no_send',
                    'policy_version': 'step4-v1',
                    'backend': 'prior',
                    'fallback': False,
                    'is_synthetic': is_synthetic,
                },
            },
        )
        self.assertTrue(resp['accepted'])
        return delivery_id

    def test_live_langfuse_otlp_annotations_and_r10_r11_r18_readout(self) -> None:
        raw_api_key = 'local-usage-meter-fixture-token'
        expected_customer = usage_meter.customer_id(f'Bearer {raw_api_key}')

        # 1. R-18: Live OpenAI-compatible /v1/chat/completions metered call.
        chat_payload = {
            'model': 'manager-prior',
            'messages': [
                {
                    'role': 'user',
                    'content': json.dumps({
                        'personal_history': {
                            'recency': 1, 'history': 50.0, 'mens': 0, 'womens': 1,
                            'zip_code': 'Urban', 'newbie': 0, 'channel': 'Web',
                        },
                        'candidates': [
                            {'intervention_id': 'breath_reset', 'arm': 'womens_email'},
                            {'intervention_id': 'no_send', 'arm': 'none'},
                        ],
                        'policy_mode': 'stochastic',
                        'seed': 7,
                    }),
                }
            ],
        }
        chat_resp = _post_json(
            f'{self.api_url}/v1/chat/completions',
            chat_payload,
            headers={'Authorization': f'Bearer {raw_api_key}'},
        )
        self.assertEqual(chat_resp['model'], 'manager-prior')

        # 2. R-10: Exercise both provenance lanes in a temporary fixture-only journal.
        d1 = self._post_decision(owner='user_hash_01', case_id='case-t1', treated=True, is_synthetic=False, surface='chat')
        d2 = self._post_decision(owner='user_hash_02', case_id='case-t2', treated=True, is_synthetic=False, surface='push')
        self._post_decision(owner='user_hash_03', case_id='case-c1', treated=False, is_synthetic=False, surface='chat')
        self._post_decision(owner='user_hash_04', case_id='case-c2', treated=False, is_synthetic=False, surface='home')
        self._post_decision(owner='sim_twin_99', case_id='case-sim1', treated=True, is_synthetic=True, surface='chat')

        # 3. Write synthetic test fixtures directly to the isolated Manager journal API;
        # quality annotations must never be treated as participant benefit.
        for owner, cid, did, val in [
            ('user_hash_01', 'case-t1', d1, 0.85),
            ('user_hash_02', 'case-t2', d2, 0.75),
            ('user_hash_03', 'case-c1', None, 0.40),
            ('user_hash_04', 'case-c2', None, 0.35),
        ]:
            fixture_id = hashlib.sha256(f'benefit-fixture:{owner}:{cid}'.encode()).hexdigest()
            outcome = _post_json(
                f'{self.api_url}/v1/decisions',
                {
                    'owner': owner, 'record_id': fixture_id,
                    'record': {
                        'schema_version': 'v2', 'case_id': cid, 'delivery_id': did,
                        'event': 'benefit_check', 'observed_at': time.time(),
                        'benefit_score': val, 'is_synthetic': False,
                    },
                },
            )
            self.assertTrue(outcome['accepted'])
            ann = record_human_annotation(
                trace_id=_trace_id_for_case(owner, cid),
                case_id=cid,
                delivery_id=did,
                owner=owner,
                score_name='timing_quality',
                score_value=val,
                annotation_id=fixture_id,
                annotation_timestamp='2026-12-17T04:00:00Z',
                manager_base_url=self.api_url,
                langfuse_host=self.langfuse.base_url,
                public_key='pk-lf-test',
                secret_key='sk-lf-test',
            )
            self.assertEqual(ann['langfuse_response']['http_status'], 202)
            self.assertEqual(ann['status'], 'accepted_for_processing')
            self.assertFalse(ann['readback_verified'])
            self.assertIsNone(ann['manager_decision_response'])

        # 4. Export allowlisted OTLP batch to live Langfuse collector & assert zero PII/keys.
        otlp_batch = build_decision_otlp_batch(self.journal_path, include_synthetic=False)
        post_resp = post_otlp_traces(
            otlp_batch,
            langfuse_host=self.langfuse.base_url,
            public_key='pk-lf-test',
            secret_key='sk-lf-test',
        )
        self.assertEqual(post_resp['status'], 'ok')
        self.assertEqual(len(self.langfuse.received_traces), 1)
        self.assertEqual(len(self.langfuse.received_scores), 4)
        self.assertTrue(all(h.startswith('Basic ') for h in self.langfuse.auth_headers))

        exported_text = json.dumps(self.langfuse.received_traces)
        self.assertNotIn(raw_api_key, exported_text)
        self.assertNotIn('sim_twin_99', exported_text)

        # 5. Unified R-10 + R-11 + R-18 Readout.
        readout = build_step4_readout(
            journal_path=self.journal_path,
            usage_log_path=self.usage_path,
            usage_customer=expected_customer,
        )
        self.assertEqual(readout['r10_decision_ledger']['real_consented'], 4)
        self.assertFalse(readout['r10_decision_ledger']['passes'])  # 4 < 100 honestly
        self.assertEqual(readout['synthetic_rows_excluded'], 1)

        self.assertEqual(readout['r11_causal_offpolicy']['status'], 'computed')
        self.assertFalse(readout['r11_causal_offpolicy']['promotion_gate_ready'])  # < 100 honestly
        self.assertGreater(readout['r11_causal_offpolicy']['ate']['dr_ate'], 0.0)

        self.assertEqual(readout['r18_usage_meter']['requests'], 1)
        self.assertEqual(readout['r18_usage_meter']['customer'], expected_customer)
        self.assertEqual(readout['langfuse_otlp_spans_ready'], 4)
        self.assertNotIn(raw_api_key, self.usage_path.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
