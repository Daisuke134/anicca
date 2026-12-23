#!/usr/bin/env python3
"""
mock_llm_server.py: a fake model server for testing the LLM plumbing without a key or any spend.

It speaks both protocols the kit uses:
    POST /v1/chat/completions   (OpenAI-compatible)
    POST /v1/messages           (Anthropic Messages API, as the anthropic SDK sends it)
    GET  /stats                 what it saw (counts and checks; never keys)

Replies are canned villager decisions in the JSON shape minds.py asks for. To exercise the
fallbacks it also, on purpose: answers some requests with HTTP 500, some with text that holds no
JSON, some (Anthropic) with stop_reason "refusal", and, with --reject-max-tokens, answers any
OpenAI request that sends max_tokens with the HTTP 400 that newer OpenAI models give.

    python tests/mock_llm_server.py --port 8765
    OPENAI_BASE_URL=http://127.0.0.1:8765/v1 OPENAI_API_KEY=test OPENAI_MODEL=mock python live.py --days 5
    ANTHROPIC_BASE_URL=http://127.0.0.1:8765 ANTHROPIC_API_KEY=test python live.py --days 5
"""
from __future__ import annotations

import argparse
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

CUSTOMS = [
    {"do": "gather", "when": "dawn", "where": "well", "amount": 1, "text": "meet at the well when the sun comes up"},
    {"do": "share", "when": "winter", "where": "square", "amount": 2, "text": "no one goes hungry in winter"},
    {"do": "feast", "when": "restday", "where": "square", "amount": 1, "text": "bread for all on rest days"},
]


class State:
    def __init__(self, reject_max_tokens=False):
        self.lock = threading.Lock()
        self.n = 0
        self.stats = {"openai": 0, "anthropic": 0, "errors_sent": 0, "no_json_sent": 0, "refusals_sent": 0,
                      "rejected_max_tokens": 0, "saw_max_completion_tokens": 0, "saw_auth": 0,
                      "forbidden_params": [], "saw_output_config": 0, "saw_prefill": 0}
        self.reject_max_tokens = reject_max_tokens


