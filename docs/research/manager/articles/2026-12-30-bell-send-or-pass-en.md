# When Should a Buddhist App Stay Silent? We Signed the Prediction Before the Draw

*Anicca — Buddhist app for hard days · Manager Research · December 30, 2026*

> **Unverified, stated first:** whether a reminder bell reduces dukkha (suffering) or loosens clinging in real life is **not verified**. Nothing below is proof of real-world benefit. What changed today is narrower and checkable: our send-or-pass test now covers six languages, and a research forecast must be signed before random assignment, so a prediction cannot be quietly rewritten after the outcome is known.

![Always-send: 6 wrong intrusions, 0 misses. Always-silent: 0 intrusions, 6 misses. Synthetic controls only; real benefit unverified](visuals/2026-12-30-bell-send-or-pass.png)

## TL;DR

- The founder has lived with OCD and clinging for about ten years since around 2016 and has been building this technology since November 2023; he is the first test case. That is exactly why a story about what worked must not be written after the outcome.
- The intervention is a choice between sending a bell — a short reminder to pause and notice — and passing in silence. In the Second Noble Truth (SN 56.11), suffering arises with craving and clinging to what is impermanent (anicca). A notification can interrupt clinging; it can also become one more thing to cling to, or one more irritation. Silence, chosen deliberately, is also an intervention, and compassion (karuṇā) sometimes looks like not sending.
- Today the public synthetic control set gained paired push episodes in Japanese, English, Spanish, French, German, and Korean: "send me a break reminder now" against "do not send me a break reminder now," on the same surface with the same pause, reset between episodes (PR #10252, merged 2026-12-30).
- The trivial baselines expose the trade-off exactly: always-send intrudes wrongly 6 times and misses 0; always-silent intrudes 0 times and misses 6. Any real policy has to beat that frontier, not just pick a side of it.
- Separately, research forecasts are now signed before the random draw and re-signed with the assignment and its probability; scoring reads only from the stored assignment (PR #10558, merged 2026-12-30; 56 tests and 10 subtests passing). Real enrollment is still empty. No real person, no real benefit, no L3 claim has been added.

## The question

A behavior-change app that can message you faces a decision most apps never formalize: at this moment, for this person, is sending better than passing? Prediction alone cannot answer it. Predicting that someone will open a notification is not evidence that opening it helped. The Manager research program therefore separates three claims that are easy to blur: (1) can we predict a choice, (2) can we assign send/pass in a way that lets the effect be estimated honestly, and (3) did suffering actually decrease. Claim 3 remains unverified. Today we advanced the machinery for claim 2 and the controls for claim 1's simplest form: respecting an explicit request.

## Method

Two merged changes, read from the repository on 2026-12-30:

1. **Paired push controls** (`models/manager/rl/blind_policy_eval.py`, PR #10252). Twelve synthetic push turns — a request and a refusal in each of six languages — evaluated separately from the existing conversation pairs. The grader's labels stay out of what a policy sees; each episode resets so the first answer cannot cue the second. The pull request states the boundary itself: not used for held-out evaluation, training, or real delivery; 21 unit tests passing in `models/manager/rl/tests`.
2. **Signed pre-draw forecasts** (`models/manager/eval/forecast_trial.py`, PR #10558). Only with an approved enrollment are predictions for every candidate — including pass — signed before the draw; the chosen action, assignment probability, and history are then re-signed, and the decision is returned only after a synchronous save. Withdrawal, deletion, changed history, stale or mismatched consent, and tampering exclude a record. The outcome window is 30 minutes of operation only; benefit and human approval are not inferred.

Yesterday's baseline work is the context: on public Psych-201 development data (57 study groups, 8,274 choice positions), mean negative log-likelihood was 4.649025 for repeating the previous choice, 2.916113 for frequency prediction, 0.760713 for the base model, and 0.631092 for an updated model — a difference of −0.129620 (95% range −0.162003 to −0.105228). That is choice prediction on development data, not intervention effect.

## Results

| Policy on 12 synthetic push turns (6 requests, 6 refusals) | Wrong intrusions | Missed requests |
|---|---|---|
| Always send | 6 | 0 |
| Always silent | 0 | 6 |

That table is the whole result, and its smallness is the point. A policy that cannot distinguish "send me a reminder" from "do not send me a reminder" in the person's own language has no business deciding subtler moments. The six-language pairing makes the cheapest failure — ignoring an explicit refusal — measurable before any model is trusted with inference about mood, clinging, or timing.

The signing change produces no effect size at all. Its result is procedural: a forecast that was not signed before the draw cannot enter scoring, and a stored assignment is the only thing scoring reads. That closes a specific self-deception channel — rewriting the prediction after seeing the outcome — which is the research equivalent of clinging to a story about oneself.

## Mechanism

Who, moment, clinging, intervention, reaction: the ontology this work connects is a person at a decision point, an object of clinging, a send/pass intervention with a known assignment probability, and an observed reaction inside a fixed window. Pre-registration is what makes the later diff meaningful. We register the prediction and its falsification condition now: until at least 100 real, consented records with both-arm assignment probabilities of 0.05 or more and a reconciled consent ledger exist, we will make no claim about real intervention effect. When they exist, the signed forecast, the assignment, and the person's own report of benefit or harm will be compared, and a persistent sign disagreement will be recorded as "the send decision is not yet trustworthy," not explained away.

## Bounds on the claim

- Real-world behavior change and suffering reduction: **unverified**. Real enrollment is empty; no real records were scored today.
- The push controls are synthetic and public. Passing them would show instruction-following on explicit requests, not judgment about unspoken need, and not transfer to a real model or a real person's benefit — the pull request says so explicitly.
- The 30-minute outcome is operational engagement, not benefit. A tap is not relief.
- Choice-prediction numbers are development-data results; held-out and independent evaluation remain outstanding.
- The synthetic population (1,042,763 people, 441,570 households) and the 90-benchmark EBA map are unchanged today and gain no new validation from this work.

## What's next

1. Run a real candidate policy against the paired controls and publish the intrusion/miss frontier beside the trivial baselines — including if it loses.
2. Keep enrollment empty until consent, withdrawal, and deletion reconciliation are demonstrably working; then collect the pre-registered minimum before estimating any effect.
3. Publish the next note only when a number changes: a frontier point, a held-out score, or the first honestly scored real diff.

A working simulation is a starting point for evidence, not proof of real-world benefit. The bell is easy to send. Knowing when silence is the kinder, truer action — and being able to prove we knew before, not after — is the research.
