# Correction-conditioned causal consequence: Japanese paired development panel
2026-12-24 JST | PARTIAL / CANDIDATE / NO PROMOTION / publish OFF.

## Hypothesis
After a human correction, preserve the established mistaken character rule but change its concrete consequence rather than repeat/escalate the same operation. Preserve the human's punchline ownership and allow their next response. Surprise must be interpretable, not random. This is an authored exploration, not a validated new Skill. Compare continuation of the same rule vs a changed consequence, with identical prefix/correction per pair. Both responses should aim to be funny; no intentionally random distractors. The author saw both options, so there is no independent generation, no blinded authoring, and the baseline is not a full old Skill run.

## Data and result
Eight new fictional Japanese scenarios, two alternative human corrections for each, 16 paired inputs and 32 actual authored AI response texts. One output per condition, no cherry-picking or model API calls. Fixed prefix per pair; the two corrections are alternative branches, not successive dialogue. Deterministic panel construction executed twice in JS, exact JSON equality. Alternate orientation (8 candidate A / 8 candidate B); separate blind panel without condition names. Authoring by current GPT-6.2 chat, exact model build / sampling settings unknown. No independent model comparison.
{
  "scenes": 8,
  "paired_inputs": 16,
  "outputs": 32,
  "orientation_A_candidate": 8,
  "lengths": {
    "continue_rule": {
      "n": 16,
      "total_codepoints": 272,
      "mean_codepoints": 17,
      "distinct": 16
    },
    "change_consequence": {
      "n": 16,
      "total_codepoints": 361,
      "mean_codepoints": 22.5625,
      "distinct": 16
    }
  }
}

Counts and codepoint length only, not comedic performance, no self-judged win. The correction-specific outputs in the continuation condition also sometimes change consequences; this is a soft authoring contrast, not a clean controlled treatment. Negative examples: the shoe material transfer may not improve on the simpler height joke; the meeting-chair remote work answer lacks physical causality; the piano audience substitution is harder to stage than the simpler silence. Keep all rows. No human ratings, teacher ratings, LLM judge, observed laughter, stage/audio regression, independent holdout, ASR, SFT/DPO/RL or intervention effect measured.

## Candidate recipe
Applies only to an opted-in fictional duo with human-led start, active boke role, established biased rule and an actual partner correction. Track the human goal, prior fact, mistaken rule and specific correction. Generate one concrete new consequence of that correction, preferably a changed operation or role, not a bigger number. Preserve world facts, do not explain the joke or speak the partner's punchline. Wait; stop at explicit stage stop/peak. If correction invalidates premise, repair the state rather than cling to it. Explicit stage cues, stop, role and genuine emergency override; do not apply to ordinary advice or real emergency. Dependencies S0/S1/S2/S3/S4.
Evaluate separately: correction comprehension, causal intelligibility, natural opportunity for partner reaction, human funniness preference, pair/episode/voice/actual laughter. Dev raters must not see receipt or code; the mapping is not cryptographic blinding. Include tie, abstention, missingness; no human labels manufactured. Randomize order per participant in actual collection and cluster by scene/person. Freeze separate unseen scenario/author holdout; existing human holdout n>=20 minimum, fixed stage gates and actual independent old/new full Skill calls before promotion. Authored panel is dev only, not training labels or holdout. If feedback arrives, record it immediately in GitHub as candidate evidence, not automatic promotion.

## Rights / reproducibility
Original newly authored text only; no third-party works, recordings, personal data or transcripts used. Public license approval pending, publish OFF. Source / current main Skill blob 2241937f20c334db8f95f79a0e1c80dc5817742f. Prior draft context-turn experiment not reused for tuning or evaluation. Existing research-site source products/anicca-products/apps/landing/data/research/comedybench-first-slice-2026-12-06-en.json, main blob 0661aefef41b28f0f65268541d6f0934a68a8b96; this is a separate unpublished draft. Model card: no trained model, no checkpoints. Data card: authored fictional Japanese dev, 8 scene clusters, two counterfactual branches each; no human annotations. Code reproduces packaging, not independent authoring. No paid resources, protected script changes, main changes, publication or external posting.

References: https://dornsife.usc.edu/norbert-schwarz/metacognitive-experiences/ (Gorenz & Schwarz 2026, coherence and fluency, four experiments); https://arxiv.org/abs/2512.21494 ; https://github.com/CyberAgentAILab/oogiri-dataset-builder (code license does not transfer to data); https://humorous.dev/reports/humorbench ; AAAI https://ojs.aaai.org/index.php/AAAI/article/view/40567 access denied. No external datasets downloaded. Existing https://aniccaai.com/blog/comedybench-first-slice-2026-12-06-en keeps human, teacher, LLM, automated and simulated channels separate.
