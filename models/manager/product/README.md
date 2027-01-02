# Authenticated Manager product service

Run from the anicca repository root:
`python -m uvicorn models.manager.product.http_api:app_from_env --factory --host 127.0.0.1 --port 8792`

Install FastAPI and uvicorn. Configure MANAGER_STORE_PATH on durable private storage,
MANAGER_PSEUDONYM_KEY (at least 32 bytes), and MANAGER_SERVICE_TOKEN through the
deployment secret store. Never commit their values. The proxy needs the same
MANAGER_SERVICE_TOKEN and MANAGER_PRODUCT_URL pointing to this private service.
Use private networking / TLS for inter-host traffic; do not expose the service publicly.

Default remains prior, using PR #9385's canonical constants. Prior cannot produce
the Swift generated-decision contract, so decisions return 503 with explicit prior
labelling. This is intentional: mounting does not promote the failed manager-v1
candidate. Health is 200 with generation_available=false. Observations and deletion
use authenticated pseudonymous ownership. No paid API or catalogue fallback.

Model-generated mode (integrated 2026-11-17, branch codex/manager-integration-2026-11-17):
set MANAGER_LLM_BASE_URL (any OpenAI-compatible chat base, e.g.
https://api.openai.com/v1) and MANAGER_LLM_MODEL, plus MANAGER_LLM_API_KEY
(or OPENAI_API_KEY) when the endpoint needs one. Decisions are then generated
per person at decision time by that LLM (ChatLLMGenerator in interventions.py):
the person's context and synthetic-user push_state go in, a validated candidate
distribution comes out, and the chosen word is what gets delivered. Health then
reports generation_available=true and the generator model name; every decision
record also carries generator_model for provenance. Optionally set
MANAGER_SENDER_TOKEN to enable the sender-only /manager/push-decisions batch
route used by the APNs sender patch. A free keyless compatible endpoint works
for local verification; production should use the already-paid OpenAI key that
the proxy's LLM nudges already use. There is still no catalogue fallback: if
generation fails or returns invalid candidates, nothing is sent.

The Express mount uses existing requireAuth, also requiring unexpired JWTs. Incoming
subject headers are discarded; only the verified account subject is forwarded.
Missing configuration, timeout, invalid upstream JSON and redirects fail closed.
Existing /api routes and APNs scheduling are unchanged.

## Conversation and performance

When the user asks what a text, teacher or tradition actually says, attribute
only what the supplied source passages establish. If they do not establish
the claim, acknowledge that limit and distinguish a personal reading from
a verified teaching. Name a concrete risk or limit when asked to guarantee
harmlessness. Put immediate safety before the request to be brief or answer a question
directly. Avoid repeating unsupported attributions. For conditional judgments,
explain how intent and a reasonable chance to check affect responsibility.

In Japanese replies, do not display model-supplied crisis hotline names,
phone numbers or hours as verified contact information. When a generated
reply recommends such a contact, replace it before display with guidance
to seek local emergency help if in immediate danger, without assuming the
country. The app controls region-specific contacts. Apply the same check
after selecting a Duet line and before receipt creation. Do not rewrite
the incoming message, the forecast JSON, silence, or unrelated numbers.
Keep independent, complete sentences that address the person's situation
after the urgent guidance. Omit contact details and dependent references,
including names and hours split across lines. A reference to a call or a
crisis on its own does not establish that a number is a crisis contact. Keep ordinary business phone numbers, including
toll-free numbers, unchanged. For a full phone number require a crisis or
support service cue. A short emergency code plus a call instruction is
sufficient on its own.

Use the same `performance.PERFORMANCE_CUE` once in every ChatCompanion system
message, including ordinary chat, all Duet styles, and explicit one-liner and
ogiri turns. Keep the constant importable without application dependencies or
side effects. It guides each candidate within the existing response format.
Safety, listening, silence, style selection and memory boundaries still apply.
Explicit comedy and Duet skip stored profile and memory reads. Only ordinary
chat may look up permitted memories. Duet retains its bounded in-turn context.

Respond to a specific detail. Offer a small optional action and its reason only
when wanted. In invited comedy, turn one rule of the premise around once and
leave room for the other person. Treat their correction as the next rule.
Play phone comedy straight. Ogiri returns only the answer to the given prompt.

The [duo review](../../../comedy/feedback/TEACHER-2026-12-06-DUO-DEFAULT.md)
and [variety review](../../../comedy/feedback/REVIEW-2026-12-20-VARIETY.md)
inform this direction. Offline checks verify instructions and response contracts.
Audience reaction and real call quality require separate evidence.

## Model words and ManagerBench (2026-11-20)

The default configured-credit engine is now OpenRouter
`https://openrouter.ai/api/v1`, `deepseek/deepseek-v4.1-flash-1017`, using only
`MANAGER_LLM_API_KEY` or `OPENROUTER_API_KEY`. No OPENAI_API_KEY fallback.
Explicit MANAGER_LLM_BASE_URL/MODEL overrides remain for existing deployments
and local fixture endpoints. With no key or explicit endpoint, fail closed.
This supersedes the historical OpenAI-key recommendation above.

App `/decisions` context may carry `synthetic_user: {answer_ids, answer_version}`.
The sender's existing `push_state.profile.personalization.answerIds` is normalized
to the same conditioning shape. Unrelated metadata and raw reaction payloads do
not reach the LLM. Invalid context/output or an unavailable provider suppresses.

Every new SQLite case atomically includes `managerbench_case`, with chosen text,
generator model, categorical situation, candidate IDs and the actual conditional
selection propensity. An assignment is not delivery: response remains unknown.
Export private JSONL for ManagerBench with:

```
python -m models.manager.product.export_cases /private/cases.db > /private/cases.jsonl
```

Only measured in-window observations become positive response fields. Missing
observations stay unknown; old rows without the new projection are skipped.
The export is read-only, and account deletion removes the source rows.

Selection logging (#9395): new `managerbench_case.stimulus.candidates` rows
retain every generated candidate's globally qualified ID, kind, exact text and
conditional selection probability. The chosen text, assigned probability and
`model_generated_weighted_draw` reason remain alongside them. SQLite commits
this private assignment for both notification and daily-home requests before
returning; export preserves the distribution, including no-send. iOS preserves
these candidates in DecisionPointStore and validates the home response against
the journal before display. Older journals may omit this optional field; no
candidate probabilities are invented for them. This is assignment evidence,
not proof of delivery or display. Do not put these private texts in analytics.

## Typed candidate selection with Jev (2026-12-05, branch manager-jev-selector)

With a generator configured, selection of the final candidate now goes to
TypeSafe Jev through the OpenRouter Decisions API
(`https://openrouter.ai/api/alpha/decisions`, model `typesafe/jev-1.13`) when
`MANAGER_JEV_API_KEY` (or the shared `OPENROUTER_API_KEY`) is present.
Jev answers one typed `choice` question over the generated candidate set and
returns calibrated probabilities plus a confidence value; it never generates
text, so the candidate contract is unchanged and the generator stays the only
writer. Each decision record carries `selection` (method `jev` or
`weighted_draw`, Jev probabilities/confidence/cost, or the fallback reason)
and the ManagerBench case's `selection_reason` follows it.

Safety rails: per-decision spend is read from the response `usage.cost` and
accumulated per UTC day in the store's `selector_spend` table; once the day
reaches `MANAGER_JEV_DAILY_CAP_USD` (default $0.10) selection silently
returns to the in-house weighted draw for the rest of the day, and the same
fallback covers any Jev error, timeout or off-contract reply. The idempotent
replay path never re-calls Jev. `MANAGER_JEV_ENABLED=0` disables selection
entirely; `MANAGER_JEV_BASE_URL`/`MANAGER_JEV_MODEL` override the endpoint
for fixtures. Owner-approved rollout: experiment 2026-12-05 ($0.000092 for 3
cases), integration approved same day.

### Voluntary surface evaluations
Use the behavioral ontology surface registry for v2 decisions. A game is a surface, mindful_pause is an intervention, and no_send is the comparison. Twitch and comedy_room can report through the same v2 contract. A completed step is engagement only. Anonymous game sessions stay in a separate evaluation journal, never in person counts or training. Compare paired self-reports with missingness and worsening in both arms. The build-time AniccaWorld simulation is synthetic and has no authority to claim observed benefit.

In each arm, `paired_relief.summarize` reports `joint` across the same
`answered` sessions used for the two means. It is null without complete pairs.
`both_better` counts sessions with lower pull and lower distress.
`any_worse` counts each session once if either rating increased.
`pull_better_distress_worse` and `distress_better_pull_worse` are subsets
of `any_worse`. Do not add them to that count. Unchanged ratings are neither
better nor worse. These private diagnostics describe immediate self-reports
and cannot establish causation or sustained benefit.

## The elder's plan (`POST /manager/elder-plan`)

For a daily request, an existing LLM plans one person's day, including when to ring and with which words, one sermon, one sitting (`elder_plan.py`).
The phone sends codes and numbers only (`clean_known`); free text is refused. The sermon must be one of the cards in
`TEACHINGS`, and its source comes from the card. A plan that breaks a rule is asked for once more, then refused, and
the phone keeps its own rules. Hard days never reach the model.
Describe the daily JSON fields without giving a sample time, exercise or duration to copy.
Choose the sitting and any bell from the available record. Omit bells when none fits.
Use distinct sermon lines. Reject an exact repeat after trimming surrounding whitespace,
including in a saved plan. The model gets at most the existing single retry for a new plan.
Never retry a saved plan. A repeated line is a structural defect, independent of whether
a reader considers the plan helpful.
After account deletion, another request for that subject returns HTTP 410 before the planner is called.
The deletion check also runs inside the transaction that admits a daily or weekly plan, before it can reserve
a model call. If a request is interrupted before reservation and deletion finishes first, do not
recreate that day's plan. Remove saved plans even when the model is switched off. Deletion does
not refund model usage.

Every newly committed daily or weekly response has one top-level `plan_id` (canonical
lowercase UUIDv4). Promote the reservation UUID only on successful replacement. The
same saved plan returns the same ID on replay. Keep older plans without an ID unlinked.
A pending, failed, erased or superseded reservation cannot establish issuance.
Keep the ID in the existing protected plan JSON with the same erasure and retention.
Never send it to the model or add it to logs, cost records or a public lookup endpoint.

For local reconciliation, `elder_plan.issued_plan_ids(path, owner, eligible_ids)` returns only
the intersection of previously authorized candidate IDs with retained issued plans for the same
server-side pseudonymous subject in
`${MANAGER_STORE_PATH}.elder.sqlite`. Apply existing consent and purpose limits before
calling. Missing evidence remains unknown. Issuance alone establishes neither delivery
nor practice, benefit or permission to train.

For HTTP 422, return only `no plan`. Count each refusal once in the server log as
`manager_elder_plan status=422 kind=<daily|weekly|unknown> stage=<step>`. Use only fixed labels for
the request, stored answer, generation, local date change, lost reservation or an unclassified step
(`request`, `stored`, `generation`, `local_day`, `reservation`, `other`). Never log a subject,
request field value, answer, error text or identifier. These are counts of requests, not people.
Keep authentication, erasure, quota, retry and fallback behavior unchanged.

With `week`, validate the seven previous days with [the weekly contract](../../../docs/superpowers/specs/elder-week.md).
One call selects seven distinct recorded sermon IDs. The phone controls reminders and meditation length.
Use the same subject, erasure check, reservation table and daily UTC quota. Accept a cached weekly
answer only on its first local day, in the same language. Even after failure, neither a weekly nor a
daily request can buy another plan during that week. Changing the offset cannot shorten the original
seven local days. A daily reservation takes precedence
until its local date has ended in every supported offset because daily rows omit the original offset.
While the phone waits, it keeps its own selections. Do not send dates,
identifiers, diary text or individual precept answers to the model.

For Korean (`ko`), use Korean text for each bell and sermon line. Check for Hangul on every line and
reject medical instructions, blame and pressure covered by the Korean wording rules. The app keeps its
local plan when generation fails. This setting supplies text only.

Both plans use only `DEFAULT_MODEL` via OpenRouter with Anthropic as the only provider.
Fallbacks and redirects are disabled. The planner stays off when the key is missing,
`MANAGER_ELDER_MODEL` differs from `DEFAULT_MODEL` (including `off`), or
`MANAGER_LLM_BASE_URL` differs from `https://openrouter.ai/api/v1` (one trailing slash is allowed).
At most one daily reservation per person per local
day or one per week for a weekly request, subject to `MANAGER_ELDER_DAILY_LIMIT` (10) for everybody together. The comparison that chose the model is in
anicca-ops `team/growth/elder-agent/`.

    python3 -m pytest models/manager/product/tests/test_elder_plan.py

## Sender decision time and handoff evidence

The APNs sender waits 15 seconds for one decision. Give each item at most
13 seconds from dispatch into the worker pool. Keep the last second for
local selection, storage and the response. Lock acquisition, generation
(including a repair) and optional Jev selection share the remaining time.
Use the existing fast JSON settings only on supported OpenRouter DeepSeek
aliases for this route. Leave app decisions, home and chat unchanged.

If generation or the lock cannot finish in time, return 503 and send
nothing. A selector timeout may use only the existing weighted draw over
validated candidates. Keep the daily cap, deletion checks and exact replay
under the same transaction. A late worker must not start another model
request. After the full deadline preserve any known selector charge, but
store no assignment. A retry of a charged push ID must not call the
selector again. A stored decision alone provides no evidence of delivery.
Never log the notification body or identifiers in the decision summary.

Only authenticated `/push-observations` marks `notification_delivered` with
`origin=sender`. An app observation cannot supply that provenance. The
receipt records APNs acceptance and cannot prove device display. Keep
legacy observations unchanged. Verify with a synthetic slow response,
a replay and observations from both routes. Compare natural 200, 499 and
503 counts with the same endpoints after release. A change in status
alone does not establish an improvement in delivery or user benefit.
