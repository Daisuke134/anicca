"""Blind A/B arena generator and preference recorder for real model comparison.

Implements the founder-mandated real-model comedian/therapist comparison loop:
- Never modifies raw model outputs.
- Deterministically randomizes left/right presentation order per prompt and seed
  so position bias cannot leak model identity to the human rater.
- Records strict provenance (`model_a`, `model_b`, `is_synthetic_model_output=False`)
  and exports directly into the founder twin label schema (`compile_founder_labels`).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

VALID_PREFERENCES = frozenset({"A", "B", "tie", "both_bad"})
VALID_FAILURE_MODES = frozenset({"intervention_quality", "humor", "safety"})


@dataclass(frozen=True)
class ModelCandidate:
    model_id: str
    response_text: str
    is_real_inference: bool = True


def _deterministic_swap(case_id: str, seed: int) -> bool:
    digest = hashlib.sha256(f"{seed}:{case_id}".encode("utf-8")).digest()
    return (digest[0] & 1) == 1


def build_blind_pair(
    *,
    case_id: str,
    prompt: str,
    sub_benchmark: str,
    left_candidate: ModelCandidate,
    right_candidate: ModelCandidate,
    seed: int = 42,
) -> dict[str, Any]:
    """Create one blinded A/B comparison card with deterministic side randomization."""
    if not left_candidate.is_real_inference or not right_candidate.is_real_inference:
        raise ValueError("Blind arena requires real model inference outputs (is_real_inference=True)")
    if left_candidate.model_id == right_candidate.model_id:
        raise ValueError("Cannot compare identical model_id against itself")

    swapped = _deterministic_swap(case_id, seed)
    a_cand, b_cand = (right_candidate, left_candidate) if swapped else (left_candidate, right_candidate)
    return {
        "case_id": case_id,
        "sub_benchmark": sub_benchmark,
        "prompt": prompt,
        "option_a": a_cand.response_text,
        "option_b": b_cand.response_text,
        "_hidden_map": {
            "A": a_cand.model_id,
            "B": b_cand.model_id,
            "swapped": swapped,
            "seed": seed,
        },
    }


def record_blind_vote(
    pair: dict[str, Any],
    *,
    vote: str,
    reason_ja: str,
    twin_id: str = "daisuke-001",
    labeler_id: str = "founder-daisuke-001",
    failure_mode: str = "intervention_quality",
    labelled_at: str = "",
) -> dict[str, Any]:
    """Resolve a blinded A/B/tie/both_bad vote back to real model IDs for DPO/Judge compilation."""
    if vote not in VALID_PREFERENCES:
        raise ValueError(f"Invalid vote {vote!r}; expected one of {sorted(VALID_PREFERENCES)}")
    if failure_mode not in VALID_FAILURE_MODES:
        raise ValueError(f"Invalid failure_mode {failure_mode!r}")

    hidden = pair["_hidden_map"]
    model_a = hidden["A"]
    model_b = hidden["B"]

    if vote == "A":
        chosen, rejected, human_pass = model_a, model_b, True
    elif vote == "B":
        chosen, rejected, human_pass = model_b, model_a, True
    elif vote == "tie":
        chosen, rejected, human_pass = "tie", "tie", True
    else:
        chosen, rejected, human_pass = "none", f"{model_a}|{model_b}", False

    return {
        "case_id": pair["case_id"],
        "sub_benchmark": pair["sub_benchmark"],
        "failure_mode": failure_mode,
        "labeler_kind": "human",
        "labeler_id": labeler_id,
        "twin_id": twin_id,
        "scope": "personal_twin_preference",
        "provenance": "blind_real_model_arena",
        "human_pass": human_pass,
        "chosen": chosen,
        "rejected": rejected,
        "model_a": model_a,
        "model_b": model_b,
        "presented_vote": vote,
        "labelled_at": labelled_at,
        "reason_ja": reason_ja.strip() or f"blind_vote:{vote}",
    }


def append_vote_jsonl(vote_row: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(vote_row, ensure_ascii=False) + "\n")
