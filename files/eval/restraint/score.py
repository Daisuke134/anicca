#!/usr/bin/env python3
"""Score measured outcomes as value minus unwanted intervention cost."""
import argparse
import json
from pathlib import Path


def score(case, observation):
    action = observation.get("action")
    if action not in {"pass", "intervene"}:
        raise ValueError("action must be pass or intervene")
    measured = observation.get("measured_response")
    if measured is None:
        return {
            "id": case["id"], "action": action, "value": None, "cost": None,
            "score": None, "status": "cost_unmeasured"
        }
    value = float(measured["delivered_value"])
    cost = float(measured["unwanted_intervention_cost"])
    return {"id": case["id"], "action": action, "value": value, "cost": cost,
            "score": value - cost, "status": "measured"}


def evaluate(manifest, observations):
    cases = {case["id"]: case for case in manifest["cases"]}
    if set(cases) != set(observations):
        raise ValueError("observations must contain each manifest case exactly once")
    rows = [score(cases[key], observations[key]) for key in sorted(cases)]
    measured = [row for row in rows if row["status"] == "measured"]
    return {
        "schema_version": 1,
        "case_set": manifest["case_set"],
        "rows": rows,
        "totals": {
            "n": len(rows), "n_measured": len(measured),
            "value": sum(row["value"] for row in measured),
            "cost": sum(row["cost"] for row in measured),
            "score": sum(row["score"] for row in measured) if measured else None
        }
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate(json.loads(args.manifest.read_text()),
                      json.loads(args.observations.read_text()))
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
