# Intervention delivery measurement

Two pipelines exist. The **V13 research record** (below, first) is the one the
current V13 app uses to send real, consented intervention data to Manager. The
**MG-06 Mixpanel** section describes the older pre-V13 screens (feed, quote
cards, APNs nudges) and is kept because those screens still ship.

## V13 chat delivery in Mixpanel

Record the first observed open at launch, before a returning user can reach
chat. StoreKit verification must never hold up the UI. While it runs, defer
only the V13 launch, onboarding and chat measurements in memory (up to 32).
Use the original session, event ID and occurrence time when sending them.
Resolve the store from the verified transaction or sandbox evidence. A
missing result must never count as production or consume the first-open
marker. Flush before an identity change so a later user cannot inherit
earlier measurements. Keep the first 32 events across a same-session
suspension. Extra events retain their current classification. An observed open can
be an upgrade or reinstall and is distinct from an App Store download.

For a new non-comedy reply, keep the successful attempt's UUID with its
bubble until the visibility check below passes. Emit it as `attempt_id` on
the existing `intervention_delivered` event (`source=v13_chat`) exactly once.
It must match both `chat_attempt_started` and `chat_attempt_finished` with
`outcome=reply`, including after retry or a later send. Keep the independent
`chat-` delivery and message IDs equal. Never attach text or research identifiers.
Silence, failed attempts, unseen replies and restored history produce no delivery.
This event does not establish consent, reading or benefit.

## V13 共有ボタンの表示

水がめ（`jar`）、七日の祝福（`seven`）、紹介（`friend`）では、操作できる共有ボタンが前面で画面内に現れたときに `elder_share_button_shown` を記録する。表示前の画像生成、画面外の行、アプリが背面にあるときは数えない。同じ表示中の再描画や共有シートから戻っただけでは件数を増やさない。表示は利用者が読んだ証拠にはならない。

水がめと着座後の固定ボタンは、長老の部屋を表示しているウィンドウ内で、ボタン全体が部屋の安全領域に収まったときに数える。領域の確定前、メニュー・時間選択・料金案内・鐘の表示中、メニューから料金案内または鐘への切替中は数えない。メニュー内の紹介行は引き続きメニュー自身の表示領域で判定する。

既存の押下・共有シート表示・完了と同じ `flow`、`surface` を使い、本文・写真・送信先は収集しない。計測できる版で本番かつテスト履歴のないIDに絞り、同じ期間・面で表示を記録したIDのうち、その後に押したIDの割合を求める。分母のない版や期間は未計測。保存やコピーも含む完了から紹介先への送達やインストールを推測しない。鐘は別集計。

## V13 料金案内を閉じた操作

`PaywallFlowContainer` で「無料のまま」または「×」を押した時に、閉じる直前に一度だけ既存の `onboarding_paywall_dismissed_free` を記録する。追加する項目は表示中の `stage`（`entry`、`compare`、`reminder`、`plans`）、操作 `by`（`free`、`close`）、表示イベントと同じ `flow_id` に限る。強制終了、画面の消失、購入、復元からは記録しない。操作の有無から離れた理由や契約状態は推定しない。

V13の表示と操作は、起動時にストアの判定を待つ既存の経路に含める。初回案内の比較には `flow_id=v13-onboarding` を使い、長老の部屋と他の経路を分ける。対象の版とビルドに絞り、`production` かつ `ran_test_build=false` のみ本番として数える。未判定、受信前、測定機能のない版をゼロ件と扱わない。

## V13 research decision records (anicca#9758, Spec 1 v2)

Code: `aniccaios/V13/DecisionRecorder.swift`. Wire contract: Spec 1 v2
(`docs/superpowers/specs/2026-12-10-micro-intervention-loop.md` §3), pinned on
both sides by `aniccaiosTests/DecisionRecorderTests.swift` and
`models/manager/product/tests/test_ios_decision_records_contract.py` (fixture
`fixtures/ios_v13_decision_records.json`). Change both when the contract moves.

Path: app → relay `POST /api/manager/decision-records` (guest token) → product
`POST /manager/decision-records`, which replaces the owner with an HMAC
pseudonym and appends to the journal. `export_journal_cases` turns the journal
into real cases (decision + delivery + outcome in the window).

