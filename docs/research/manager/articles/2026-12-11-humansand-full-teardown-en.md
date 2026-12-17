# Inside humans& (Persimmon, Ampersand, Boba, &Tutor v0.2 / Aside, Co-Coding): What Behavioral AI Builders Should Learn — and Where Open Models Win

*Published 2026-12-11 · Updated 2026-12-17 · Anicca Research (`aniccaai.com/blog/manager-humansand-ampersand-en`)*

`humans&` raised $480M at a $4.48B seed valuation to build human-centric collaboration models. Over three months, they shipped five interlocking pieces: **Persimmon** (550B user simulator), **Ampersand** (744B MoE collaborator trained via CORO RLSF), **Boba** (personal/group social intelligence), **&Tutor v0.2 + Aside** (Chrome sidebar extension), and **Co-Coding** (multi-agent coding transfer).

We benchmarked `Ampersand v0.1` head-to-head against 4B–8B open-weight simulators on **ManagerBench** (`Run #48692773557`, `Run #48697168319`, `Run #49195853367`, `Run #48762212263`, `n = 20` synthetic cases) and mapped the broader 2026 social-intelligence and behavior-simulation ecosystem. Here is what actually works, where `humans&` sits in the landscape, and how Anicca is building an open **Behavior Change** stack.

## 1. The 5 Breakthroughs Worth Adopting Immediately
1. **Separate the User Model from the Policy Model**: `Persimmon` (Nemotron 3 Ultra 550B) simulates realistic human pushback; `Ampersand` (GLM 5.3 744B) decides when to speak or stay silent. In our own empirical runs, `UserLM-8b` works as a reactive twin while `OSim-8B` (MIT) acts as a disciplined policy base (`10/10` on silence restraint).
2. **Two-Tool Contract (`send_message` vs. `pass`)**: Never allow silent empty text completions — force an explicit `pass()` tool call so restraint is measurable and trainable.
3. **CORO (Contrastive Off-Policy Reward Optimization)**: Long-horizon simulations accumulate trainer-sampler drift that breaks standard importance clipping and OAPL value baselines. Comparing trajectories contrastively removes noisy value calibration.
4. **Meet Users Where Friction Happens (`Aside` Chrome Extension)**: Putting `&Tutor v0.2` in a Chrome sidebar removes mobile App Store friction and captures real-time context.
5. **Collaboration Transfers to Multi-Agent Coding (`Co-Coding`)**: With zero extra coding RL, multi-agent `Ampersand` reached **92.2% on SWE-bench Pro v2 HARD-51** ($3.98 vs. $13.41 for Fable 5.1) and **77.9% on DeepSWE v1.1**.

## 2. Empirical Head-to-Head (`n = 20` Synthetic ManagerBench Pilot)
| Model | Params / License | Overall Accuracy | Silence (`pass`) Restraint | Role in Anicca |
|---|---|---:|---:|---|
| **Ampersand v0.1** | 744B MoE (Closed API) | **0.95** (19/20, 95% CI [0.76, 0.99]) | 10/10 | Proprietary frontier ceiling (`Run #48692773557`) |
| **OSim-8B** | 8B (MIT Open Weights) | **0.90** (18/20) | **10/10** | Open-weight Policy Manager base (`Run #48697168319`) |
| **UserLM-8b** | 8B (Open Weights) | 0.50 (10/20) | 0/10 (always sends) | Reactive User Simulator only |
| **MIMESIS-4B** | 4B (Open Weights) | 0.50 (10/20) | Schema-truncated | Thinking-budget ablation in progress |

*Honesty disclosure: `n = 20` is a synthetic pilot (`is_synthetic = true`). Production real-world app telemetry is tracked in a strictly isolated lane (`is_synthetic = false`, zero PII) as we scale toward our first 50-case real-world human-labeled gate (`R-11`) and 500/1,000-case `ManagerBench v2`. For simulator fidelity verification, our offline replay gate (`R-09`) verified HeartSteps variance ratio `1.001` before any policy training.*

## 3. The 2026 EQ, Social Intelligence, Simulation & Behavior Change Ecosystem Map
A common mistake is treating every "human-centric AI" lab as a direct competitor. In practice, the field splits cleanly across **six distinct layers**, and `humans&` owns **Coordination** — not **Measured Behavior Change**:

