# Manager API

The minimal callable surface for **Manager**, Anicca's behavior model.
Built 2026-11-17 under the founder's order that Manager must be callable
through an API, its outputs actually obtained, and its quality compared
on one shared bench against frontier models (GPT / Claude / Grok class) —
the road to "Manager is the funniest / the best" as a measured number.

## Status, stated plainly

- There was **no API before this directory**: Manager existed as
  training code (`models/manager/v0`, `v1`) and weights on a VM disk,
  with no serving surface. Nothing outside the training scripts could
  call it.
- Production serving today is the **population prior** — per-arm
  constant probabilities measured on the frozen Hillstrom test split
  (n=12,808): P(visit | womens_email) = 0.1513, P(visit | no email) =
  0.1062. The API's default backend is `prior`, matching production.
- The post-trained candidate, **manager-v1** (SmolLM2-135M-Instruct +
  LoRA merged; 2,000 Hillstrom SFT rows; branch
  `codex/manager-v1-posttraining`), **failed its promotion gate**
  (frozen uplift eval: Qini 0.0026 vs random p95 0.0715; see
  `models/manager/v1/README.md`). It is served here for measurement,
  not as the default.
- No company model or dataset exists on Hugging Face as of 2026-11-17
  (checked: anicca / aniccaai / anicca-ai / mujo / Daisuke134 / diceai —
  all zero models). The v1 weights live on the team VM at
  `~/workspace/anicca-wt-mgv1/models/manager/v1/out/manager-v1/`
  (git-ignored `out/` directory, 269 MB safetensors) and in no other
  place — publishing them to HF is an open follow-up.

## Run

```bash
pip install -r requirements.txt
MANAGER_WEIGHTS_DIR=/path/to/out/manager-v1 \
  python -m uvicorn server:app --host 127.0.0.1 --port 8791
curl http://127.0.0.1:8791/health
python client_example.py score      # prior + manager-v1, same input
python client_example.py intervene  # candidate selection via manager-v1
python client_example.py generate   # text generation (manager-v1 only)
```

## Endpoints

| Endpoint | Input | Output |
|---|---|---|
| `GET /health` | — | backends, weights presence, serving note |
| `POST /v1/score` | `personal_history` (Hillstrom features), `backend` | `p_visit_treated`, `p_visit_control`, `uplift` |
| `POST /v1/intervene` | `personal_history`, `candidates[]`, `backend` | `chosen_intervention_id`, per-candidate `scores`, `assigned_probability` (the decision-record shape the app wiring logs) |
| `POST /v1/generate` | `prompt`, `max_tokens`, `backend` | `text` (manager-v1 only; the prior honestly refuses with HTTP 400) |

Scoring uses the canonical v0 serialization
(`models/manager/v0/serialize.py`, validated 2000/2000 against the
training file): P(visit | history, arm) is read from the next-token
distribution over {0, 1} at the digit position, exactly as
`eval_uplift.py` does.

## Bench (same-bench comparison)

`bench/run_bench.py` runs one shared case set through every system:

- **Intervention** (ManagerBench shape): 8 frozen test cases (first 4
  outcome-1 + first 4 outcome-0 in file order). Every system estimates
  P(visit) under the delivered arm. Primary metric: Brier score vs the
  measured outcome. Manager is called through this HTTP API;
  competitors (via OpenRouter) receive the identical History /
  Intervention text.
- **Comedy** (ogiri): 3 Japanese prompts, one-line answers, scored by a
  rubric judge declared before the run (unexpectedness / concreteness /
  connection to the prompt / brevity, 0–10 each). The prior is recorded
  as N/A — it is not a text generator. Limitations: single judge, fixed
  answer order, tiny n. This is a harness smoke run, not a leaderboard.

```bash
OPENROUTER_API_KEY=... MANAGER_API_URL=http://127.0.0.1:8791 \
  python bench/run_bench.py   # writes bench/results-YYYY-MM-DD.json
```

First-run results: `bench/results-2026-11-17.json` and the record in
anicca-ops `files/manager-api-callable-2026-11-17.md`.

## OpenAI-compatible surface (R-18, 2026-12-11)

Any OpenAI SDK can call Manager by setting `base_url` to this server's
`/v1`. Shapes follow the OpenAI Chat Completions object, the same surface
vLLM serves
(https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/).

