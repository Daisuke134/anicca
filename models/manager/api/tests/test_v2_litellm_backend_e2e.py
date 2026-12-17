"""Real HTTP E2E tests for Spec §17 (A-1) Anicca v2 Live OpenAI-Compatible / LiteLLM Backend."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import unittest

from fastapi.testclient import TestClient

from models.manager.api import server


class _StubOpenAIUpstreamHandler(BaseHTTPRequestHandler):
    """Minimal real HTTP server speaking OpenAI /v1/chat/completions."""

    received_requests: list[dict] = []

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/v1/chat/completions":
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        type(self).received_requests.append(body)

        last_user = body["messages"][-1]["content"]
        if '"schema": "anicca.manager.v2"' in last_user:
            parsed = json.loads(last_user)
            if parsed.get("suffering_state") == "dnd_deep_work":
                reply = json.dumps(
                    {
                        "scores": {"gentle_nudge": 0.12, "no_send": 0.91},
                        "two_tool_action": "pass",
                        "intervention_text": "",
                    }
                )
            else:
                reply = json.dumps(
                    {
                        "scores": {"breath_reset": 0.88, "no_send": 0.21},
                        "two_tool_action": "send_message",
                        "intervention_text": "Take one slow breath before replying.",
                    }
                )
        else:
            reply = "Concise live response from manager-v2."

        resp = {
            "id": "chatcmpl-upstream-test",
            "object": "chat.completion",
            "model": body.get("model", "osim-8b"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": reply},
                    "finish_reason": "stop",
                }
            ],
            "usage": {"prompt_tokens": 42, "completion_tokens": 18, "total_tokens": 60},
        }
        encoded = json.dumps(resp).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


class TestAniccaV2LiteLLMBackendE2E(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        _StubOpenAIUpstreamHandler.received_requests.clear()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _StubOpenAIUpstreamHandler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self) -> None:
        self._old_env = {
            k: os.environ.get(k)
            for k in ("MANAGER_LLM_BASE_URL", "MANAGER_LLM_MODEL", "MANAGER_LLM_API_KEY")
        }
        os.environ["MANAGER_LLM_BASE_URL"] = f"http://127.0.0.1:{self.port}/v1"
        os.environ["MANAGER_LLM_MODEL"] = "osim-8b"
        os.environ["MANAGER_LLM_API_KEY"] = "test-key"
        self.client = TestClient(server.app)

    def tearDown(self) -> None:
        for k, v in self._old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_intervene_v2_send_message_and_pass_restraint(self) -> None:
        # 1. send_message case
        resp = self.client.post(
            "/v1/intervene",
            json={
                "backend": "anicca-v2",
                "policy_mode": "argmax",
                "personal_history": {
                    "surface": "ios_chat",
                    "suffering_state": "rumination_spike",
                    "clinging_score": 0.78,
                    "personal_graph": {"recent_triggers": ["late_night_scroll"]},
                    "social_graph": {"room_size": 1},
                },
                "candidates": [
                    {"intervention_id": "breath_reset", "arm": "send_message"},
                    {"intervention_id": "no_send", "arm": "none"},
                ],
            },
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body["chosen_intervention_id"], "breath_reset")
        self.assertEqual(body["two_tool_action"], "send_message")
        self.assertEqual(body["intervention_text"], "Take one slow breath before replying.")
        self.assertEqual(body["upstream_model"], "osim-8b")
        self.assertEqual(body["usage"]["prompt_tokens"], 42)

        # 2. pass restraint case
        resp_pass = self.client.post(
            "/v1/intervene",
            json={
                "backend": "anicca-v2",
                "policy_mode": "argmax",
                "personal_history": {
                    "surface": "group_chat",
                    "suffering_state": "dnd_deep_work",
                },
                "candidates": [
                    {"intervention_id": "gentle_nudge", "arm": "send_message"},
                    {"intervention_id": "no_send", "arm": "none"},
                ],
            },
        )
        self.assertEqual(resp_pass.status_code, 200, resp_pass.text)
        body_pass = resp_pass.json()
        self.assertEqual(body_pass["chosen_intervention_id"], "no_send")
        self.assertEqual(body_pass["two_tool_action"], "pass")
        self.assertEqual(body_pass["intervention_text"], "")

    def test_chat_completions_manager_v2_and_generate(self) -> None:
        chat = self.client.post(
            "/v1/chat/completions",
            json={
                "model": "manager-v2",
                "messages": [{"role": "user", "content": "Suggest a one-line grounding cue."}],
            },
        )
        self.assertEqual(chat.status_code, 200, chat.text)
        body = chat.json()
        self.assertEqual(body["model"], "manager-v2")
        self.assertEqual(body["choices"][0]["message"]["content"], "Concise live response from manager-v2.")
        self.assertEqual(body["usage"]["total_tokens"], 60)

        gen = self.client.post(
            "/v1/generate",
            json={"prompt": "Hello", "backend": "anicca-v2", "max_tokens": 32},
        )
        self.assertEqual(gen.status_code, 200, gen.text)
        self.assertEqual(gen.json()["upstream_model"], "osim-8b")

    def test_unconfigured_v2_fails_loudly_with_503_never_hillstrom_prior(self) -> None:
        os.environ.pop("MANAGER_LLM_BASE_URL", None)
        resp = self.client.post(
            "/v1/intervene",
            json={
                "backend": "anicca-v2",
                "personal_history": {"surface": "ios_chat"},
                "candidates": [
                    {"intervention_id": "breath_reset", "arm": "send_message"},
                    {"intervention_id": "no_send", "arm": "none"},
                ],
            },
        )
        self.assertEqual(resp.status_code, 503)
        self.assertIn("MANAGER_LLM_BASE_URL", resp.text)


if __name__ == "__main__":
    unittest.main()
