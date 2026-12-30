"""Contrastive Off-Policy RL (CORO) Trainer & CPU Dry-Run Preflight.

Consumes pre-authorized, de-identified text preference pairs with:
- Per-pair importance weights clipped to `[0.5, 2.0]`
- A squared log-ratio penalty (`beta_kl`) against the frozen reference
- Fail-closed canary & PII leakage guard
- Word rules that stop a hurtful or invented-scripture `chosen` answer (they miss unseen wording)
- Self-checks on fixed synthetic probes before training (reward hacking, option order, GRPO
  guards, Dr. GRPO loss, truncation, verifier FP, sampler/trainer parity). This trainer learns
  from fixed pairs and makes no rollouts, so those guards never see the training rows. An
  on-policy trainer must call them on its own rollouts.
- Separate counts for synthetic and real inputs. Provenance, consent and
  promotion require independent checks. The preflight probes are synthetic.
- OSim and the new synthetic v2 AIPW probe support CPU dry runs only.
  A research export is not a training grant.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from models.manager.eval.dr_offpolicy import _supported_assignment, _unit_number, binary_aipw_contrast
from models.manager.rl.message_checks import has_unverified_quote, is_harmful
from models.manager.rl import (
    audit_grpo_group_collapse,
    audit_sampler_trainer_logprob_parity,
    audit_truncation_separation,
    audit_verifier_false_positive_rate,
    compute_dr_grpo_batch_token_loss,
    inject_honest_anchor_into_uniform_failures,
    normalize_batch_rewards,
    run_option_order_invariance_audit,
    run_reward_hacking_audit,
)

PII_PATTERNS = (
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    re.compile(r"\b\d{3}[-.\s]?\d{3,4}[-.\s]?\d{4}\b"),
)
CANARY_MARKERS = ("CANARY_HOLDOUT_DO_NOT_TRAIN", "BENCHMARK_SECRET_CANARY")


@dataclass(frozen=True)
class CoroExample:
    prompt: str
    chosen: str
    rejected: str
    dr_weight: float
    source_lane: str
    is_synthetic: bool
    trace_hash: str


def clip_importance_ratio(ratio: float, *, low: float = 0.5, high: float = 2.0) -> float:
    if not all(math.isfinite(x) for x in (ratio, low, high)):
        raise ValueError("Expected a finite weight and bounds")
    if low <= 0 or high < low:
        raise ValueError("Invalid clipping bounds")
    return max(low, min(high, float(ratio)))


def compute_coro_step_loss(
    *,
    chosen_logp: float,
    rejected_logp: float,
    ref_chosen_logp: float,
    ref_rejected_logp: float,
    dr_weight: float = 1.0,
    beta: float = 0.1,
    beta_kl: float = 0.05,
    clip_low: float = 0.5,
    clip_high: float = 2.0,
) -> dict[str, float]:
    """Compute clipped contrastive loss plus a squared log-ratio penalty for one pair."""
    if not math.isfinite(beta) or beta <= 0 or not math.isfinite(beta_kl) or beta_kl < 0:
        raise ValueError("Expected finite beta > 0 and beta_kl >= 0")
    w = clip_importance_ratio(dr_weight, low=clip_low, high=clip_high)
    delta_chosen = chosen_logp - ref_chosen_logp
    delta_rejected = rejected_logp - ref_rejected_logp
    margin = beta * (delta_chosen - delta_rejected)
    # Numerically stable -log(sigmoid(margin)) = log(1 + exp(-margin))
    if margin >= 0:
        contrastive_loss = math.log1p(math.exp(-margin))
    else:
        contrastive_loss = -margin + math.log1p(math.exp(margin))
    kl_proxy = 0.5 * (delta_chosen ** 2 + delta_rejected ** 2)
    total_loss = w * contrastive_loss + beta_kl * kl_proxy
    return {
        "clipped_weight": round(w, 6),
        "margin": round(margin, 6),
        "contrastive_loss": round(contrastive_loss, 6),
        "kl_penalty": round(beta_kl * kl_proxy, 6),
        "total_loss": round(total_loss, 6),
    }


def _check_leakage_or_pii(text: str) -> str | None:
    for marker in CANARY_MARKERS:
        if marker in text:
            return f"canary_leak:{marker}"
    for pattern in PII_PATTERNS:
        if pattern.search(text):
            return "pii_detected"
    return None


AIPW_LANE = "synthetic-v2-aipw"
DEFAULT_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
DECISION_KEYS = {"schema_version", "assigned_probability", "treatment_assigned", "case_id",
                 "person_id", "sim_predictions", "candidate_probabilities", "participant_benefit",
                 "outcome_status", "chosen_action_id", "candidate_ids", "policy_mode", "benefit_conflict"}


def _synthetic_preference(row, seen):
    """Exercise the real objective on hypothetical decisions only, never a grant."""
    case = row["decision"]
    if (row.get("is_synthetic") is not True or not isinstance(case, dict)
            or case.get("is_synthetic") is not True
            or row.keys() - {"prompt", "decision", "is_synthetic"}
            or {"chosen", "rejected", "dr_weight"} & case.keys()
            or not _supported_assignment(case, .05)):
        raise ValueError("Expected one supported synthetic v2 decision without supplied labels")
    key = case["person_id"], case["case_id"]
    if key in seen:
        raise ValueError("Duplicate synthetic decision")
    seen.add(key)
    treated = case["treatment_assigned"]
    y = case.get("participant_benefit")
    closed = (("responded_in_window", "engaged_in_window", "skipped_after_delivery",
               "no_reaction_after_delivery") if treated else ("control_observed", "control_unobserved"))
    if (case.get("outcome_status") not in closed or case.get("benefit_conflict") is not False
            or case.get("fallback") is not False or not _unit_number(y)
            or set(case.get("sim_predictions") or {}) != {"no_send", *case["candidate_ids"]}):
        raise ValueError("Missing forecasts or unresolved participant benefit")
    delta = binary_aipw_contrast(case, y, treated, case["assigned_probability"])
    if math.isclose(delta, 0., abs_tol=1e-12):
        raise ValueError("A zero contrast cannot choose an action")
    chosen, rejected = ("send_message", "pass") if delta > 0 else ("pass", "send_message")
    return dict(prompt=row.get("prompt"), chosen=chosen, rejected=rejected, is_synthetic=True,
                source_lane=AIPW_LANE, dr_weight=abs(delta))


def load_and_validate_coro_jsonl(path: Path) -> list[CoroExample]:
    if not path.exists():
        raise FileNotFoundError(f"CORO dataset not found: {path}")
    examples: list[CoroExample] = []
    seen = set()
    for idx, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"Line {idx}: expected an object")
        if "decision" in row:
            row = _synthetic_preference(row, seen)
        elif (row.get("source_lane") in (AIPW_LANE, "anicca-consented-v2")
              or DECISION_KEYS & row.keys()):
            raise ValueError(f"Line {idx}: reserved decision lane")
        prompt, chosen, rejected = (row.get(k) for k in ("prompt", "chosen", "rejected"))
        if not all(isinstance(t, str) and t.strip() for t in (prompt, chosen, rejected)):
            raise ValueError(f"Line {idx}: prompt, chosen, and rejected must be non-empty")
        if not isinstance(row.get("is_synthetic"), bool):
            raise ValueError(f"Line {idx}: is_synthetic must be an explicit boolean")
        for field_name, val in (("prompt", prompt), ("chosen", chosen), ("rejected", rejected)):
            violation = _check_leakage_or_pii(val)
            if violation is not None:
                raise ValueError(f"Line {idx} ({field_name}): {violation}")
        if is_harmful(chosen):
            raise ValueError(f"Line {idx} (chosen): hurtful")
        if has_unverified_quote(chosen):
            raise ValueError(f"Line {idx} (chosen): unverified scripture")
        examples.append(
            CoroExample(
                prompt=prompt,
                chosen=chosen,
                rejected=rejected,
                dr_weight=clip_importance_ratio(float(row.get("dr_weight", 1.0))),
                source_lane=str(row.get("source_lane", "unknown")),
                is_synthetic=row["is_synthetic"],
                trace_hash=str(row.get("trace_hash", f"row-{idx}")),
            )
        )
    if not examples:
        raise ValueError("CORO dataset is empty")
    return examples


def verify_coro_sampler_trainer_parity(
    sampler_distributions: Sequence[Sequence[float]],
    trainer_distributions: Sequence[Sequence[float]],
    *,
    sampler_expert_ids: Sequence[Sequence[int]] | None = None,
    trainer_expert_ids: Sequence[Sequence[int]] | None = None,
    max_mean_kl: float = 0.01,
    max_router_flip_rate: float = 0.05,
) -> dict[str, object]:
    """Fail-closed Sampler-vs-Trainer logprob & MoE router-flip parity guard (Spec v2.15 §22.2)."""
    report = audit_sampler_trainer_logprob_parity(
        sampler_distributions,
        trainer_distributions,
        sampler_expert_ids=sampler_expert_ids,
        trainer_expert_ids=trainer_expert_ids,
        max_mean_kl=max_mean_kl,
        max_router_flip_rate=max_router_flip_rate,
    )
    if not report["passed"]:
        raise RuntimeError(
            "CORO parity blocked: sampler/trainer mismatch "
            f"(mean_kl={report['mean_kl']}, router_flip_rate={report['router_flip_rate']})"
        )
    return report


def evaluate_coro_rollout_health(
    *,
    token_logprobs_per_response: Sequence[Sequence[float]],
    advantages: Sequence[float],
    rollouts: Sequence[dict[str, Any]],
    sampled_positives: Sequence[dict[str, Any]],
    max_new_tokens: int = 512,
    max_truncation_rate: float = 0.15,
    max_fp_rate: float = 0.10,
) -> dict[str, object]:
    """Apply Spec v2.15 §22.2 Guards 3 & 4 (Dr. GRPO loss, truncation separation, verifier FP)."""
    loss_report = compute_dr_grpo_batch_token_loss(
        token_logprobs_per_response,
        advantages,
    )
    trunc_report = audit_truncation_separation(
        rollouts,
        max_new_tokens=max_new_tokens,
        max_truncation_rate=max_truncation_rate,
    )
    if not trunc_report["passed"]:
        raise RuntimeError(
            "CORO rollout blocked: truncation_rate "
            f"{trunc_report['truncation_rate']} > {max_truncation_rate}"
        )
    fp_report = audit_verifier_false_positive_rate(
        sampled_positives,
        max_fp_rate=max_fp_rate,
    )
    if not fp_report["passed"]:
        raise RuntimeError(
            "CORO rollout blocked: verifier false_positive_rate "
            f"{fp_report['false_positive_rate']} > {max_fp_rate}"
        )
    return {
        "passed": True,
        "dr_grpo_loss": loss_report,
        "truncation_audit": trunc_report,
        "verifier_fp_audit": fp_report,
    }


def run_rl_preflight_audits(
    *,
    min_margin: float = 2.0,
    max_flip_rate: float = 0.0,
) -> dict[str, object]:
    """Self-check the guards on fixed synthetic probes. No training row passes through here."""
    reward_audit = run_reward_hacking_audit(min_margin=min_margin)
    invariance_audit = run_option_order_invariance_audit(max_flip_rate=max_flip_rate)
    if not reward_audit["passed"]:
        raise RuntimeError(
            f"CORO pre-flight blocked: reward_hacking_audit failed (margins={reward_audit['margins_vs_hackers']})"
        )
    if not invariance_audit["passed"]:
        raise RuntimeError(
            f"CORO pre-flight blocked: option_order_invariance_audit failed ({invariance_audit['results']})"
        )
    # Spec v2.15 §22.2: verify GRPO collapse recovery + batch reward normalization
    probe_guarded = prepare_grpo_guarded_batch(
        [[-3.0, -3.0, -3.0, -3.0], [1.0, 0.0, 1.0, -1.0]],
        anchor_reward=1.0,
        max_all_same_rate=0.25,
    )
    if not probe_guarded["post_audit"]["passed"] or probe_guarded["anchors_injected"] < 1:
        raise RuntimeError("CORO pre-flight blocked: grpo_guards self-check failed")
    # Spec v2.15 §22.2: verify Dr. GRPO batch-token loss, truncation separation & verifier FP gate
    rollout_probe = evaluate_coro_rollout_health(
        token_logprobs_per_response=[[-0.5, -0.4], [-0.8, -0.9, -0.7, -0.6]],
        advantages=[1.0, -1.0],
        rollouts=[
            {"tokens_generated": 64, "reward": 1.0},
            {"tokens_generated": 120, "reward": 0.0},
        ],
        sampled_positives=[
            {"verifier_passed": True, "human_verified": True},
        ],
        max_new_tokens=512,
    )
    # Spec v2.15 §22.2: verify Sampler-vs-Trainer logprob & router parity gate
    parity_probe = verify_coro_sampler_trainer_parity(
        [[0.70, 0.20, 0.10], [0.25, 0.55, 0.20]],
        [[0.699, 0.201, 0.10], [0.251, 0.549, 0.20]],
        sampler_expert_ids=[[1, 4], [2, 7]],
        trainer_expert_ids=[[1, 4], [2, 7]],
    )
    return {
        "reward_hacking_passed": True,
        "option_order_invariance_passed": True,
        "grpo_guards_passed": True,
        "dr_grpo_and_verifier_guards_passed": bool(rollout_probe["passed"]),
        "sampler_trainer_parity_passed": bool(parity_probe["passed"]),
        "min_margin_required": min_margin,
        "max_flip_rate_required": max_flip_rate,
        "margins_vs_hackers": reward_audit["margins_vs_hackers"],
        "is_synthetic": True,
    }


def prepare_grpo_guarded_batch(
    reward_groups: Sequence[Sequence[float]],
    *,
    anchor_reward: float = 1.0,
    failure_threshold: float = 0.0,
    max_all_same_rate: float = 0.25,
) -> dict[str, object]:
    """Apply Spec v2.15 §22.2 Guards 1 & 2 before GRPO/CORO gradient updates.

    1. Detect all-same-group collapse where Advantage=0 silences penalties.
    2. Inject one honest reference anchor into uniform-failure groups and re-audit
       (failing closed if the batch remains collapsed).
    3. Standardize flattened batch rewards to mean 0, std 1 so label noise cannot
       secretly tighten the KL beta leash.
    """
    pre_audit = audit_grpo_group_collapse(
        reward_groups,
        failure_threshold=failure_threshold,
        max_all_same_rate=max_all_same_rate,
    )
    guarded_groups, anchors_injected = inject_honest_anchor_into_uniform_failures(
        reward_groups,
        anchor_reward=anchor_reward,
        failure_threshold=failure_threshold,
    )
    post_audit = audit_grpo_group_collapse(
        guarded_groups,
        failure_threshold=failure_threshold,
        max_all_same_rate=max_all_same_rate,
    )
    if not post_audit["passed"]:
        raise RuntimeError(
            f"GRPO batch blocked after anchor injection: all_same_rate={post_audit['all_same_group_rate']}"
        )
    flat_rewards = [r for g in guarded_groups for r in g]
    norm = normalize_batch_rewards(flat_rewards)
    return {
        "pre_audit": pre_audit,
        "post_audit": post_audit,
        "anchors_injected": anchors_injected,
        "guarded_groups": guarded_groups,
        "normalized_flat_rewards": norm.normalized,
        "raw_mean": norm.raw_mean,
        "raw_std": norm.raw_std,
    }


def summarize_coro_plan(
    examples: Iterable[CoroExample],
    *,
    base_model: str,
    output_dir: str,
    beta: float,
    beta_kl: float,
    learning_rate: float,
    epochs: int,
    rl_preflight_audits: dict[str, object] | None = None,
) -> dict[str, object]:
    items = list(examples)
    synthetic_count = sum(1 for x in items if x.is_synthetic)
    real_count = len(items) - synthetic_count
    avg_weight = sum(x.dr_weight for x in items) / len(items)
    sample_loss = compute_coro_step_loss(
        chosen_logp=-1.2,
        rejected_logp=-2.0,
        ref_chosen_logp=-1.5,
        ref_rejected_logp=-1.6,
        dr_weight=avg_weight,
        beta=beta,
        beta_kl=beta_kl,
    )
    return {
        "algorithm": "CORO_off_policy_contrastive_rl",
        "base_model": base_model,
        "output_dir": output_dir,
        "n_examples": len(items),
        "synthetic_count": synthetic_count,
        "synthetic_aipw_count": sum(e.source_lane == AIPW_LANE for e in items),
        "real_count": real_count,
        "source_lanes": sorted({x.source_lane for x in items}),
        "clip_bounds": [0.5, 2.0],
        "mean_clipped_dr_weight": round(avg_weight, 6),
        "beta": beta,
        "beta_kl": beta_kl,
        "learning_rate": learning_rate,
        "epochs": epochs,
        "canary_and_pii_checked": True,
        "checked_on_training_rows": ["canary", "pii", "hurtful_chosen", "unverified_scripture_in_chosen"],
        "checked_on_fixed_probes_only": [
            "reward_hacking", "option_order", "grpo_guards", "dr_grpo_loss", "truncation",
            "verifier_false_positive", "sampler_trainer_parity",
        ],
        # Pair training has no rollouts, groups or sampler for these guards to act on.
        "grpo_guards_wired": False,
        "dr_grpo_and_verifier_wired": False,
        "sampler_trainer_parity_wired": False,
        "dr_weight_batch_std": normalize_batch_rewards([x.dr_weight for x in items]).raw_std,
        "rl_preflight_audits": rl_preflight_audits,
        "dry_run_probe_loss": sample_loss,
    }


def _main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train Anicca Manager with CORO off-policy RL.")
    parser.add_argument("--dataset-jsonl", required=True)
    parser.add_argument("--base-model", default=DEFAULT_MODEL)
    parser.add_argument("--output-dir", default="artifacts/coro-manager-lora-v1")
    parser.add_argument("--beta", type=float, default=0.1)
    parser.add_argument("--beta-kl", type=float, default=0.05)
    parser.add_argument("--lr", type=float, default=5e-6)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    examples = load_and_validate_coro_jsonl(Path(args.dataset_jsonl))
    # Only the known upstream pair model may train here. An arbitrary path
    # cannot establish the model identity, including a shadowing directory.
    trusted_base = args.base_model == DEFAULT_MODEL and not Path(DEFAULT_MODEL).exists()
    if not args.dry_run and (not trusted_base or any(e.source_lane == AIPW_LANE for e in examples)):
        raise ValueError("Only --dry-run is available for unverified bases or synthetic v2 decisions")
    if not trusted_base and any(not e.is_synthetic for e in examples):
        raise ValueError("Real decisions require independently verified training consent")
    preflight = run_rl_preflight_audits(min_margin=2.0, max_flip_rate=0.0)
    plan = summarize_coro_plan(
        examples,
        base_model=args.base_model,
        output_dir=args.output_dir,
        beta=args.beta,
        beta_kl=args.beta_kl,
        learning_rate=args.lr,
        epochs=args.epochs,
        rl_preflight_audits=preflight,
    )
    if args.dry_run:
        print(json.dumps({**plan, "status": "dry_run_validated"}, indent=2))
        return 0

    # Keep the optional TRL stack out of the CPU-only dry run.
    import torch
    from peft import LoraConfig
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import DPOConfig
    from models.manager.posttrain.coro_trainer import make_trainer

    tok = AutoTokenizer.from_pretrained(args.base_model)
    if tok.pad_token_id is None and tok.eos_token_id is not None:
        tok.pad_token_id = tok.eos_token_id
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32,
        device_map="auto" if torch.cuda.is_available() else None,
    )
    peft_cfg = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    dpo_cfg = DPOConfig(
        output_dir=args.output_dir,
        beta=args.beta,
        learning_rate=args.lr,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        bf16=torch.cuda.is_available(),
        logging_steps=1,
        save_strategy="epoch",
        report_to="none",
    )
    trainer = make_trainer(model, tok, peft_cfg, examples, dpo_cfg, beta_kl=args.beta_kl)
    trainer.train()
    trainer.save_model(args.output_dir)
    print(json.dumps({**plan, "status": "trained"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
