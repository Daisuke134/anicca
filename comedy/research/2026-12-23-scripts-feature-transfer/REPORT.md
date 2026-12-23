# Performer-disjoint linguistic-feature transfer
2026-12-23. PARTIAL / NO PROMOTION. Internal research; no new human data, no LLM inference or stage performance.

Source: Turano & Strapparava (LREC 2022), https://aclanthology.org/2022.lrec-1.558/ ; GPL-3.0 repository https://github.com/b-turano/scripts_dataset . Source transcripts originate from third parties; use existing numeric linguistic features/labels only, never train on or redistribute text, raw data, identity or social features, or weights. Publication OFF pending rights review. Group key used only for splitting, not as feature. This is a laughter-marker classification task, not individualized audience preference, fresh laughter, or causal humor quality.

**Failure and correction:** Initial prefix (1–8000) contained only negatives because CSV is label-sorted. Initial metrics and checkpoint are INVALID; -Infinity became null on serialization. Full 19138 physical lines subsequently obtained; explicit two-class checks per partition and finite-checkpoint guard added. Initial commit e10cd73bac3fb0949d75faf68b6bf3aa2bedd830 is retained as failure evidence only. Hyperparameters unchanged. This is a corrected exploratory evaluation, not a preregistered independent result.

Hypothesis: ambiguity, incongruity and specificity features improve transfer beyond phonetic features on held-out performers. Full source; unmatched performer IDs and invalid rows excluded. Group-hash split, fixed hyperparameters; dev not used for selection. Four matched logistic models: prior, phonetic, meaning-related, all. No word embeddings run; features are published precomputed numerical values. Same sample rows. Train-only normalization. 250 full-batch updates each; bootstrap test performer groups (1000), exploratory, no multiplicity correction. Source feature extraction may encode sample construction or reaction markers; not an exact paper replication. Performer alias matching heuristic, no full historic contamination audit.

```json
{
  "counts": {
    "rows": 18304,
    "groups": 67,
    "scripts": 88,
    "train": {
      "n": 10150,
      "groups": 40,
      "scripts": 53
    },
    "dev": {
      "n": 4001,
      "groups": 13,
      "scripts": 17
    },
    "test": {
      "n": 4153,
      "groups": 14,
      "scripts": 18
    }
  },
  "excluded": {
    "incomplete": 0,
    "unmatched": 833,
    "invalid": 0
  },
  "test": {
    "prior": {
      "n": 4153,
      "positive": 0.6010113171201541,
      "nll": 0.7047702242288864,
      "brier": 0.255806189929621,
      "acc": 0.3989886828798459,
      "auc": 0.5,
      "ece": 0.1265285584994464
    },
    "phonetic": {
      "n": 4153,
      "positive": 0.6010113171201541,
      "nll": 0.6308376005334859,
      "brier": 0.22170715531938687,
      "acc": 0.6388153142306766,
      "auc": 0.7025384247868406,
      "ece": 0.15334637692209213
    },
    "meaning": {
      "n": 4153,
      "positive": 0.6010113171201541,
      "nll": 0.6044431362420505,
      "brier": 0.20824495367746396,
      "acc": 0.701420659764026,
      "auc": 0.72731264410504,
      "ece": 0.10613945281315049
    },
    "all": {
      "n": 4153,
      "positive": 0.6010113171201541,
      "nll": 0.5927645532400164,
      "brier": 0.20349612055821856,
      "acc": 0.7093667228509511,
      "auc": 0.7319363365210528,
      "ece": 0.10325910162719867
    }
  },
  "diffs": {
    "meaning-phonetic": {
      "point": -0.026394464291435438,
      "ci": [
        -0.038921630885870966,
        -0.014635246064632183
      ]
    },
    "all-phonetic": {
      "point": -0.0380730472934695,
      "ci": [
        -0.05164236664097858,
        -0.028267185003576945
      ]
    },
    "all-prior": {
      "point": -0.11200567098886993,
      "ci": [
        -0.14573419234816223,
        -0.09143122824149048
      ]
    }
  }
}
```

Candidate S4: evaluate humor mechanisms on performer-disjoint samples, compare phonetic-only and meaning-related feature groups, freeze groups and report NLL/Brier/AUC and clustered uncertainty. Do not use audience identity or demographics as a shortcut. Do not infer stage laughter, personal utility, or skill promotion from classification. Preserve duo, human opening/ending, one beat, partner punchline ownership, real emergency exception. Dependencies S0/S1/S2/S3/S4; before promotion need fresh matched generation, fixed regression and independent audience/teacher evaluation. Chat lessons logged immediately as candidate evidence. Protected scripts unchanged. Exact skill main blob 2241937f20c334db8f95f79a0e1c80dc5817742f. Existing research site path verified; no website edit or public release.

Reproduce locally with Node: `node analyze.cjs SCRIPTS.csv comedians.csv [local-checkpoint.json]` after rights check; exact Git blob verification. This code was executed in JS isolate twice; standalone Node invocation not yet verified. No new compute spend.