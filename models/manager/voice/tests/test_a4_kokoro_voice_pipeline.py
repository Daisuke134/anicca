"""TDD tests for A-4: ASR -> Manager -> Kokoro TTS (<2.0s) realtime voice pipeline."""
from __future__ import annotations

import http.server
import json
import threading
import unittest

from models.manager.voice.kokoro_voice_pipeline import (
    RealtimeVoiceKokoroPipeline,
    VoiceTurnInput,
)


class _MockVoiceManagerHandler(http.server.BaseHTTPRequestHandler):
    forced_action: str = 'breath_reset'
    decisions: list[dict] = []

    def log_message(self, format, *args):  # noqa: A002
        return

    def do_POST(self):
        length = int(self.headers.get('Content-Length', '0'))
        body = json.loads(self.rfile.read(length).decode('utf-8'))
        if self.path == '/v1/intervene':
            chosen = self.__class__.forced_action
            resp = {
                'chosen_intervention_id': chosen,
                'assigned_probability': 0.8,
                'candidate_probabilities': {'breath_reset': 0.8, 'no_send': 0.2},
                'backend': 'prior',
                'intervention_text': 'Take one slow breath and drop your shoulders.',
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


class TestA4KokoroVoicePipeline(unittest.TestCase):
    def setUp(self):
        _MockVoiceManagerHandler.decisions = []
        _MockVoiceManagerHandler.forced_action = 'breath_reset'
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _MockVoiceManagerHandler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f'http://127.0.0.1:{self.port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_asr_manager_kokoro_e2e_under_2000ms(self):
        tts_calls: list[str] = []

        def fake_asr(audio_pcm: bytes) -> str:
            return 'I cannot stop checking my phone right now.'

        def fake_kokoro_tts(text: str, voice: str) -> bytes:
            tts_calls.append(f'{voice}:{text}')
            return b'\x00\x01' * 1600  # simulated 16-bit PCM audio

        pipe = RealtimeVoiceKokoroPipeline(
            manager_base_url=self.base_url,
            asr_fn=fake_asr,
            tts_fn=fake_kokoro_tts,
            kokoro_voice='af_heart',
        )
        receipt = pipe.process_turn(
            VoiceTurnInput(
                actor_id='voice-user@example.com',
                audio_pcm=b'\x00\x00' * 3200,
                suffering_state='rumination',
                barge_in_detected=False,
                is_synthetic=False,
            )
        )
        self.assertTrue(receipt.spoke)
        self.assertEqual(receipt.chosen_action, 'breath_reset')
        self.assertTrue(receipt.slo_under_2000ms)
        self.assertGreater(receipt.audio_bytes_len, 0)
        self.assertEqual(len(tts_calls), 1)
        self.assertGreaterEqual(receipt.asr_ms, 0.0)
        self.assertGreaterEqual(receipt.manager_ms, 0.0)
        self.assertGreaterEqual(receipt.tts_ms, 0.0)
        # Zero-PII check on journaled decision
        self.assertEqual(len(_MockVoiceManagerHandler.decisions), 1)
        self.assertNotIn('voice-user@example.com', str(_MockVoiceManagerHandler.decisions[0]))

    def test_barge_in_and_no_send_suppress_tts(self):
        tts_calls: list[str] = []

        pipe = RealtimeVoiceKokoroPipeline(
            manager_base_url=self.base_url,
            asr_fn=lambda _: 'wait hold on',
            tts_fn=lambda text, voice: (tts_calls.append(text), b'\x00\x01')[1],
        )

        # 1. Barge-in suppresses TTS immediately.
        r_barge = pipe.process_turn(
            VoiceTurnInput(
                actor_id='u1',
                audio_pcm=b'\x00' * 320,
                suffering_state='rumination',
                barge_in_detected=True,
                is_synthetic=False,
            )
        )
        self.assertFalse(r_barge.spoke)
        self.assertEqual(r_barge.audio_bytes_len, 0)
        self.assertEqual(r_barge.tts_ms, 0.0)
        self.assertEqual(len(tts_calls), 0)

        # 2. Manager chooses no_send -> suppresses TTS.
        _MockVoiceManagerHandler.forced_action = 'no_send'
        r_pass = pipe.process_turn(
            VoiceTurnInput(
                actor_id='u1',
                audio_pcm=b'\x00' * 320,
                suffering_state='rumination',
                barge_in_detected=False,
                is_synthetic=False,
            )
        )
        self.assertFalse(r_pass.spoke)
        self.assertEqual(r_pass.chosen_action, 'no_send')
        self.assertEqual(len(tts_calls), 0)


if __name__ == '__main__':
    unittest.main()
