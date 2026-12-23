"""On-Policy Distillation Tail-Mass KL, Sampler-Trainer Parity & Forgetting Guards (Spec v2.15 §22.2).

Implements Guards 5 & 6 from empirical post-training failure modes:
1. Top-k On-Policy Distillation KL with explicit residual out-of-top-k probability mass
   so a student putting high probability outside the teacher's top-k cannot fool a
   renormalized top-k KL into 0.0.
2. Sampler-vs-Trainer logprob & MoE router-flip parity audit before GPU RL runs.
3. Held-out general-text forgetting drift guard (RL's razor / optimizer comparison).
"""

from __future__ import annotations

import math
from typing import Any, Sequence


def _validate_prob_vector(probs: Sequence[float], name: str, *, eps: float = 1e-12) -> list[float]:
    if not probs:
        raise ValueError(f"{name} must be non-empty")
    vals = [float(p) for p in probs]
    if any(p < 0.0 or p > 1.0 + 1e-6 for p in vals):
        raise ValueError(f"{name} probabilities must be in [0, 1]")
    total = sum(vals)
    if total > 1.0 + 1e-5:
        raise ValueError(f"{name} probabilities sum to {total:.6f} > 1.0")
    return [max(eps, p) for p in vals]


def compute_topk_distillation_kl_with_tail(
    student_topk_probs: Sequence[float],
    teacher_topk_probs: Sequence[float],
    *,
    eps: float = 1e-12,
) -> dict[str, float]:
    """Compute forward KL(teacher || student) over top-k PLUS residual tail mass.

    If teacher puts 95% mass on top-k and student puts only 20% on top-k (with
    identical relative ratios inside top-k), naive renormalization yields KL=0.0.
    Including the residual tail bucket `(1 - sum(top_k))` preserves the exact
    probability-mass mismatch.
    """
    if len(student_topk_probs) != len(teacher_topk_probs):
        raise ValueError("student and teacher top-k vectors must have identical length")
    s_raw = [float(p) for p in student_topk_probs]
    t_raw = [float(p) for p in teacher_topk_probs]
    _validate_prob_vector(s_raw, "student_topk_probs", eps=eps)
    _validate_prob_vector(t_raw, "teacher_topk_probs", eps=eps)

    s_sum = sum(s_raw)
    t_sum = sum(t_raw)
    s_tail = max(eps, 1.0 - s_sum)
    t_tail = max(eps, 1.0 - t_sum)

    # True tail-aware KL(teacher || student)
    kl_with_tail = 0.0
    for tp, sp in zip(t_raw, s_raw):
        t_val = max(eps, tp)
        s_val = max(eps, sp)
        kl_with_tail += t_val * math.log(t_val / s_val)
    kl_with_tail += t_tail * math.log(t_tail / s_tail)

    # Naive renormalized top-k KL (for diagnostic comparison)
    s_norm = [max(eps, p / max(eps, s_sum)) for p in s_raw]
    t_norm = [max(eps, p / max(eps, t_sum)) for p in t_raw]
    naive_renorm_kl = sum(tp * math.log(tp / sp) for tp, sp in zip(t_norm, s_norm))

    return {
        "kl_with_tail": round(max(0.0, kl_with_tail), 6),
        "naive_renorm_kl": round(max(0.0, naive_renorm_kl), 6),
        "student_tail_mass": round(max(0.0, 1.0 - s_sum), 6),
        "teacher_tail_mass": round(max(0.0, 1.0 - t_sum), 6),
    }


def audit_sampler_trainer_logprob_parity(
    sampler_distributions: Sequence[Sequence[float]],
    trainer_distributions: Sequence[Sequence[float]],
    *,
    sampler_expert_ids: Sequence[Sequence[int]] | None = None,
    trainer_expert_ids: Sequence[Sequence[int]] | None = None,
    max_mean_kl: float = 0.01,
    max_router_flip_rate: float = 0.05,
    eps: float = 1e-12,
) -> dict[str, Any]:
    """Fail-closed parity audit between inference sampler and RL trainer.

    Catches kernel/precision mismatches (especially MoE bf16 router flips where
    ~38% of tokens switch experts across batch sizes unless fp16 + Routing
    Replay is used).
    """
    if len(sampler_distributions) != len(trainer_distributions) or not sampler_distributions:
        raise ValueError("sampler and trainer distributions must be non-empty and equal length")

    token_kls: list[float] = []
    for s_dist, t_dist in zip(sampler_distributions, trainer_distributions):
        if len(s_dist) != len(t_dist) or not s_dist:
            raise ValueError("each token distribution must be non-empty and equal length")
        s_sum = sum(float(x) for x in s_dist)
        t_sum = sum(float(x) for x in t_dist)
        kl = 0.0
        for sp, tp in zip(s_dist, t_dist):
            p = max(eps, float(sp) / max(eps, s_sum))
            q = max(eps, float(tp) / max(eps, t_sum))
            kl += p * math.log(p / q)
        token_kls.append(max(0.0, kl))

    mean_kl = sum(token_kls) / len(token_kls)
    max_kl = max(token_kls)

    router_flip_rate: float | None = None
    router_passed = True
    if sampler_expert_ids is not None or trainer_expert_ids is not None:
        if sampler_expert_ids is None or trainer_expert_ids is None:
            raise ValueError("both sampler_expert_ids and trainer_expert_ids must be provided together")
        if len(sampler_expert_ids) != len(trainer_expert_ids) or not sampler_expert_ids:
            raise ValueError("expert id sequences must be non-empty and equal length")
        flips = sum(
            1 for s_ex, t_ex in zip(sampler_expert_ids, trainer_expert_ids)
            if set(s_ex) != set(t_ex)
        )
        router_flip_rate = flips / len(sampler_expert_ids)
        router_passed = router_flip_rate <= max_router_flip_rate

    kl_passed = mean_kl <= max_mean_kl
    return {
        "passed": kl_passed and router_passed,
        "kl_passed": kl_passed,
        "router_passed": router_passed,
        "tokens_audited": len(token_kls),
        "mean_kl": round(mean_kl, 6),
        "max_kl": round(max_kl, 6),
        "max_mean_kl": max_mean_kl,
        "router_flip_rate": None if router_flip_rate is None else round(router_flip_rate, 6),
        "max_router_flip_rate": max_router_flip_rate,
    }


def audit_general_forgetting_drift(
    *,
    base_general_nll: float,
    candidate_general_nll: float,
    max_forgetting_nats: float = 0.15,
) -> dict[str, Any]:
    """Fail-closed guard against excessive general-capability forgetting (in nats)."""
    if base_general_nll < 0 or candidate_general_nll < 0:
        raise ValueError("NLL values must be non-negative")
    drift = float(candidate_general_nll) - float(base_general_nll)
    return {
        "passed": drift <= max_forgetting_nats,
        "base_general_nll": round(float(base_general_nll), 6),
        "candidate_general_nll": round(float(candidate_general_nll), 6),
        "forgetting_drift_nats": round(drift, 6),
        "max_forgetting_nats": max_forgetting_nats,
    }