| Surface | Decision point | Events sent |
| --- | --- | --- |
| `chat` (home tab) | A new non-comedy reply intersects the foreground chat viewport below the header | `shown`, then `responded` when the person writes next |
| typed chat (signed pass) | Manager returns a matching pass receipt with an empty reply | A `no_send` decision with no delivery ID, display, response or rating |
| `push` (daily words at the times the person chose, `ReminderPlanner`) | notification delivered | `notification_delivered`; `notification_opened` / `dismissed` from the tap handler; `app_opened` when the app opens within 30 min |
| goal checklist | No decision | The recorder allows `completed_step`, but the checklist does not send it. |

A network reply ends the request, independently of exposure. Count delivery
only once per new bubble when at least 20 vertical points (or the full height
of a shorter bubble) are inside the visible chat, excluding the header.
Hold while another tab, an inactive scene or a chat sheet covers it.
Restored history and intentional silence never generate a shown event.
Include the feedback and clinging survey sheets in the visibility gate.
If the StoreKit environment check is pending, retain the exposure time only
in memory along with its message ID, permission and prior turn count. Discard
on failed verification. Recheck permission at exposure and before recording. Only the newest reply
can invite a rating or receive the next response. The client-generated case
does not establish which server model or policy selected the reply.

Rules:

- **Consent.** Sent only when the optional research-data switch is on (consent
  screen and menu, default off, per-account storage, version
  `research-v1-2026-12-11`). The app works fully with it off (App Review 5.1.2(i);
  Apple, "User Privacy and Data Use"). Turning it off sends `consent_revoked`
  for every known case. Once a withdrawal is queued, keep research off for
  that local account across retries, matching receipts and restart. The service
  has no verified renewal protocol. Another account is independent. Turning
  off before any known case does not create a server withdrawal. Reset the
  screen selection on identity changes. If another device withdrew, the first
  authenticated 422 with detail `research_consent_withdrawn` stops this local
  account. An ordinary invalid payload does not revoke participation.
- **No personal data.** Only event type, times, random case IDs, a SHA-256 of
  the choice IDs of onboarding answers, and the app version. Never message
  text, goal text or names. The server's PII firewall rejects such keys too.
- **Order and replay.** The decision is queued before its first event. The
  queue survives relaunch (max 500); only a matching receipt removes a withdrawal. For other records, a matching 200 or a 422 removes the entry. Anything else
  is retried later. `record_id` is a hash of the case, event and time, so the
  tap path and the next-launch sweep can both report one reminder without
  duplicates.
- **Not yet usable for off-policy evaluation.** Local reminders and visible
  chat replies record an intervention. A signed typed pass records `no_send`.
  Each record lists only the selected action with `assigned_probability: 1.0`
  and `policy_mode: deterministic`. This does not capture the probability
  that Manager would choose a reply or silence. Comparing the groups cannot
  establish a causal effect. Evaluating another policy requires logged
  selection probabilities and support for the actions it might choose.
- **Known gaps.** A reminder swiped away without opening is seen only if it is
  still in Notification Center at the next launch. `poyo_tap` has no V13
  decision point yet. Server-sent push needs a sender that writes the decision.

Replaced: the V13 app used to post `delivered` and `goal_done` to
`/manager/outcomes`. The server accepts neither name and those IDs were never
decided, so every such outcome was rejected and no real V13 outcome was stored.

## MG-06 Mixpanel delivery events (pre-V13 screens)

The existing Mixpanel pipeline emits `intervention_delivered` when the onboarding
words finish revealing, a home card is displayed, or iOS reports a delivered
notification. Notification Center deliveries still present when the app becomes
active are also reconciled. Receipt/open/reconciliation and preview-to-home
carryover reuse the existing delivery ID and emit once per assignment, including
across relaunches. Ordinary repeat views remain `affirmation_viewed` events.

| Event | Measurement fields |
| --- | --- |
| `nudge_decision_made` | `delivery_id`, `message_id`, `candidate_ids`, `assigned_probability`, existing policy/reason fields |
| `intervention_delivered` | `delivery_id`, `message_id`, `candidate_ids`, `assigned_probability`, `source`, `delivered_at` (Unix milliseconds), `assignment_metadata_available` |
| `notification_received`, `notification_opened` | Existing fields plus `delivery_id` |

