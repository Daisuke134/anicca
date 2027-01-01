#!/usr/bin/env python3
"""Grade ManagerBench intervention cases: E2E invariants + prediction scoring.

Deterministic, standard library only.

Invariants (fail-closed; any violation -> GRADE_FAIL, exit 1):
  I1  intervention_id is unique among treated cases.
  I2  a treated case always carries a non-empty delivery_id (reaction linkage
      key); a case whose delivery cannot be identified is not evidence.
  I3  outcome_observed is False  =>  proximal_outcome must be null
      (an unobserved outcome is never written as 0).
  I4  every case passes the same field validation as check_intervention_cases.

Scoring (only what is recorded is scored):
  - A case is scored when it carries a numeric `predicted_outcome`, has
    outcome_observed true, and a numeric proximal_outcome. Score = absolute
    error. Cases without a recorded prediction are counted as unscored;
    no prediction is ever reconstructed after the fact.
  - Arm summaries report proximal-outcome means per treatment arm over
    observed numeric outcomes only, with n stated. No cross-case pooling
    beyond that, no invented baselines.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_intervention_cases import load_cases, validate  # noqa: E402


def grade(cases):
    violations = []
    seen_interventions = {}
    scored_errors = []
    unscored = 0
    arms = {True: [], False: []}
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            violations.append(f"case {index}: not an object")
            continue
        error = validate(case)
        if error:
            violations.append(f"case {index}: {error}")
            continue
        if case["treatment_assigned"]:
            iid = case.get("intervention_id")
            if iid in seen_interventions:
                violations.append(
                    f"case {index}: I1 duplicate intervention_id {iid!r} "
                    f"(first at case {seen_interventions[iid]})"
                )
            else:
                seen_interventions[iid] = index
            if not case.get("delivery_id"):
                violations.append(f"case {index}: I2 treated case without delivery_id")
        if case.get("outcome_observed") is False and case.get("proximal_outcome") is not None:
            violations.append(
                f"case {index}: I3 outcome_observed is false but proximal_outcome is not null"
            )
        outcome = case.get("proximal_outcome")
        observed_numeric = (
            case.get("outcome_observed") is True
            and isinstance(outcome, (int, float))
            and not isinstance(outcome, bool)
        )
        if observed_numeric:
            arms[bool(case["treatment_assigned"])].append(float(outcome))
        prediction = case.get("predicted_outcome")
        if (
            observed_numeric
            and isinstance(prediction, (int, float))
            and not isinstance(prediction, bool)
        ):
            scored_errors.append(abs(float(prediction) - float(outcome)))
        else:
            unscored += 1
    summary = {
        "cases": len(cases),
        "violations": violations,
        "scored": len(scored_errors),
        "unscored": unscored,
        "mean_absolute_error": (
            sum(scored_errors) / len(scored_errors) if scored_errors else None
        ),
        "arms": {
            "treated": {
                "n_observed_numeric": len(arms[True]),
                "mean_proximal_outcome": (
                    sum(arms[True]) / len(arms[True]) if arms[True] else None
                ),
            },
            "control": {
                "n_observed_numeric": len(arms[False]),
                "mean_proximal_outcome": (
                    sum(arms[False]) / len(arms[False]) if arms[False] else None
                ),
            },
        },
    }
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", type=Path)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    cases = []
    for path in args.paths:
        cases.extend(load_cases(path))
    summary = grade(cases)
    if args.output:
        args.output.write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if summary["violations"]:
        print("GRADE_FAIL")
        return 1
    print("GRADE_PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
