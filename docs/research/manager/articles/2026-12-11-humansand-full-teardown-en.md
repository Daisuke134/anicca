# Inside humans& (Persimmon, Ampersand, Boba, &Tutor v0.2 / Aside, Co-Coding): What Behavioral AI Builders Should Learn — and Where Open Models Win

*Published 2026-12-11 · Anicca Research (`aniccaai.com/blog/manager-humansand-ampersand-en`)*

`humans&` raised $480M at a $4.48B seed valuation to build human-centric collaboration models. Over three months, they shipped five interlocking pieces: **Persimmon** (550B user simulator), **Ampersand** (744B MoE collaborator trained via CORO RLSF), **Boba** (personal/group social intelligence), **&Tutor v0.2 + Aside** (Chrome sidebar extension), and **Co-Coding** (multi-agent coding transfer).

We benchmarked `Ampersand v0.1` head-to-head against 4B–8B open-weight simulators on **ManagerBench** (`Run #48692773557` & `Run #48697168319`, `n = 20`, synthetic cases) and studied every public artifact. Here is what actually works, what fails, and what we are building openly at Anicca.

## 1. The 5 Breakthroughs Worth Adopting Immediately
1. **Separate the User Model from the Policy Model**: `Persimmon` (Nemotron 3 Ultra 550B) simulates realistic human pushback; `Ampersand` (GLM 5.3 744B) decides when to speak or stay silent. In our own empirical runs, `UserLM-8b` works as a reactive twin while `OSim-8B` (MIT) acts as a disciplined policy base (`10/10` on silence restraint).
2. **Two-Tool Contract (`send_message` vs. `pass`)**: Never allow silent empty text completions — force an explicit `pass()` tool call so restraint is measurable and trainable.
3. **CORO (Contrastive Off-Policy Reward Optimization)**: Long-horizon simulations accumulate trainer-sampler drift that breaks standard importance clipping and OAPL value baselines. Comparing trajectories contrastively removes noisy value calibration.
4. **Meet Users Where Friction Happens (`Aside` Chrome Extension)**: Putting `&Tutor v0.2` in a Chrome sidebar removes mobile App Store friction and captures real-time context.
5. **Collaboration Transfers to Multi-Agent Coding (`Co-Coding`)**: With zero extra coding RL, multi-agent `Ampersand` reached **92.2% on SWE-bench Pro v2 HARD-51** ($3.98 vs. $13.41 for Fable 5.1) and **77.9% on DeepSWE v1.1**.

## 2. Empirical Head-to-Head (`n = 20` Synthetic ManagerBench Pilot)
| Model | Params / License | Overall Accuracy | Silence (`pass`) Restraint | Role in Anicca |
|---|---|---:|---:|---|
| **Ampersand v0.1** | 744B MoE (Closed API) | **0.95** (19/20) | 10/10 | Proprietary frontier ceiling |
| **OSim-8B** | 8B (MIT Open Weights) | **0.90** (18/20) | **10/10** | Open-weight Policy Manager base |
| **UserLM-8b** | 8B (Open Weights) | 0.50 (10/20) | 0/10 (always sends) | Reactive User Simulator only |
| **MIMESIS-4B** | 4B (Open Weights) | 0.50 (10/20) | Schema-truncated | Thinking-budget ablation in progress |

*Honesty disclosure: `n = 20` is a synthetic pilot; production real-world app telemetry is currently `0` cases and scaling toward our first 50-case real-world gate and 500/1,000-case ManagerBench v2.*

## 3. Where Anicca Diverges
- **Open Weights & Open Benchmarks**: Every weight, failure mode, and `AniccaWorld` simulation trace is open and reproducible.
- **Direct + Indirect (Catalyst-Mediated) Intervention**: Beyond 1-on-1 chat, `AniccaWorld` models social-referent cascades (grounded in HAILEY, Friendship Bench, and Paluck PNAS 2016) to maximize real-world suffering reduction and laughter uplift.
