"""2x2 Factorial Social Influence & Counterfactual Intervention do(a) simulator.

Supports exact decomposition of Information Effect vs. Exposure Effect vs. Interaction,
plus Common Random Numbers (CRN) counterfactual intervention uplift with 95% bootstrap CI.
"""
from dataclasses import dataclass
import random


@dataclass(frozen=True)
class InterventionPolicy:
    name: str
    exposure_temperature: float = 1.0  # 0.0 = uniform exposure, >0 = popularity-weighted
    info_blend: float = 1.0            # 0.0 = fixed 0.5 info, 1.0 = full real popularity info
    intervention_id: str = 'none'


def gini_coefficient(values):
    """Compute exact Gini coefficient in [0, 1] for non-negative counts."""
    vals = sorted(float(v) for v in values)
    n = len(vals)
    if n == 0:
        return 0.0
    total = sum(vals)
    if total <= 0.0:
        return 0.0
    weighted_sum = sum((2 * (i + 1) - n - 1) * v for i, v in enumerate(vals))
    return weighted_sum / (n * total)


def _weighted_choice(rng, weights):
    total = sum(weights)
    if total <= 0.0:
        return rng.randrange(len(weights))
    threshold = rng.random() * total
    cumulative = 0.0
    for idx, w in enumerate(weights):
        cumulative += w
        if cumulative >= threshold:
            return idx
    return len(weights) - 1


def simulate_world(
    *,
    engine,
    seed,
    n_events=250,
    n_items=10,
    exposure_temperature=1.0,
    info_blend=1.0,
    intervention_id='none',
    personas=('social_sensitive', 'balanced'),
    orders=('normal', 'reversed'),
):
    """Run one deterministic artificial society/market world."""
    rng = random.Random(seed)
    downloads = [0] * n_items
    total_downloads = 0

    for _ in range(n_events):
        persona = personas[rng.randrange(len(personas))]
        order = orders[rng.randrange(len(orders))]

        # Step 1: Exposure mechanism
        if exposure_temperature <= 0.0:
            item_idx = rng.randrange(n_items)
        else:
            weights = [(d + 1.0) ** (1.5 * exposure_temperature) for d in downloads]
            item_idx = _weighted_choice(rng, weights)

        # Step 2: Popularity information signal
        max_dl = max(downloads)
        raw_pop = (downloads[item_idx] / max_dl) if max_dl > 0 else 0.5
        info_signal = 0.5 * (1.0 - info_blend) + raw_pop * info_blend

        # Step 3: Multi-fidelity Manager choice probability
        slice_key = (persona, order, intervention_id)
        prob = engine.predict(slice_key, info_signal)
        if rng.random() < prob:
            downloads[item_idx] += 1
            total_downloads += 1

    return {
        'download_rate': total_downloads / float(n_events) if n_events > 0 else 0.0,
        'gini': gini_coefficient(downloads),
        'downloads': downloads,
    }


def run_factorial_experiment(
    *,
    engine,
    n_seeds=16,
    n_events=250,
    n_items=10,
    base_seed=0,
    intervention_id='none',
):
    """Run 2x2 factorial design (A/B/C/D) across n_seeds worlds with Common Random Numbers."""
    configs = {
        'A': {'info_blend': 0.0, 'exposure_temperature': 0.0},
        'B': {'info_blend': 1.0, 'exposure_temperature': 0.0},
        'C': {'info_blend': 0.0, 'exposure_temperature': 1.0},
        'D': {'info_blend': 1.0, 'exposure_temperature': 1.0},
    }

    conditions = {}
    for label, cfg in configs.items():
        dl_rates = []
        ginis = []
        for s in range(n_seeds):
            res = simulate_world(
                engine=engine,
                seed=base_seed + s,
                n_events=n_events,
                n_items=n_items,
                exposure_temperature=cfg['exposure_temperature'],
                info_blend=cfg['info_blend'],
                intervention_id=intervention_id,
            )
            dl_rates.append(res['download_rate'])
            ginis.append(res['gini'])
        conditions[label] = {
            'download_rate': sum(dl_rates) / len(dl_rates),
            'gini': sum(ginis) / len(ginis),
        }

    y00_dl, y10_dl = conditions['A']['download_rate'], conditions['B']['download_rate']
    y01_dl, y11_dl = conditions['C']['download_rate'], conditions['D']['download_rate']

    y00_g, y10_g = conditions['A']['gini'], conditions['B']['gini']
    y01_g, y11_g = conditions['C']['gini'], conditions['D']['gini']

    effects = {
        'info_download_rate': ((y10_dl - y00_dl) + (y11_dl - y01_dl)) / 2.0,
        'exposure_download_rate': ((y01_dl - y00_dl) + (y11_dl - y10_dl)) / 2.0,
        'interaction_download_rate': y11_dl - y10_dl - y01_dl + y00_dl,
        'info_gini': ((y10_g - y00_g) + (y11_g - y01_g)) / 2.0,
        'exposure_gini': ((y01_g - y00_g) + (y11_g - y10_g)) / 2.0,
        'interaction_gini': y11_g - y10_g - y01_g + y00_g,
    }

    return {
        'n_seeds': n_seeds,
        'n_events': n_events,
        'conditions': conditions,
        'effects': effects,
    }


