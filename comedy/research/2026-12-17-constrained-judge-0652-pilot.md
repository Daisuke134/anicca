# Constrained judge decoding (2026-12-17 JST)
Exploratory dev; no promotion. Ollama structured outputs (2024-12-06 https://ollama.com/blog/structured-outputs) provide JSON schema constraints. Compare free JSON generation and schema enum with identical messages and 32-token budget; both orientations, two installed checkpoints. Four reused and four new authored structural anchors; three new generated control/candidate pairs. Gold author-defined, not human humor preference. Strict JSON parser rejects any extra text; no post-hoc extraction. Same prompt has legacy single-character instruction followed by explicit JSON instruction in both arms, a possible conflict; no inference about pure unconstrained model reasoning. Format enforcement is not calibration. New cues audited for exact lexical duplicates before inference; no semantic or pretraining audit. Qwen3 judges own generation; not independent. Fixed router test only trusted metadata. No new learning, reward labels, active skill edits, protected script edits, raw publication or research-site deployment.

{
  "qwen3:4b-instruct-2507-q4_K_M free reused_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 1,
      "T": 1,
      "INVALID": 0,
      "UNSTABLE": 2
    },
    "anchor_correct": 2
  },
  "qwen3:4b-instruct-2507-q4_K_M free new_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 0,
      "T": 1,
      "INVALID": 0,
      "UNSTABLE": 3
    },
    "anchor_correct": 1
  },
  "qwen3:4b-instruct-2507-q4_K_M free new_generated_dev": {
    "n": 3,
    "valid_calls": 6,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 1,
      "T": 0,
      "INVALID": 0,
      "UNSTABLE": 2
    },
    "anchor_correct": null
  },
  "qwen3:4b-instruct-2507-q4_K_M enum reused_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 1,
      "T": 1,
      "INVALID": 0,
      "UNSTABLE": 2
    },
    "anchor_correct": 2
  },
  "qwen3:4b-instruct-2507-q4_K_M enum new_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 0,
      "T": 1,
      "INVALID": 0,
      "UNSTABLE": 3
    },
    "anchor_correct": 1
  },
  "qwen3:4b-instruct-2507-q4_K_M enum new_generated_dev": {
    "n": 3,
    "valid_calls": 6,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 1,
      "T": 0,
      "INVALID": 0,
      "UNSTABLE": 2
    },
    "anchor_correct": null
  },
  "qwen2.5:1.5b free reused_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "anchor_correct": 1
  },
  "qwen2.5:1.5b free new_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "anchor_correct": 1
  },
  "qwen2.5:1.5b free new_generated_dev": {
    "n": 3,
    "valid_calls": 6,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 3,
      "T": 0,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "anchor_correct": null
  },
  "qwen2.5:1.5b enum reused_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "anchor_correct": 1
  },
  "qwen2.5:1.5b enum new_anchor": {
    "n": 4,
    "valid_calls": 8,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 0,
      "T": 4,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "anchor_correct": 1
  },
  "qwen2.5:1.5b enum new_generated_dev": {
    "n": 3,
    "valid_calls": 6,
    "length_stops": 0,
    "counts": {
      "A": 0,
      "B": 3,
      "T": 0,
      "INVALID": 0,
      "UNSTABLE": 0
    },
    "anchor_correct": null
  }
}
