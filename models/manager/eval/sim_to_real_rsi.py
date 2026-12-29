"""Offline R-16 calibration diagnostics. No training or production promotion."""
from __future__ import annotations

import json
import math
from collections import Counter
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Sequence


@dataclass(frozen=True)
class SimRealPair:
    """Low-level input for already consent-filtered, target-matched observations."""
    case_id: str
    sim_pred: float
    real_outcome: float
    is_synthetic: bool | None = None
    withdrawn: bool = False
    mature: bool = True


def _identifier(value):
    return isinstance(value, str) and bool(value) and value.strip() == value


def _score(value):
    return type(value) in (float, int) and 0 <= value <= 1


def audit_sim_to_real_and_rsi(
    pairs: Sequence[SimRealPair],
    *,
    kl_drift: float,
    max_kl_drift: float = 0.08,
    min_real_cases: int = 50,
    max_mae: float = 0.15,
) -> dict[str, object]:
    for metric in (kl_drift, max_kl_drift, max_mae):
        if type(metric) not in (float, int) or not 0 <= metric < math.inf:
            raise ValueError("Expected non-negative finite drift and error thresholds")
    if type(min_real_cases) is not int or min_real_cases < 1:
        raise ValueError("Invalid case count")
    min_real_cases = max(min_real_cases, 50)
    max_mae = min(max_mae, 0.15)
    max_kl_drift = min(max_kl_drift, 0.08)

    # Discard every occurrence of conflicting keys, including withdrawn copies.
    counts = Counter(p.case_id for p in pairs if _identifier(p.case_id))
    errors = [
        abs(p.sim_pred - p.real_outcome) for p in pairs
        if _identifier(p.case_id) and counts[p.case_id] == 1
        and p.is_synthetic is False and p.withdrawn is False and p.mature is True
        and _score(p.sim_pred) and _score(p.real_outcome)
    ]
    n = len(errors)
    mae = math.fsum(errors) / n if n else None
    drift_ok = kl_drift <= max_kl_drift
    if n < min_real_cases:
        blocker = f"need_at_least_{min_real_cases}_real_cases_have_{n}"
    elif mae > max_mae:
        blocker = "mae_exceeded"
    elif not drift_ok:
        blocker = "drift_exceeded"
    else:
        blocker = None
    return {
        "real_cases": n,
        "synthetic_excluded": sum(p.is_synthetic is True for p in pairs),
        "excluded_total": len(pairs) - n,
        "real_mae": round(mae, 4) if mae is not None else None,
        "kl_drift": round(kl_drift, 4),
        "drift_budget_ok": drift_ok,
        "fast_rsi_allowed": drift_ok,
        "medium_slow_rsi_allowed": blocker is None,
        "blocker": blocker,
    }


@dataclass(frozen=True)
class ForecastDefinition:
    target: str
    scale: str
    origin: str
    window_sec: int
    trial: object | None = field(default=None, compare=False, repr=False)


# Add an entry only after verifying the producer records its prediction before
# the action. Current iOS v13 stores allocation probabilities, not forecasts.
# Keyed by (surface, policy_version, backend). A target change needs a new version.
REVIEWED_FORECASTS = MappingProxyType({})


def _verified_backend(surface, policy_version, target, window_sec):
    scale = "engagement_0_half_1" if target == "proximal_engagement" else "unit_rating"
    required = ForecastDefinition(target, scale, "decision", 1800)
    matches = [
        backend for (s, version, backend), definition in REVIEWED_FORECASTS.items()
        if (s, version) == (surface, policy_version) and _identifier(backend)
        and definition == required and type(definition.window_sec) is int
        and definition.window_sec == window_sec
    ]
    return matches[0] if len(matches) == 1 else None


def audit_journal(path, *, surface, policy_version, prediction_target, kl_drift):
    """Audit one pre-registered forecast and its matching outcome."""
    from models.manager.product.export_cases import WINDOW_SEC, export_journal_cases

    if not _identifier(surface) or not _identifier(policy_version):
        raise ValueError("One surface and policy version required")
    windows = {
        "participant_benefit": "assignment",
        "post_exposure_benefit": "confirmed_sends_after_delivery",
        "proximal_engagement": None,
    }
    if not isinstance(prediction_target, str) or prediction_target not in windows:
        raise ValueError("Declare the original prediction target")
    backend = _verified_backend(surface, policy_version, prediction_target, WINDOW_SEC)
    unverified = 0
    definition = REVIEWED_FORECASTS.get((surface, policy_version, backend))
    trial = definition.trial if definition else None
    options = {}
    if trial is not None:
        from .forecast_trial import verified as verify_forecast
        options["verify_forecast"] = lambda row: (
            row["surface"] == surface and row["policy_version"] == policy_version
            and row["backend"] == backend and verify_forecast(trial, prediction_target, row))
    rows = export_journal_cases(path, include_synthetic=False, **options)["cases"]
    pairs = []
    for row in rows:
        if (row.get("schema_version") != "v2" or row.get("surface") != surface
                or row.get("policy_version") != policy_version):
            continue
        person, case = row.get("person_id"), row.get("case_id")
        if not _identifier(person) or not _identifier(case):
            continue
        verified = (backend is not None and row.get("backend") == backend
                    and row.get("fallback") is False
                    and (trial is None or row.get("forecast_verified") is True))
        unverified += int(not verified)
        chosen = row.get("chosen_action_id")
        arm = row.get("treatment_assigned")
        status = row.get("outcome_status")
        mature = (
            arm is False and chosen == "no_send" and (
                status == "control_observed"
                or (status == "control_unobserved" and prediction_target == "participant_benefit")
            )
        ) or (
            arm is True and _identifier(chosen) and chosen != "no_send" and status in (
                "responded_in_window", "engaged_in_window", "skipped_after_delivery",
                "no_reaction_after_delivery",
            )
        )
        if prediction_target != "proximal_engagement" and row.get("benefit_conflict"):
            mature = False
        if prediction_target == "post_exposure_benefit":
            mature = mature and arm is True and row.get("delivery_confirmed") is True
        # Retain invalid entries as ineligible pairs to reject both copies
        # of a duplicate decision, including a conflicting producer.
        mature = mature and verified
        preds = row.get("sim_predictions")
        prediction = preds.get(chosen) if isinstance(preds, dict) and mature else None
        pairs.append(SimRealPair(
            json.dumps([person, case]), prediction, row.get(prediction_target),
            row.get("is_synthetic"), mature=mature,
        ))
    metrics = audit_sim_to_real_and_rsi(pairs, kl_drift=kl_drift)
    return {
        **metrics,
        "prediction_target": prediction_target,
        "benefit_window": windows[prediction_target],
        "unverified_definition": unverified,
        "fast_rsi_allowed": metrics["drift_budget_ok"] and metrics["real_cases"] > 0,
    }