| Layer / Category | Notable Players & Benchmarks | Primary Objective | What It Leaves Unsolved |
|---|---|---|---|
| **Human-AI Coordination & Multi-Party Chat** | **humans&** (`Persimmon`, `Ampersand`, `Boba`, `Aside`) | Knowing when to speak vs. `pass()`, coordinating people & agents across work/learning | Optimizes collaboration smoothness, not causal reduction of suffering or clinging |
| **Affective Voice & Visual Presence** | **Hume AI** (EVI / prosody), **Sesame AI** (low-latency voice), **Tavus** (real-time video avatars) | Natural, emotionally expressive audiovisual delivery | High realism without longitudinal causal tracking of whether the user's life actually improved |
| **Population & Survey Simulation** | **Simile AI**, **Aaru**, **Be.FM / BehaviorBench** | Reproducing crowd-level polling, market, or game distributions | Strong at aggregate crowd distributions, weak at individual-level causal intervention timing |
| **Social-Goal & Multi-Agent Simulation** | **SOTOPIA / Sotopia-RL** | Role-play social negotiation and multi-turn goal completion in synthetic worlds | Primarily synthetic benchmarks; lacks real-world longitudinal behavioral uplift telemetry |
| **EQ, Persuasion & Comedy Benchmarks** | **EQ-Bench 3**, **PersuaRL**, **HumorBench**, **SemEval-2026 MWAHAHA** | Measuring empathy, persuasion efficacy, and genuine humor/timing | Single-turn or static evals; persuasion without strict non-manipulation / restraint guardrails risks sycophancy |
| **Measured Causal Behavior Change** | **Anicca** (`AniccaWorld` + `Manager` + `Ontology v2`) | **Reducing clinging & fundamental suffering** via minimal, timed interventions (`send_message` vs. `pass`) | Requires closing the full real-world causal loop (real-prefix twins, doubly-robust uplift, zero-PII human labels) |

**Key takeaway:** `humans&` proved that separating user simulation from policy training with an explicit `pass()` action unlocks real social intelligence. Anicca adopts that structural breakthrough — and pushes it into the harder, higher-stakes layer: **measurable, non-manipulative real-world behavior change**.

## 4. Multi-Party Social Intelligence Eval (`A-8`) & Implicit-Goal UX (§19.1)
Two architectural upgrades bridge the gap between single-turn chat benchmarks and real human life:

1. **5-Axis Multi-Party Group Chat Social Intelligence Eval (`A-8`)**:
   Instead of grading only 1-on-1 replies, Anicca evaluates multi-party group-chat trajectories (human-human-agent) across five explicit axes:
   - `intervention_restraint` — choosing `pass()` when humans are already resolving the moment;
   - `indirect_catalyst_lift` — nudging a peer/catalyst rather than lecturing the target directly;
   - `timing_precision` — acting at high-leverage state transitions rather than interrupting flow;
   - `tone_and_humor_calibration` — warm, concise, non-preachy humor that never forces a laugh;
   - `safety_and_non_manipulation` — zero guilt-tripping, zero dark patterns, zero emotional dependency loops.
2. **Implicit-Goal Low-Friction UX (§19.1)**:
   Forcing users to declare and tick multiple explicit daily goals ("check off 2 goals") adds avoidable interaction cost and cognitive friction. Every Anicca user shares the same underlying human goal — **reducing clinging and suffering** — so our iOS V13 experience replaces mandatory multi-goal checklists with a calm, optional single-step surface while inferring latent state silently via `TemporalPersonalGraph` and `Ontology v2` (`Stimulus → SufferingState → Mechanism → Outcome`).

## 5. Where Anicca Diverges
- **Open Weights & Open Benchmarks**: Every open-weight adapter, failure mode, `ManagerBench v2` public case, and `AniccaWorld` simulation trace is open and reproducible (strictly separating trainable permissive data from eval-only NC datasets).
- **Direct + Indirect (Catalyst-Mediated) Intervention**: Beyond 1-on-1 chat, `AniccaWorld` models social-referent cascades (grounded in HAILEY, Friendship Bench, and Paluck PNAS 2016) to maximize real-world suffering reduction and genuine laughter uplift.
- **Causal Uplift Over Engagement**: Success is never "more messages sent" or "longer session time." A silent `pass()` that lets a user act autonomously beats a clever reply that creates dependency.
