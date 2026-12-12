"""event-outcome-v1: shared vocabulary across observability, eval,
simulation and self-improvement (user directive 2026-12-12 14:00 JST:
"Observability / Ontology / Eval / Self Improvement / Simulation -
Connected in every way").

Two record types:
- event_record: one decision point for one subject. Observation or
  simulation, never ambiguous. Aligns with ManagerBench
  intervention-case schema v1 (models/manager/v0/product/case-format.md):
  outcomes join deliveries 1:1 by delivery_id; control/pass is a
  delivery with intervention_id None (null is a MEANINGFUL arm value,
  not missing data).
- cohort_result: aggregate-only. Must never carry subject_id, case_id,
  delivery_id or per-case observed outcomes.

Null rules: record_kind is required and may not be null; null means
writer bug and the record is rejected. intervention_id null = control.
outcome_observed False = window closed without a measured outcome
(case is unobserved, never silently extended).
"""
from __future__ import annotations

import re

SCHEMA_VERSION = "event-outcome-v1"

RECORD_KINDS = ("observation", "simulation")
SURFACES = ("managerbench", "comedy", "agent-loop", "society", "app")
ARMS = ("control", "treatment", "info_only", "exposure_only")

_ID = re.compile(r"[a-zA-Z0-9._:-]{1,120}")
# fields that would leak per-subject data into an aggregate record
_FORBIDDEN_IN_COHORT = ("subject_id", "case_id", "person_id", "delivery_id",
                        "observed_outcome", "proximal_outcome", "predictions")


def _err(errors, msg):
    errors.append(msg)


def validate_event_record(rec):
    """Return list of problems; empty list = valid event_record v1."""
    errors = []
    if not isinstance(rec, dict):
        return ["record is not an object"]
    if rec.get("schema_version") != SCHEMA_VERSION:
        _err(errors, "schema_version must be event-outcome-v1")
    if rec.get("record_kind") not in RECORD_KINDS:
        # covers None (null) too: null record_kind = writer bug, rejected
        _err(errors, "record_kind must be observation|simulation (null rejected)")
    if rec.get("surface") not in SURFACES:
        _err(errors, f"surface must be one of {SURFACES}")
    sid = rec.get("subject_id")
    if not (isinstance(sid, str) and _ID.fullmatch(sid)):
        _err(errors, "subject_id must be a non-identifying id string")
    dec = rec.get("decision")
    if not isinstance(dec, dict):
        _err(errors, "decision object required")
    else:
        if not (isinstance(dec.get("delivery_id"), str) and _ID.fullmatch(dec["delivery_id"])):
            _err(errors, "decision.delivery_id required (outcomes join on it 1:1)")
        if dec.get("arm") not in ARMS:
            _err(errors, f"decision.arm must be one of {ARMS}")
        if dec.get("intervention_id") is None and dec.get("arm") != "control":
            _err(errors, "intervention_id null means control: arm must be 'control'")
        if dec.get("intervention_id") is not None and dec.get("arm") == "control":
            _err(errors, "control arm must have intervention_id null")
        p = dec.get("assigned_probability")
        if not (isinstance(p, (int, float)) and 0 < p < 1):
            _err(errors, "assigned_probability must be in (0,1) exclusive")
        if not dec.get("decided_at"):
            _err(errors, "decision.decided_at required")
    out = rec.get("outcome")
    if out is not None:
        if not isinstance(out, dict):
            _err(errors, "outcome must be an object when present")
        else:
            if not out.get("outcome_name"):
                _err(errors, "outcome.outcome_name required")
            if not isinstance(out.get("outcome_observed"), bool):
                _err(errors, "outcome.outcome_observed must be a bool")
            if out.get("outcome_observed") and "proximal_outcome" not in out:
                _err(errors, "observed outcome needs proximal_outcome")
            w = out.get("outcome_window_sec")
            if not (isinstance(w, int) and w > 0):
                _err(errors, "outcome.outcome_window_sec must be a positive int")
    return errors


def validate_cohort_result(rec):
    """Return list of problems; empty list = valid cohort_result v1."""
    errors = []
    if not isinstance(rec, dict):
        return ["record is not an object"]
    if rec.get("schema_version") != SCHEMA_VERSION:
        _err(errors, "schema_version must be event-outcome-v1")
    if rec.get("record_kind") not in RECORD_KINDS:
        _err(errors, "record_kind must be observation|simulation (null rejected)")
    if rec.get("surface") not in SURFACES:
        _err(errors, f"surface must be one of {SURFACES}")
    if rec.get("level") != "aggregate":
        _err(errors, "cohort_result.level must be 'aggregate'")
    for f in _FORBIDDEN_IN_COHORT:
        if f in rec:
            _err(errors, f"aggregate record must not carry {f}")
    if not (isinstance(rec.get("scenario_id"), str) and _ID.fullmatch(rec["scenario_id"])):
        _err(errors, "scenario_id required (engine has none today: adapter must supply)")
    m = rec.get("metrics")
    if not isinstance(m, dict) or not m:
        _err(errors, "metrics object required")
    else:
        for k, v in m.items():
            if v is not None and not isinstance(v, (int, float)):
                _err(errors, f"metrics.{k} must be numeric or null")
    n = rec.get("n_subjects")
    if not (isinstance(n, int) and n > 0):
        _err(errors, "n_subjects (population denominator) must be a positive int")
    if not rec.get("horizon"):
        _err(errors, "horizon required; engine has no time mapping - never zero-fill")
    return errors
