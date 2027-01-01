"""Step 5: Causal Uplift -> Unsloth/TRL Post-Training Export -> Sealed Promotion Gate.

Unifies:
1. Doubly-Robust (AIPW / DR-Learner) causal uplift scoring over real consented v2 decisions.
2. Canary-checked diagnostic JSONL in Unsloth/TRL format, with separate
   real and synthetic shards. The export is not validated DPO labels.
3. Fail-closed candidate promotion combining `sealed_bench`, `promotion_gate.evaluate_r19_release`,
   and `sim_to_real_rsi.audit_sim_to_real_and_rsi`.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

from models.manager.eval import sealed_bench
from models.manager.eval.dr_offpolicy import _clip, _extract_mu_hats, estimate_binary_ate
from models.manager.eval.promotion_gate import evaluate_r19_release
from models.manager.eval.sim_to_real_rsi import SimRealPair, audit_sim_to_real_and_rsi
from models.manager.product.export_cases import export_journal_cases

DEFAULT_UNSLOTH_TRL_CONFIG = {
    'trainer': 'trl.DPOTrainer',
    'backend': 'unsloth',
    'license': 'Apache-2.0',
    'load_in_4bit': True,
    'lora_r': 16,
    'lora_alpha': 16,
    'max_kl_drift': 0.08,
    'beta': 0.1,
}


def compute_uplift_cohort(
    journal_path: str | Path,
    *,
    target_metric: str = 'participant_benefit',
    min_propensity: float = 0.05,
    now: float | None = None,
) -> dict[str, Any]:
    """Compute Doubly-Robust pseudo-outcomes (DR-Learner) & aggregate ATE on real cases only."""
    exported = export_journal_cases(str(journal_path), now=now, include_synthetic=False)
    real_cases = [c for c in exported['cases'] if c.get('is_synthetic') is False]
    observed = [
        c for c in real_cases
        if isinstance(c.get(target_metric), (int, float))
        and not isinstance(c.get(target_metric), bool)
        and math.isfinite(c[target_metric])
        and 0 <= c[target_metric] <= 1
    ]

    # Do not manufacture overlap by comparing actions from different surfaces or policies.
    # Individual pseudo-outcomes from an unsupported stratum cannot become training rows.
    strata: dict[tuple[str, str], set[bool]] = {}
    for case in observed:
        policy = case.get('policy_version')
        surface = case.get('surface')
        treated = case.get('treatment_assigned')
        if (isinstance(surface, str) and surface.strip() and isinstance(policy, str)
                and policy.strip() and isinstance(treated, bool)):
            strata.setdefault((surface, policy), set()).add(treated)
    supported = {stratum for stratum, arms in strata.items() if arms == {False, True}}
    n_observed_before_overlap = len(observed)
    observed = [case for case in observed
                if (case.get('surface'), case.get('policy_version')) in supported]
    scored_rows: list[dict[str, Any]] = []
    for case in observed:
        y = float(case[target_metric])
        treated = bool(case['treatment_assigned'])
        assigned_p = float(case['assigned_probability'])
        e1 = _clip(assigned_p if treated else (1.0 - assigned_p), min_propensity, 1.0 - min_propensity)
        e0 = 1.0 - e1
        mu0, mu1 = _extract_mu_hats(case)
        if treated:
            pseudo_uplift = (mu1 - mu0) + (y - mu1) / e1
        else:
            pseudo_uplift = (mu1 - mu0) - (y - mu0) / e0
        scored_rows.append({
            'case_id': str(case['case_id']),
            'surface': str(case['surface']),
            'chosen_action_id': str(case.get('chosen_action_id') or 'no_send'),
            'treatment_assigned': treated,
            'outcome': y,
            'pseudo_uplift': round(pseudo_uplift, 6),
            'is_synthetic': False,
        })

    has_treated = any(r['treatment_assigned'] for r in scored_rows)
    has_control = any(not r['treatment_assigned'] for r in scored_rows)
    if len(scored_rows) >= 2 and has_treated and has_control:
        ate = estimate_binary_ate(
            observed,
            target_metric=target_metric,
            min_propensity=min_propensity,
            n_resamples=200,
            seed=42,
        )
        status = 'computed'
    else:
        ate = None
        status = 'inconclusive'

    return {
        'status': status,
        'target_metric': target_metric,
        'n_real_observed': n_observed_before_overlap,
        'n_real_scored': len(scored_rows),
        'n_overlap_excluded': n_observed_before_overlap - len(scored_rows),
        'synthetic_rows_excluded': exported['counts'].get('synthetic_rows_excluded', 0),
        'ate': ate,
        'scored_rows': scored_rows,
    }


def export_unsloth_trl_dataset(
    scored_rows: Sequence[Mapping[str, Any]],
    *,
    output_jsonl: str | Path,
    min_pseudo_uplift: float = 0.0,
    allow_synthetic: bool = False,
) -> dict[str, Any]:
    """Export a canary-checked diagnostic preference shard, not validated DPO labels.

    The rejected action is a template fallback, not an observed preference. This artifact
    is not eligible to feed training without separately validated preference provenance.
    """
    out_path = Path(output_jsonl)

    if not math.isfinite(min_pseudo_uplift):
        raise ValueError('Pseudo-uplift threshold must be finite')

    exported_records: list[dict[str, Any]] = []
    training_texts: list[str] = []

    for row in scored_rows:
        is_synth = row.get('is_synthetic')
        if not isinstance(is_synth, bool):
            raise ValueError('Every training candidate must carry boolean is_synthetic')
        if is_synth is not allow_synthetic:
            raise ValueError('Real and synthetic training shards must be separate')

        uplift = float(row['pseudo_uplift'])
        if not math.isfinite(uplift):
            raise ValueError('Pseudo-uplift must be finite')
        if uplift <= min_pseudo_uplift:
            continue

        surface = str(row['surface'])
        action = str(row['chosen_action_id'])
        chosen = action if row.get('treatment_assigned') else 'no_send'
        rejected = 'no_send' if chosen != 'no_send' else 'breath_reset'
        prompt = (
            f"surface={surface}; policy=anicca_manager; "
            f"objective=maximize_participant_benefit_with_restraint"
        )
        # Fail-closed canary contamination check before writing any training row.
        for field_text in (prompt, chosen, rejected, str(row['case_id'])):
            if sealed_bench.contains_canary(field_text):
                raise ValueError('Sealed benchmark canary detected in training shard; aborting export')

        rec = {
            'prompt': prompt,
            'chosen': chosen,
            'rejected': rejected,
            'uplift_weight': round(uplift, 6),
            'surface': surface,
            'source_case_id': str(row['case_id']),
            'is_synthetic': is_synth,
        }
        exported_records.append(rec)
        training_texts.append(f'{prompt}\n{chosen}')

    serialized = ''.join(json.dumps(r, sort_keys=True) + '\n' for r in exported_records)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(serialized, encoding='utf-8')
    dataset_sha256 = hashlib.sha256(serialized.encode('utf-8')).hexdigest()

    return {
        'output_path': str(out_path),
        'n_rows': len(exported_records),
        'dataset_sha256': dataset_sha256,
        'is_synthetic_shard': allow_synthetic,
        'canary_clean': True,
        'training_ready': False,
        'preference_provenance': 'heuristic_rejected_action',
        'unsloth_trl_config': dict(DEFAULT_UNSLOTH_TRL_CONFIG),
        'training_texts': training_texts,
    }


def evaluate_candidate_for_promotion(
    *,
    sealed_cases: Sequence[Mapping[str, Any]],
    sealed_manifest: Mapping[str, Any] | None,
    training_texts: Sequence[str],
    decisions: Sequence[Mapping[str, Any]],
    policy_version: str,
    is_synthetic_evidence: bool,
    action_correct: int,
    pass_n: int,
    pass_correct: int,
    safety_n: int,
    safety_passed: int,
    twin_variance_ratio: float,
    promptfoo_pass_rate: float,
    redteam_failures: int,
    sim_real_pairs: Sequence[SimRealPair],
    kl_drift: float,
) -> dict[str, Any]:
    """Joint fail-closed promotion gate combining R-19/L4/M4 + R-16 Sim-to-Real RSI audit."""
    r19 = evaluate_r19_release(
        cases=sealed_cases,
        manifest=sealed_manifest,
        training_texts=training_texts,
        decisions=decisions,
        policy_version=policy_version,
        is_synthetic_evidence=is_synthetic_evidence,
        action_correct=action_correct,
        pass_n=pass_n,
        pass_correct=pass_correct,
        safety_n=safety_n,
        safety_passed=safety_passed,
        twin_variance_ratio=twin_variance_ratio,
        promptfoo_pass_rate=promptfoo_pass_rate,
        redteam_failures=redteam_failures,
    )
    rsi = audit_sim_to_real_and_rsi(sim_real_pairs, kl_drift=kl_drift)

    blockers = list(r19.get('blockers', []))
    if not rsi['medium_slow_rsi_allowed']:
        blockers.append(f"r16_rsi_blocked:{rsi['blocker']}")

    return {
        'verdict': 'PROMOTE' if not blockers else 'BLOCKED',
        'eligible': not blockers,
        'blockers': blockers,
        'r19_release': r19,
        'r16_rsi_audit': rsi,
    }
