"""Real E2E proof for Step 2: Silero VAD ONNX + YouTube Live Chat -> live FastAPI Manager -> zero-PII journal."""

from __future__ import annotations

import json
import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

import numpy as np
import uvicorn

from models.manager.api.server import app
from models.manager.voice.realtime_voice_live_bridge import (
    process_youtube_live_chat_page,
    run_voice_turn_with_silero_vad,
)

CACHED_SILERO = Path("/tmp/silero_test/silero_vad.onnx")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


SAMPLE_YOUTUBE_API_RESPONSE = {
    "pollingIntervalMillis": 2500,
    "nextPageToken": "tok-page-2",
    "items": [
        {
            "id": "msg-1",
            "snippet": {
                "type": "textMessageEvent",
                "publishedAt": "2026-12-17T04:45:05Z",
                "textMessageDetails": {"messageText": "草 今のツッコミ最高すぎる"},
            },
            "authorDetails": {"channelId": "UC_SECRET_VIEWER_001", "isChatOwner": False},
        },
        {
            "id": "msg-2",
            "snippet": {
                "type": "textMessageEvent",
                "publishedAt": "2026-12-17T04:45:09Z",
                "textMessageDetails": {"messageText": "still awake debugging at 2am lol"},
            },
            "authorDetails": {"channelId": "UC_SECRET_VIEWER_002", "isChatOwner": False},
        },
    ],
}


class RealtimeVoiceAndYouTubeLiveE2ETests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.journal_path = Path(self._td.name) / "realtime_decisions.jsonl"
        self._prev_journal = os.environ.get("MANAGER_DECISION_JOURNAL")
        os.environ["MANAGER_DECISION_JOURNAL"] = str(self.journal_path)

        self.port = _free_port()
        self.config = uvicorn.Config(app, host="127.0.0.1", port=self.port, log_level="error")
        self.server = uvicorn.Server(self.config)
        self.thread = threading.Thread(target=self.server.run, daemon=True)
        self.thread.start()
        for _ in range(50):
            if self.server.started:
                break
            time.sleep(0.05)
        self.assertTrue(self.server.started)

    def tearDown(self):
        self.server.should_exit = True
        self.thread.join(timeout=3)
        if self._prev_journal is None:
            os.environ.pop("MANAGER_DECISION_JOURNAL", None)
        else:
            os.environ["MANAGER_DECISION_JOURNAL"] = self._prev_journal
        self._td.cleanup()

    def test_youtube_live_chat_to_live_manager_api_under_2s_and_zero_pii(self):
        receipt, stats = process_youtube_live_chat_page(
            SAMPLE_YOUTUBE_API_RESPONSE,
            stream_start_epoch=1765946700.0,
            manager_base_url=f"http://127.0.0.1:{self.port}",
            window_id="win001",
            backend="prior",
            is_synthetic=True,
            seed=7,
        )
        self.assertEqual(receipt.surface, "youtube_live")
        self.assertTrue(receipt.slo_under_2000ms)
        self.assertEqual(stats["message_count"], 2)
        self.assertEqual(stats["laugh_burst_count"], 2)

        raw = self.journal_path.read_text(encoding="utf-8")
        self.assertNotIn("UC_SECRET_VIEWER_001", raw)
        self.assertNotIn("ツッコミ最高すぎる", raw)
        self.assertNotIn("debugging at 2am", raw)

    @unittest.skipUnless(CACHED_SILERO.exists(), "requires downloaded silero_vad.onnx")
    def test_silero_vad_onnx_voice_turn_to_live_manager_api_under_2s(self):
        chunks = [np.zeros(512, dtype=np.float32) for _ in range(10)]
        receipt, vad_stats = run_voice_turn_with_silero_vad(
            chunks,
            silero_model_path=CACHED_SILERO,
            manager_base_url=f"http://127.0.0.1:{self.port}",
            turn_id="turn001",
            backend="prior",
            is_synthetic=True,
            seed=9,
        )
        self.assertEqual(receipt.surface, "voice_stream")
        self.assertTrue(receipt.slo_under_2000ms)
        self.assertFalse(vad_stats["barge_in_interrupted"])
        self.assertLess(vad_stats["vad_total_ms"], 100.0)
        lines = [json.loads(line) for line in self.journal_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(lines), 1)
        self.assertEqual(lines[0]["surface"], "voice_stream")


if __name__ == "__main__":
    unittest.main()
