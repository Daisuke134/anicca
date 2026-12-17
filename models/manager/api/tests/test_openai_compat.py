"""R-18: the Manager API answers the OpenAI Chat Completions surface.

Shapes follow the OpenAI Chat Completions object as served by vLLM's
OpenAI-compatible server
(https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/).
"""
import json
import unittest

from fastapi.testclient import TestClient

from models.manager.api import server

DECISION = {
    "personal_history": {"recency": 2},
    "candidates": [
        {"intervention_id": "breath_reset", "arm": "womens_email"},
        {"intervention_id": "no_send", "arm": "none"},
    ],
    "policy_mode": "stochastic",
    "seed": 42,
}


class OpenAICompatTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(server.app)

    def test_models_lists_both_backends(self):
        resp = self.client.get("/v1/models")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(body["object"], "list")
        ids = [m["id"] for m in body["data"]]
        self.assertEqual(ids, ["manager-prior", "manager-v1", "manager-v2"])
        for m in body["data"]:
            self.assertEqual(m["object"], "model")
            self.assertIsInstance(m["created"], int)

    def test_prior_chat_returns_the_same_decision_as_intervene(self):
        resp = self.client.post(
            "/v1/chat/completions",
            json={
                "model": "manager-prior",
                "messages": [
                    {"role": "system", "content": "decide"},
                    {"role": "user", "content": json.dumps(DECISION)},
                ],
            },
        )
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body["object"], "chat.completion")
        self.assertTrue(body["id"].startswith("chatcmpl-"))
        self.assertEqual(body["model"], "manager-prior")
        choice = body["choices"][0]
        self.assertEqual(choice["message"]["role"], "assistant")
        self.assertEqual(choice["finish_reason"], "stop")
        decision = json.loads(choice["message"]["content"])
        direct = self.client.post(
            "/v1/intervene", json={**DECISION, "backend": "prior"}
        ).json()
        self.assertEqual(decision, direct)
        self.assertEqual(body["usage"]["total_tokens"], 0)

    def test_prior_refuses_free_text_instead_of_faking_an_answer(self):
        resp = self.client.post(
            "/v1/chat/completions",
            json={"model": "manager-prior", "messages": [{"role": "user", "content": "hi"}]},
        )
        self.assertEqual(resp.status_code, 400)
        err = resp.json()["error"]
        self.assertEqual(err["param"], "messages")
        self.assertIn("decision model", err["message"])

    def test_unknown_model_is_404_and_stream_is_400(self):
        missing = self.client.post(
            "/v1/chat/completions",
            json={"model": "gpt-x", "messages": [{"role": "user", "content": "{}"}]},
        )
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(missing.json()["error"]["type"], "NotFoundError")
        streamed = self.client.post(
            "/v1/chat/completions",
            json={
                "model": "manager-prior",
                "stream": True,
                "messages": [{"role": "user", "content": json.dumps(DECISION)}],
            },
        )
        self.assertEqual(streamed.status_code, 400)
        self.assertEqual(streamed.json()["error"]["param"], "stream")

    def test_v1_chat_generates_text_and_reports_length(self):
        calls = []

        def fake_generate(prompt, max_tokens):
            calls.append((prompt, max_tokens))
            return "ok", 7, max_tokens

        original = server._v1_generate
        server._v1_generate = fake_generate
        try:
            resp = self.client.post(
                "/v1/chat/completions",
                json={
                    "model": "manager-v1",
                    "max_tokens": 5,
                    "messages": [
                        {"role": "system", "content": "be brief"},
                        {"role": "user", "content": "hello"},
                    ],
                },
            )
        finally:
            server._v1_generate = original
        self.assertEqual(resp.status_code, 200, resp.text)
        body = resp.json()
        self.assertEqual(body["choices"][0]["message"]["content"], "ok")
        self.assertEqual(body["choices"][0]["finish_reason"], "length")
        self.assertEqual(body["usage"], {"prompt_tokens": 7, "completion_tokens": 5, "total_tokens": 12})
        self.assertEqual(calls, [("system: be brief\nuser: hello\nassistant:", 5)])

    def test_openai_sdk_can_call_manager(self):
        try:
            import openai
        except ImportError:
            self.skipTest("openai SDK not installed")
        sdk = openai.OpenAI(
            api_key="unused", base_url="http://testserver/v1", http_client=self.client
        )
        names = [m.id for m in sdk.models.list()]
        self.assertIn("manager-prior", names)
        out = sdk.chat.completions.create(
            model="manager-prior",
            messages=[{"role": "user", "content": json.dumps(DECISION)}],
        )
        self.assertIn(
            json.loads(out.choices[0].message.content)["chosen_intervention_id"],
            {"breath_reset", "no_send"},
        )


if __name__ == "__main__":
    unittest.main()
