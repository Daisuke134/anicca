# Contextual ad-lib candidate ranker — 2026-12-22
PARTIAL / NO PROMOTION. Existing main Skill v0.11 blob 2241937f20c334db8f95f79a0e1c80dc5817742f. Main inspected f6c9bcfc2f251b211524d3814aff9fc38b859ca7. Existing candidate tree at f273b54dcec9ce5ba0db18cb33149cbb62a54dd8 (draft PR #10193 currently mergeable=false, main tree absent); do not create a second tree or modify runtime. Candidate evidence for S1.2/S4: test whether a learned ranker can distinguish changed cue from unchanged cue while selecting a single line. Dependencies S0 phase/stop/safety; S1 fixed character belief; S3 yield. Procedure: compare two original lines against cue and prefix, select only if context aligns; ties abstain; never substitute for a real safety/stop gate. Counterexample: good absurd consequence may share no characters with cue, so lexical overlap is not semantic humor. Existing 12/06 and 12/20 feedback, KANEKO, #10153/#10150 read; no new feedback found in issue search. Log authorized rehearsal learning immediately, not on schedule only.

## Actual training and evaluation
Six archived development families (12 rows), eight fresh authored families (16 rows) with opposite intended selections for two cues; no external data. Frozen single deterministic fit, 1000 gradient updates per arm; six scenario-level label-flip controls. No cue arm cannot distinguish two contexts with identical prefix/candidates. Candidate selection outputs persisted in receipt. Actual fit and exact JSON re-execution in V8, not independent Node CLI or open-weight LLM; this is a tiny trained discriminative model, NOT generative or SFT/DPO. No human or LLM judge labels, no heldout audit, no fixed stage regression, no audience/voice, no personalization/intervention benefit. No additional paid compute. 

Metrics (intended contextual alignment, not humor):
```json
{
  "prior": {
    "accuracy": 0.5,
    "nll": 0.6931471805599453,
    "brier": 0.25,
    "both_correct": 0,
    "ties": 16
  },
  "untrained_overlap": {
    "accuracy": 0.875,
    "nll": 0.49379101061800845,
    "brier": 0.15910184277180248,
    "both_correct": 6,
    "ties": 0
  },
  "no_cue": {
    "accuracy": 0.5,
    "nll": 0.6931471805599453,
    "brier": 0.25,
    "both_correct": 0,
    "ties": 16
  },
  "context": {
    "accuracy": 0.875,
    "nll": 0.6033981932525716,
    "brier": 0.20604191152457157,
    "both_correct": 6,
    "ties": 0
  },
  "shuffled": [
    {
      "accuracy": 0.8125,
      "nll": 0.6586810039309983,
      "brier": 0.2328214429395778,
      "both_correct": 5,
      "ties": 0
    },
    {
      "accuracy": 0.1875,
      "nll": 0.7309114554460225,
      "brier": 0.2688166100825965,
      "both_correct": 0,
      "ties": 0
    },
    {
      "accuracy": 0.8125,
      "nll": 0.6586810039309983,
      "brier": 0.2328214429395778,
      "both_correct": 5,
      "ties": 0
    },
    {
      "accuracy": 0.1875,
      "nll": 0.7309114554460225,
      "brier": 0.2688166100825965,
      "both_correct": 0,
      "ties": 0
    },
    {
      "accuracy": 0.8125,
      "nll": 0.6586810039309983,
      "brier": 0.2328214429395778,
      "both_correct": 5,
      "ties": 0
    },
    {
      "accuracy": 0.1875,
      "nll": 0.7309114554460225,
      "brier": 0.2688166100825965,
      "both_correct": 0,
      "ties": 0
    }
  ]
}
```

## Reproduction and model/data card
Run node rank.cjs input.json > result.json. Coefficients and predictions in receipt.json. Input and labels from one ChatGPT session plus prior original development examples, no independent human annotation; exact prompt/answer order fixed; no real person or external work. GPT-6.2 product label, exact build/sampling unavailable for authored examples. Data rights for internal use only, public license review pending. No third-party download. Oogiri builder MIT does not extend to source data (https://github.com/CyberAgentAILab/oogiri-dataset-builder); HumorBench uses third-party captions (https://arxiv.org/abs/2507.21476); AAAI six dimensions separate from alignment (https://arxiv.org/abs/2511.09133). Research site source products/anicca-products/apps/landing/app/research/page.tsx inspected; publication OFF. Desktop Commander monthly quota explicitly paused; local environment lacks transformers/tokenizers/cache and DNS. No production changes. Next: independent native old/new same-model generations, untouched family splits and human blind pair/episode ratings; do not promote this ranker as humor or deploy.

## Negative result and limitations after inspecting frozen outputs
The trained ranker and untuned character overlap each selected 14/16 intended lines (both cues correct in 6/8 families). Trained NLL 0.603398 is worse than fixed overlap 0.493791; Brier 0.206042 worse than 0.159102. No promotion. Both fail thermostat's changed cue: numeric word overlap favors the stale line despite the correction; learned ranker also fails subtitle (absence of speech), while overlap fails archive (silence). Neither understands the meaning reliably. The no-cue model ties all 16; 50% is tie credit, not 8 actual selections. Six label-flip fits consist of only two distinct complementary masks repeated three times; do not report as six independent controls or compute a significance test. Candidate labels are authored, not preferences; 8 test families are distinct IDs from training but semantic overlap with full corpus not audited. No retuning on these examples. Future experiment should use independent semantic encoder or actual native LLM calls and independently judged paraphrase/negation contrasts. A new dedicated draft is used because the previous candidate tree PR #10193 was nonmergeable; no candidate was promoted into the tree.
