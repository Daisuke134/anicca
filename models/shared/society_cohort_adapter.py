"""Adapter: society-engine aggregate output -> cohort_result v1.

The engine (models/manager/simulation/factorial_society.py, merged in
#9764) emits exactly six aggregate fields:
    steps, baseline_mean_adoption, treatment_mean_adoption,
    uplift_mean, info_only_uplift, exposure_only_uplift
It has no scenario ID, no population denominator and no step->time
mapping. The adapter therefore REQUIRES scenario_id, n_subjects and
horizon from the caller, and raises rather than zero-filling them.
Output passes validate_cohort_result before it is returned.
"""
from __future__ import annotations

from event_outcome_v1 import (SCHEMA_VERSION, validate_cohort_result)

_ENGINE_FIELDS = ("baseline_mean_adoption", "treatment_mean_adoption",
                  "uplift_mean", "info_only_uplift", "exposure_only_uplift")


def society_output_to_cohort(engine_output, *, scenario_id, n_subjects,
                             horizon, release_sha="unknown", source="factorial_society"):
    """Convert one engine result dict into a cohort_result v1 record.

    Raises ValueError on anything the engine cannot back: unknown extra
    metrics are dropped (logged via dropped_fields), missing engine
    fields become metric nulls (unknown stays unknown, never zero).
    """
    if not isinstance(engine_output, dict):
        raise ValueError("engine output must be a dict")
    if not horizon:
        # steps exists in the engine output but has no wall-clock mapping;
        # refuse to invent one.
        raise ValueError("horizon (time mapping) is required and cannot be derived today")
    metrics = {k: engine_output.get(k) for k in _ENGINE_FIELDS}
    metrics["steps"] = engine_output.get("steps")
    rec = {
        "schema_version": SCHEMA_VERSION,
        "record_kind": "simulation",
        "surface": "society",
        "level": "aggregate",
        "scenario_id": scenario_id,
        "metrics": metrics,
        "n_subjects": n_subjects,
        "horizon": horizon,
        "provenance": {"release_sha": release_sha, "source": source},
    }
    problems = validate_cohort_result(rec)
    if problems:
        raise ValueError("cohort_result invalid: " + "; ".join(problems))
    dropped = sorted(set(engine_output) - set(_ENGINE_FIELDS) - {"steps"})
    return rec, dropped