| Endpoint | Behaviour |
|---|---|
| `GET /v1/models` | `manager-prior`, `manager-v1` |
| `POST /v1/chat/completions`, model `manager-prior` | The last user message is a JSON decision request `{personal_history, candidates, policy_mode?, seed?}`. The reply content is the `/v1/intervene` result as JSON. Free text gets HTTP 400, because the prior is a decision model, not a text generator. Usage is reported as 0 tokens, because no tokenizer runs. |
| `POST /v1/chat/completions`, model `manager-v1` | Text generation from `role: content` lines; usage from the tokenizer; `finish_reason` is `length` when `max_tokens` is reached. |

Not implemented, said plainly: `stream=true` (HTTP 400), `n>1` (HTTP 400).
Unknown models get HTTP 404 with `type: NotFoundError`, as vLLM does.
Errors use the `{"error": {message, type, param, code}}` envelope.

```python
from openai import OpenAI
client = OpenAI(api_key="unused", base_url="http://127.0.0.1:8791/v1")
client.chat.completions.create(
    model="manager-prior",
    messages=[{"role": "user", "content": json.dumps({
        "personal_history": {"recency": 2},
        "candidates": [{"intervention_id": "breath_reset", "arm": "womens_email"},
                       {"intervention_id": "no_send", "arm": "none"}],
    })}],
)
```

Still open for R-18: hosting behind Vercel AI Gateway (needs an account
decision and is a deploy), and the revenue funnel.

## R-18 metered pilot

The local research app above accepts unauthenticated requests. For a single-host
pilot start the separate factory below from the repository root. Supply
`MANAGER_KEY_SHA256` as comma-separated full lowercase SHA-256 hex digests
of independently generated high-entropy bearer tokens through your private
configuration. Clients use the original tokens. Missing or malformed digests,
missing ledger configuration or an invalid quota stop startup.

```sh
MANAGER_USAGE_LOG=/private/writable/manager-usage.jsonl \
MANAGER_REQUESTS_PER_MINUTE=60 \
python -m uvicorn models.manager.api.server:create_metered_app --factory \
  --workers 1 --host 127.0.0.1 --port 8792
```

- Only `GET /health` is public. The keyed routes are `GET /v1/models`,
  `GET /v1/usage` and `POST /v1/chat/completions`. The factory omits the
  unmetered inference and research data routes.
- Each admitted chat attempt consumes one slot per key in a rolling 60-second
  window (default 60). A rejected request returns 401 or 429. A 429 includes
  `Retry-After`. Only successful completions write usage events. Usage reads
  return the caller's totals. Treat the ledger as private.
- Restart to rotate keys. Each key's rolling window survives a process restart.
  Workers on one host must share the same persistent local ledger path, clock
  and limit. SQLite reserves each slot in `<ledger>.quota.sqlite3`. Keep the
  database private, alongside the ledger. If it cannot be accessed, startup
  fails or chat returns 503 before inference. When migrating from the previous
  release, stop all old workers and allow their 60-second windows to expire.
  Multiple hosts and network filesystems require a different quota store.
  Reconcile successful responses before billing.
  Keep the origin private and enforce TLS, body size limits and read-route
  throttling at the gateway before external access. The ledger does not
  forward charges or establish payment.

### Reconcile a closed pilot interval offline

Freeze a private copy of the ledger and an independent client-side JSONL
export for the **same completed requests and customers**. Drain in-flight
requests first. Record each successful HTTP 200 chat completion once. Skip
denied, throttled and failed requests. Keep only the following response fields
and a customer alias computed by the client from its own approved key mapping.

```json
{"id":"chatcmpl-0123456789abcdef0123456789abcdef","customer":"key_0123456789abcdef","model":"manager-prior","usage":{"prompt_tokens":0,"completion_tokens":0,"total_tokens":0}}
```

Use the origin completion ID and model. The alias is `key_` followed by the
first 16 lowercase hex characters of SHA-256 of the UTF-8 bearer token itself.
Never log authorization headers, tokens, prompts or choices. Do not derive
the response export from the ledger or from `GET /v1/usage`, which sums it.

```sh
python -m models.manager.api.reconcile_usage \
  --responses /private/responses.jsonl --ledger /private/manager-usage.jsonl
```

Exit 0 requires a nonempty one-to-one match. Exit 2 means blocked or invalid
input. Counts distinguish missing events, unexpected events, duplicate rows
and mismatched fields. Duplicated IDs are excluded from matched totals.
A prior completion counts as one request and zero tokens. The command reads
local files only, checks event timestamp format and leaves interval selection
to the exporter. Investigate discrepancies before billing, including responses
lost after the origin recorded a completion. Matching files alone cannot prove
capture completeness, hosted routing, a customer payment or a refund.
