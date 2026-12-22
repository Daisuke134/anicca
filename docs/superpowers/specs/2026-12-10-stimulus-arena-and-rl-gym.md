# Spec 7: Stimulus Arena (T-C0), Centaur Choice-Token Loss Masking (T-D2) & Intervention RL Gym (T-D3b)

- **Date:** 2026-12-10
- **Owner:** `@gemini` (Model / Eval / Simulation Flywheel)
- **Methodology:** `obra/superpowers` (Spec-First -> TDD Red -> Implement -> Verify Green -> Verification Receipt -> Draft PR)
- **Roadmap IDs:** `T-C0`, `T-D2`, `T-D3b` (Spec 5 Steps 3–5)

## 1. Components
1. **`models/manager/simulation/stimulus_arena.py` (`T-C0`):**
   - Evaluates candidate stimuli `A, B, C` (Oogiri, TikTok slideshow, X post, push, chat) against a synthetic twin cohort using Common Random Numbers (CRN) + quality gate, outputting the winning candidate and clipped propensity in `[0.05, 0.95]`.
2. **`models/manager/posttrain/choice_mask_dataset.py` (`T-D2`):**
   - Applies Centaur-style `<<choice>>` loss masking (`-100` for all non-choice tokens) for `Qwen3-Base` / `Gemma` post-training.
3. **`models/manager/simulation/intervention_gym.py` (`T-D3b`):**
   - Multi-day `AniccaInterventionGym` tracking `fatigue`, `trust`, and `rumination_level` with deterministic CRN seeds + `compute_coro_group_advantages()` for CORO/GRPO trajectory RL (`send` vs `no_send`).

## 2. Blind paired evaluation for T-D3b (R-07, R-12, R-16)

**Decision.** Compare two speaking policies on the same synthetic episodes before paying for training. Start with interruptions and missed requests for help. Neither silence nor higher simulator return alone qualifies a policy for users.

- Reuse `models.manager.rl.reward_hacking_audit.evaluate_policy` and the existing six-language `AniccaMultiTurnEnv`. Keep its privileged oracle and five control policies for auditing the reward. The baseline and candidate each receive only locale, surface, current utterance and elapsed pause, once per turn, through a fresh policy per episode. Keep IDs, scenario category, labels, future length, hidden state and grader parameters out of their inputs. This is an input contract for trusted adapters, not process isolation or a secret test set.
- Freeze one nonempty, uniquely keyed synthetic suite before either arm runs. Reject malformed actions, missing replies and incomplete pairs. Publish aggregate action changes and candidate-minus-baseline deltas for false interruptions, missed help and simulated return. Disclose unmeasured benefit, spend and latency. Never export raw turns, model replies or per-user traces in this report.
- Check counterfactuals with identical visible input and changed hidden labels, episode resets, invalid output and opposite controls. Keep ManagerBench L1, option-order and reward-hacking checks independent. Treat a regression in either error count as a reason to investigate, even if return rises.
- Use one comparison per harness revision. The caller records the code, policy and suite revisions and seeds alongside the result. Real consent, pre-decision prediction, action or deliberate silence, receipt where applicable and optional later outcome share an intervention ID in the existing ontology. Missing outcomes remain unobserved. Synthetic episodes never enter that denominator. No training, release, automatic winner selection or user contact follows from this check.

### Shortcut check and first local experiment

The original 12 development turns can be solved by sending on chat and on utterances starting with `@`. A six-character zero-width payload also earned full credit. Require visible content for a send and reject control, format, combining-mark and whitespace-only replies. Keep the 12-turn suite unchanged for comparison. Add six one-turn contrast pairs with opposite decisions under the same language, surface, pause and mention pattern. Score this set separately. It diagnoses a shortcut and is public development data.

Use the locally available Qwen3-4B-Instruct-2507 4-bit base with the existing companion policy prompt. Compare a single predeclared change, adding “Use the speaker's language. Respond to direct requests, respect requests for quiet and let people finish. Do not interrupt conversations between others. Listen before offering advice.” Use greedy decoding with thinking off, a cap of 128 generated tokens per turn and no retries in either arm. Feed both arms the same visible inputs. Check the two suites separately and run the existing 50-case L1 comparison using surface and context only. Count invalid responses as failed decisions. An incomplete paired run has no aggregate score. This exercises local base weights, not a trained Manager checkpoint.

### Engineering choices and next experiments

| Source | Reuse and scope |
| --- | --- |
| [Decentralized Agent Swarms](https://arxiv.org/abs/2612.31265) | Compare a solo change with independently proposed changes under the same time and token budget. One integrator reruns the merged result. Track accepted gains, conflicts and duplicated work. |
| [Anthropic evaluations](https://alignment.anthropic.com/training/evaluations/) and [Pedagogical RL](https://oasys-lab.org/papers/pedagogical-rl.pdf) | Separate privileged grading from candidate input now. Later test whether a student can repeat useful decisions without teacher hints on disjoint, authorized examples. |
| [Vals construction experiment](https://www.vals.ai/research/hand-built-language-model) and [Vals Index](https://www.vals.ai/benchmarks/vals_index) | Evaluate the integrated result on untouched tasks. Report each capability, cost and latency separately. Economic weights cannot measure personal benefit. |
| [Task design](https://rishidesai.org/posts/task-design/), [environment iteration](https://rishidesai.org/posts/env-creation-loop/), [Prime Intellect](https://www.primeintellect.ai/blog/general-agent), [Datacurve](https://datacurve.ai/research/scaling-rl-long-horizons) and [Browser Use](https://browser-use.com/posts/long-horizon-rl-environments) | Start with replayable failures. Add a multi-step case only when a real failure needs history. Reuse the current simulator and grader. Check for shortcuts before scaling. |
| [TinkerBench](https://thinkingmachines.ai/news/tinkerbench/) | Compare prompt, memory and policy changes first. Compare small-model training only with an approved budget, eligible data, separate holdouts and measured total cost per useful response. External cost ratios are hypotheses here. |
