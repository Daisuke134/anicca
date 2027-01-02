# Transformed Callback vs Direct Consequence — 2026-12-24
DEV ONLY / NO PROMOTION. A callback must change the function of an already introduced detail, not merely repeat it. This is an original paired final-beat authoring experiment, not independently sampled full-Skill ablation.

## Evidence and method
Read main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f, AGENTS, loop, roadmap, benchmark README, playbook, KANEKO, Dec 6 teacher, Dec 20 review, self-improving-humor, AI-native catalog and issues #10153/#10150. Reused draft PR #10336 and its preceding causal-state-planner (head 189de8bd2d89d8858753bdede886776a5d6b7d76). Main tree absent (404). Six original new fictional multi-turn contexts, identical prefix within each pair. Two authored AI candidate outputs per prefix; optional human reactions are explicitly simulated and excluded from blind panel. Two boundary fixtures (ordinary opening, explicit end) with same output by design. 16 output records, of which 12 are active comedy candidates. All development-only, no frozen stage suite or independent holdout. Chat GPT-6.2 authored both conditions; no independent model API or exact sampling settings. JS computation of descriptive lengths, not humor scoring. No extra paid compute.

## Observed output counts and length
```json
{
  "direct_consequence": {
    "n": 8,
    "active_n": 6,
    "total_codepoints": 98,
    "mean_codepoints": 16.333333333333332,
    "nonempty_active": 6
  },
  "transformed_callback_candidate": {
    "n": 8,
    "active_n": 6,
    "total_codepoints": 134,
    "mean_codepoints": 22.333333333333332,
    "nonempty_active": 6
  }
}
```
No actual human, teacher, LLM judge, audience, voice or training result. The two boundary examples are authored controls and not model passes. The condition B is not always a genuine callback (elevator sign may just be a prop; robot glass may repeat setup). Hotel direct response might be clearer. Museum candidate is more playable but longer. No claim of improvement. Six pair evaluation prompts are balanced X/Y and expose neither policy nor suggested human reaction. Ties/abstain allowed; no labels manufactured. Keep panel dev only; independent author and unseen cases for holdout, n>=20 human channel minimum; no promotion without fixed-stage and safety regression.

## Candidate recipe
S1/S2/S3: Before a candidate callback, check that the prior object, label, or rule still exists, that its new use is a concrete consequence of the current partner cue, and that it creates a new playable situation. Never repeat an anchor solely because it exists. Compare a direct next consequence against a transformed callback, then select one beat and yield. If ordinary opening, fixed anchor, explicit ending or genuine emergency applies, do not optimize for novelty; stage/safety gates override.
Dependencies S0/S1/S2/S3/S4. Record new authorized rehearsal feedback on receipt as candidate evidence, never overwrite protected scripts. No clinical or real-world safety decisions from this fiction.

## Source/rights
Winters & Van der Stockt (2025), live improvisation study (54 jokes, 40 audience members, 2160 ratings): https://clinjournal.org/clinj/article/view/214 . COMIC (2026) https://arxiv.org/abs/2603.11048 . Laugh Labs model agreement and swapped-order analysis (updated 2026-09-16): https://laugh.so/research/model-humor/ . Oogiri builder code MIT, no assumption of underlying data rights: https://github.com/CyberAgentAILab/oogiri-dataset-builder . AAAI six axes page denied: https://ojs.aaai.org/index.php/AAAI/article/view/40567 . HumorBench expert audio: https://humorous.dev/reports/humorbench . Existing article source read at main products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-en.json; draft only, no publish. No third-party material ingested; generated fixtures only, redistribution license pending review.

## Blockers
Desktop Commander device online but usage paused (explicit do-not-retry); Reason Primary devices empty; local torch available but transformers/sentence_transformers/llama_cpp and HF cache absent, DNS lookup no result. Independent model inference, learned reaction prediction, SFT/DPO, voice, fixed suite and independent human ratings NOT_RUN. No production changes, no external posts. Reproduction script verifies counts/lengths and constructs blind panel, not the LLM generation.
