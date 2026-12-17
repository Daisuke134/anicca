"""Real E2E runtime verification for Step 1: live WebSocket -> live FastAPI Manager -> durable journal."""

from __future__ import annotations

import asyncio
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn
import websockets

from models.manager.api.server import app
from models.manager.streams.live_stream_bridge import run_jetstream_bridge


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


SAMPLE_JETSTREAM_FRAMES = [
    json.dumps(
        {
            "did": "did:plc:testuser001",
            "time_us": 1765946400000001,
            "kind": "commit",
            "commit": {
                "operation": "create",
                "collection": "app.bsky.feed.post",
                "rkey": "post001",
                "record": {
                    "text": "Still replaying that awkward meeting from 6 hours ago, can't sleep.",
                    "langs": ["en"],
                },
            },
        }
    ),
    json.dumps(
        {
            "did": "did:plc:testuser002",
            "time_us": 1765946400000002,
            "kind": "commit",
            "commit": {
                "operation": "create",
                "collection": "app.bsky.feed.post",
                "rkey": "post002",
                "record": {
                    "text": "Beautiful sunset over Tokyo tonight.",
                    "langs": ["en"],
                },
            },
        }
    ),
    json.dumps(
        {
            "did": "did:plc:testuser003",
            "time_us": 1765946400000003,
            "kind": "commit",
            "commit": {
                "operation": "create",
                "collection": "app.bsky.feed.post",
                "rkey": "post003",
                "record": {
                    "text": "夜中にSNS見て他人と比較して落ち込んでる。",
                    "langs": ["ja"],
                },
            },
        }
    ),
]


class LiveStreamBridgeE2ETests(unittest.TestCase):
    def test_real_websocket_to_real_manager_api_and_zero_pii_journal(self):
        with tempfile.TemporaryDirectory() as td:
            journal_path = Path(td) / "stream_decisions.jsonl"
            prev_journal = os.environ.get("MANAGER_DECISION_JOURNAL")
            os.environ["MANAGER_DECISION_JOURNAL"] = str(journal_path)

            api_port = _free_port()
            ws_port = _free_port()

            config = uvicorn.Config(app, host="127.0.0.1", port=api_port, log_level="error")
            server = uvicorn.Server(config)
            api_thread = threading.Thread(target=server.run, daemon=True)
            api_thread.start()

            # Wait for live FastAPI server to bind
            for _ in range(50):
                if server.started:
                    break
                time.sleep(0.05)
            self.assertTrue(server.started, "Manager FastAPI server failed to start")

            async def _run_live_flow():
                async def _ws_handler(websocket):
                    for frame in SAMPLE_JETSTREAM_FRAMES:
                        await websocket.send(frame)
                    await asyncio.sleep(0.5)

                async with websockets.serve(_ws_handler, "127.0.0.1", ws_port):
                    return await run_jetstream_bridge(
                        jetstream_url=f"ws://127.0.0.1:{ws_port}",
                        manager_base_url=f"http://127.0.0.1:{api_port}",
                        backend="prior",
                        max_events=3,
                        shadow_mode=True,
                        is_synthetic=True,
                        seed=42,
                        timeout_sec=5.0,
                    )

            try:
                receipts = asyncio.run(_run_live_flow())
            finally:
                server.should_exit = True
                api_thread.join(timeout=3)
                if prev_journal is None:
                    os.environ.pop("MANAGER_DECISION_JOURNAL", None)
                else:
                    os.environ["MANAGER_DECISION_JOURNAL"] = prev_journal

            self.assertEqual(len(receipts), 3)
            for r in receipts:
                self.assertEqual(r.surface, "bluesky_stream")
                self.assertTrue(r.shadow_mode)
                self.assertGreater(r.assigned_probability, 0.0)
                self.assertLessEqual(r.assigned_probability, 1.0)
                self.assertLess(r.latency_ms, 2000.0)

            # Verify durable journal on disk has 3 records and ZERO raw post text (PII firewall)
            lines = [json.loads(line) for line in journal_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(lines), 3)
            raw_journal = journal_path.read_text(encoding="utf-8")
            self.assertNotIn("awkward meeting", raw_journal)
            self.assertNotIn("Tokyo tonight", raw_journal)
            self.assertNotIn("落ち込んでる", raw_journal)


if __name__ == "__main__":
    unittest.main()
