# CFM / AI Comedian — Evaluation-driven research charter
2026-12-06 | Design and implementation backlog; no new model training or audience result claimed.

## Mission
Develop a genuinely funny AI Comedian, not merely a fixed script generator. Comedy Foundation Model (CFM) is a capability track within the common Manager human-behavior foundation model, not an independent production foundation model by default. ComedyBench should become a domain of ManagerBench. The default live cast is Dais + AI; third-person appearances are optional. Preserve established stage safety and cue rules.

## Architecture
- Skill Tree: versioned, portable recipes with prerequisites, applicability, procedure, failure modes, counterexamples, evidence and tests.
- ComedyBench: fixed regressions, unseen scenarios, independent human evaluation, live quantitative and qualitative outcomes.
- Manager: predict audience/partner reactions conditional on context and candidate actions; simulate trajectories, calibrated uncertainty and alternative actions. Do not equate simulated laughter with actual human laughter.
- AI Comedian: deployable agent using model + skill + memory + turn-taking/voice; short responses, co-performer punchline ownership, peak ending.
- Stage and YouTube: authorized real-world evaluation and publication; collect only consented, appropriately licensed data and aggregate/anonymize audience feedback. LINE and teacher comments are qualitative evidence, not invented numeric scores.

## Skill tree priority
Character and premise; incongruity and specificity; causal escalation; structural surprise (AI changes the situation while the human keeps a consistent role); callback; ad-lib recovery; co-performance; timing, audience comprehension and ending. Stable character, unpredictable action. Build progressively larger consequences instead of unrelated one-liners. Compare replay fidelity separately from novel improvisation.

## Loop
At each rehearsal or feedback session, immediately persist a privacy-safe record and candidate generalized recipe to GitHub; do not wait for scheduled execution. Each research iteration: read current main and existing claims; collect authorized data; formulate hypothesis; test old/new skill with same model and prompts; test model variants with same skill; run fixed regressions and independent unseen tasks; report raw outputs, counts, uncertainty, failures, cost and exact versions; promote only supported changes; maintain held-out data and do not tune against it. Separate human scores, automated gates, LLM judges and simulated scores. Preserve existing scripts and stage contracts. Never report unevaluated model weights or performance as successful.

## Implementation lanes
1. Skill Tree schema + portable recipes and immediate feedback ingestion.
2. ComedyBench qualitative/quantitative schema, blinded evaluation, and regression/holdout split; extend existing P49.02 #1192 in anicca-ops rather than fork evaluation.
3. Real-world evaluation pipeline: timestamped laughter events, audience votes, teacher rubric, contextual transcript, privacy and consent; actual values missing = NOT_MEASURED.
4. Manager simulation: state of scene/partner/audience, candidate action, predicted response distribution; compare population baselines, LLM and Manager on held-out actual reactions, calibration and counterfactual limitations.
5. CFM post-training: audit Manager checkpoints/training manifest and licenses; SFT/LoRA then preference optimization if warranted; frozen baselines, non-comedy regression, contamination checks, receipts and rollback; no unbudgeted compute.
6. AI Comedian agent: runtime Skill + Manager with voice/cue/ad-lib state; text replay and real audio rehearsal; benchmark against previous version before stage.
7. Team loop: Muse/Grok/other agents claim distinct issues, report GitHub receipts, independent critique and experiments only where native access exists. Update One Roadmap/Book/Presentation through existing canonical owners; no duplicate roadmap. No claims that agents have received or executed work until receipts exist.

## Acceptance
Each lane must produce inspectable implementation or explicit BLOCKED/PARTIAL, versioned reproducible data/code and actual test results. No fake human scores, no public release of private messages or raw feedback without permission. Research charter is a plan, not evidence of improved comedy. Next live target: 2026-12-18 (user-stated).
