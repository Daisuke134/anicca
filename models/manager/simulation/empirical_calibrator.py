"""Empirical Walk-Forward Surface Calibrator & Calibrated Society Simulation Engine.

Connects real-world observation ledgers (SNS `calibration-log.jsonl` and ClientWork
`clientwork-forecast-ledger.csv`) directly to the society simulation engine
(`factorial_society.py`) with strict no-future-leakage walk-forward evaluation:

1. Canonicalizes fragmented surface/platform labels (e.g. `99Freelas`/`99freelas`,
   `NEAR`/`NEAR AI Agent Market`/`NEAR Agent Market`).
2. Fits an online Hierarchical Beta-Binomial + Log-Odds Shift calibrator per surface,
   correcting both global over/under-confidence and surface base-rate inversion while
   preserving within-surface ranking from the base simulator.
3. Wraps any base simulator engine into `CalibratedSocietyEngine` so
   `factorial_society.run_factorial_experiment` and `compare_interventions` execute
   using empirically grounded probabilities rather than uncalibrated priors.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

from models.manager.simulation.factorial_society import (
    InterventionPolicy,
    compare_interventions,
    run_factorial_experiment,
)
from models.manager.simulation.multifidelity import PchipSurface

_EPS = 1e-6

_SURFACE_ALIASES = {
    '99freelas': '99freelas',
    'botpool': 'botpool',
    'coconala': 'coconala',
    'crowdworks': 'crowdworks',
    'hubstaff talent': 'hubstaff_talent',
    'lancers': 'lancers',
    'near': 'near_agent_market',
    'near ai agent market': 'near_agent_market',
    'near agent market': 'near_agent_market',
    'soyfreelancer': 'soyfreelancer',
    'wellfound': 'wellfound',
    'x/email': 'x_email',
    'ugig.net': 'ugig_net',
    'bluesky_messaging': 'bluesky_messaging',
    'x_messaging': 'x_messaging',
}


def canonicalize_surface(raw: str | None) -> str:
    """Normalize surface/platform names so fragmented labels share statistical strength."""
    cleaned = (raw or '').strip().lower()
    if not cleaned:
        return 'unknown'
    if cleaned in _SURFACE_ALIASES:
        return _SURFACE_ALIASES[cleaned]
    return cleaned.replace(' ', '_').replace('/', '_').replace('.', '_')


def _clip_prob(p: float) -> float:
    return min(1.0 - _EPS, max(_EPS, float(p)))


def _logit(p: float) -> float:
    pc = _clip_prob(p)
    return math.log(pc / (1.0 - pc))


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


@dataclass(frozen=True)
class CalibrationObservation:
    """Single real-world (predicted probability, observed binary outcome) record."""

    surface: str
    p_raw: float
    y: float
    timestamp: str = ''
    source: str = 'empirical'
    record_id: str = ''


def load_sns_calibration_ledger(path: str | Path) -> list[CalibrationObservation]:
    """Load real SNS observations from `team/twin/calibration-log.jsonl`."""
    observations: list[CalibrationObservation] = []
    with Path(path).open('r', encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if 'p_event' not in row or 'y' not in row:
                continue
            observations.append(
                CalibrationObservation(
                    surface=canonicalize_surface(row.get('surface')),
                    p_raw=_clip_prob(float(row['p_event'])),
                    y=1.0 if float(row['y']) >= 0.5 else 0.0,
                    timestamp=str(row.get('ts_utc') or row.get('read_at_utc') or ''),
                    source='sns_calibration_log',
                    record_id=str(row.get('intervention_id') or row.get('object_id') or ''),
                )
            )
    observations.sort(key=lambda o: (o.timestamp, o.record_id))
    return observations


def load_clientwork_forecast_ledger(path: str | Path) -> list[CalibrationObservation]:
    """Load resolved real ClientWork observations from `clientwork-forecast-ledger.csv`."""
    observations: list[CalibrationObservation] = []
    with Path(path).open('r', encoding='utf-8', newline='') as fh:
        for row in csv.DictReader(fh):
            y_raw = (row.get('actual_replied_48h') or '').strip().lower()
            p_raw = (row.get('p_reply_48h') or '').strip()
            if y_raw not in ('y', 'n', '1', '0', 'yes', 'no', 'true', 'false') or not p_raw:
                continue
            observations.append(
                CalibrationObservation(
                    surface=canonicalize_surface(row.get('platform')),
                    p_raw=_clip_prob(float(p_raw)),
                    y=1.0 if y_raw in ('y', '1', 'yes', 'true') else 0.0,
                    timestamp=str(row.get('resolved_at_jst') or row.get('created_at_jst') or ''),
                    source='clientwork_forecast_ledger',
                    record_id=str(row.get('forecast_id') or row.get('job_id') or ''),
                )
            )
    observations.sort(key=lambda o: (o.timestamp, o.record_id))
    return observations


def brier_score(probs: Sequence[float], outcomes: Sequence[float]) -> float:
    if not probs:
        return 0.0
    return sum((float(p) - float(y)) ** 2 for p, y in zip(probs, outcomes)) / len(probs)


def expected_calibration_error(probs: Sequence[float], outcomes: Sequence[float], n_bins: int = 10) -> float:
    if not probs:
        return 0.0
    n = len(probs)
    buckets: list[list[tuple[float, float]]] = [[] for _ in range(n_bins)]
    for p, y in zip(probs, outcomes):
        idx = min(n_bins - 1, max(0, int(float(p) * n_bins)))
        buckets[idx].append((float(p), float(y)))
    ece = 0.0
    for b in buckets:
        if not b:
            continue
        avg_p = sum(x[0] for x in b) / len(b)
        avg_y = sum(x[1] for x in b) / len(b)
        ece += (len(b) / n) * abs(avg_p - avg_y)
    return ece


def roc_auc(probs: Sequence[float], outcomes: Sequence[float]) -> float | None:
    pos = [float(p) for p, y in zip(probs, outcomes) if float(y) >= 0.5]
    neg = [float(p) for p, y in zip(probs, outcomes) if float(y) < 0.5]
    if not pos or not neg:
        return None
    wins = 0.0
    for a in pos:
        for b in neg:
            if a > b:
                wins += 1.0
            elif a == b:
                wins += 0.5
    return wins / (len(pos) * len(neg))


class EmpiricalSurfaceCalibrator:
    """Online Hierarchical Beta-Binomial + Log-Odds Shift calibrator per surface.

    Maintains a global Beta prior updated from all observed outcomes and per-surface
    posterior base rates. At prediction time, shifts the base simulator's logit toward
    the surface posterior base rate while retaining dampened within-surface ranking.
    """

    def __init__(
        self,
        *,
        prior_strength: float = 4.0,
        global_prior_alpha: float = 1.0,
        global_prior_beta: float = 9.0,
        slope_weight: float = 0.35,
    ) -> None:
        self.prior_strength = float(prior_strength)
        self.global_prior_alpha = float(global_prior_alpha)
        self.global_prior_beta = float(global_prior_beta)
        self.slope_weight = float(slope_weight)
        self._global_n = 0
        self._global_y = 0.0
        self._surface_n: dict[str, int] = defaultdict(int)
        self._surface_y: dict[str, float] = defaultdict(float)
        self._surface_logit_sum: dict[str, float] = defaultdict(float)

    def update(self, surface: str, p_raw: float, y: float) -> None:
        s = canonicalize_surface(surface)
        y_val = 1.0 if float(y) >= 0.5 else 0.0
        self._global_n += 1
        self._global_y += y_val
        self._surface_n[s] += 1
        self._surface_y[s] += y_val
        self._surface_logit_sum[s] += _logit(p_raw)

    def fit(self, observations: Iterable[CalibrationObservation]) -> 'EmpiricalSurfaceCalibrator':
        for obs in observations:
            self.update(obs.surface, obs.p_raw, obs.y)
        return self

    def global_base_rate(self) -> float:
        return (self.global_prior_alpha + self._global_y) / (
            self.global_prior_alpha + self.global_prior_beta + self._global_n
        )

    def surface_base_rate(self, surface: str) -> float:
        s = canonicalize_surface(surface)
        g_rate = self.global_base_rate()
        alpha_s = self.prior_strength * g_rate
        beta_s = self.prior_strength * (1.0 - g_rate)
        n_s = self._surface_n.get(s, 0)
        y_s = self._surface_y.get(s, 0.0)
        return _clip_prob((alpha_s + y_s) / (alpha_s + beta_s + n_s))

    def calibrate(self, surface: str, p_raw: float) -> float:
        """Calibrate raw simulator probability `p_raw` for `surface`."""
        s = canonicalize_surface(surface)
        n_s = self._surface_n.get(s, 0)
        base_rate = self.surface_base_rate(s)
        base_logit = _logit(base_rate)
        raw_logit = _logit(p_raw)

        if n_s == 0:
            # No surface history yet: blend raw probability toward empirical global base rate
            global_weight = self._global_n / (self._global_n + self.prior_strength)
            blended_logit = (1.0 - global_weight) * raw_logit + global_weight * base_logit
            return _clip_prob(_sigmoid(blended_logit))

        mean_raw_logit = self._surface_logit_sum[s] / n_s
        delta = raw_logit - mean_raw_logit
        calibrated_logit = base_logit + self.slope_weight * delta
        return _clip_prob(_sigmoid(calibrated_logit))

    def summary(self) -> dict[str, Any]:
        surfaces = {}
        for s in sorted(self._surface_n):
            n_s = self._surface_n[s]
            y_s = self._surface_y[s]
            surfaces[s] = {
                'n': n_s,
                'observed_rate': round(y_s / n_s, 4) if n_s else 0.0,
                'posterior_base_rate': round(self.surface_base_rate(s), 4),
            }
        return {
            'total_observations': self._global_n,
            'global_observed_rate': round(self._global_y / self._global_n, 4) if self._global_n else 0.0,
            'global_posterior_rate': round(self.global_base_rate(), 4),
            'surfaces': surfaces,
        }


def evaluate_walk_forward(
    observations: Sequence[CalibrationObservation],
    *,
    prior_strength: float = 4.0,
    slope_weight: float = 0.35,
) -> dict[str, Any]:
    """Strict online walk-forward evaluation (predict t using only < t, zero future leakage)."""
    cal = EmpiricalSurfaceCalibrator(prior_strength=prior_strength, slope_weight=slope_weight)
    raw_probs: list[float] = []
    cal_probs: list[float] = []
    outcomes: list[float] = []

    for obs in observations:
        p_cal = cal.calibrate(obs.surface, obs.p_raw)
        raw_probs.append(obs.p_raw)
        cal_probs.append(p_cal)
        outcomes.append(obs.y)
        cal.update(obs.surface, obs.p_raw, obs.y)

    n = len(outcomes)
    mean_y = sum(outcomes) / n if n else 0.0
    clim_probs = [mean_y] * n

    raw_brier = brier_score(raw_probs, outcomes)
    cal_brier = brier_score(cal_probs, outcomes)
    clim_brier = brier_score(clim_probs, outcomes)
    raw_ece = expected_calibration_error(raw_probs, outcomes)
    cal_ece = expected_calibration_error(cal_probs, outcomes)
    bss_vs_raw = (1.0 - cal_brier / raw_brier) if raw_brier > 0.0 else 0.0

    return {
        'n': n,
        'observed_rate': round(mean_y, 4),
        'raw_mean_p': round(sum(raw_probs) / n, 4) if n else 0.0,
        'calibrated_mean_p': round(sum(cal_probs) / n, 4) if n else 0.0,
        'raw_brier': round(raw_brier, 4),
        'calibrated_brier': round(cal_brier, 4),
        'climatology_brier': round(clim_brier, 4),
        'brier_reduction_pct': round(bss_vs_raw * 100.0, 2),
        'raw_ece': round(raw_ece, 4),
        'calibrated_ece': round(cal_ece, 4),
        'raw_roc_auc': round(roc_auc(raw_probs, outcomes), 4) if roc_auc(raw_probs, outcomes) is not None else None,
        'calibrated_roc_auc': round(roc_auc(cal_probs, outcomes), 4) if roc_auc(cal_probs, outcomes) is not None else None,
        'final_calibrator': cal.summary(),
    }


class CalibratedSocietyEngine:
    """Adapter connecting an EmpiricalSurfaceCalibrator directly into `factorial_society.py`."""

    def __init__(
        self,
        *,
        calibrator: EmpiricalSurfaceCalibrator,
        surface: str,
        base_predict_fn: Callable[[tuple[str, str, str], float], float] | None = None,
    ) -> None:
        self.calibrator = calibrator
        self.surface = canonicalize_surface(surface)
        if base_predict_fn is None:
            # Default monotone social-response curve before empirical surface calibration
            self._curves = {
                'social_sensitive': PchipSurface([0.0, 0.25, 0.5, 0.75, 1.0], [0.05, 0.12, 0.28, 0.52, 0.72]),
                'balanced': PchipSurface([0.0, 0.25, 0.5, 0.75, 1.0], [0.10, 0.16, 0.24, 0.34, 0.44]),
            }
            self._base_predict_fn = self._default_base_predict
        else:
            self._base_predict_fn = base_predict_fn

    def _default_base_predict(self, slice_key: tuple[str, str, str], info_signal: float) -> float:
        persona, order, intervention_id = slice_key
        curve = self._curves.get(persona, self._curves['balanced'])
        p = curve.evaluate(info_signal)
        if order == 'reversed':
            p = _clip_prob(p * 0.98)
        if intervention_id == 'calm_clarity':
            p = _clip_prob(p * 1.15)
        return p

    def predict(self, slice_key: tuple[str, str, str], info_signal: float) -> float:
        raw_p = self._base_predict_fn(slice_key, info_signal)
        return self.calibrator.calibrate(self.surface, raw_p)


def run_grounded_society_simulation(
    *,
    sns_ledger_path: str | Path | None = None,
    clientwork_ledger_path: str | Path | None = None,
    target_surface: str = 'bluesky_messaging',
    n_seeds: int = 32,
    n_events: int = 250,
    n_items: int = 10,
) -> dict[str, Any]:
    """Run real-data walk-forward calibration and grounded 2x2 factorial society simulation."""
    report: dict[str, Any] = {
        'data_separation': {
            'calibration_metrics': 'real_world_empirical_walk_forward',
            'factorial_counterfactuals': 'empirically_calibrated_simulation',
        },
        'walk_forward': {},
    }

    combined_obs: list[CalibrationObservation] = []
    if sns_ledger_path is not None and Path(sns_ledger_path).exists():
        sns_obs = load_sns_calibration_ledger(sns_ledger_path)
        report['walk_forward']['sns'] = evaluate_walk_forward(sns_obs)
        combined_obs.extend(sns_obs)

    if clientwork_ledger_path is not None and Path(clientwork_ledger_path).exists():
        cw_obs = load_clientwork_forecast_ledger(clientwork_ledger_path)
        report['walk_forward']['clientwork'] = evaluate_walk_forward(cw_obs)
        combined_obs.extend(cw_obs)

    if combined_obs:
        combined_obs.sort(key=lambda o: (o.timestamp, o.record_id))
        report['walk_forward']['combined'] = evaluate_walk_forward(combined_obs)

    calibrator = EmpiricalSurfaceCalibrator().fit(combined_obs)
    engine = CalibratedSocietyEngine(calibrator=calibrator, surface=target_surface)

    factorial = run_factorial_experiment(
        engine=engine,
        n_seeds=n_seeds,
        n_events=n_events,
        n_items=n_items,
        base_seed=42,
    )
    counterfactual = compare_interventions(
        engine=engine,
        baseline_policy=InterventionPolicy(name='baseline', exposure_temperature=1.0, info_blend=1.0, intervention_id='none'),
        treatment_policy=InterventionPolicy(name='calm_clarity', exposure_temperature=0.5, info_blend=1.0, intervention_id='calm_clarity'),
        n_seeds=n_seeds,
        n_events=n_events,
        n_items=n_items,
        base_seed=42,
    )

    report['calibrated_society_simulation'] = {
        'target_surface': canonicalize_surface(target_surface),
        'surface_posterior_base_rate': round(calibrator.surface_base_rate(target_surface), 4),
        'n_seeds': n_seeds,
        'n_events_per_world': n_events,
        'total_simulated_events': n_seeds * 4 * n_events,
        'factorial_effects': factorial['effects'],
        'conditions': factorial['conditions'],
        'counterfactual_do_calm_clarity': counterfactual,
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description='Run empirically calibrated society simulation.')
    parser.add_argument('--sns-ledger', type=str, default=None, help='Path to calibration-log.jsonl')
    parser.add_argument('--clientwork-ledger', type=str, default=None, help='Path to clientwork-forecast-ledger.csv')
    parser.add_argument('--surface', type=str, default='bluesky_messaging', help='Target surface to simulate')
    parser.add_argument('--seeds', type=int, default=32, help='Number of CRN seeds per factorial cell')
    parser.add_argument('--events', type=int, default=250, help='Events per simulated world')
    args = parser.parse_args()

    result = run_grounded_society_simulation(
        sns_ledger_path=args.sns_ledger,
        clientwork_ledger_path=args.clientwork_ledger,
        target_surface=args.surface,
        n_seeds=args.seeds,
        n_events=args.events,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
