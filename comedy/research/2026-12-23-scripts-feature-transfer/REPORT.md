# Performer-disjoint linguistic-feature transfer
2026-12-23. PARTIAL / NO PROMOTION. Internal research; no new human data, no LLM inference or stage performance.

Source: Turano & Strapparava (LREC 2022), https://aclanthology.org/2022.lrec-1.558/ ; GPL-3.0 repository https://github.com/b-turano/scripts_dataset . Source transcripts originate from third parties; use existing numeric linguistic features/labels only, never train on or redistribute text, raw data, identity or social features, or weights. Publication OFF pending rights review. Group key used only for splitting, not as feature. This is a laughter-marker classification task, not individualized audience preference, fresh laughter, or causal humor quality.

Hypothesis: ambiguity, incongruity and specificity features improve transfer beyond phonetic features on held-out performers. Frozen first 8000 physical lines; last partial show removed; unmatched performer IDs and invalid rows excluded. Group-hash split, fixed hyperparameters; dev not used for selection. Four matched logistic models: prior, phonetic, meaning-related, all. No word embeddings run; features are published precomputed numerical values. Same sample rows. Train-only normalization. 250 full-batch updates each; bootstrap test performer groups (1000), exploratory, no multiplicity correction. Source feature extraction may encode sample construction or reaction markers; not an exact paper replication. No full historic contamination audit.

```json
{
  "counts": {
    "rows": 7719,
    "groups": 53,
    "scripts": 73,
    "train": {
      "n": 4404,
      "groups": 31,
      "scripts": 44
    },
    "dev": {
      "n": 2036,
      "groups": 11,
      "scripts": 14
    },
    "test": {
      "n": 1279,
      "groups": 11,
      "scripts": 15
    }
  },
  "excluded": {
    "incomplete": 32,
    "unmatched": 248,
    "invalid": 0
  },
  "test": {
    "prior": {
      "n": 1279,
      "positive": 0,
      "nll": 0.6931471805599231,
      "brier": 0.25,
      "acc": 0,
      "auc": null,
      "ece": 0.5
    },
    "phonetic": {
      "n": 1279,
      "positive": 0,
      "nll": 0.6931471805599231,
      "brier": 0.25,
      "acc": 0,
      "auc": null,
      "ece": 0.5
    },
    "meaning": {
      "n": 1279,
      "positive": 0,
      "nll": 0.6931471805599231,
      "brier": 0.25,
      "acc": 0,
      "auc": null,
      "ece": 0.5
    },
    "all": {
      "n": 1279,
      "positive": 0,
      "nll": 0.6931471805599231,
      "brier": 0.25,
      "acc": 0,
      "auc": null,
      "ece": 0.5
    }
  },
  "diffs": {
    "meaning-phonetic": {
      "point": 0,
      "ci": [
        0,
        0
      ]
    },
    "all-phonetic": {
      "point": 0,
      "ci": [
        0,
        0
      ]
    },
    "all-prior": {
      "point": 0,
      "ci": [
        0,
        0
      ]
    }
  }
}
```

Candidate S4: evaluate humor mechanisms on performer-disjoint samples, compare phonetic-only and meaning-related feature groups, freeze groups and report NLL/Brier/AUC and clustered uncertainty. Do not use audience identity or demographics as a shortcut. Do not infer stage laughter, personal utility, or skill promotion from classification. Preserve duo, human opening/ending, one beat, partner punchline ownership, real emergency exception. Dependencies S0/S1/S2/S3/S4; before promotion need fresh matched generation, fixed regression and independent audience/teacher evaluation. Chat lessons logged immediately as candidate evidence. Protected scripts unchanged. Exact skill main blob 2241937f20c334db8f95f79a0e1c80dc5817742f. Existing research site path verified; no website edit or public release.

Reproduce locally with Node: `node analyze.cjs SCRIPTS.csv comedians.csv [local-checkpoint.json]` after rights check; exact Git blob verification. This code was executed in JS isolate twice; standalone Node invocation not yet verified. No new compute spend.