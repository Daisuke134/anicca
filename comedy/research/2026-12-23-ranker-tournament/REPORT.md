# Frozen humor rankers: from pair order to tournament selection
2026-12-23 JST | PARTIAL / NO PROMOTION | publication OFF

## Hypothesis
Complement-centered pair logits might change actual shortlist selection and improve stability when comparison budgets are limited. This is a continuation of #10285, using different prompt IDs, not a new human holdout or a live Skill ablation.

## Sources and scope
Tikhonov & Ivanov, SemEval 2026, https://aclanthology.org/2026.semeval-1.15/ and https://github.com/altsoph/lmfaoooo (MIT repository, LICENSE blob 8f0d5445dcad156de2b601aac098e68b3f95d6a4). Source feature blob bcf4687631f26ca0b03adc739cfba8a07c7dc8e8. Frozen three exported logistic regression models including selected indices and scalers; SHAs in receipt. No redistribution of third-party jokes or feature vectors. Original numeric analysis code only. Candidate indices refer to first occurrence in each observed graph, not author IDs. No human labels were accessed. No new training or generation. Oogiri-Master CC BY-NC-SA 4.0, AAAI six-axis annotations and HumorBench third-party content not imported; confirm source rights before using. Audio HumorBench full data requires separate request. No permission to publish new data asserted.

## Method
Three interior groups en_2017, en_2018, en_2019, 256 distinct non-self edges each, 53/50/51 observed candidate texts respectively. Boundary groups excluded. Selection uses degree-normalized mean predicted pair wins (soft Borda), deterministic ordinal tie-break. Raw, reverse mapped to original candidate, and complement-centered logits. For each group/model, 32 seeded 128/128 edge splits; same edges across conditions, mean centered predicted win on held-out incident edges of selected candidate. These are model-derived pseudo-rewards, not independent observed outcomes; same candidates, variable opponents and sparse degrees. Complement is assumed, not an independent LLM extraction. Two identical V8 runs, 4,608 logit evaluations per run, 9,216 total. CLI code provided, not independently executed in Node. No paid compute requested; actual service cost unknown.

## Results
Raw vs reverse top-1 agrees 6/9, centered vs centered reverse 9/9 by construction; raw vs centered 7/9. All 3 Reddit groups change raw vs reverse top-1. Centered top-five identical 9/9 under reversal. Degree 5–15 across graphs. Split summary (equal-weight group/model means):
```json
{
  "raw": {
    "meanProxy": 0.7011564994611708,
    "covered": 288,
    "matches": 96,
    "meanUnique": 8.222222222222221
  },
  "reverse": {
    "meanProxy": 0.7242339244125259,
    "covered": 288,
    "matches": 123,
    "meanUnique": 8.444444444444445
  },
  "sym": {
    "meanProxy": 0.7318155768443959,
    "covered": 288,
    "matches": 150,
    "meanUnique": 7.222222222222222
  }
}
```
The centered proxy is not independent of the selection score: it privileges the centered definition and cannot justify promotion. Even centered half-budget top-1 often differs from full graph, and graph density/opponent mix vary. No confidence interval across independent populations; n=3 prompts. No laughter, new LLM judge or human judgments. Main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f, fixed stage regression NOT_RUN, no protected scripts touched.

## Candidate Skill Tree recipe: Budget-aware shortlist selection (S4/S5)
For off-stage candidate selection only: freeze context/candidate pool; compare both orders with independent extraction when available; normalize by comparison opportunities; test rank stability under a fixed budget; carry a shortlist rather than assert a robust winner when rank is unstable. Failure: position-dependent or sparse-degree winner; counterexample: order meaningful in a pair episode, ties/abstentions, different opponents or live latency require a different protocol. Preserve human opening/closing and punchline ownership, one beat, default duo, real emergency override. New rehearsal/chat evidence should be recorded immediately as provenance-linked candidate records. Require independent human NLL/Brier, target-choice reward, equal-budget comparison, fixed stage regressions and untouched Japanese prompts before any promotion. No change to runtime Skill.

## Research site
Existing article source path confirmed: products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-en.json (main blob 0661aefef41b28f0f65268541d6f0934a68a8b96). https://aniccaai.com/blog/c/research . This report is internal draft material; no site deployment. Desktop Commander execution paused monthly; Reason Primary no devices. New LLM inference/training NOT_RUN. Next: independent human-labelled pairs with both-order features and fixed-budget selection comparison.
