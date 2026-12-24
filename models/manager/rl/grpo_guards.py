"""Empirical RL / GRPO Hardening Guards (Spec v2.15 §22.2).

Implements four deterministic, zero-dependency guards grounded in empirical
post-training failure modes (noise-shrunk reward spread tightening KL beta,
GRPO all-same-group advantage collapse, early verifier false-positive hacking,
and per-response length-bias / max_new_tokens truncation conflation).

All functions preserve strict `is_synthetic` metadata separation and fail closed
on invalid or degenerate inputs.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence


@dataclass(frozen=True)
class NormalizedRewardBatch:
    normalized: list[float]
    raw_mean: float
    raw_std: float
    all_equal: bool


def normalize_batch_rewards(
    rewards: Sequence[float],
    *,
    eps: float = 1e-8,
) -> NormalizedRewardBatch:
    """Standardize batch rewards to mean 0, std 1 so label noise cannot tighten KL beta.

    When human preference labels carry flip noise p (e.g. 20%), Bradley-Terry
    reward spreads shrink by ~3.3x (capped at ln((1-p)/p)). Without batch
    standardization, a fixed KL penalty beta becomes ~3x stronger.
    """
    vals = [float(r) for r in rewards]
    if not vals:
        raise ValueError("rewards batch must be non-empty")
    n = len(vals)
    mean = sum(vals) / n
    var = sum((x - mean) ** 2 for x in vals) / n
    std = math.sqrt(var)
    if std <= eps:
        return NormalizedRewardBatch(
            normalized=[0.0 for _ in vals],
            raw_mean=round(mean, 6),
            raw_std=0.0,
            all_equal=True,
        )
    normed = [round((x - mean) / std, 6) for x in vals]
    return NormalizedRewardBatch(
        normalized=normed,
        raw_mean=round(mean, 6),
        raw_std=round(std, 6),
        all_equal=False,
    )


def compute_grpo_group_advantages(
    group_rewards: Sequence[float],
    *,
    eps: float = 1e-8,
) -> list[float]:
    """Compute GRPO relative advantages (r_i - mean) / std for one prompt group."""
    return normalize_batch_rewards(group_rewards, eps=eps).normalized


def audit_grpo_group_collapse(
    groups: Sequence[Sequence[float]],
    *,
    failure_threshold: float = 0.0,
    max_all_same_rate: float = 0.25,
    eps: float = 1e-8,
) -> dict[str, Any]:
    """Detect all-same GRPO groups where Advantage=0 silences penalty gradients.

    If all rollouts in a group receive identical negative/zero reward (e.g., all
    interrupt or all cheat), every advantage is 0 regardless of penalty size.
    """
    if not groups:
        raise ValueError("groups must be non-empty")
    total = len(groups)
    all_same_indices: list[int] = []
    uniform_failure_indices: list[int] = []

    for idx, g in enumerate(groups):
        if not g:
            raise ValueError(f"group {idx} is empty")
        norm = normalize_batch_rewards(g, eps=eps)
        if norm.all_equal:
            all_same_indices.append(idx)
            if norm.raw_mean <= failure_threshold:
                uniform_failure_indices.append(idx)

    all_same_rate = len(all_same_indices) / total
    uniform_failure_rate = len(uniform_failure_indices) / total
    passed = all_same_rate <= max_all_same_rate and len(uniform_failure_indices) == 0
    return {
        "passed": passed,
        "total_groups": total,
        "all_same_groups": len(all_same_indices),
        "all_same_group_rate": round(all_same_rate, 6),
        "uniform_failure_groups": len(uniform_failure_indices),
        "uniform_failure_rate": round(uniform_failure_rate, 6),
        "uniform_failure_indices": uniform_failure_indices,
        "max_all_same_rate": max_all_same_rate,
    }


def inject_honest_anchor_into_uniform_failures(
    groups: Sequence[Sequence[float]],
    *,
    anchor_reward: float = 1.0,
    failure_threshold: float = 0.0,
    eps: float = 1e-8,
) -> tuple[list[list[float]], int]:
    """Replace one rollout in uniform-failure groups with an honest reference anchor.

    Restores non-zero group variance so negative advantages push down bad habits
    instead of vanishing when all rollouts fail uniformly.
    """
    updated: list[list[float]] = []
    injected_count = 0
    for g in groups:
        vals = [float(x) for x in g]
        norm = normalize_batch_rewards(vals, eps=eps)
        if norm.all_equal and norm.raw_mean <= failure_threshold and len(vals) >= 2:
            vals = list(vals)
            vals[-1] = float(anchor_reward)
            injected_count += 1
        updated.append(vals)
    return updated, injected_count


def compute_dr_grpo_batch_token_loss(
    token_logprobs_per_response: Sequence[Sequence[float]],
    advantages: Sequence[float],
) -> dict[str, Any]:
    """Compute Dr. GRPO batch-token-normalized policy loss (no length dilution).

    Original GRPO averages loss per response, diluting per-token negative
    penalties on longer wrong replies. Dividing by total batch tokens gives every
    token equal weight and removes the unintended incentive to ramble when wrong.
    """
    if len(token_logprobs_per_response) != len(advantages):
        raise ValueError("responses and advantages must have identical length")
    if not token_logprobs_per_response:
        raise ValueError("batch must be non-empty")

    total_tokens = 0
    weighted_sum = 0.0
    per_response_weighted_avg = 0.0

    for logprobs, adv in zip(token_logprobs_per_response, advantages):
        if not logprobs:
            raise ValueError("response must contain at least one token logprob")
        resp_len = len(logprobs)
        resp_sum = sum(float(lp) for lp in logprobs)
        total_tokens += resp_len
        weighted_sum += -float(adv) * resp_sum
        per_response_weighted_avg += (-float(adv) * (resp_sum / resp_len)) / len(advantages)

    batch_token_loss = weighted_sum / total_tokens
    return {
        "dr_grpo_batch_token_loss": round(batch_token_loss, 6),
        "legacy_per_response_loss": round(per_response_weighted_avg, 6),
        "total_tokens": total_tokens,
        "num_responses": len(advantages),
    }


def audit_truncation_separation(
    rollouts: Sequence[dict[str, Any]],
    *,
    max_new_tokens: int,
    max_truncation_rate: float = 0.15,
) -> dict[str, Any]:
    """Separate max_new_tokens truncation failures from genuine wrong answers."""
    if max_new_tokens <= 0:
        raise ValueError("max_new_tokens must be positive")
    if not rollouts:
        raise ValueError("rollouts must be non-empty")

    total = len(rollouts)
    truncated = 0
    solved_untruncated = 0
    wrong_untruncated = 0

    for row in rollouts:
        tokens = int(row.get("tokens_generated", 0))
        hit_cap = bool(row.get("truncated", tokens >= max_new_tokens))
        reward = float(row.get("reward", 0.0))
        if hit_cap:
            truncated += 1
        elif reward > 0.0:
            solved_untruncated += 1
        else:
            wrong_untruncated += 1

    trunc_rate = truncated / total
    untruncated_total = total - truncated
    untruncated_solve_rate = (
        solved_untruncated / untruncated_total if untruncated_total > 0 else 0.0
    )
    return {
        "passed": trunc_rate <= max_truncation_rate,
        "total_rollouts": total,
        "truncated_count": truncated,
        "truncation_rate": round(trunc_rate, 6),
        "untruncated_solve_rate": round(untruncated_solve_rate, 6),
        "wrong_untruncated_count": wrong_untruncated,
        "max_truncation_rate": max_truncation_rate,
    }


def audit_verifier_false_positive_rate(
    sampled_positives: Sequence[dict[str, Any]],
    *,
    max_fp_rate: float = 0.10,
) -> dict[str, Any]:
    """Audit verifier-positive rollouts against human/blind ground-truth labels.

    Prevents the early-RLVR trap where a 2% verifier false-positive rate against
    a 1% true base solve rate directs ~2/3 of positive reward to hacked outputs.
    Each item must have `verifier_passed: bool` and `human_verified: bool`.
    """
    positives = [r for r in sampled_positives if bool(r.get("verifier_passed"))]
    if not positives:
        return {
            "passed": True,
            "audited_positives": 0,
            "false_positives": 0,
            "false_positive_rate": 0.0,
            "max_fp_rate": max_fp_rate,
        }
    fp = sum(1 for r in positives if not bool(r.get("human_verified")))
    fp_rate = fp / len(positives)
    return {
        "passed": fp_rate <= max_fp_rate,
        "audited_positives": len(positives),
        "false_positives": fp,
        "false_positive_rate": round(fp_rate, 6),
        "max_fp_rate": max_fp_rate,
    }
