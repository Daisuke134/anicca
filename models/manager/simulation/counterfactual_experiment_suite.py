"""R-09: Nature-Grade AniccaWorld Counterfactual Experiment Suite.

Runs paired Common Random Numbers (CRN) factorial experiments inside AniccaWorld:
- Control (`none`)
- Direct Intervention (AI -> target)
- Indirect Catalyst Intervention (AI -> Paluck Social Referent -> network neighbors)
Computes paired uplift, bootstrap 95% CI, and Twin-2K-500 / Centaur variance-ratio audit.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Sequence

from models.manager.simulation.anicca_world import (
    AniccaWorld,
    InterventionAction,
    MobileAppGameMaster,
    TwinEntity,
)


@dataclass(frozen=True)
class CounterfactualSummary:
    n_seeds: int
    mean_control_benefit: float
    mean_direct_benefit: float
    mean_indirect_catalyst_benefit: float
    indirect_minus_direct: float
    indirect_ci95_low: float
    indirect_ci95_high: float
    variance_ratio: float
    variance_guardrail_passed: bool
    is_synthetic: bool = True
    human_reference_source: str = "none"


def _build_world(seed: int, n_nodes: int = 12) -> AniccaWorld:
    rng = random.Random(seed)
    entities: list[TwinEntity] = []
    for i in range(n_nodes):
        is_referent = i == 0
        entities.append(
            TwinEntity(
                entity_id=f"u_{i}",
                role="catalyst" if is_referent else "target",
                suffering_level=round(rng.uniform(0.35, 0.85), 3),
                receptive_prior=round(rng.uniform(0.45, 0.85), 3),
            )
        )
    world = AniccaWorld(entities=entities, game_master=MobileAppGameMaster())
    for j in range(1, n_nodes):
        world.connect("u_0", f"u_{j}", weight=0.75)
        world.connect(f"u_{j}", f"u_{(j % (n_nodes - 1)) + 1}", weight=0.25)
    return world


def _std(vals: Sequence[float]) -> float:
    if len(vals) < 2:
        return 0.0
    m = sum(vals) / len(vals)
    return math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))


def run_crn_counterfactual_suite(
    n_seeds: int = 30,
    n_nodes: int = 12,
    human_reference_std: float | None = None,
    human_reference_source: str = "",
) -> CounterfactualSummary:
    """Run paired CRN experiment comparing Control vs Direct vs Indirect Catalyst.

    The variance audit compares the simulated spread with a real human spread
    measured on the same outcome scale. There is no built-in default: the old
    default of 0.045 had no cited source, and AniccaWorld's `benefit_delta` has
    no published human counterpart yet. Without `human_reference_std` (and a
    `human_reference_source` naming where it was measured), the audit is
    reported as unmeasured and the guardrail fails closed.
    """
    if human_reference_std is not None and human_reference_std > 0 and not human_reference_source.strip():
        raise ValueError("human_reference_std needs human_reference_source (dataset + measure it came from)")
    ctrl_scores: list[float] = []
    direct_scores: list[float] = []
    indirect_scores: list[float] = []

    for seed in range(n_seeds):
        w_ctrl = _build_world(seed, n_nodes)
        r_ctrl = w_ctrl.step(
            InterventionAction(kind="none", channel="mobile_app", target_id="u_1", content="", is_synthetic=True)
        )
        ctrl_scores.append(r_ctrl.benefit_delta)

        w_dir = _build_world(seed, n_nodes)
        r_dir = w_dir.step(
            InterventionAction(
                kind="action",
                channel="mobile_app",
                target_id="u_1",
                content="Take one slow breath and drop the next worry.",
                is_synthetic=True,
            )
        )
        direct_scores.append(r_dir.benefit_delta)

        w_ind = _build_world(seed, n_nodes)
        referent_id = w_ind.select_social_referent()
        r_ind = w_ind.step(
            InterventionAction(
                kind="teaching",
                channel="mobile_app",
                target_id="u_1",
                catalyst_id=referent_id,
                content="Share one calm grounding question with your group tonight.",
                is_synthetic=True,
            )
        )
        # Network-level ripple captures multi-hop community benefit mediated by the referent
        indirect_scores.append(r_ind.benefit_delta + 0.15 * r_ind.indirect_propagated_signal)

    mean_ctrl = sum(ctrl_scores) / n_seeds
    mean_dir = sum(direct_scores) / n_seeds
    mean_ind = sum(indirect_scores) / n_seeds
    diffs = [i - d for i, d in zip(indirect_scores, direct_scores)]
    mean_diff = sum(diffs) / n_seeds

    boot_rng = random.Random(20261211)
    boot_means = sorted(
        sum(boot_rng.choices(diffs, k=n_seeds)) / n_seeds for _ in range(400)
    )
    ci_low = boot_means[int(0.025 * len(boot_means))]
    ci_high = boot_means[int(0.975 * len(boot_means))]

    sim_std = _std(indirect_scores)
    # Without a positive human reference there is nothing to audit against, so the
    # guardrail fails closed (ratio 0.0) rather than defaulting to a passing 1.0.
    has_reference = human_reference_std is not None and human_reference_std > 0
    variance_ratio = round(sim_std / human_reference_std, 4) if has_reference else 0.0
    variance_ok = has_reference and 0.85 <= variance_ratio <= 1.15

    return CounterfactualSummary(
        n_seeds=n_seeds,
        mean_control_benefit=round(mean_ctrl, 4),
        mean_direct_benefit=round(mean_dir, 4),
        mean_indirect_catalyst_benefit=round(mean_ind, 4),
        indirect_minus_direct=round(mean_diff, 4),
        indirect_ci95_low=round(ci_low, 4),
        indirect_ci95_high=round(ci_high, 4),
        variance_ratio=variance_ratio,
        variance_guardrail_passed=variance_ok,
        is_synthetic=True,
        human_reference_source=human_reference_source.strip() if has_reference else "none",
    )


def _control_and_direct_scores(n_seeds: int, n_nodes: int) -> tuple[list[float], list[float]]:
    ctrl: list[float] = []
    direct: list[float] = []
    for seed in range(n_seeds):
        ctrl.append(_build_world(seed, n_nodes).step(
            InterventionAction(kind="none", channel="mobile_app", target_id="u_1", content="", is_synthetic=True)
        ).benefit_delta)
        direct.append(_build_world(seed, n_nodes).step(
            InterventionAction(kind="action", channel="mobile_app", target_id="u_1",
                               content="Take one slow breath and drop the next worry.", is_synthetic=True)
        ).benefit_delta)
    return ctrl, direct


def run_same_scale_direct_audit(
    n_seeds: int = 1000,
    n_nodes: int = 12,
    *,
    real_vr: float | None = None,
    real_source: str = "",
):
    """R-09 same-scale audit of the direct arm against a real randomized trial.

    Uses the unit-free variability ratio (SD treated / SD control, lnVR of
    Nakagawa et al. 2015) so AniccaWorld's `benefit_delta` and a real outcome
    such as step counts can be compared. Fails closed when unmeasured.
    """
    from models.manager.simulation.variance_audit import same_scale_audit

    ctrl, direct = _control_and_direct_scores(n_seeds, n_nodes)
    return same_scale_audit(direct, ctrl, real_vr=real_vr, real_source=real_source)
