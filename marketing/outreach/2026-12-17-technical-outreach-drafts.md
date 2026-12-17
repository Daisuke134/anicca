# R-17 Technical Outreach Follow-Up Drafts (2026-12-17)

- **Sender / Reply-To**: Daisuke (`keiodaisuke@gmail.com` ONLY — never use any other contact email)
- **Data Integrity Rule**: Every quantitative claim explicitly distinguishes `n = 20` synthetic ManagerBench pilot results (`is_synthetic = true`) and offline replay gates (`R-09`, HeartSteps variance ratio `1.001`) from upcoming real-world human-labeled gates (`R-11` / `R-19`, `is_synthetic = false`).
- **Status**: Drafts ready for review / sending (do NOT send automatically without explicit send approval).

---

## 1. `humans&` Research / Engineering Team

**Subject**: Following up — our technical teardown of Persimmon/Ampersand/CORO + open ManagerBench v2 notes

Hi [Name / humans& team],

Quick follow-up with the full engineering teardown we just published on Persimmon, Ampersand, Boba, Aside, and Co-Coding:
https://aniccaai.com/blog/manager-humansand-ampersand-en

We ran an `n = 20` synthetic ManagerBench pilot (`is_synthetic = true`) comparing `Ampersand v0.1` (0.95, 10/10 restraint) against 4B–8B open-weight baselines (MIT `OSim-8B` hit 0.90, 10/10 restraint), and we adopted your `send_message` vs. `pass()` two-tool contract and CORO off-policy contrastive framing inside our open **Behavior Change** stack (`AniccaWorld` + `Manager`).

We're now expanding `ManagerBench v2` to 100 MIT-licensed public cases (20% easy / 80% hard adversarial across 1:1 coaching, multi-party group chat, silence restraint, humor timing, and safety boundaries) alongside a strictly isolated zero-PII real-world human-labeled calibration lane (`R-11`).

Would love to share our multi-party restraint failure taxonomy (`A-8`) or compare notes on CORO drift stability if anyone on your team has 15 minutes next week.

Best,
Daisuke
Founder, Anicca
keiodaisuke@gmail.com

---

## 2. `Simile` Team (Population & Behavioral Simulation)

**Subject**: Comparing notes on simulation fidelity — HeartSteps replay (`1.001`) & individual causal intervention timing

Hi [Name / Simile team],

Following up on our earlier note — we just published our 2026 6-layer map of the social-intelligence and behavioral-simulation ecosystem (including where population simulation like Simile sits relative to individual causal behavior-change systems):
https://aniccaai.com/blog/manager-humansand-ampersand-en

On our side, before running any policy post-training, we gated our offline behavioral simulator (`R-09`) on HeartSteps variance ratio (`1.001`) and are now pairing real-prefix counterfactual rollouts with clipped Doubly Robust / CORO off-policy updates so simulation improvements actually hold under real-world human labels (`is_synthetic = false`).

Curious how your team thinks about bridging aggregate population fidelity to individual-level intervention timing (`send_message` vs. `pass()`). Happy to trade notes anytime.

Best,
Daisuke
Founder, Anicca
keiodaisuke@gmail.com

---

## 3. EQ / Affective Voice & Presence Neolabs (`Hume AI` / `Sesame` / `Tavus`)

**Subject**: Pairing expressive voice/presence with causal restraint (`pass()`) — Anicca technical notes

Hi [Name / Team],

Wanted to share a short technical piece we just published mapping the 2026 EQ, affective voice/presence, and behavioral-AI landscape:
https://aniccaai.com/blog/manager-humansand-ampersand-en

We're building **Anicca** — an open real-time Behavior Change manager (`send_message` vs. `pass()`) focused on reducing clinging and suffering rather than maximizing session time. One gap we keep running into across affective voice and avatar stacks is longitudinal causal evaluation: expressive delivery works best when paired with disciplined silence restraint and calibrated human-labeled failure modes.

We're open-sourcing our `ManagerBench v2` 100-case MIT benchmark and our 5-axis multi-party social intelligence eval (`A-8`). If your team is exploring behavioral restraint or longitudinal eval hooks on top of voice/avatar sessions, I'd love to compare notes.

Best,
Daisuke
Founder, Anicca
keiodaisuke@gmail.com

---

## 4. AI-Native VCs / Technical Angels

**Subject**: Anicca update — `humans&` teardown, 8B MIT restraint parity on synthetic pilot, and open ManagerBench v2

Hi [Name],

Quick technical update from **Anicca** (The Real-Time Behavior Change Company — *One Model. One Eval. Many Interventions.*):

1. **Published full teardown of `humans&`** ($4.48B seed) and mapped the 6-layer 2026 EQ / simulation / behavior-change stack: https://aniccaai.com/blog/manager-humansand-ampersand-en
2. **Synthetic pilot signal (`n = 20`, `is_synthetic = true`)**: MIT-licensed 8B `OSim-8B` reached **0.90 overall / 10/10 silence restraint** vs. 744B closed `Ampersand v0.1` (**0.95 / 10/10**). Offline simulator fidelity gate (`R-09`) verified HeartSteps variance ratio `1.001`.
3. **Strict synthetic vs. real-world discipline**: We never conflate synthetic pilots with production lift. We just shipped our 100-case MIT `ManagerBench v2` expansion, CORO off-policy RL trainer, and zero-PII human-labeling / Blind Turing calibration tooling (`R-11`) ahead of our real-world sealed benchmark (`R-19`).

Happy to send over the benchmark repo or walk through the architecture in 15 minutes whenever helpful.

Best,
Daisuke
Founder, Anicca
keiodaisuke@gmail.com