def _bootstrap_ci95(deltas, n_resamples=1000, seed=12345):
    if not deltas:
        return (0.0, 0.0)
    rng = random.Random(seed)
    n = len(deltas)
    means = []
    for _ in range(n_resamples):
        sample_mean = sum(deltas[rng.randrange(n)] for _ in range(n)) / n
        means.append(sample_mean)
    means.sort()
    low = means[int(0.025 * n_resamples)]
    high = means[int(0.975 * n_resamples)]
    return (low, high)


def compare_interventions(
    *,
    engine,
    baseline_policy,
    treatment_policy,
    n_seeds=16,
    n_events=250,
    n_items=10,
    base_seed=0,
):
    """Evaluate counterfactual intervention do(a_1) vs baseline do(a_0) using paired CRN."""
    dl_deltas = []
    gini_deltas = []
    for s in range(n_seeds):
        world_seed = base_seed + s
        base = simulate_world(
            engine=engine,
            seed=world_seed,
            n_events=n_events,
            n_items=n_items,
            exposure_temperature=baseline_policy.exposure_temperature,
            info_blend=baseline_policy.info_blend,
            intervention_id=baseline_policy.intervention_id,
        )
        treat = simulate_world(
            engine=engine,
            seed=world_seed,
            n_events=n_events,
            n_items=n_items,
            exposure_temperature=treatment_policy.exposure_temperature,
            info_blend=treatment_policy.info_blend,
            intervention_id=treatment_policy.intervention_id,
        )
        dl_deltas.append(treat['download_rate'] - base['download_rate'])
        gini_deltas.append(treat['gini'] - base['gini'])

    return {
        'baseline': baseline_policy.name,
        'treatment': treatment_policy.name,
        'n_seeds': n_seeds,
        'download_rate_delta_mean': sum(dl_deltas) / len(dl_deltas),
        'download_rate_delta_ci95': _bootstrap_ci95(dl_deltas, seed=base_seed + 1),
        'gini_delta_mean': sum(gini_deltas) / len(gini_deltas),
        'gini_delta_ci95': _bootstrap_ci95(gini_deltas, seed=base_seed + 2),
    }


def simulate_graph_intervention_crn(
    *,
    graph,
    baseline_seed_adoption,
    treatment_seed_adoption,
    steps=2,
    info_gain=0.4,
    exposure_gain=0.2,
):
    """Evaluate counterfactual seed adoption on a SocialInfluenceGraph separating Info vs Exposure."""
    def _mean(d):
        return sum(d.values()) / len(d) if d else 0.0

    base_full = graph.propagate(
        seed_adoption=baseline_seed_adoption,
        steps=steps,
        info_gain=info_gain,
        exposure_gain=exposure_gain,
    )
    treat_full = graph.propagate(
        seed_adoption=treatment_seed_adoption,
        steps=steps,
        info_gain=info_gain,
        exposure_gain=exposure_gain,
    )
    base_info = graph.propagate(
        seed_adoption=baseline_seed_adoption,
        steps=steps,
        info_gain=info_gain,
        exposure_gain=0.0,
    )
    treat_info = graph.propagate(
        seed_adoption=treatment_seed_adoption,
        steps=steps,
        info_gain=info_gain,
        exposure_gain=0.0,
    )
    base_exp = graph.propagate(
        seed_adoption=baseline_seed_adoption,
        steps=steps,
        info_gain=0.0,
        exposure_gain=exposure_gain,
    )
    treat_exp = graph.propagate(
        seed_adoption=treatment_seed_adoption,
        steps=steps,
        info_gain=0.0,
        exposure_gain=exposure_gain,
    )

    base_m = _mean(base_full)
    treat_m = _mean(treat_full)
    return {
        'steps': steps,
        'baseline_mean_adoption': base_m,
        'treatment_mean_adoption': treat_m,
        'uplift_mean': treat_m - base_m,
        'info_only_uplift': _mean(treat_info) - _mean(base_info),
        'exposure_only_uplift': _mean(treat_exp) - _mean(base_exp),
    }