Candidate IDs are captured from the final eligible ranked pool at selection time,
not recomputed at delivery and not truncated to the 12-card home deck. Existing
selection probabilities and selection behavior are preserved. Candidate IDs and
probabilities survive storage in `ManagerBenchCase.stimulus`; old records remain
decodable. No message text or personal answers are added to delivery events.

## Notification sender boundary — outstanding

This checkout contains no APNs sender or `notification_sent` emitter. Consequently
this change cannot update that event. The sender must emit `notification_sent`
with its occurrence's `delivery_id`, and put the same ID in the APNs payload.
The payload must also contain the chosen `quoteId` and the actual assignment's
`candidate_ids` and `assigned_probability`, either at the top level or inside
`decision_point.stimulus`. The latter uses the existing ManagerBench case schema.

The app never substitutes a uniform probability for missing sender metadata.
Legacy/incomplete payloads emit an empty candidate list, omit an unknown or invalid
probability, and set `assignment_metadata_available` to false. These events must
be excluded from propensity-weighted analysis. A sender deployment is required
before MG-06 can be considered complete end to end.

Silent background deliveries removed before the app can observe them are not
observable through these app callbacks. Delivery receipt coverage therefore must
not be interpreted as the total number of sends. No receipt is labelled as a send.

## LIVE27 channel links

The chat menu offers standard HTTPS links to Anicca on Twitch and YouTube in all six locales, independent of app sign-in, Pro and research consent. The menu does not assert either channel is live. Opening a channel is not evidence of viewing, an intervention, or benefit. Pass no account, chat or research identifiers.

## Verification

XCTest coverage in `PersonalizationPhase1Tests` checks greedy/exploratory candidate
sets, cooldown exclusion and preview carryover. `ManagerBenchCaseTests` checks
wire keys, persistence, legacy decode, analytics fields and missing/invalid
probabilities. Run these with the app's macOS/Xcode test target; Linux has neither
Swift nor Xcode installed in the assigned environment.

## Signed typed decisions

For typed chat, a simulated pass requires an explicit empty reply string.
Reject a missing, non-string or nonempty reply on pass as a decoding failure
before returning a silence event or a research receipt.

Accept an optional Manager receipt only on a simulated typed choice with
matching action and backend. Preserve the existing user response if proof
is absent or malformed. Never send proof to analytics or chat history.
Require the same research permission at request and observation, a verified
production environment and AI consent before returning proof through the
decision queue. Signed replies retain the real visibility timestamp for
shown. Signed pass records carry no delivery ID, display or rating. Both
use signed server time for the decision and remain subject to withdrawal.
A client cannot verify the MAC. Only the server can count verified arms.

Reject inverted clock samples before queueing a signed record. Never backdate
a decision or invent an exposure to compensate for a slow device clock.
The request result remains available to the user. A dropped research sample
is missing evidence and must not shift attribution to an older decision.

Freeze the user-turn count at each request start, including the submitted
non-comedy turn. A later send must not enter an earlier reply or pass.
If production verification is still pending, retain the first response
time only for the visible latest reply in memory. Once verified, enqueue
the decision and shown before responded using the original event times.
Discard pending attribution on failed verification, stale chat ownership
or changed research permission. Never attach a response to a pass,
an unseen reply, or a different bubble. Do not reopen an old rating prompt.

Use the same 1,800-second rating deadline as the product exporter. For
a signed reply, start the window at issued_ms, not bubble display. Keep
the lower bound at actual display and accept the exact endpoint. Never
offer an expired prompt. Unverified local decisions still start at display.
A pass has no exposure or rating. Recheck the deadline on submission.

The shared voice sheet covers the chat until dismissed. Preserve the
parent's voice binding across tab changes. Leaving chat closes the
visibility window, clears keyboard focus and records chat closure.
Opening or closing voice must never record a hidden reply as shown.

ChatView reads the current SwiftUI scene phase from its environment.
Only an active scene can record a shown event. The inline comedy check-in
does not present a sheet, so it does not gate exposure.
