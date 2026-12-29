"""Research worker only. The caller cannot choose predictions, arm or enrollment."""
from dataclasses import dataclass
import hmac
import json
from pathlib import Path
from random import SystemRandom
import re
from secrets import token_hex
from time import time as now
from typing import Callable

from .selector import select_intervention
from . import sim_to_real_rsi as rsi
from ..product.decision_records import _require_fresh, ingest
from ..product.export_cases import (WINDOW_SEC, _check_account_deletions, _journal_snapshot,
                                    _present, _unique_fields)


@dataclass(frozen=True)
class SignedTrial:
    enrollment: Callable
    predict: Callable
    signing_key: Callable
    candidates: tuple[str, ...]
    consent_version: str


def _mac(trial, row):
    key = trial.signing_key()
    if not isinstance(key, bytes) or len(key) < 32:
        raise ValueError("missing trial key")
    data = json.dumps(row, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
    return hmac.new(key, b"manager-research-v2\0" + data, "sha256").hexdigest()


def _enrolled(context, target, trial):
    if not isinstance(context, dict):
        return False
    consent = context.get("consent")
    return (context.get("is_synthetic") is False and context.get("available") is True
            and context.get("random_assignment") is True and context.get("prediction_target") == target
            and isinstance(consent, dict) and set(consent) == {"simulation", "research_data", "consent_version"}
            and consent.get("simulation") is True
            and consent.get("research_data") is True and rsi._identifier(trial.consent_version)
            and trial.consent_version != "research-v1-2026-12-11"
            and consent["consent_version"] == trial.consent_version)


def verified(trial, target, decision, *, committing=False):
    row = dict(decision)
    mac = row.pop("forecast_mac", None)
    if (not isinstance(mac, str) or not mac.isascii() or not hmac.compare_digest(mac, _mac(trial, row))
            or row.get("prediction_target") != target or row.get("forecast_window_sec") != WINDOW_SEC
            or row["forecast_at"] > row["decision_point_at"]):
        return False
    # The first MAC covers exactly the context available before the random draw.
    after_draw = {"prediction_mac", "decision_point_at", "delivery_id", "intervention_type",
                  "treatment_assigned", "assigned_probability", "policy_mode",
                  "candidate_probabilities", "chosen_action_id"}
    before = {k: v for k, v in row.items() if k not in after_draw}
    if not hmac.compare_digest(row["prediction_mac"], _mac(trial, before)):
        return False
    context = trial.enrollment(row["person_id"], row["case_id"])
    return (_enrolled(context, target, trial) and context["consent"] == row["consent"]
            and (not committing or all(context.get(k) == v for k, v in row["personal_history"].items())))


def issue_decision(path, person, case, surface, policy_version):
    """Return only a durable new assignment. A retry must not trigger another send."""
    if not all(map(rsi._identifier, [person, case, surface, policy_version])):
        raise ValueError("invalid study identifiers")
    target = "proximal_engagement"
    backend = rsi._verified_backend(surface, policy_version, target, WINDOW_SEC)
    definition = rsi.REVIEWED_FORECASTS.get((surface, policy_version, backend))
    if not backend or not definition or not definition.trial:
        raise ValueError("unregistered trial")
    trial = definition.trial
    # Check before prediction, then recheck under the writer lock at commit.
    path = Path(path)
    if _present(Path(str(path) + ".repair-pending")):
        raise OSError("journal repair pending")
    if _present(path):
        with _journal_snapshot(path) as journal:
            for line in journal:
                _require_fresh(json.loads(line, object_pairs_hook=_unique_fields), person, case)
    _check_account_deletions(path, {person})
    context = trial.enrollment(person, case)
    if not _enrolled(context, target, trial):
        raise ValueError("ineligible decision")
    history = {k: context[k] for k in ("history_hash", "prior_turns_count")}
    if not re.fullmatch("[0-9a-f]{64}", history["history_hash"]):
        raise ValueError("invalid history digest")
    ids = trial.candidates
    forecasts = dict(trial.predict(dict(history)))
    if ("no_send" in ids or set(forecasts) != {*ids, "no_send"}
            or not all(map(rsi._score, forecasts.values()))):
        raise ValueError("incomplete forecasts")
    row = dict(schema_version="v2", person_id=person, case_id=case, surface=surface,
               policy_version=policy_version, backend=backend, fallback=False,
               available=True, is_synthetic=False, consent=dict(context["consent"]),
               personal_history=history, forecast_at=now(), candidate_ids=list(ids),
               prediction_target=target, forecast_window_sec=WINDOW_SEC, sim_predictions=forecasts)
    row["prediction_mac"] = _mac(trial, row)
    assignment = select_intervention(dict(forecasts), ids, rng=SystemRandom())
    assignment.pop("expected_uplift")
    sent = assignment["treatment_assigned"]
    row.update(decision_point_at=now(), delivery_id=token_hex(16) if sent else None,
               intervention_type="other" if sent else "no_send", **assignment)
    row["forecast_mac"] = _mac(trial, row)
    ingest(path, person, dict(record_id=token_hex(32), record=row),
           before_assignment=lambda: verified(trial, target, row, committing=True))
    return dict(case_id=case, delivery_id=row["delivery_id"], **assignment)