def decide(n: int, prompt: str) -> str:
    """A canned decision, varied by request number and by who the prompt says is near."""
    near = re.findall(r"Near you: ([A-Z][a-z]+)", prompt)
    keeps = re.findall(r"\[(c\d+)\]", prompt.split("Customs you have heard of")[0]) if "Customs you keep" in prompt else []
    heard = re.findall(r"\[(c\d+)\]", prompt.split("Customs you have heard of")[1]) if "Customs you have heard of" in prompt else []
    k = n % 9
    if k == 0:
        r = {"action": "work", "say": "Fields first, talk later."}
    elif k == 1 and near:
        r = {"action": "talk", "target": near[0], "say": f"{near[0]}, have you eaten today?"}
    elif k == 2:
        r = {"action": "propose", "custom": CUSTOMS[(n // 9) % len(CUSTOMS)], "say": "Hear me out, everyone."}
    elif k == 3 and keeps:
        r = {"action": "follow", "target": keeps[0], "say": "Time to keep our custom."}
    elif k == 4 and near:
        r = {"action": "share", "target": near[0], "say": "Take a grain, you look thin."}
    elif k == 5:
        r = {"action": "sell", "say": "Grain for sale, fair price."}
    elif k == 6 and heard:
        r = {"action": "wander", "adopt": [heard[0]], "say": "Fine, I'll do it your way."}
    elif k == 7:
        r = {"action": "rest", "say": "My back aches."}
    else:
        r = {"action": "wander", "say": ""}
    return "Here is what I'll do:\n" + json.dumps(r)


class Handler(BaseHTTPRequestHandler):
    state: State = None

    def log_message(self, *a):          # quiet
        pass

    def _send(self, code, obj):
        payload = json.dumps(obj).encode()
        self.send_response(code)
        for name, value in (("Content-Type", "application/json"), ("Content-Length", str(len(payload)))):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/stats":
            with self.state.lock:
                self._send(200, self.state.stats)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": {"message": "bad json"}})
        st = self.state
        with st.lock:
            st.n += 1
            n = st.n
            if self.headers.get("Authorization") or self.headers.get("x-api-key"):
                st.stats["saw_auth"] += 1
        if self.path.rstrip("/").endswith("/chat/completions"):
            return self.openai(body, n)
        if self.path.rstrip("/").endswith("/v1/messages"):
            return self.anthropic(body, n)
        self._send(404, {"error": {"message": f"no route {self.path}"}})

    def openai(self, body, n):
        st = self.state
        with st.lock:
            st.stats["openai"] += 1
            if "max_completion_tokens" in body:
                st.stats["saw_max_completion_tokens"] += 1
        if st.reject_max_tokens and "max_tokens" in body:
            with st.lock:
                st.stats["rejected_max_tokens"] += 1
            return self._send(400, {"error": {"message": "Unsupported parameter: 'max_tokens' is not supported "
                                              "with this model. Use 'max_completion_tokens' instead.",
                                              "type": "invalid_request_error", "param": "max_tokens"}})
        if n % 13 == 0:
            with st.lock:
                st.stats["errors_sent"] += 1
            return self._send(500, {"error": {"message": "mock server error"}})
        prompt = "\n".join(str(m.get("content", "")) for m in body.get("messages", []))
        if n % 11 == 0:
            with st.lock:
                st.stats["no_json_sent"] += 1
            text = "I think I will just go and work in the fields."
        else:
            text = decide(n, prompt)
        self._send(200, {"id": f"mock-{n}", "object": "chat.completion", "model": body.get("model"),
                         "choices": [{"index": 0, "message": {"role": "assistant", "content": text},
                                      "finish_reason": "stop"}],
                         "usage": {"prompt_tokens": len(prompt) // 4, "completion_tokens": len(text) // 4,
                                   "total_tokens": (len(prompt) + len(text)) // 4}})

    def anthropic(self, body, n):
        st = self.state
        bad = [k for k in ("temperature", "top_p", "top_k", "thinking") if k in body]
        msgs = body.get("messages", [])
        with st.lock:
            st.stats["anthropic"] += 1
            if bad:
                st.stats["forbidden_params"] += bad
            if "output_config" in body:
                st.stats["saw_output_config"] += 1
            if msgs and msgs[-1].get("role") == "assistant":
                st.stats["saw_prefill"] += 1
        if bad:
            return self._send(400, {"type": "error", "error": {"type": "invalid_request_error",
                                                               "message": f"{bad[0]}: not supported on this model"}})
        if n % 13 == 0:
            with st.lock:
                st.stats["errors_sent"] += 1
            return self._send(500, {"type": "error", "error": {"type": "api_error", "message": "mock overloaded"}})
        prompt = str(body.get("system", "")) + "\n" + "\n".join(
            m["content"] if isinstance(m.get("content"), str) else json.dumps(m.get("content")) for m in msgs)
        usage = {"input_tokens": len(prompt) // 4, "output_tokens": 40}
        if n % 17 == 0:
            with st.lock:
                st.stats["refusals_sent"] += 1
            return self._send(200, message(n, body.get("model"), [], "refusal", usage))
        text = "I would rather not say." if n % 11 == 0 else decide(n, prompt)
        if n % 11 == 0:
            with st.lock:
                st.stats["no_json_sent"] += 1
        self._send(200, message(n, body.get("model"), [{"text": text, "type": "text"}], "end_turn", usage))


def message(n, model, content, stop, usage):
    """A Messages API reply body: what the mock sends back for call number n."""
    return {"type": "message", "id": f"msg_mock_{n}", "model": model, "role": "assistant",
            "stop_reason": stop, "stop_sequence": None, "content": content, "usage": usage}


def serve(port=0, reject_max_tokens=False):
    """Start the server in a background thread. Returns (server, state)."""
    state = State(reject_max_tokens)
    handler = type("H", (Handler,), {"state": state})
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, state


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="A fake OpenAI-compatible and Anthropic server for tests.")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--reject-max-tokens", action="store_true")
    a = ap.parse_args()
    srv, _ = serve(a.port, a.reject_max_tokens)
    print(f"mock server on http://127.0.0.1:{srv.server_address[1]} (Ctrl-C stops it)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        srv.shutdown()
