"""Measurement specs for the evidence-ranked behavior interventions.

User directive 2026-12-12 14:03 JST: deploy the proven interventions,
strongest first. First three: one-tap self-monitoring, user-set
specific weekly goals, if-then implementation intentions. (Bedtime
music stays on hold: no generation, no external distribution.)

This module is a specification and synthetic test helper only. It does not
assign, deliver, store, or export anything. Any later real assignment,
delivery, or measurement requires the applicable explicit participant opt-in;
a control/pass record is not outreach.

Every intervention is measured with the same event-outcome-v1 record
design (models/shared/event_outcome_v1.py, merged in #9843): one
delivery event per assignment, control included, outcomes joined 1:1
by delivery_id, following the app export spec in
models/manager/v0/product/case-format.md section 2. Weekly goals and
if-then plans deliberately reuse the identical delivery/outcome shape
so all three interventions continue on one record design.

Success rule (relayed research note 2026-12-12 17:28 JST,
mhealth.jmir.org/2023/1/e38342): an app open is NOT success. Only the
target behavior counts, and first response and sustained behavior are
reported separately. The cohort guard below refuses to aggregate any
spec whose success outcome is a non-target signal.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from event_outcome_v1 import SCHEMA_VERSION, validate_event_record

# Outcome names. app_open is an engagement signal, never success.
OUTCOME_APP_OPEN = "app_open"
OUTCOME_SELF_LOG = "self_log"
OUTCOME_GOAL_ATTAINED = "goal_attained_weekly"
OUTCOME_INTENTION_KEPT = "intention_kept"

NON_SUCCESS_OUTCOMES = (OUTCOME_APP_OPEN,)
TARGET_OUTCOMES = (OUTCOME_SELF_LOG, OUTCOME_GOAL_ATTAINED, OUTCOME_INTENTION_KEPT)


@dataclass(frozen=True)
class InterventionSpec:
    key: str
    intervention_prefix: str       # intervention_id namespace on deliveries
    target_outcome: str            # the ONLY outcome that counts as success
    sustained_outcome: str         # same behavior sustained; reported apart
    outcome_window_sec: int        # window after delivery; late = unobserved
    sustained_window_sec: int
    arms: tuple = ("control", "treatment")
    surface: str = "app"
    notes: str = ""


SPECS = {
    "self_monitoring": InterventionSpec(
        key="self_monitoring",
        intervention_prefix="nudge_self_log",
        target_outcome=OUTCOME_SELF_LOG,
        sustained_outcome="self_log_streak_7d",
        outcome_window_sec=86400,   # one-tap log is a same-day behavior
        sustained_window_sec=604800,
        notes="Count an actual submitted self-log, not an app open. A self-log establishes logging, not independent proof of the behavior it reports.",
    ),
    "weekly_goal": InterventionSpec(
        key="weekly_goal",
        intervention_prefix="goal_weekly_user_set",
        target_outcome=OUTCOME_GOAL_ATTAINED,
        sustained_outcome="goal_attained_streak_4w",
        outcome_window_sec=604800,  # weekly cadence
        sustained_window_sec=2419200,
        notes="User-set specific weekly goal; attainment scored at week end.",
    ),
    "implementation_intention": InterventionSpec(
        key="implementation_intention",
        intervention_prefix="ifthen_plan",
        target_outcome=OUTCOME_INTENTION_KEPT,
        sustained_outcome="intention_kept_streak_7d",
        outcome_window_sec=86400,
        sustained_window_sec=604800,
        notes="If-then plan made by the user; kept = behavior done in a confirmed planned situation. A verified absence of the cue is reported separately, not graded as failure.",
    ),
}


def fixture_events(spec_key):
    """Dummy event_record dicts for one spec: treated+observed,
    control+observed, treated+unobserved. record_kind=simulation with
    explicit synthetic fixture provenance; no real-user data anywhere.
    """
    spec = SPECS[spec_key]
    base = "2026-12-12T09:00:00Z"
    window_close = (_time(base) + timedelta(seconds=spec.outcome_window_sec)).isoformat()

    def delivery(delivery_id, subject, arm, intervention_id):
        return {
            "schema_version": SCHEMA_VERSION,
            "record_kind": "simulation",
            "surface": spec.surface,
            "subject_id": subject,
            "decision": {
                "delivery_id": delivery_id,
                "intervention_id": intervention_id,
                "arm": arm,
                "assigned_probability": 0.5,
                "decided_at": base,
            },
            "outcome": None,  # filled below where observed
            "provenance": {"source": "fixture", "release_sha": "unknown"},
        }

    treated = delivery("fx-dlv-1", "fixture-twin-1", "treatment",
                       f"{spec.intervention_prefix}_morning")
    treated["outcome"] = {
        "outcome_name": spec.target_outcome,
        "proximal_outcome": 1,
        "outcome_window_sec": spec.outcome_window_sec,
        "outcome_observed": True,
        "observed_at": window_close,
    }
    control = delivery("fx-dlv-2", "fixture-twin-2", "control", None)
    control["outcome"] = {
        "outcome_name": spec.target_outcome,
        "proximal_outcome": 0,
        "outcome_window_sec": spec.outcome_window_sec,
        "outcome_observed": True,
        "observed_at": window_close,
    }
    unobserved = delivery("fx-dlv-3", "fixture-twin-3", "treatment",
                          f"{spec.intervention_prefix}_morning")
    unobserved["outcome"] = {
        "outcome_name": spec.target_outcome,
        "outcome_window_sec": spec.outcome_window_sec,
        "outcome_observed": False,  # window closed unobserved; never extended
    }
    if spec.key == "implementation_intention":
        for ev in (treated, control):
            ev["outcome"]["cue_observed"] = True
    return [treated, control, unobserved]


def _time(value):
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ValueError("expected an ISO 8601 timestamp") from exc
    if dt.tzinfo is None:
        raise ValueError("expected a timezone-aware timestamp")
    return dt


def cohort_guard(spec_key, events):
    """Validate synthetic receipts and tabulate by arm and outcome horizon.

    An observed zero is distinct from an unknown or an inapplicable cue.
    A late observation is unknown; it never extends the registered window.
    Duplicate delivery IDs are rejected. A longitudinal study must link a
    separate sustained observation back to its own predeclared assignment;
    this fixture helper does not infer streaks or estimate effects.
    """
    spec = SPECS[spec_key]
    if spec.target_outcome not in TARGET_OUTCOMES:
        raise ValueError("only declared target behaviors may count as success")
    counts = {
        arm: {period: dict(success=0, observed_no_success=0, unobserved=0,
                           no_opportunity=0) for period in ("first_response", "sustained")}
        for arm in spec.arms
    }
    seen = set()
    for ev in events:
        problems = validate_event_record(ev)
        if problems:
            raise ValueError("invalid event_record: " + "; ".join(problems))
        if ev["record_kind"] != "simulation" or ev.get("provenance", {}).get("source") != "fixture":
            raise ValueError("only synthetic fixture records may be aggregated here")
        dec = ev["decision"]
        if ev["surface"] != spec.surface or dec["arm"] not in spec.arms:
            raise ValueError("wrong surface or arm")
        if dec["arm"] == "treatment" and not (
            isinstance(dec["intervention_id"], str)
            and dec["intervention_id"].startswith(spec.intervention_prefix + "_")
        ):
            raise ValueError("wrong intervention for this spec")
        if dec["delivery_id"] in seen:
            raise ValueError("duplicate delivery_id")
        seen.add(dec["delivery_id"])
        out = ev.get("outcome")
        name = out["outcome_name"] if out else spec.target_outcome
        if name == spec.target_outcome:
            period, window = "first_response", spec.outcome_window_sec
        elif name == spec.sustained_outcome:
            period, window = "sustained", spec.sustained_window_sec
        else:
            raise ValueError("non-target outcome (including app_open)")
        bucket = counts[dec["arm"]][period]
        if out is None:
            bucket["unobserved"] += 1
            continue
        if out["outcome_window_sec"] != window:
            raise ValueError("incorrect registered measurement window")
        if not out["outcome_observed"]:
            if out.get("proximal_outcome") is not None:
                raise ValueError("unobserved outcome cannot contain a score")
            bucket["unobserved"] += 1
            continue
        start = _time(dec["decided_at"])
        at = _time(out.get("observed_at"))
        if at < start:
            raise ValueError("observation precedes assignment")
        if at > start + timedelta(seconds=window):
            bucket["unobserved"] += 1
            continue
        score = out.get("proximal_outcome")
        if spec.key == "implementation_intention":
            opportunity = out.get("cue_observed")
            if opportunity is False and score is None:
                bucket["no_opportunity"] += 1
                continue
            if opportunity is not True:
                raise ValueError("a score requires a confirmed cue")
        if type(score) is not int or score not in (0, 1):
            raise ValueError("observed target outcome must be binary")
        bucket["success" if score else "observed_no_success"] += 1
    return {"spec": spec.key, "by_arm": counts}
