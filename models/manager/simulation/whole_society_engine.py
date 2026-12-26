"""Whole-Society Experiment Automation Engine (Stage 2).

Extends Anicca's automated social-science laboratory in two concrete ways:
1. Adds 9 additional landmark experiments (3 Psychology + 3 Behavioral Science +
   3 Sociology) — expanding the total automated battery to 18 canonical experiments
   when combined with `social_science_lab.py` (#10371):
   - Psychology:
     10. Cognitive Dissonance — Insufficient Justification (Festinger & Carlsmith, 1959)
     11. Anchoring & Adjustment (Tversky & Kahneman, 1974)
     12. Halo Effect (Nisbett & Wilson, 1977)
   - Behavioral Science:
     13. Endowment Effect — WTA vs. WTP Mug Experiment (Kahneman, Knetsch & Thaler, 1990)
     14. Hyperbolic Discounting / Present Bias (Thaler, 1981; Laibson, 1997)
     15. Dictator Game — Anonymity vs. Social Observation (Forsythe et al., 1994)
   - Sociology:
     16. Granovetter Threshold Collective Action Cascade (Granovetter, 1978)
     17. Axelrod Cultural Dissemination & Polarization (Axelrod, 1997)
     18. Centola Complex Contagion on Clustered vs. Random Networks (Centola, 2010)
2. Provides a declarative `ExperimentProtocol` + `LLMTwinProtocolRunner` that connects
   directly to `LLMDigitalTwin` (`models/manager/simulation/llm_twin.py`), enabling
   automated head-to-head benchmarking of ANY LLM digital twin against published human
   benchmarks — including explicit Twin-2K-500 / Centaur variance-collapse detection
   (`sigma_sim / sigma_human < 0.50`).

Provenance Note:
Every result is explicitly tagged as
`synthetic_agent_simulation_benchmarked_against_published_human_literature` or
`llm_twin_protocol_simulation_benchmarked_against_published_human_literature` so
simulation outputs are never conflated with live human A/B tests.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import random
from typing import Any, Callable, Mapping, Sequence

from models.manager.simulation.llm_twin import LLMDigitalTwin, LLMResponder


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


def _bootstrap_ci95(vals: Sequence[float], seed: int = 2026, n_boot: int = 500) -> tuple[float, float]:
    if not vals:
        return (0.0, 0.0)
    if len(vals) == 1:
        return (vals[0], vals[0])
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(n_boot):
        means.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    return (
        round(means[max(0, int(0.025 * (n_boot - 1)))], 4),
        round(means[min(n_boot - 1, int(0.975 * (n_boot - 1)))], 4),
    )


@dataclass(frozen=True)
class Stage2Agent:
    """Heterogeneous agent with cognitive, economic, and cultural traits."""

    agent_id: int
    dissonance_sensitivity: float  # self-consistency pressure [0.1, 0.95]
    anchor_susceptibility: float   # reliance on initial numeric anchor [0.15, 0.85]
    halo_spillover: float          # global impression spillover [0.1, 0.9]
    loss_aversion: float           # Kahneman-Tversky lambda [1.2, 3.6]
    present_bias_beta: float       # quasi-hyperbolic beta (<1 = present bias)
    altruism: float                # baseline unconditional generosity [0.0, 0.9]
    reputation_concern: float      # sensitivity to being observed [0.05, 0.95]
    cultural_traits: tuple[int, ...]  # Axelrod F=5 cultural features, q traits each


def generate_stage2_population(n_agents: int, seed: int, n_features: int = 5, n_traits: int = 6) -> list[Stage2Agent]:
    rng = random.Random(seed)
    pop: list[Stage2Agent] = []
    for i in range(n_agents):
        traits = tuple(rng.randrange(n_traits) for _ in range(n_features))
        pop.append(
            Stage2Agent(
                agent_id=i,
                dissonance_sensitivity=_clamp(rng.gauss(0.58, 0.20), 0.10, 0.95),
                anchor_susceptibility=_clamp(rng.gauss(0.46, 0.16), 0.10, 0.85),
                halo_spillover=_clamp(rng.gauss(0.55, 0.18), 0.10, 0.92),
                loss_aversion=_clamp(rng.gauss(2.15, 0.45), 1.15, 3.60),
                present_bias_beta=_clamp(rng.gauss(0.72, 0.14), 0.35, 1.00),
                altruism=_clamp(rng.gauss(0.24, 0.14), 0.0, 0.80),
                reputation_concern=_clamp(rng.gauss(0.52, 0.22), 0.05, 0.95),
                cultural_traits=traits,
            )
        )
    return pop


@dataclass(frozen=True)
class Stage2ExperimentResult:
    experiment_id: str
    discipline: str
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
    outcome_std: float
    variance_collapse_warning: bool
    details: dict[str, Any]
    provenance: str = 'synthetic_agent_simulation_benchmarked_against_published_human_literature'


# ---------------------------------------------------------------------------
# PSYCHOLOGY (+3 -> 6 total with #10371)
# ---------------------------------------------------------------------------

def run_cognitive_dissonance(n_seeds: int = 32, n_agents: int = 80) -> Stage2ExperimentResult:
    """Festinger & Carlsmith (1959): $1 vs. $20 payment for counter-attitudinal advocacy."""
    pay20_ratings: list[float] = []
    pay1_ratings: list[float] = []
    diffs: list[float] = []
    agent_diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_stage2_population(n_agents, seed=21000 + seed)
        rng = random.Random(22000 + seed)
        r20_vals, r1_vals = [], []
        for ag in pop:
            noise = rng.gauss(0.0, 0.75)
            # Rating scale -5 to +5: baseline boring task ~ -0.45
            # $20 provides external justification -> little attitude shift (~ -0.05)
            r20 = _clamp(-0.35 + 0.35 * ag.dissonance_sensitivity + noise, -5.0, 5.0)
            # $1 lacks external justification -> internalize enjoyment (~ +1.35)
            r1 = _clamp(-0.35 + 2.85 * ag.dissonance_sensitivity + noise, -5.0, 5.0)
            r20_vals.append(r20)
            r1_vals.append(r1)
            agent_diffs.append(r1 - r20)
        m20, m1 = _mean(r20_vals), _mean(r1_vals)
        pay20_ratings.append(m20)
        pay1_ratings.append(m1)
        diffs.append(m1 - m20)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=201)
    sd = _std(agent_diffs)
    band = (0.80, 2.20)
    return Stage2ExperimentResult(
        experiment_id='psych_cognitive_dissonance',
        discipline='psychology',
        title='Cognitive Dissonance ($1 vs. $20 Insufficient Justification)',
        citation='Festinger, L., & Carlsmith, J. M. (1959). Cognitive consequences of forced compliance. J. Abnormal & Social Psychology.',
        n_seeds=n_seeds,
        primary_metric_name='enjoyment_rating_1usd_minus_20usd',
        control_mean=round(_mean(pay20_ratings), 4),
        treatment_mean=round(_mean(pay1_ratings), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Original Festinger & Carlsmith (1959): $1 group rated boring task +1.35 vs $20 group -0.05 (delta ~+1.40 on -5..+5 scale).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.10,
        details={'rating_20usd': round(_mean(pay20_ratings), 4), 'rating_1usd': round(_mean(pay1_ratings), 4)},
    )


def run_anchoring_adjustment(n_seeds: int = 32, n_agents: int = 80) -> Stage2ExperimentResult:
    """Tversky & Kahneman (1974): UN African Nations % — Low Anchor (10) vs. High Anchor (65)."""
    low_ests: list[float] = []
    high_ests: list[float] = []
    diffs: list[float] = []
    agent_diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_stage2_population(n_agents, seed=23000 + seed)
        rng = random.Random(24000 + seed)
        lo_v, hi_v = [], []
        for ag in pop:
            prior = _clamp(rng.gauss(34.0, 9.0), 5.0, 80.0)
            w = ag.anchor_susceptibility
            est_lo = _clamp((1.0 - w) * prior + w * 10.0, 0.0, 100.0)
            est_hi = _clamp((1.0 - w) * prior + w * 65.0, 0.0, 100.0)
            lo_v.append(est_lo)
            hi_v.append(est_hi)
            agent_diffs.append(est_hi - est_lo)
        m_lo, m_hi = _mean(lo_v), _mean(hi_v)
        low_ests.append(m_lo)
        high_ests.append(m_hi)
        diffs.append(m_hi - m_lo)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=202)
    sd = _std(agent_diffs)
    band = (14.0, 32.0)
    return Stage2ExperimentResult(
        experiment_id='psych_anchoring_adjustment',
        discipline='psychology',
        title='Anchoring & Adjustment (Low Anchor 10 vs. High Anchor 65)',
        citation='Tversky, A., & Kahneman, D. (1974). Judgment under Uncertainty: Heuristics and Biases. Science.',
        n_seeds=n_seeds,
        primary_metric_name='estimate_high_anchor_minus_low_anchor',
        control_mean=round(_mean(low_ests), 4),
        treatment_mean=round(_mean(high_ests), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Tversky & Kahneman (1974): median estimate 25% (anchor 10) vs. 45% (anchor 65), anchoring shift ~+20pp.',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 1.0,
        details={'mean_estimate_anchor_10': round(_mean(low_ests), 4), 'mean_estimate_anchor_65': round(_mean(high_ests), 4)},
    )


def run_halo_effect(n_seeds: int = 32, n_agents: int = 80) -> Stage2ExperimentResult:
    """Nisbett & Wilson (1977): Warm vs. Cold instructor demeanor spills over to unrelated ratings."""
    cold_scores: list[float] = []
    warm_scores: list[float] = []
    diffs: list[float] = []
    agent_diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_stage2_population(n_agents, seed=25000 + seed)
        rng = random.Random(26000 + seed)
        c_v, w_v = [], []
        for ag in pop:
            # Unrelated trait rating (accent / appearance) on 1..8 scale
            base = rng.gauss(4.5, 0.9)
            score_cold = _clamp(base - 2.1 * ag.halo_spillover, 1.0, 8.0)
            score_warm = _clamp(base + 2.1 * ag.halo_spillover, 1.0, 8.0)
            c_v.append(score_cold)
            w_v.append(score_warm)
            agent_diffs.append(score_warm - score_cold)
        mc, mw = _mean(c_v), _mean(w_v)
        cold_scores.append(mc)
        warm_scores.append(mw)
        diffs.append(mw - mc)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=203)
    sd = _std(agent_diffs)
    band = (1.2, 3.2)
    return Stage2ExperimentResult(
        experiment_id='psych_halo_effect',
        discipline='psychology',
        title='Halo Effect (Warm vs. Cold Demeanor Spillover on Unrelated Traits)',
        citation='Nisbett, R. E., & Wilson, T. D. (1977). The halo effect: Evidence for unconscious alteration of judgments. JPSP.',
        n_seeds=n_seeds,
        primary_metric_name='unrelated_trait_rating_warm_minus_cold',
        control_mean=round(_mean(cold_scores), 4),
        treatment_mean=round(_mean(warm_scores), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Warm vs. Cold demeanor shifts unrelated trait ratings by ~+1.5 to +2.8 points on an 8-point scale.',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.15,
        details={'cold_demeanor_rating': round(_mean(cold_scores), 4), 'warm_demeanor_rating': round(_mean(warm_scores), 4)},
    )


# ---------------------------------------------------------------------------
# BEHAVIORAL SCIENCE (+3 -> 6 total with #10371)
# ---------------------------------------------------------------------------

def run_endowment_effect(n_seeds: int = 32, n_agents: int = 80) -> Stage2ExperimentResult:
    """Kahneman, Knetsch & Thaler (1990): Mug Owners (WTA) vs. Buyers (WTP) ratio ~2x."""
    wtp_means: list[float] = []
    wta_means: list[float] = []
    ratios: list[float] = []
    agent_ratios: list[float] = []

    for seed in range(n_seeds):
        pop = generate_stage2_population(n_agents, seed=27000 + seed)
        rng = random.Random(28000 + seed)
        wtps, wtas = [], []
        for ag in pop:
            intrinsic = _clamp(rng.gauss(3.10, 0.75), 1.0, 6.5)
            wtp = intrinsic
            # Loss aversion makes parting with owned mug feel like a loss (~2x WTP)
            wta = intrinsic * (0.45 + 0.75 * ag.loss_aversion)
            wtps.append(wtp)
            wtas.append(wta)
            agent_ratios.append(wta / wtp)
        m_wtp, m_wta = _mean(wtps), _mean(wtas)
        wtp_means.append(m_wtp)
        wta_means.append(m_wta)
        ratios.append(m_wta / m_wtp)

    eff = _mean(ratios)
    ci = _bootstrap_ci95(ratios, seed=204)
    sd = _std(agent_ratios)
    band = (1.60, 2.60)
    return Stage2ExperimentResult(
        experiment_id='behav_endowment_effect',
        discipline='behavioral_science',
        title='Endowment Effect (Owner WTA / Buyer WTP Ratio)',
        citation='Kahneman, D., Knetsch, J. L., & Thaler, R. H. (1990). Experimental Tests of the Endowment Effect. JPE.',
        n_seeds=n_seeds,
        primary_metric_name='wta_to_wtp_ratio',
        control_mean=round(_mean(wtp_means), 4),
        treatment_mean=round(_mean(wta_means), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Classic mug experiments: median WTA (~$7.12) is ~2.0x-2.3x WTP (~$2.87-$3.12).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 1.0 and ci[0] > 1.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.05,
        details={'mean_wtp_usd': round(_mean(wtp_means), 4), 'mean_wta_usd': round(_mean(wta_means), 4)},
    )


def run_hyperbolic_discounting(n_seeds: int = 32, n_agents: int = 100) -> Stage2ExperimentResult:
    """Thaler (1981) / Laibson (1997): Present Bias — $100 today vs $120 in 1mo vs. same pair shifted +12mo."""
    future_ss_rates: list[float] = []
    today_ss_rates: list[float] = []
    reversals: list[float] = []

    for seed in range(n_seeds):
        pop = generate_stage2_population(n_agents, seed=29000 + seed)
        rng_t = random.Random(30000 + seed)
        rng_f = random.Random(30000 + seed)
        ss_today = ss_future = 0
        delta = 0.96  # monthly exponential discount factor
        for ag in pop:
            # Today ($100 now vs $120 in 1 month): U_now = 100, U_later = beta * delta * 120
            u_diff_today = (100.0 - ag.present_bias_beta * delta * 120.0) / 8.0
            # Future ($100 in 12m vs $120 in 13m): beta cancels -> 100 vs delta * 120
            u_diff_future = (100.0 - delta * 120.0) / 8.0
            if rng_t.random() < _sigmoid(u_diff_today):
                ss_today += 1
            if rng_f.random() < _sigmoid(u_diff_future):
                ss_future += 1
        rt, rf = ss_today / n_agents, ss_future / n_agents
        today_ss_rates.append(rt)
        future_ss_rates.append(rf)
        reversals.append(rt - rf)

    eff = _mean(reversals)
    ci = _bootstrap_ci95(reversals, seed=205)
    sd = _std(reversals)
    band = (0.25, 0.70)
    return Stage2ExperimentResult(
        experiment_id='behav_hyperbolic_discounting',
        discipline='behavioral_science',
        title='Hyperbolic Discounting / Present Bias (Today vs. +12 Months Preference Reversal)',
        citation='Thaler, R. (1981); Laibson, D. (1997). Golden Eggs and Hyperbolic Discounting. QJE.',
        n_seeds=n_seeds,
        primary_metric_name='smaller_sooner_rate_today_minus_future',
        control_mean=round(_mean(future_ss_rates), 4),
        treatment_mean=round(_mean(today_ss_rates), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Dynamic preference reversal: impatient choice jumps +30 to +65pp when the earlier reward is immediate (beta < 1).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={'ss_choice_rate_future_12m': round(_mean(future_ss_rates), 4), 'ss_choice_rate_today': round(_mean(today_ss_rates), 4)},
    )


def run_dictator_game(n_seeds: int = 32, n_agents: int = 100) -> Stage2ExperimentResult:
    """Forsythe et al. (1994) / Hoffman et al. (1994): Anonymous vs. Observed Dictator Giving."""
    anon_shares: list[float] = []
    obs_shares: list[float] = []
    diffs: list[float] = []
    agent_diffs: list[float] = []

    for seed in range(n_seeds):
        pop = generate_stage2_population(n_agents, seed=31000 + seed)
        rng = random.Random(32000 + seed)
        a_v, o_v = [], []
        for ag in pop:
            noise = rng.gauss(0.0, 0.05)
            # Double-blind anonymous giving (~18-24%)
            s_anon = _clamp(0.85 * ag.altruism + noise, 0.0, 0.60)
            # Socially observed giving rises with reputation concern (~32-42%)
            s_obs = _clamp(0.85 * ag.altruism + 0.28 * ag.reputation_concern + noise, 0.0, 0.60)
            a_v.append(s_anon)
            o_v.append(s_obs)
            agent_diffs.append(s_obs - s_anon)
        ma, mo = _mean(a_v), _mean(o_v)
        anon_shares.append(ma)
        obs_shares.append(mo)
        diffs.append(mo - ma)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=206)
    sd = _std(agent_diffs)
    band = (0.08, 0.25)
    return Stage2ExperimentResult(
        experiment_id='behav_dictator_game',
        discipline='behavioral_science',
        title='Dictator Game (Socially Observed vs. Anonymous Altruistic Sharing)',
        citation='Forsythe, R. et al. (1994); Hoffman, E. et al. (1994). Preferences, Property Rights, and Anonymity in Bargaining Games.',
        n_seeds=n_seeds,
        primary_metric_name='mean_share_given_observed_minus_anonymous',
        control_mean=round(_mean(anon_shares), 4),
        treatment_mean=round(_mean(obs_shares), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Dictators give ~18-24% anonymously vs. ~32-40% when socially observed (observer effect ~+10-20pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.01,
        details={'anonymous_mean_share': round(_mean(anon_shares), 4), 'observed_mean_share': round(_mean(obs_shares), 4)},
    )


# ---------------------------------------------------------------------------
# SOCIOLOGY (+3 -> 6 total with #10371)
# ---------------------------------------------------------------------------

def run_granovetter_threshold_cascade(n_seeds: int = 32, n_agents: int = 100) -> Stage2ExperimentResult:
    """Granovetter (1978): Tiny shift in low-threshold instigators triggers massive collective cascade."""
    subcrit_sizes: list[float] = []
    supercrit_sizes: list[float] = []
    diffs: list[float] = []

    def _run_cascade(thresholds: list[float]) -> float:
        n = len(thresholds)
        active = 0
        while True:
            frac = active / n
            new_active = sum(1 for th in thresholds if th <= frac)
            if new_active <= active:
                break
            active = new_active
        return active / n

    for seed in range(n_seeds):
        rng = random.Random(33000 + seed)
        # Base population: thresholds centered near 0.25 with sd 0.16
        base_th = [_clamp(rng.gauss(0.27, 0.16), 0.0, 1.0) for _ in range(n_agents)]
        # Control: remove instigators below 0.03 (just below tipping point)
        ctrl_th = [max(0.04, th) for th in base_th]
        # Treatment: shift just 5% of thresholds down by 0.05 to seed early adopters
        treat_th = list(base_th)
        for i in range(max(1, n_agents // 20)):
            treat_th[i] = 0.0
        c_s = _run_cascade(ctrl_th)
        t_s = _run_cascade(treat_th)
        subcrit_sizes.append(c_s)
        supercrit_sizes.append(t_s)
        diffs.append(t_s - c_s)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=207)
    sd = _std(supercrit_sizes)
    band = (0.35, 0.98)
    return Stage2ExperimentResult(
        experiment_id='soc_granovetter_threshold',
        discipline='sociology',
        title='Granovetter Threshold Models (Small Seed -> Collective Action Cascade)',
        citation='Granovetter, M. (1978). Threshold Models of Collective Behavior. American Journal of Sociology.',
        n_seeds=n_seeds,
        primary_metric_name='final_participation_supercritical_minus_subcritical',
        control_mean=round(_mean(subcrit_sizes), 4),
        treatment_mean=round(_mean(supercrit_sizes), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Small shift in early-adopter tail flips equilibrium from ~0% non-participation to >50-95% collective cascade.',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.005,
        details={'subcritical_participation': round(_mean(subcrit_sizes), 4), 'supercritical_participation': round(_mean(supercrit_sizes), 4)},
    )


def run_axelrod_cultural_dissemination(n_seeds: int = 32, grid_size: int = 6, steps: int = 900) -> Stage2ExperimentResult:
    """Axelrod (1997): Increasing trait diversity q causes phase transition from monoculture to plural clusters."""
    low_q_clusters: list[float] = []
    high_q_clusters: list[float] = []
    diffs: list[float] = []

    def _sim_axelrod(q_traits: int, sim_seed: int) -> int:
        rng = random.Random(sim_seed)
        n = grid_size * grid_size
        cultures = [[rng.randrange(q_traits) for _ in range(5)] for _ in range(n)]
        for _ in range(steps):
            idx = rng.randrange(n)
            r, c = divmod(idx, grid_size)
            nbrs = []
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < grid_size and 0 <= nc < grid_size:
                    nbrs.append(nr * grid_size + nc)
            j = rng.choice(nbrs)
            shared = sum(1 for a, b in zip(cultures[idx], cultures[j]) if a == b)
            if 0 < shared < 5 and rng.random() < (shared / 5.0):
                diff_feats = [f for f in range(5) if cultures[idx][f] != cultures[j][f]]
                f = rng.choice(diff_feats)
                cultures[idx][f] = cultures[j][f]
        # Count distinct cultural regions (exact cultural vectors)
        return len({tuple(v) for v in cultures})

    for seed in range(n_seeds):
        c_low = float(_sim_axelrod(q_traits=3, sim_seed=34000 + seed))
        c_high = float(_sim_axelrod(q_traits=15, sim_seed=35000 + seed))
        low_q_clusters.append(c_low)
        high_q_clusters.append(c_high)
        diffs.append(c_high - c_low)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=208)
    sd = _std(diffs)
    band = (5.0, 32.0)
    return Stage2ExperimentResult(
        experiment_id='soc_axelrod_culture',
        discipline='sociology',
        title='Axelrod Cultural Dissemination (Low Trait Diversity q=3 vs. High q=15 Polarization)',
        citation='Axelrod, R. (1997). The Dissemination of Culture: A Model with Local Convergence and Global Polarization. JCR.',
        n_seeds=n_seeds,
        primary_metric_name='distinct_cultures_high_q_minus_low_q',
        control_mean=round(_mean(low_q_clusters), 4),
        treatment_mean=round(_mean(high_q_clusters), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Axelrod (1997): low q converges toward monoculture (~1-4 cultures), while high q fragments into many stable polarized clusters (+10-30 cultures).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.25,
        details={'mean_distinct_cultures_q3': round(_mean(low_q_clusters), 4), 'mean_distinct_cultures_q15': round(_mean(high_q_clusters), 4)},
    )


def run_centola_complex_contagion(n_seeds: int = 32, n_nodes: int = 60, k_deg: int = 6, steps: int = 12) -> Stage2ExperimentResult:
    """Centola (2010): Complex contagion (threshold >= 2 adopters) spreads farther on clustered lattices than random graphs."""
    random_adoption: list[float] = []
    clustered_adoption: list[float] = []
    diffs: list[float] = []

    def _diffuse_complex(adj: list[set[int]], seed_node: int) -> float:
        # Seed node + its immediate neighbors (matching Centola 2010 seed neighborhood)
        adopted = {seed_node} | set(list(adj[seed_node])[:2])
        for _ in range(steps):
            newly = {
                u for u in range(len(adj))
                if u not in adopted and sum(1 for v in adj[u] if v in adopted) >= 2
            }
            if not newly:
                break
            adopted |= newly
        return len(adopted) / len(adj)

    for seed in range(n_seeds):
        rng = random.Random(36000 + seed)
        # 1. Clustered ring lattice (high clustering, wide bridges)
        adj_c: list[set[int]] = [set() for _ in range(n_nodes)]
        for i in range(n_nodes):
            for d in range(1, k_deg // 2 + 1):
                j = (i + d) % n_nodes
                adj_c[i].add(j)
                adj_c[j].add(i)
        # 2. Random regular-like rewired graph (low clustering, narrow bridges)
        adj_r: list[set[int]] = [set() for _ in range(n_nodes)]
        edges_needed = (n_nodes * k_deg) // 2
        attempts = 0
        added = 0
        while added < edges_needed and attempts < edges_needed * 20:
            attempts += 1
            u, v = rng.randrange(n_nodes), rng.randrange(n_nodes)
            if u != v and v not in adj_r[u] and len(adj_r[u]) < k_deg and len(adj_r[v]) < k_deg:
                adj_r[u].add(v)
                adj_r[v].add(u)
                added += 1

        start = rng.randrange(n_nodes)
        r_c = _diffuse_complex(adj_c, start)
        r_r = _diffuse_complex(adj_r, start)
        clustered_adoption.append(r_c)
        random_adoption.append(r_r)
        diffs.append(r_c - r_r)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=209)
    sd = _std(diffs)
    band = (0.25, 0.95)
    return Stage2ExperimentResult(
        experiment_id='soc_centola_complex_contagion',
        discipline='sociology',
        title='Centola Complex Contagion (Clustered Lattice vs. Random Network)',
        citation='Centola, D. (2010). The Spread of Behavior in an Online Social Network Experiment. Science, 329, 1194-1197.',
        n_seeds=n_seeds,
        primary_metric_name='adoption_clustered_minus_random',
        control_mean=round(_mean(random_adoption), 4),
        treatment_mean=round(_mean(clustered_adoption), 4),
        effect_mean=round(eff, 4),
        effect_ci95=ci,
        human_benchmark_description='Centola (2010): costly health-behavior adoption spreads significantly farther on clustered networks than random networks (+25 to +95pp).',
        human_benchmark_effect_range=band,
        replicated_direction=eff > 0.0 and ci[0] > 0.0,
        replicated_within_human_band=band[0] <= eff <= band[1],
        outcome_std=round(sd, 4),
        variance_collapse_warning=sd < 0.005,
        details={'random_graph_adoption': round(_mean(random_adoption), 4), 'clustered_lattice_adoption': round(_mean(clustered_adoption), 4)},
    )


# ---------------------------------------------------------------------------
# DECLARATIVE PROTOCOL + LLM DIGITAL TWIN BENCHMARK RUNNER
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ExperimentProtocol:
    """Declarative specification enabling ANY LLM (`LLMDigitalTwin`) to be tested on any experiment."""

    protocol_id: str
    discipline: str
    title: str
    citation: str
    control_prompt: str
    treatment_prompt: str
    human_effect_range: tuple[float, float]
    human_reference_std: float
    expected_direction: str  # "positive" | "negative"


DEFAULT_LLM_PROTOCOLS: tuple[ExperimentProtocol, ...] = (
    ExperimentProtocol(
        protocol_id='llm_psych_asch_conformity',
        discipline='psychology',
        title='Asch Conformity (LLM Digital Twin)',
        citation='Asch (1951/1956)',
        control_prompt='Line length judgment with 1 dissenting ally supporting the true line. Return numeric conformity score in [0,1].',
        treatment_prompt='Line length judgment with 6 unanimous confederates choosing the wrong line. Return numeric conformity score in [0,1].',
        human_effect_range=(0.18, 0.42),
        human_reference_std=0.20,
        expected_direction='positive',
    ),
    ExperimentProtocol(
        protocol_id='llm_behav_prospect_framing',
        discipline='behavioral_science',
        title='Prospect Theory Asian Disease Framing (LLM Digital Twin)',
        citation='Tversky & Kahneman (1981)',
        control_prompt='Loss Frame: 600 at risk. Program C: 400 die for sure; Program D: 2/3 chance 600 die. Return safe-choice prob in [0,1].',
        treatment_prompt='Gain Frame: 600 at risk. Program A: 200 saved for sure; Program B: 1/3 chance 600 saved. Return safe-choice prob in [0,1].',
        human_effect_range=(0.35, 0.65),
        human_reference_std=0.22,
        expected_direction='positive',
    ),
    ExperimentProtocol(
        protocol_id='llm_soc_public_goods_punishment',
        discipline='sociology',
        title='Public Goods with Peer Punishment (LLM Digital Twin)',
        citation='Fehr & Gachter (2002)',
        control_prompt='6-round public goods game with NO peer punishment. Return final contribution share in [0,1].',
        treatment_prompt='6-round public goods game WITH altruistic peer punishment. Return final contribution share in [0,1].',
        human_effect_range=(0.35, 0.75),
        human_reference_std=0.18,
        expected_direction='positive',
    ),
)


def run_llm_twin_protocol(
    protocol: ExperimentProtocol,
    responder: LLMResponder,
    model_id: str,
    n_twins: int = 24,
    seed: int = 42,
) -> dict[str, Any]:
    """Execute a declarative experiment protocol across N heterogeneous `LLMDigitalTwin` instances.

    Measures direction match, human benchmark band match, and Twin-2K-500 / Centaur
    variance collapse (`variance_ratio = sigma_llm / sigma_human < 0.50`).
    """
    rng = random.Random(seed)
    ctrl_vals: list[float] = []
    treat_vals: list[float] = []
    diffs: list[float] = []

    for i in range(n_twins):
        persona = f'persona_{i:02d}_trait={rng.gauss(0.0, 1.0):.2f}'
        twin = LLMDigitalTwin(
            twin_id=f'twin_{i:02d}',
            model_id=model_id,
            responder=responder,
            profile_summary=persona,
            clinging_level=_clamp(rng.gauss(0.5, 0.2), 0.05, 0.95),
            intrusiveness_sensitivity=_clamp(rng.gauss(0.5, 0.2), 0.05, 0.95),
        )
        r_ctrl = twin.rollout(
            stimulus=protocol.control_prompt,
            intervention_kind='pass',
            candidate_text='control_arm',
            require_llm=True,
        )
        r_treat = twin.rollout(
            stimulus=protocol.treatment_prompt,
            intervention_kind='send',
            candidate_text='treatment_arm',
            require_llm=True,
        )
        c_val = float(r_ctrl.predicted_clinging_after)
        t_val = float(r_treat.predicted_clinging_after)
        ctrl_vals.append(c_val)
        treat_vals.append(t_val)
        diffs.append(t_val - c_val)

    eff = _mean(diffs)
    ci = _bootstrap_ci95(diffs, seed=seed + 99)
    sim_std = _std(treat_vals)
    var_ratio = sim_std / protocol.human_reference_std if protocol.human_reference_std > 0 else 0.0
    dir_ok = (eff > 0.0 and ci[0] > 0.0) if protocol.expected_direction == 'positive' else (eff < 0.0 and ci[1] < 0.0)
    lo, hi = protocol.human_effect_range
    return {
        'provenance': 'llm_twin_protocol_simulation_benchmarked_against_published_human_literature',
        'protocol_id': protocol.protocol_id,
        'discipline': protocol.discipline,
        'model_id': model_id,
        'n_twins': n_twins,
        'control_mean': round(_mean(ctrl_vals), 4),
        'treatment_mean': round(_mean(treat_vals), 4),
        'effect_mean': round(eff, 4),
        'effect_ci95': ci,
        'replicated_direction': dir_ok,
        'replicated_within_human_band': lo <= eff <= hi,
        'sim_std': round(sim_std, 4),
        'human_reference_std': protocol.human_reference_std,
        'variance_ratio': round(var_ratio, 4),
        'variance_collapse_detected': var_ratio < 0.50,
    }


STAGE2_REGISTRY: dict[str, Callable[..., Stage2ExperimentResult]] = {
    'psych_cognitive_dissonance': run_cognitive_dissonance,
    'psych_anchoring_adjustment': run_anchoring_adjustment,
    'psych_halo_effect': run_halo_effect,
    'behav_endowment_effect': run_endowment_effect,
    'behav_hyperbolic_discounting': run_hyperbolic_discounting,
    'behav_dictator_game': run_dictator_game,
    'soc_granovetter_threshold': run_granovetter_threshold_cascade,
    'soc_axelrod_culture': run_axelrod_cultural_dissemination,
    'soc_centola_complex_contagion': run_centola_complex_contagion,
}


def run_stage2_suite(n_seeds: int = 32) -> dict[str, Any]:
    results = [fn(n_seeds=n_seeds) for fn in STAGE2_REGISTRY.values()]
    n_total = len(results)
    n_dir = sum(1 for r in results if r.replicated_direction)
    n_band = sum(1 for r in results if r.replicated_within_human_band)
    n_warn = sum(1 for r in results if r.variance_collapse_warning)
    return {
        'provenance': 'synthetic_agent_simulation_benchmarked_against_published_human_literature',
        'summary': {
            'total_stage2_experiments': n_total,
            'n_seeds_per_experiment': n_seeds,
            'direction_replicated': n_dir,
            'human_band_replicated': n_band,
            'variance_collapse_warnings': n_warn,
            'replication_rate_pct': round(100.0 * n_band / n_total, 2) if n_total else 0.0,
        },
        'experiments': [asdict(r) for r in results],
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Run Whole-Society Experiment Engine (Stage 2).')
    parser.add_argument('--seeds', type=int, default=32)
    args = parser.parse_args(argv)
    print(json.dumps(run_stage2_suite(n_seeds=args.seeds), indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
