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
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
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
    decision_at: str = ''


def _utc(value: str, *, jst=False) -> datetime:
    t = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if t.tzinfo is None:
        if not jst:
            raise ValueError('Missing time zone')
        t = t.replace(tzinfo=timezone(timedelta(hours=9)))
    return t.astimezone(timezone.utc)


def _jsonl(path: Path):
    with path.open('r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def _unique(rows, key):
    result = {}
    for row in rows:
        uid = key(row)
        if isinstance(uid, str) and uid and uid.strip() == uid:
            result[uid] = None if uid in result else row
    return result


def load_sns_calibration_ledger(path: str | Path, *, horizon='1h') -> list[CalibrationObservation]:
    """Replay one legacy reaction window. Likes are post-level proxies, not author reports."""
    start, end = {'1h': (1, 3), '24h': (24, 30)}[horizon]
    path = Path(path)
    source = path.parent.parent / 'data/social-interventions.jsonl'
    actions = _unique(_jsonl(source), lambda r: (r.get('intervention') or {}).get('intervention_id'))
    reads = _unique((r for r in _jsonl(path) if r.get('horizon') == horizon),
                    lambda r: r.get('intervention_id'))
    object_counts = Counter(r.get('object_id') for r in actions.values() if r)
    observations = []
    for uid, row in reads.items():
        action = actions.get(uid)
        if not action or not row:
            continue
        pred = action.get('predicted_response') or {}
        metrics = row.get('metrics') or {}
        p, y = row.get('p_event'), row.get('y')
        likes, reply = metrics.get('likes'), metrics.get('reply_back')
        if (any(r.get('withdrawn') or r.get('is_synthetic')
                for r in (row, action, action['intervention'], action.get('stimulus') or {}, pred))
                or object_counts[row.get('object_id')] != 1
                or (action.get('stimulus') or {}).get('consent_scope') != 'public_timeline_reply'
                or not row.get('object_id') or row['object_id'] != action.get('object_id')
                or row.get('surface') not in ('x_messaging', 'bluesky_messaging')
                or row['surface'] != action.get('source_surface')
                or pred.get('locked_before_execution') is not True
                or pred.get('predicted_outcome') != 'author_like_or_reply'
                or row.get('predicted_outcome') != pred['predicted_outcome']
                or row.get('event') != 'reply_or_like'
                or type(p) not in (int, float) or not 0 <= p <= 1
                or (pred.get('probabilities') or {}).get('reply_or_like') != p
                or type(likes) is not int or likes < 0 or type(reply) is not bool
                or type(y) not in (int, float) or y != int(reply or likes > 0)):
            continue
        try:
            decision = _utc(action['intervention']['timestamp_utc'])
            published = decision
            if row['surface'] == 'x_messaging':
                published = _utc((action.get('real_outcome') or {})['published_at_utc'])
            read = _utc(row['read_at_utc'])
            logged = _utc(row['ts_utc'])
        except (AttributeError, KeyError, ValueError):
            continue
        if (published < decision or read > logged
                or not timedelta(hours=start) <= read - published < timedelta(hours=end)):
            continue
        observations.append(CalibrationObservation(
            row['surface'], p, y, logged.isoformat(), 'sns_calibration_log', uid, decision.isoformat()))
    return observations


def load_clientwork_forecast_ledger(path: str | Path) -> list[CalibrationObservation]:
    """Use the forecast's creation time, never its resolution time, for replay."""
    observations = []
    with Path(path).open('r', encoding='utf-8', newline='') as fh:
        rows = _unique(csv.DictReader(fh), lambda row: row.get('forecast_id'))
    for uid, row in rows.items():
        if not row:
            continue
        y = (row.get('actual_replied_48h') or '').strip().lower()
        if y not in ('y', 'n', '1', '0', 'yes', 'no', 'true', 'false'):
            continue
        try:
            p = float(row['p_reply_48h'])
            decision = _utc(row['created_at_jst'], jst=True)
            logged = _utc(row['resolved_at_jst'], jst=True)
        except (KeyError, AttributeError, ValueError, TypeError):
            continue
        positive = y in ('y', '1', 'yes', 'true')
        window_end = decision + timedelta(hours=48)
        if (not 0 <= p <= 1 or logged <= decision or not row.get('platform')
                or (not positive and logged < window_end)):
            continue
        observations.append(CalibrationObservation(
            canonicalize_surface(row['platform']), p, float(positive),
            max(logged, window_end).isoformat(), 'clientwork_forecast_ledger', uid, decision.isoformat()))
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
            'global_observed_rate': round(self._global_y / self._global_n, 4) if self._global_n else None,
            'global_posterior_rate': round(self.global_base_rate(), 4),
            'surfaces': surfaces,
        }


