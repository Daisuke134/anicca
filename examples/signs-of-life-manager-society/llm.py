"""
llm.py: one small client for a language model, with a free mode that needs nothing.

Standard library only, except the optional `anthropic` package for the Anthropic provider.

    from llm import LLM
    llm = LLM(log_path="runs/<run_id>/llm.jsonl")
    reply = llm.ask_json(system, user, schema_hint, tick=12, agent="Ada")   # a dict, or None
    if reply is None:
        ...  # use your free logic for this turn

Which provider (LLM_PROVIDER in the environment or in .env):
    auto       (default) ANTHROPIC_API_KEY set -> anthropic; else OPENAI_API_KEY or
               OPENAI_BASE_URL set -> openai; else free mode (no model, no network)
    none       free mode
    openai     any OpenAI-compatible server: OpenAI, Ollama, LM Studio, vLLM, OpenRouter, Groq, ...
               OPENAI_BASE_URL (default https://api.openai.com/v1), OPENAI_API_KEY, OPENAI_MODEL (required)
    anthropic  the official anthropic SDK (pip install -r requirements-anthropic.txt)
               ANTHROPIC_API_KEY, ANTHROPIC_MODEL (default claude-opus-5-5), ANTHROPIC_EFFORT (optional),
               ANTHROPIC_BASE_URL (optional, read by the SDK itself)

Both: LLM_MAX_CALLS (default 300 per run), LLM_TIMEOUT (seconds, default 60),
LLM_MAX_TOKENS (default 400), LLM_TEMPERATURE (openai only, sent only if set).

Every call is logged to llm.jsonl: tick, agent, provider, model, the prompt messages, the reply,
token usage if the server returns it, latency and any error. Keys and headers are never logged.
A failed, refused or capped call returns None; it never raises. A life must not crash because
of the network.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_ANTHROPIC_MODEL = "claude-opus-5-5"
DEFAULT_OPENAI_BASE = "https://api.openai.com/v1"


class LLMConfigError(Exception):
    """A setting is missing or wrong. Raised at start-up only, never during a life."""


# ---------------------------------------------------------------- .env
def load_env(path: str | os.PathLike = ".env") -> dict:
    """Read KEY=VALUE lines from a .env file into os.environ. Never overrides a variable that is
    already set. Returns the keys it set (names only)."""
    p = Path(path)
    loaded = {}
    if not p.is_file():
        return loaded
    for line in (text.strip() for text in p.read_text(encoding="utf-8").splitlines()):
        if line[:1] in ("", "#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        quoted = len(value) >= 2 and value[0] == value[-1] and value[0] in "'\""
        if quoted:
            value = value[1:-1]
        elif " #" in value:
            value = value[:value.index(" #")].rstrip()          # trailing comment
        if key and key not in os.environ:
            os.environ[key] = value
            loaded[key] = True
    return loaded


def _env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v not in (None, "") else default


# ---------------------------------------------------------------- JSON
def parse_json_object(text: str | None) -> dict | None:
    """The first {...} object in a reply, parsed tolerantly (code fences, text around it). None if none."""
    if not text:
        return None
    s = text.strip()
    if s.startswith("```"):
        s = s.strip("`")
        s = s[s.find("\n") + 1:] if "\n" in s else s
    start = s.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(s)):
            ch = s[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(s[start:i + 1])
                    except json.JSONDecodeError:
                        break
                    return obj if isinstance(obj, dict) else None
        start = s.find("{", start + 1)
    return None


# ---------------------------------------------------------------- client
class LLM:
    def __init__(self, log_path: str | os.PathLike | None = None, provider: str | None = None,
                 max_calls: int | None = None, env_file: str | os.PathLike | None = ".env"):
        if env_file:
            load_env(env_file)
        choice = (provider or _env("LLM_PROVIDER", "auto")).strip().lower()
        if choice not in ("auto", "none", "openai", "anthropic"):
            raise LLMConfigError(f"LLM_PROVIDER={choice!r}: use auto, none, openai or anthropic")
        if choice == "auto":
            if _env("ANTHROPIC_API_KEY"):
                choice = "anthropic"
            elif _env("OPENAI_API_KEY") or _env("OPENAI_BASE_URL"):
                choice = "openai"
            else:
                choice = "none"
        self.provider = choice
        self.max_calls = int(max_calls if max_calls is not None else _env("LLM_MAX_CALLS", "300"))
        self.timeout = float(_env("LLM_TIMEOUT", "60"))
        self.max_tokens = int(_env("LLM_MAX_TOKENS", "400"))
        self.calls = 0          # calls made (each counts once, however many retries it took)
        self.failures = 0       # calls that returned no usable reply
        self.capped = False
        self.log_path = Path(log_path) if log_path else None
        self.model = None
        self._client = None
        self._token_param = "max_tokens"
        if self.provider == "openai":
            self.base_url = (_env("OPENAI_BASE_URL", DEFAULT_OPENAI_BASE)).rstrip("/")
            self.model = _env("OPENAI_MODEL")
            if not self.model:
                raise LLMConfigError(
                    "OPENAI_MODEL is not set. Set it to a model your server serves (for Ollama, one you pulled, "
                    "e.g. OPENAI_MODEL=llama3.2). It has no default.")
            t = _env("LLM_TEMPERATURE")
            self.temperature = float(t) if t is not None else None
        elif self.provider == "anthropic":
            if not _env("ANTHROPIC_API_KEY"):
                raise LLMConfigError("LLM_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set.")
            try:
                import anthropic  # optional: pip install -r requirements-anthropic.txt
            except ImportError:
                raise LLMConfigError("The anthropic package is not installed. Run:  "
                                     "pip install -r requirements-anthropic.txt  (or set LLM_PROVIDER=none)")
            self.model = _env("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL)
            self.effort = _env("ANTHROPIC_EFFORT")
            # the SDK reads ANTHROPIC_API_KEY and ANTHROPIC_BASE_URL itself; it retries, so we keep ours small
            self._client = anthropic.Anthropic(timeout=self.timeout, max_retries=1)
            self._anthropic = anthropic

    # -- public -----------------------------------------------------------
    @property
    def enabled(self) -> bool:
        return self.provider != "none"

    def available(self, tick=None) -> bool:
        """True if a call can still be made this run. The first time the cap stops a call, it is logged."""
        if not self.enabled:
            return False
        if self.calls >= self.max_calls:
            if not self.capped:
                self.capped = True
                self._log({"tick": tick, "provider": self.provider, "model": self.model,
                           "note": f"LLM_MAX_CALLS={self.max_calls} reached; free logic from here"})
            return False
        return True

    def describe(self) -> str:
        if not self.enabled:
            return "free mode (no model, no network)"
        where = f" at {self.base_url}" if self.provider == "openai" else ""
        return f"{self.provider} model {self.model}{where}, up to {self.max_calls} calls"

    def ask_json(self, system: str, user: str, schema_hint: str = "", *, tick=None, agent=None,
                 max_tokens: int | None = None) -> dict | None:
        """Ask for one JSON object. Returns the parsed dict, or None on any failure (no key, cap reached,
        network error, refusal, no JSON in the reply). The caller then uses its free logic."""
        if schema_hint:
            user = (f"{user}\n\nReply with a single JSON object and nothing else, in this shape:\n{schema_hint}")
        text = self.chat(system, user, tick=tick, agent=agent, max_tokens=max_tokens)
        obj = parse_json_object(text)
        if text is not None and obj is None:
            self.failures += 1
            self._log({"tick": tick, "agent": agent, "provider": self.provider, "model": self.model,
                       "note": "the reply held no JSON object; free logic used"})
        return obj

    def chat(self, system: str, user: str, *, tick=None, agent=None, max_tokens: int | None = None) -> str | None:
        """One system + user message in, the reply text out (or None)."""
        if not self.enabled:
            return None
        if self.calls >= self.max_calls:
            if not self.capped:
                self.capped = True
                self._log({"tick": tick, "agent": agent, "provider": self.provider, "model": self.model,
                           "note": f"LLM_MAX_CALLS={self.max_calls} reached; free logic from here"})
            return None
        self.calls += 1
        max_tokens = max_tokens or self.max_tokens
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        rec = {"tick": tick, "agent": agent, "provider": self.provider, "model": self.model, "call": self.calls,
               "messages": messages}
        t0 = time.time()
        text, usage, error = None, None, None
        try:
            if self.provider == "openai":
                text, usage = self._openai(messages, max_tokens)
            else:
                text, usage = self._anthropic_call(system, user, max_tokens)
        except Exception as e:                       # never let the network end a life
            error = f"{type(e).__name__}: {e}"[:500]
        rec.update({"reply": text, "usage": usage, "latency_s": round(time.time() - t0, 3), "error": error})
        if text is None:
            self.failures += 1
        self._log(rec)
        return text

    # -- providers -----------------------------------------------------------
    def _openai(self, messages, max_tokens):
        url = f"{self.base_url}/chat/completions"
        key = _env("OPENAI_API_KEY")
        attempt, swapped = 0, False
        while True:
            body = {"model": self.model, "messages": messages, self._token_param: max_tokens}
            if self.temperature is not None:
                body["temperature"] = self.temperature
            req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
            req.add_header("Content-Type", "application/json")
            if key:
                req.add_header("Authorization", f"Bearer {key}")
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    data = json.loads(r.read().decode("utf-8", "replace"))
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode("utf-8", "replace")[:400]
                if (e.code == 400 and not swapped and
                        ("max_tokens" in detail or "max_completion_tokens" in detail)):
                    # some models want max_completion_tokens instead (and some servers the other way round)
                    self._token_param = ("max_completion_tokens" if self._token_param == "max_tokens"
                                         else "max_tokens")
                    swapped = True
                    continue
                if e.code in (408, 409, 429) or e.code >= 500:
                    if attempt < 2:
                        attempt += 1
                        time.sleep(1.5 * attempt ** 2)
                        continue
                raise RuntimeError(f"HTTP {e.code}: {detail}") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt < 2:
                    attempt += 1
                    time.sleep(1.5 * attempt ** 2)
                    continue
                raise RuntimeError(f"cannot reach {self.base_url}: {getattr(e, 'reason', e)}") from None
        choices = data.get("choices") or [{}]
        choice = choices[0]
        msg = choice.get("message") or {}
        content = msg.get("content")
        if isinstance(content, list):                # some servers return content parts
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        if choice.get("finish_reason") == "content_filter" or msg.get("refusal"):
            content = None
        return (content if content else None), data.get("usage")

    def _anthropic_call(self, system, user, max_tokens):
        kwargs = {"model": self.model, "system": system, "max_tokens": max_tokens,
                  "messages": [{"role": "user", "content": user}]}
        if self.effort:
            kwargs["output_config"] = {"effort": self.effort}
        attempt = 0
        while True:
            try:
                try:
                    resp = self._client.messages.create(**kwargs)
                except TypeError:
                    if "output_config" not in kwargs:
                        raise
                    # an older SDK without output_config: send it in the body instead
                    oc = kwargs.pop("output_config")
                    resp = self._client.messages.create(**kwargs, extra_body={"output_config": oc})
                    kwargs["output_config"] = oc
                break
            except (self._anthropic.APIConnectionError, self._anthropic.RateLimitError,
                    self._anthropic.InternalServerError):
                if attempt < 1:
                    attempt += 1
                    time.sleep(2.0)
                    continue
                raise
        usage = None
        if getattr(resp, "usage", None) is not None:
            usage = {"input_tokens": getattr(resp.usage, "input_tokens", None),
                     "output_tokens": getattr(resp.usage, "output_tokens", None)}
        if resp.stop_reason == "refusal":
            return None, usage
        parts = [block.text for block in resp.content if getattr(block, "type", None) == "text"]
        text = "".join(parts)
        return (text if text else None), usage

    # -- log ---------------------------------------------------------------
    def _log(self, rec: dict) -> None:
        if not self.log_path:
            return
        entry = json.dumps(rec, ensure_ascii=False)
        with Path(self.log_path).open("a", encoding="utf-8") as log:
            print(entry, file=log)


_default: LLM | None = None


def ask_json(system: str, user: str, schema_hint: str = "", **kw) -> dict | None:
    """Module-level shortcut with a default client (no log file). Kits pass their own LLM(log_path=...)."""
    global _default
    if _default is None:
        _default = LLM()
    return _default.ask_json(system, user, schema_hint, **kw)
