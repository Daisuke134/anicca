# Targeted corrective feedback for Japanese duet comedy (development)
2026-12-22 JST. PARTIAL / NO PROMOTION.

## Hypothesis
Feedback should identify a specific failed constraint and preserve the character's causal mechanism and partner's reaction slot. Generic "make it funnier" may change an already valid beat. No-change and silence controls are necessary. A deliberately authored failure is NOT evidence that a model actually failed.

## Evidence
{
  "rows": 8,
  "roles": {
    "boke": 6,
    "tsukkomi": 2
  },
  "active": 7,
  "synthetic_failure_rows": 6,
  "no_change_controls": 2,
  "controls_preserved": 2,
  "mean_chars": {
    "draft": 25.333333333333332,
    "generic": 15.833333333333334,
    "revised": 20
  },
  "lengths": [
    {
      "id": "museum-label",
      "draft": 27,
      "generic": 16,
      "revised": 24
    },
    {
      "id": "ai-archive",
      "draft": 21,
      "generic": 17,
      "revised": 27
    },
    {
      "id": "ai-subscription",
      "draft": 20,
      "generic": 17,
      "revised": 22
    },
    {
      "id": "ai-plant",
      "draft": 10,
      "generic": 14,
      "revised": 23
    },
    {
      "id": "ai-invoice",
      "draft": 19,
      "generic": 13,
      "revised": 10
    },
    {
      "id": "ai-museum-audio",
      "draft": 55,
      "generic": 18,
      "revised": 14
    },
    {
      "id": "ai-stamp",
      "draft": 17,
      "generic": 17,
      "revised": 17
    },
    {
      "id": "ai-curtain",
      "draft": 0,
      "generic": 0,
      "revised": 0
    }
  ],
  "changed_revisions": 6
}

Single-chat authored original examples, not old/new independent generation. Generic alternatives are authored in the same context, not unbiased baselines. The author thinks the museum audio revision may be harder to understand ("耳に付ける休館日"); keep it as a negative/uncertain candidate, not a chosen DPO label. Museum label revision may be less physically coherent than generic. No independent judge or human preference. No hard-gate regression on fixed material. Code executed as JS function in chat runtime; Node CLI not executed. No open-weight model: Desktop Commander monthly limit; local torch available, transformers/tokenizers/model cache absent and HF DNS failed. No new paid compute, no external posts.

## Research
Pinninti et al., AACL-IJCNLP Nov 2026 https://aclanthology.org/2026.aacl-long.132/ reports corrective supervision of a GPT-2 generator; reproduction not performed. DICOMO 2026 Japanese manzai abstract https://tsys.jp/dicomo/2026/program/program_abst.html reports audience laughter improved while performer subjective ratings declined; separate partner agency from audience response. AAAI six dimensions https://arxiv.org/abs/2511.09133 and Oogiri-Master https://arxiv.org/abs/2512.21494 inform evaluation only. Oogiri builder https://github.com/CyberAgentAILab/oogiri-dataset-builder MIT does not transfer to source data; Humor-Bench https://github.com/ReubenNarad/Humor-Bench uses third-party works. No external examples collected. Site source path verified at products/anicca-products/apps/landing/app/research/page.tsx; publication OFF.

## Future matched experiment
Freeze base Skill + original prompt, model, token budget and seeds. Arms: direct generation, generic feedback, failure-specific feedback, shuffled feedback negative control; add equal-token neutral feedback and no-change cases. Same number of inference calls and identical draft per revision condition. Compare independent human six-axis and partner/episode measures; do not treat synthetic failure labels as humor preferences. Then SFT vs corrective SFT vs DPO only with cleared train data and separate scenario/author dev and sealed holdout. Stage start/stop, two-person default, telephone observation, no stolen punchline, real emergency override remain fixed. Record new authorized chat learning immediately. No promotion.
