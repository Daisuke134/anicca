# Frozen humor preference ranker: order-complement audit (2026-12-23)
Status: PARTIAL / NO PROMOTION; no publish, no production change.

Source: Tikhonov & Ivanov, SemEval 2026 (https://aclanthology.org/2026.semeval-1.15/), official task paper https://aclanthology.org/2026.semeval-1.454/. MIT supplementary repo https://github.com/altsoph/lmfaoooo; only numerical feature records and fitted coefficients used in memory, no third-party joke texts or raw data redistributed. Model card: three exported LogisticRegression checkpoints, source training sizes harena: 59, reddit: 39, scale: 83; scaler applied only when present. Data card: 600 feature records from five English competition prompts, pre-existing LLM-extracted 17-dimensional pairwise features, no ground-truth choice labels consumed. This is an exploratory metamorphic diagnostic, not a fresh human benchmark, independent model generation, or new model training. Actual reversed feature extraction may not equal 1-x. Class semantics not independently checked; report class-1 probability. Full upstream file SHA and ranges in receipt.

Hypothesis: a preference ranker for an unordered pair should obey p(x)+p(1-x)=1 if features are complementary. Compare original frozen scorer with centered logit (f(x)-f(1-x))/2, no fitting. Two JS runs identical. 3600 raw logits per run, plus derived scores. Original models compared on exactly the same rows. No inference cost paid beyond existing tools; exact service cost unknown.

{
  "n": 600,
  "groups": [
    "en_2001",
    "en_2004",
    "en_2005",
    "en_2008",
    "en_2009"
  ],
  "stats": [
    {
      "name": "harena",
      "sourceTestAccuracy": 0.7692307692307693,
      "sourceTestSize": 26,
      "neutralProbability": 0.5050232968094727,
      "meanSwapError": 0.006766711473640964,
      "maxSwapError": 0.01004659298004551,
      "sameSide": 11,
      "neutralTie": 0,
      "originalVsCorrectedFlips": 2,
      "correctedMeanSwapError": 5.551115123125783e-18
    },
    {
      "name": "reddit",
      "sourceTestAccuracy": 0.8333333333333334,
      "sourceTestSize": 18,
      "neutralProbability": 0.6688127142889938,
      "meanSwapError": 0.31329488786934795,
      "maxSwapError": 0.337625388918783,
      "sameSide": 448,
      "neutralTie": 0,
      "originalVsCorrectedFlips": 230,
      "correctedMeanSwapError": 1.1102230246251566e-18
    },
    {
      "name": "scale",
      "sourceTestAccuracy": 0.6388888888888888,
      "sourceTestSize": 36,
      "neutralProbability": 0.5891138378801147,
      "meanSwapError": 0.1244481462466054,
      "maxSwapError": 0.17822732648822215,
      "sameSide": 118,
      "neutralTie": 0,
      "originalVsCorrectedFlips": 61,
      "correctedMeanSwapError": 6.29126380620922e-18
    }
  ],
  "agreements": [
    {
      "a": "harena",
      "b": "reddit",
      "original": 271,
      "corrected": 237
    },
    {
      "a": "harena",
      "b": "scale",
      "original": 366,
      "corrected": 353
    },
    {
      "a": "reddit",
      "b": "scale",
      "original": 347,
      "corrected": 294
    }
  ]
}

Candidate Skill recipe (S4/S5): **Order-equivariant preference scoring**. For selection only, not live dialogue: hold context/candidates fixed, extract both orders independently, compute both directions, reconcile only if the task is a genuine complementary choice. Gate with human preference NLL/Brier and selection reward on new prompts/participants before adopting. Failure: selecting by position, or treating algebraic symmetry as funniness. Counterexample: ties, abstentions and context that changes with order require explicit separate outcomes. Preserve partner's punchline, default duo, human start and stop, real emergency override. Store new chat/rehearsal lessons immediately as candidates with provenance. Existing fixed stage benchmark and Skill unchanged. No promotion.

Source references: Oogiri-Master CC BY-NC-SA 4.0 (https://arxiv.org/abs/2512.21494), AAAI six axes (https://ojs.aaai.org/index.php/AAAI/article/view/40567), Humor-Bench third-party cartoons (https://github.com/ReubenNarad/Humor-Bench); none imported. Research site https://aniccaai.com/blog/c/research; deployment source not verified, publish off. Mac online but Desktop Commander execution monthly paused; Reason primary zero devices; local transformers/checkpoints absent and HF DNS unavailable. No protected scripts touched, no new paid compute, no external posts. Next: real swapped feature extraction + independent human judgments and actual native Japanese Skill ablation.