def evaluate_walk_forward(
    observations: Sequence[CalibrationObservation],
    *,
    prior_strength: float = 4.0,
    slope_weight: float = 0.35,
) -> dict[str, Any]:
    """Update only from labels logged strictly before each decision."""
    cal = EmpiricalSurfaceCalibrator(prior_strength=prior_strength, slope_weight=slope_weight)
    rows = sorted((_utc(o.decision_at or o.timestamp), _utc(o.timestamp), i)
                  for i, o in enumerate(observations))
    resolved = sorted((end, i) for _, end, i in rows)
    totals, counts = Counter(), Counter()
    cursor = 0
    raw_probs, cal_probs, outcomes = [], [], []
    comparisons = []
    for start, end, i in rows:
        obs = observations[i]
        if (end < start or type(obs.y) not in (int, float) or obs.y not in (0, 1)
                or type(obs.p_raw) not in (int, float) or not 0 <= obs.p_raw <= 1):
            raise ValueError('Invalid binary replay observation')
        while cursor < len(resolved) and resolved[cursor][0] < start:
            past = observations[resolved[cursor][1]]
            cal.update(past.surface, past.p_raw, past.y)
            totals[past.surface] += past.y
            counts[past.surface] += 1
            cursor += 1
        p_cal = cal.calibrate(obs.surface, obs.p_raw)
        raw_probs.append(obs.p_raw)
        cal_probs.append(p_cal)
        outcomes.append(obs.y)
        if counts[obs.surface]:
            comparisons.append((obs.p_raw, p_cal, totals[obs.surface] / counts[obs.surface], obs.y))
    for _, i in resolved[cursor:]:
        past = observations[i]
        cal.update(past.surface, past.p_raw, past.y)

    n, k = len(rows), len(comparisons)
    def average(values):
        return math.fsum(values) / k if k else None

    raw, adjusted, prior_mean = [average(abs(r[j] - r[3]) for r in comparisons) for j in range(3)]
    infinite = any(p in (0, 1) and q != p for p, q, _, _ in comparisons)
    kl = None if infinite else average(
        q * (math.log(q) - math.log(p)) + (1 - q) * (math.log1p(-q) - math.log1p(-p))
        for p, q, _, _ in comparisons)
    blockers = []
    if k < 50:
        blockers.append('insufficient_history')
    if infinite or (kl is not None and kl > .08):
        blockers.append('drift_exceeded')
    if k and adjusted > .15:
        blockers.append('mae_exceeded')
    if k and adjusted >= min(raw, prior_mean):
        blockers.append('no_improvement')
    raw_brier = brier_score(raw_probs, outcomes) if n else None
    cal_brier = brier_score(cal_probs, outcomes) if n else None
    def rounded(value):
        return round(value, 6) if value is not None else None

    return {
        'n': n, 'no_history': n - k, 'use_calibration': not blockers, 'blockers': blockers,
        'comparison': {'n': k, 'raw_mae': rounded(raw), 'calibrated_mae': rounded(adjusted),
                       'prior_mae': rounded(prior_mean), 'kl_nats': rounded(kl), 'kl_infinite': infinite},
        'observed_rate': rounded(sum(outcomes) / n) if n else None,
        'raw_mean_p': rounded(sum(raw_probs) / n) if n else None,
        'calibrated_mean_p': rounded(sum(cal_probs) / n) if n else None,
        'raw_brier': rounded(raw_brier), 'calibrated_brier': rounded(cal_brier),
        'climatology_brier': rounded(average((p - y) ** 2 for _, _, p, y in comparisons)),
        'brier_reduction_pct': round((1 - cal_brier / raw_brier) * 100, 2) if raw_brier else None,
        'raw_ece': rounded(expected_calibration_error(raw_probs, outcomes)) if n else None,
        'calibrated_ece': rounded(expected_calibration_error(cal_probs, outcomes)) if n else None,
        'raw_roc_auc': rounded(roc_auc(raw_probs, outcomes)),
        'calibrated_roc_auc': rounded(roc_auc(cal_probs, outcomes)),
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
    sns_horizon: str = '1h',
    n_seeds: int = 32,
    n_events: int = 250,
    n_items: int = 10,
) -> dict[str, Any]:
    """Evaluate related observations only. A rejected correction leaves the base model intact."""
    target_surface = canonicalize_surface(target_surface)
    report: dict[str, Any] = {
        'data_separation': {
            'calibration_metrics': 'historical_replay_only',
            'factorial_counterfactuals': 'simulation_only',
        },
        'walk_forward': {},
    }
    inputs = {}
    if sns_ledger_path is not None:
        inputs['sns'] = load_sns_calibration_ledger(sns_ledger_path, horizon=sns_horizon)
        report['sns_horizon'] = sns_horizon
    if clientwork_ledger_path is not None:
        inputs['clientwork'] = load_clientwork_forecast_ledger(clientwork_ledger_path)

    calibrator = EmpiricalSurfaceCalibrator()
    applied = False
    for source, records in inputs.items():
        report['walk_forward'][source] = evaluate_walk_forward(records)
        social = target_surface in ('x_messaging', 'bluesky_messaging')
        if (source == 'sns') != social:
            continue
        target = [row for row in records if row.surface == target_surface]
        if target:
            decision = evaluate_walk_forward(target)
            report['target_replay'] = decision
            applied = decision['use_calibration']
            if applied:
                calibrator.fit(target)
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
        'calibration_applied': applied,
        'surface_posterior_base_rate': round(calibrator.surface_base_rate(target_surface), 4) if applied else None,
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
    parser.add_argument('--sns-horizon', choices=('1h', '24h'), default='1h')
    parser.add_argument('--clientwork-ledger', type=str, default=None, help='Path to clientwork-forecast-ledger.csv')
    parser.add_argument('--surface', type=str, default='bluesky_messaging', help='Target surface to simulate')
    parser.add_argument('--seeds', type=int, default=32, help='Number of CRN seeds per factorial cell')
    parser.add_argument('--events', type=int, default=250, help='Events per simulated world')
    args = parser.parse_args()

    result = run_grounded_society_simulation(
        sns_ledger_path=args.sns_ledger,
        sns_horizon=args.sns_horizon,
        clientwork_ledger_path=args.clientwork_ledger,
        target_surface=args.surface,
        n_seeds=args.seeds,
        n_events=args.events,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
