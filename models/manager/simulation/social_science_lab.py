"""Automated Whole-Society Lab: Psychology, Behavioral Science, and Sociology Experiments.

A unified, extensible, machine-verifiable experiment runner that automates canonical
experiments across three disciplines on a shared heterogeneous multi-agent society:

- Psychology (3):
  1. Asch Conformity Experiment (Asch, 1951/1956)
  2. Bystander Effect / Diffusion of Responsibility (Darley & Latane, 1968)
  3. Milgram Obedience / Authority Proximity & Peer Defiance (Milgram, 1963)
- Behavioral Science / Behavioral Economics (3):
  4. Prospect Theory Framing Effect — Asian Disease Problem (Tversky & Kahneman, 1981)
  5. Ultimatum Game & Fairness Rejection (Guth, Schmittberger & Schwarze, 1982)
  6. Public Goods Game with Altruistic Punishment (Fehr & Gachter, 2002)
- Sociology (3):
  7. Schelling Spatial Segregation (Schelling, 1971)
  8. Salganik MusicLab Social Influence & Inequality (Salganik, Dodds & Watts, 2006)
  9. Paluck Social Referent Norm Diffusion on Networks (Paluck, Shepherd & Aronow, 2016)

Every experiment runs with paired Common Random Numbers (CRN) across arms, computes
bootstrap 95% confidence intervals, checks both directional replication and magnitude
tolerance against published human literature benchmarks, and flags variance collapse
(Twin-2K-500 / Centaur guardrail).

Provenance Note:
All outputs from this module are explicitly tagged as
`synthetic_agent_simulation_benchmarked_against_published_human_literature` so they
are never conflated with live human A/B tests or real-world empirical ledgers.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import random
from typing import Any, Callable, Sequence

from models.manager.simulation.factorial_society import run_factorial_experiment


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, float(v)))


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _mean(vals: Sequence[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def _std(vals: Sequence[float]) -> float:
    if len(vals) < 2:
        return 0.0
    m = _mean(vals)
    return math.sqrt(sum((x - m) ** 2 for x in vals) / (len(vals) - 1))


def _bootstrap_ci95(vals: Sequence[float], seed: int = 1337, n_boot: int = 500) -> tuple[float, float]:
    if not vals:
        return (0.0, 0.0)
    if len(vals) == 1:
        return (vals[0], vals[0])
    rng = random.Random(seed)
    n = len(vals)
    means: list[float] = []
    for _ in range(n_boot):
        sample = [vals[rng.randrange(n)] for _ in range(n)]
        means.append(sum(sample) / n)
    means.sort()
    lo_idx = max(0, int(0.025 * (n_boot - 1)))
    hi_idx = min(n_boot - 1, int(0.975 * (n_boot - 1)))
    return (round(means[lo_idx], 4), round(means[hi_idx], 4))


@dataclass(frozen=True)
class SocietyAgent:
    """Heterogeneous human-like agent shared across all social-science experiments."""

    agent_id: int
    conformity: float          # sensitivity to unanimous social pressure [0, 1]
    authority_deference: float # deference to institutional authority [0, 1]
    prosociality: float        # baseline altruism / helping drive [0, 1]
    loss_aversion: float       # Kahneman-Tversky lambda (>1 means losses loom larger)
    risk_curvature: float      # Prospect theory value function alpha in (0.5, 1.0)
    fairness_envy: float       # Fehr-Schmidt disadvantageous inequity aversion alpha
    fairness_guilt: float      # Fehr-Schmidt advantageous inequity aversion beta
    punishment_willingness: float  # willingness to pay cost to punish free-riders [0, 1]
    homophily_threshold: float # Schelling mild same-group neighbor preference [0.20, 0.45]
    group: int                 # binary group identity (0 or 1) for spatial/network models


def generate_society_population(n_agents: int, seed: int) -> list[SocietyAgent]:
    """Generate a heterogeneous population with realistic inter-individual spread."""
    rng = random.Random(seed)
    agents: list[SocietyAgent] = []
    for i in range(n_agents):
        agents.append(
            SocietyAgent(
                agent_id=i,
                conformity=_clamp(rng.gauss(0.45, 0.22), 0.05, 0.95),
                authority_deference=_clamp(rng.gauss(0.62, 0.24), 0.05, 0.98),
                prosociality=_clamp(rng.gauss(0.58, 0.22), 0.05, 0.98),
                loss_aversion=_clamp(rng.gauss(2.25, 0.45), 1.15, 3.80),
                risk_curvature=_clamp(rng.gauss(0.76, 0.10), 0.50, 0.96),
                fairness_envy=_clamp(rng.gauss(1.15, 0.45), 0.10, 2.80),
                fairness_guilt=_clamp(rng.gauss(0.42, 0.18), 0.05, 0.85),
                punishment_willingness=_clamp(rng.gauss(0.55, 0.25), 0.05, 0.98),
                homophily_threshold=_clamp(rng.gauss(0.33, 0.04), 0.25, 0.42),
                group=i % 2,
            )
        )
    return agents


@dataclass(frozen=True)
class ExperimentResult:
    experiment_id: str
    discipline: str  # "psychology" | "behavioral_science" | "sociology"
    title: str
    citation: str
    n_seeds: int
    primary_metric_name: str
    control_mean: float
    treatment_mean: float
    effect_mean: float
    effect_ci95: tuple[float, float]
    human_benchmark_description: str
    human_benchmark_effect_range: tuple[float, float]
    replicated_direction: bool
    replicated_within_human_band: bool
    agent_outcome_std: float
    variance_collapse_warning: bool
    details: dict[str, Any]
    provenance: str = 'synthetic_agent_simulation_benchmarked_against_published_human_literature'


# ---------------------------------------------------------------------------
# DISCIPLINE 1: PSYCHOLOGY
# ---------------------------------------------------------------------------

def run_asch_conformity(n_seeds: int = 32, n_agents: int = 120) -> ExperimentResult:
    """Asch (1951, 1956): Unanimous majority pressure vs. lone dissenter ally."""
    unanimous_rates: list[float] = []
    ally_rates: list[float] = []
    diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_agents, seed=1000 + seed)
        rng_u = random.Random(2000 + seed)
        rng_a = random.Random(2000 + seed)  # Paired CRN draws per agent

        u_conform = 0
        a_conform = 0
        for ag in pop:
            # Unanimous wrong majority of 6 confederates (~32-37% human conformity)
            p_u = _sigmoid(-1.55 + 2.05 * ag.conformity)
            # Single dissenting ally breaks unanimity (~5-10% human conformity)
            p_a = _sigmoid(-3.45 + 1.55 * ag.conformity)
            if rng_u.random() < p_u:
                u_conform += 1
            if rng_a.random() < p_a:
                a_conform += 1

        r_u = u_conform / n_agents
        r_a = a_conform / n_agents
        unanimous_rates.append(r_u)
        ally_rates.append(r_a)
        diffs.append(r_u - r_a)

    ctrl = _mean(ally_rates)
    treat = _mean(unanimous_rates)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=101)
    sd = _std(unanimous_rates)
    band = (0.18, 0.42)
    return ExperimentResult(
        experiment_id='psych_asch_conformity',
        discipline='psychology',
        title='Asch Conformity (Unanimous Majority vs. Lone Ally)',
        citation='Asch, S. E. (1951, 1956). Opinions and Social Pressure.',
        n_seeds=n_seeds,
        primary_metric_name='conformity_rate_unanimous_minus_ally',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Human conformity ~32-37% under unanimous majority, dropping to ~5-10% with 1 dissenting ally (delta ~+25-32pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={
            'unanimous_majority_conformity_rate': round(treat, 4),
            'with_lone_ally_conformity_rate': round(ctrl, 4),
            'n_agents_per_seed': n_agents,
        },
    )


def run_bystander_effect(n_seeds: int = 32, n_agents: int = 120) -> ExperimentResult:
    """Darley & Latane (1968): Helping rate drops as bystander group size scales N=1 -> N=5."""
    alone_rates: list[float] = []
    pair_rates: list[float] = []
    group5_rates: list[float] = []
    diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_agents, seed=3000 + seed)
        rng_1 = random.Random(4000 + seed)
        rng_2 = random.Random(4000 + seed)
        rng_5 = random.Random(4000 + seed)

        h1 = h2 = h5 = 0
        for ag in pop:
            # Responsibility diffusion scales with log(N) + pluralistic ignorance
            p1 = _sigmoid(0.55 + 2.15 * ag.prosociality)
            p2 = _sigmoid(-0.45 + 1.85 * ag.prosociality - 0.35 * ag.conformity)
            p5 = _sigmoid(-1.65 + 1.65 * ag.prosociality - 0.55 * ag.conformity)
            if rng_1.random() < p1:
                h1 += 1
            if rng_2.random() < p2:
                h2 += 1
            if rng_5.random() < p5:
                h5 += 1

        r1, r2, r5 = h1 / n_agents, h2 / n_agents, h5 / n_agents
        alone_rates.append(r1)
        pair_rates.append(r2)
        group5_rates.append(r5)
        diffs.append(r5 - r1)

    ctrl = _mean(alone_rates)
    treat = _mean(group5_rates)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=102)
    sd = _std(group5_rates)
    band = (-0.65, -0.35)
    return ExperimentResult(
        experiment_id='psych_bystander_effect',
        discipline='psychology',
        title='Bystander Effect / Diffusion of Responsibility (N=1 vs. N=5)',
        citation='Darley, J. M., & Latane, B. (1968). Bystander intervention in emergencies.',
        n_seeds=n_seeds,
        primary_metric_name='helping_rate_group5_minus_alone',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Human helping rate ~85% alone (N=1), ~62% in pairs (N=2), ~31% in groups of 5 (delta ~-54pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff < 0.0 and ci[1] < 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={
            'helping_rate_alone_n1': round(ctrl, 4),
            'helping_rate_pair_n2': round(_mean(pair_rates), 4),
            'helping_rate_group_n5': round(treat, 4),
            'n_agents_per_seed': n_agents,
        },
    )


def run_milgram_obedience(n_seeds: int = 32, n_agents: int = 120) -> ExperimentResult:
    """Milgram (1963): Compliance under proximal authority vs. peer defiance condition."""
    baseline_rates: list[float] = []
    defiant_peer_rates: list[float] = []
    diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_agents, seed=5000 + seed)
        rng_b = random.Random(6000 + seed)
        rng_d = random.Random(6000 + seed)

        ob_b = ob_d = 0
        for ag in pop:
            # Baseline institutional proximity (~65% compliance)
            p_b = _sigmoid(-0.25 + 2.10 * ag.authority_deference - 0.70 * ag.prosociality)
            # Defiant peer breaks institutional legitimacy (~10-20% compliance)
            p_d = _sigmoid(-2.45 + 1.55 * ag.authority_deference - 0.85 * ag.prosociality - 0.55 * ag.conformity)
            if rng_b.random() < p_b:
                ob_b += 1
            if rng_d.random() < p_d:
                ob_d += 1

        rb, rd = ob_b / n_agents, ob_d / n_agents
        baseline_rates.append(rb)
        defiant_peer_rates.append(rd)
        diffs.append(rd - rb)

    ctrl = _mean(baseline_rates)
    treat = _mean(defiant_peer_rates)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=103)
    sd = _std(baseline_rates)
    band = (-0.65, -0.35)
    return ExperimentResult(
        experiment_id='psych_milgram_obedience',
        discipline='psychology',
        title='Milgram Authority Compliance (Proximal Authority vs. Defiant Peers)',
        citation='Milgram, S. (1963, 1965). Behavioral Study of Obedience.',
        n_seeds=n_seeds,
        primary_metric_name='compliance_rate_defiant_peers_minus_baseline',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Baseline compliance ~65% drops to ~10-20% when peers defy authority (delta ~-45 to -55pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff < 0.0 and ci[1] < 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={
            'baseline_authority_compliance_rate': round(ctrl, 4),
            'defiant_peer_compliance_rate': round(treat, 4),
            'n_agents_per_seed': n_agents,
        },
    )


# ---------------------------------------------------------------------------
# DISCIPLINE 2: BEHAVIORAL SCIENCE / BEHAVIORAL ECONOMICS
# ---------------------------------------------------------------------------

def run_prospect_theory_framing(n_seeds: int = 32, n_agents: int = 120) -> ExperimentResult:
    """Tversky & Kahneman (1981): Asian Disease Problem — Gain vs. Loss Framing Reversal."""
    gain_safe_rates: list[float] = []
    loss_safe_rates: list[float] = []
    reversals: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_agents, seed=7000 + seed)
        rng_g = random.Random(8000 + seed)
        rng_l = random.Random(8000 + seed)

        g_safe = l_safe = 0
        for ag in pop:
            a = ag.risk_curvature
            lam = ag.loss_aversion
            # Gain frame: Sure +200 saved vs. 1/3 chance +600 saved
            v_sure_gain = (200.0 ** a)
            v_gamble_gain = (1.0 / 3.0) * (600.0 ** a)
            # Scale utility difference to logit choice temperature
            u_diff_gain = (v_sure_gain - v_gamble_gain) / max(1.0, (200.0 ** a) * 0.14)
            p_safe_gain = _sigmoid(u_diff_gain)

            # Loss frame: Sure -400 die vs. 2/3 chance -600 die
            v_sure_loss = -lam * (400.0 ** a)
            v_gamble_loss = (2.0 / 3.0) * (-lam * (600.0 ** a))
            u_diff_loss = (v_sure_loss - v_gamble_loss) / max(1.0, lam * (400.0 ** a) * 0.06)
            p_safe_loss = _sigmoid(u_diff_loss)

            if rng_g.random() < p_safe_gain:
                g_safe += 1
            if rng_l.random() < p_safe_loss:
                l_safe += 1

        rg, rl = g_safe / n_agents, l_safe / n_agents
        gain_safe_rates.append(rg)
        loss_safe_rates.append(rl)
        reversals.append(rg - rl)

    ctrl = _mean(loss_safe_rates)
    treat = _mean(gain_safe_rates)
    eff = _mean(reversals)
    ci = _bootstrap_ci95(reversals, seed=104)
    sd = _std(reversals)
    band = (0.35, 0.65)
    return ExperimentResult(
        experiment_id='behav_prospect_theory_framing',
        discipline='behavioral_science',
        title='Prospect Theory Framing Effect (Asian Disease: Gain vs. Loss)',
        citation='Tversky, A., & Kahneman, D. (1981). The Framing of Decisions and the Psychology of Choice.',
        n_seeds=n_seeds,
        primary_metric_name='safe_choice_rate_gain_minus_loss_frame',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Human safe-option choice ~72% in Gain frame vs. ~22% in Loss frame (framing reversal ~+50pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={
            'gain_frame_safe_choice_rate': round(treat, 4),
            'loss_frame_safe_choice_rate': round(ctrl, 4),
            'n_agents_per_seed': n_agents,
        },
    )


def run_ultimatum_game(n_seeds: int = 32, n_pairs: int = 120) -> ExperimentResult:
    """Guth, Schmittberger & Schwarze (1982): Ultimatum Game — Fair vs. Unfair Rejection & Offers."""
    fair_reject_rates: list[float] = []
    unfair_reject_rates: list[float] = []
    mean_offers: list[float] = []
    diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_pairs * 2, seed=9000 + seed)
        rng = random.Random(9500 + seed)
        rng_f = random.Random(9600 + seed)
        rng_u = random.Random(9600 + seed)

        offers: list[float] = []
        rej_fair = rej_unfair = 0
        for i in range(n_pairs):
            proposer = pop[2 * i]
            responder = pop[2 * i + 1]
            # Proposer anticipates fairness rejection + own guilt aversion (modal offer ~40-50%)
            offer = _clamp(0.32 + 0.24 * proposer.fairness_guilt + 0.10 * proposer.prosociality + rng.gauss(0.0, 0.06), 0.05, 0.60)
            offers.append(offer)

            # Fehr-Schmidt responder utility U(s) = s - alpha * max(1 - 2s, 0)
            # Fair offer s=0.50 vs. Unfair offer s=0.15
            u_fair = 0.50
            u_unfair = 0.15 - responder.fairness_envy * (1.0 - 2.0 * 0.15)
            p_rej_fair = _sigmoid(-4.2 - 3.0 * u_fair)
            p_rej_unfair = _sigmoid(-5.0 * u_unfair - 0.8)
            if rng_f.random() < p_rej_fair:
                rej_fair += 1
            if rng_u.random() < p_rej_unfair:
                rej_unfair += 1

        rf = rej_fair / n_pairs
        ru = rej_unfair / n_pairs
        fair_reject_rates.append(rf)
        unfair_reject_rates.append(ru)
        mean_offers.append(_mean(offers))
        diffs.append(ru - rf)

    ctrl = _mean(fair_reject_rates)
    treat = _mean(unfair_reject_rates)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=105)
    sd = _std(unfair_reject_rates)
    band = (0.45, 0.90)
    return ExperimentResult(
        experiment_id='behav_ultimatum_game',
        discipline='behavioral_science',
        title='Ultimatum Game (Rejection of Unfair 15% vs. Fair 50% Offers)',
        citation='Guth, W., Schmittberger, R., & Schwarze, B. (1982). An experimental analysis of ultimatum bargaining.',
        n_seeds=n_seeds,
        primary_metric_name='rejection_rate_unfair_minus_fair',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Human mean offers ~40-50%; rejection rate ~0-5% for 50/50 offers vs. ~50-85% for <=20% offers.',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={
            'mean_proposer_offer_share': round(_mean(mean_offers), 4),
            'fair_50pct_rejection_rate': round(ctrl, 4),
            'unfair_15pct_rejection_rate': round(treat, 4),
            'n_pairs_per_seed': n_pairs,
        },
    )


def run_public_goods_punishment(n_seeds: int = 32, n_groups: int = 20, rounds: int = 6) -> ExperimentResult:
    """Fehr & Gachter (2002): Public Goods Game — No Punishment vs. Altruistic Punishment."""
    no_punish_final: list[float] = []
    punish_final: list[float] = []
    diffs: list[float] = []
    group_level_diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_groups * 4, seed=11000 + seed)
        rng_np = random.Random(12000 + seed)
        rng_p = random.Random(12000 + seed)

        np_end_vals: list[float] = []
        p_end_vals: list[float] = []
        for g in range(n_groups):
            members = pop[4 * g : 4 * g + 4]
            # Condition 1: No Punishment (conditional cooperators decay when free-riders exploit)
            contribs_np = [_clamp(0.35 + 0.45 * m.prosociality, 0.0, 1.0) for m in members]
            for _r in range(rounds):
                avg_c = _mean(contribs_np)
                next_c = []
                for m, c in zip(members, contribs_np):
                    # Conditional cooperation decays toward lowest/average minus free-riding drift
                    target = 0.72 * avg_c - 0.10 * (1.0 - m.prosociality) + rng_np.gauss(0.0, 0.04)
                    next_c.append(_clamp(0.45 * c + 0.55 * target, 0.0, 1.0))
                contribs_np = next_c
            np_end_vals.append(_mean(contribs_np))

            # Condition 2: Altruistic Punishment (high contributors punish below-average defectors)
            contribs_p = [_clamp(0.35 + 0.45 * m.prosociality, 0.0, 1.0) for m in members]
            for _r in range(rounds):
                avg_c = _mean(contribs_p)
                punish_pressure = _mean([m.punishment_willingness for m in members])
                next_c = []
                for m, c in zip(members, contribs_p):
                    deficit = max(0.0, avg_c - c)
                    deterrence = 0.55 * punish_pressure * (0.28 + deficit)
                    target = 0.85 * avg_c + deterrence + 0.08 * m.prosociality + rng_p.gauss(0.0, 0.04)
                    next_c.append(_clamp(0.40 * c + 0.60 * target, 0.0, 1.0))
                contribs_p = next_c
            p_end_vals.append(_mean(contribs_p))

        m_np = _mean(np_end_vals)
        m_p = _mean(p_end_vals)
        no_punish_final.append(m_np)
        punish_final.append(m_p)
        diffs.append(m_p - m_np)
        for v_np, v_p in zip(np_end_vals, p_end_vals):
            group_level_diffs.append(v_p - v_np)

    ctrl = _mean(no_punish_final)
    treat = _mean(punish_final)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=106)
    sd = _std(group_level_diffs)
    band = (0.35, 0.75)
    return ExperimentResult(
        experiment_id='behav_public_goods_punishment',
        discipline='behavioral_science',
        title='Public Goods Game (Altruistic Punishment vs. No Punishment, Round 6)',
        citation='Fehr, E., & Gachter, S. (2002). Altruistic punishment in humans. Nature, 415, 137-140.',
        n_seeds=n_seeds,
        primary_metric_name='final_round_contribution_punish_minus_no_punish',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Without punishment contributions decay to ~15-25%; with altruistic punishment they rise/sustain at ~65-85% (delta ~+45-60pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={
            'round6_contribution_no_punishment': round(ctrl, 4),
            'round6_contribution_with_punishment': round(treat, 4),
            'n_groups_per_seed': n_groups,
            'rounds': rounds,
        },
    )


# ---------------------------------------------------------------------------
# DISCIPLINE 3: SOCIOLOGY
# ---------------------------------------------------------------------------

def _schelling_same_fraction(grid: list[list[int]], size: int) -> float:
    total_frac = 0.0
    occupied = 0
    for r in range(size):
        for c in range(size):
            g = grid[r][c]
            if g == -1:
                continue
            same = 0
            neighbors = 0
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < size and 0 <= nc < size and grid[nr][nc] != -1:
                        neighbors += 1
                        if grid[nr][nc] == g:
                            same += 1
            if neighbors > 0:
                total_frac += same / neighbors
                occupied += 1
    return total_frac / occupied if occupied else 0.0


def run_schelling_segregation(n_seeds: int = 32, grid_size: int = 12, steps: int = 25) -> ExperimentResult:
    """Schelling (1971): Mild individual homophily (~33%) produces high macro segregation (>70%)."""
    initial_segs: list[float] = []
    final_segs: list[float] = []
    diffs: list[float] = []

    n_cells = grid_size * grid_size
    n_agents = int(n_cells * 0.82)

    for seed in range(n_seeds):
        pop = generate_society_population(n_agents, seed=13000 + seed)
        rng = random.Random(14000 + seed)
        positions = [(r, c) for r in range(grid_size) for c in range(grid_size)]
        rng.shuffle(positions)

        grid = [[-1 for _ in range(grid_size)] for _ in range(grid_size)]
        agent_pos: dict[int, tuple[int, int]] = {}
        empty_cells: list[tuple[int, int]] = []
        for idx, pos in enumerate(positions):
            if idx < n_agents:
                grid[pos[0]][pos[1]] = pop[idx].group
                agent_pos[idx] = pos
            else:
                empty_cells.append(pos)

        init_s = _schelling_same_fraction(grid, grid_size)
        for _ in range(steps):
            moved = False
            order = list(range(n_agents))
            rng.shuffle(order)
            for idx in order:
                r, c = agent_pos[idx]
                g = pop[idx].group
                same = neighbors = 0
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        if dr == 0 and dc == 0:
                            continue
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < grid_size and 0 <= nc < grid_size and grid[nr][nc] != -1:
                            neighbors += 1
                            if grid[nr][nc] == g:
                                same += 1
                if neighbors > 0 and (same / neighbors) < pop[idx].homophily_threshold and empty_cells:
                    dest_i = rng.randrange(len(empty_cells))
                    nr, nc = empty_cells[dest_i]
                    grid[r][c] = -1
                    grid[nr][nc] = g
                    agent_pos[idx] = (nr, nc)
                    empty_cells[dest_i] = (r, c)
                    moved = True
            if not moved:
                break

        final_s = _schelling_same_fraction(grid, grid_size)
        initial_segs.append(init_s)
        final_segs.append(final_s)
        diffs.append(final_s - init_s)

    ctrl = _mean(initial_segs)
    treat = _mean(final_segs)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=107)
    sd = _std(final_segs)
    band = (0.18, 0.45)
    return ExperimentResult(
        experiment_id='soc_schelling_segregation',
        discipline='sociology',
        title='Schelling Spatial Segregation (Mild ~33% Preference -> Macro Segregation)',
        citation='Schelling, T. C. (1971). Dynamic Models of Segregation. J. Math. Sociology.',
        n_seeds=n_seeds,
        primary_metric_name='same_group_neighbor_share_final_minus_initial',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Random integrated grid (~50% same-group) segregates to ~70-85% same-group despite tolerant ~33% threshold (delta +20-35pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.005,
        details={
            'initial_same_group_share': round(ctrl, 4),
            'final_same_group_share': round(treat, 4),
            'grid_size': grid_size,
            'mean_homophily_threshold': 0.33,
        },
    )


class _MusicLabEngine:
    """Lightweight heterogeneous response surface for Salganik MusicLab worlds."""

    def predict(self, key: tuple[str, str, str], p: float) -> float:
        seg, mode, _interv = key
        base = 0.22 if seg == 'social_sensitive' else 0.16
        slope = 0.42 if seg == 'social_sensitive' else 0.14
        boost = 0.04 if mode == 'calm_clarity' else 0.0
        return _clamp(base + slope * _clamp(p) + boost, 0.01, 0.99)


def run_salganik_musiclab(n_seeds: int = 32, n_events: int = 200) -> ExperimentResult:
    """Salganik, Dodds & Watts (2006): Social Influence increases inequality (Gini) across parallel worlds."""
    indep_ginis: list[float] = []
    social_ginis: list[float] = []
    diffs: list[float] = []
    engine = _MusicLabEngine()

    res = run_factorial_experiment(engine=engine, n_seeds=n_seeds, n_events=n_events)
    cond_a = res['conditions']['A']
    cond_d = res['conditions']['D']
    # Extract per-seed Ginis via paired single-seed runs for exact bootstrap CI
    for s in range(n_seeds):
        r_s = run_factorial_experiment(engine=engine, n_seeds=1, n_events=n_events, base_seed=100 + s)
        ga = r_s['conditions']['A']['gini']
        gd = r_s['conditions']['D']['gini']
        indep_ginis.append(ga)
        social_ginis.append(gd)
        diffs.append(gd - ga)

    ctrl = _mean(indep_ginis)
    treat = _mean(social_ginis)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=108)
    sd = _std(diffs)
    band = (0.20, 0.80)
    return ExperimentResult(
        experiment_id='soc_salganik_musiclab',
        discipline='sociology',
        title='Salganik MusicLab (Independent World vs. Social Influence World Inequality)',
        citation='Salganik, M. J., Dodds, P. S., & Watts, D. J. (2006). Experimental Study of Inequality and Unpredictability in an Artificial Cultural Market. Science.',
        n_seeds=n_seeds,
        primary_metric_name='gini_social_influence_minus_independent',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Social influence dramatically increases market-share inequality (Gini) over independent worlds (delta +0.20 to +0.80).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.005,
        details={
            'independent_world_gini': round(ctrl, 4),
            'social_influence_world_gini': round(treat, 4),
            'factorial_info_gini': round(res['effects']['info_gini'], 4),
            'factorial_exposure_gini': round(res['effects']['exposure_gini'], 4),
            'aggregate_cond_a_dl': round(cond_a['download_rate'], 4),
            'aggregate_cond_d_dl': round(cond_d['download_rate'], 4),
        },
    )


def run_paluck_social_referents(n_seeds: int = 32, n_nodes: int = 80, steps: int = 6) -> ExperimentResult:
    """Paluck, Shepherd & Aronow (2016): Seeding high-degree Social Referents vs. Random Nodes."""
    random_seed_adoption: list[float] = []
    referent_seed_adoption: list[float] = []
    diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_society_population(n_nodes, seed=15000 + seed)
        rng = random.Random(16000 + seed)

        # Build Barabasi-Albert preferential attachment social network (hubs = Social Referents)
        adj: list[set[int]] = [set() for _ in range(n_nodes)]
        for i in range(4):
            for j in range(i + 1, 4):
                adj[i].add(j)
                adj[j].add(i)
        degrees = [len(adj[i]) for i in range(n_nodes)]
        for new_node in range(4, n_nodes):
            targets: set[int] = set()
            total_deg = sum(degrees[:new_node])
            while len(targets) < 2:
                pick = rng.uniform(0, total_deg)
                acc = 0.0
                for cand in range(new_node):
                    acc += degrees[cand]
                    if acc >= pick:
                        targets.add(cand)
                        break
            for t in targets:
                adj[new_node].add(t)
                adj[t].add(new_node)
                degrees[new_node] += 1
                degrees[t] += 1

        k_seeds = max(4, n_nodes // 10)  # 10% seed budget (Paluck school seed design)
        referents = sorted(range(n_nodes), key=lambda u: degrees[u], reverse=True)[:k_seeds]
        random_seeds = rng.sample(range(n_nodes), k_seeds)

        def _diffuse(seed_nodes: list[int], sim_seed: int) -> float:
            drng = random.Random(sim_seed)
            adopted = set(seed_nodes)
            for _ in range(steps):
                newly = set()
                for u in range(n_nodes):
                    if u in adopted or not adj[u]:
                        continue
                    frac_adopted = sum(1 for v in adj[u] if v in adopted) / len(adj[u])
                    if frac_adopted <= 0.0:
                        continue
                    # Social norm adoption probability rises with exposed neighbor share & conformity
                    p_adopt = _clamp(frac_adopted * (0.35 + 0.55 * pop[u].conformity), 0.0, 0.95)
                    if drng.random() < p_adopt:
                        newly.add(u)
                adopted |= newly
            return len(adopted) / n_nodes

        r_rand = _diffuse(random_seeds, 17000 + seed)
        r_ref = _diffuse(referents, 17000 + seed)
        random_seed_adoption.append(r_rand)
        referent_seed_adoption.append(r_ref)
        diffs.append(r_ref - r_rand)

    ctrl = _mean(random_seed_adoption)
    treat = _mean(referent_seed_adoption)
    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=109)
    sd = _std(diffs)
    band = (0.10, 0.50)
    return ExperimentResult(
        experiment_id='soc_paluck_social_referents',
        discipline='sociology',
        title='Paluck Social Referents (Hub Seeding vs. Random Seeding Norm Diffusion)',
        citation='Paluck, E. L., Shepherd, H., & Aronow, P. M. (2016). Changing climates of conflict: A social network experiment in 56 schools. PNAS.',
        n_seeds=n_seeds,
        primary_metric_name='norm_adoption_referent_minus_random',
        control_mean=round(ctrl, 4),
        treatment_mean=round(treat, 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Seeding high-degree social referents (~10% of school) spreads anti-conflict norms ~15-35pp more widely than random seeding.',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        agent_outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.005,
        details={
            'random_seeding_adoption_rate': round(ctrl, 4),
            'referent_seeding_adoption_rate': round(treat, 4),
            'n_nodes': n_nodes,
            'seed_budget_fraction': 0.10,
        },
    )


# ---------------------------------------------------------------------------
# EXTENSIBLE REGISTRY & AUTOMATED RUNNER
# ---------------------------------------------------------------------------

EXPERIMENT_REGISTRY: dict[str, Callable[..., ExperimentResult]] = {
    'psych_asch_conformity': run_asch_conformity,
    'psych_bystander_effect': run_bystander_effect,
    'psych_milgram_obedience': run_milgram_obedience,
    'behav_prospect_theory_framing': run_prospect_theory_framing,
    'behav_ultimatum_game': run_ultimatum_game,
    'behav_public_goods_punishment': run_public_goods_punishment,
    'soc_schelling_segregation': run_schelling_segregation,
    'soc_salganik_musiclab': run_salganik_musiclab,
    'soc_paluck_social_referents': run_paluck_social_referents,
}


def run_all_social_science_experiments(
    n_seeds: int = 32,
    disciplines: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Automate and score all registered psychology, behavioral science, and sociology experiments."""
    allowed = {d.strip().lower() for d in disciplines} if disciplines else None
    results: list[ExperimentResult] = []
    discipline_prefix = {
        'psych_': 'psychology',
        'behav_': 'behavioral_science',
        'soc_': 'sociology',
    }
    for exp_id, fn in EXPERIMENT_REGISTRY.items():
        if allowed:
            inferred = next((d for pref, d in discipline_prefix.items() if exp_id.startswith(pref)), None)
            if inferred and inferred not in allowed:
                continue
        res = fn(n_seeds=n_seeds)
        if allowed and res.discipline not in allowed:
            continue
        results.append(res)

    n_total = len(results)
    n_dir = sum(1 for r in results if r.replicated_direction)
    n_band = sum(1 for r in results if r.replicated_within_human_band)
    n_var_warn = sum(1 for r in results if r.variance_collapse_warning)

    by_discipline: dict[str, dict[str, int]] = {}
    for r in results:
        bucket = by_discipline.setdefault(
            r.discipline, {'total': 0, 'direction_pass': 0, 'human_band_pass': 0}
        )
        bucket['total'] += 1
        bucket['direction_pass'] += int(r.replicated_direction)
        bucket['human_band_pass'] += int(r.replicated_within_human_band)

    return {
        'provenance': 'synthetic_agent_simulation_benchmarked_against_published_human_literature',
        'summary': {
            'total_experiments': n_total,
            'n_seeds_per_experiment': n_seeds,
            'direction_replicated': n_dir,
            'human_band_replicated': n_band,
            'variance_collapse_warnings': n_var_warn,
            'replication_rate_pct': round(100.0 * n_band / n_total, 2) if n_total else 0.0,
            'by_discipline': by_discipline,
        },
        'experiments': [asdict(r) for r in results],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description='Run the Automated Whole-Society Social Science Experiment Suite.'
    )
    parser.add_argument('--seeds', type=int, default=32, help='Paired CRN seeds per experiment.')
    parser.add_argument(
        '--discipline',
        action='append',
        choices=['psychology', 'behavioral_science', 'sociology'],
        help='Filter to specific discipline(s). Defaults to all 3.',
    )
    args = parser.parse_args(argv)
    report = run_all_social_science_experiments(n_seeds=args.seeds, disciplines=args.discipline)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
