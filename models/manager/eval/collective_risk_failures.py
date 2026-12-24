"""Replay observed group forecasts into error discovery, without exporting traces."""
import argparse
import hashlib
import json
from pathlib import Path

from evals.promptfoo.error_discovery import discover_failure_modes
from . import collective_risk as cr
from .collective_risk_report import build

RECEIPTS = {
    "base": "e08ef552f67fa521bcefd272636818c25de6148f1fe2e7340a821aef20fa7b13",
    "manager": "4f949ba5e2c3429b99c7d7a0b8cde5f992ac2bf58d57cd60f4e241e6029a0794",
}


def receipt(root, name):
    data = (root / f"{name}.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != RECEIPTS[name]:
        raise ValueError("prediction file changed")
    return json.loads(data)


def unique_histories(data):
    if len({cr.prompt(past) for past, _ in data}) != len(data):
        raise ValueError("repeated model input")


def _counts():
    return dict(both_right=0, both_wrong=0, manager_only_wrong=0, base_only_wrong=0)


def _increment(counts, base_miss, manager_miss):
    if base_miss == manager_miss:
        key = "both_wrong" if base_miss else "both_right"
    else:
        key = "base_only_wrong" if base_miss else "manager_only_wrong"
    counts[key] += 1


def paired(reference, base, manager):
    """Count each question once, with a separate within-question breakdown."""
    inputs, seats, flags = _counts(), _counts(), []
    same_total = {"base": 0, "manager": 0}
    for truth, a, b in zip(reference, base, manager, strict=True):
        for row in (truth, a, b):
            if len(row) != 6 or any(type(v) is not int or v not in cr.ACTIONS for v in row):
                raise ValueError("expected six valid contributions")
        for actual, x, y in zip(truth, a, b, strict=True):
            _increment(seats, x != actual, y != actual)
        _increment(inputs, a != truth, b != truth)
        flags.append(b != truth)
        for name, forecast in (("base", a), ("manager", b)):
            if truth != forecast and sum(truth) == sum(forecast):
                same_total[name] += 1
    return dict(inputs=inputs, seats=seats, same_total_wrong_choices=same_total), flags


def replay(csv_path, directory):
    data = cr.read(csv_path)
    unique_histories(data)
    base, manager = (receipt(directory, name) for name in ("base", "manager"))
    report = build(data, base, manager)
    stats, failures = paired([row for _, row in data], base["forecasts"], manager["forecasts"])
    # The provenance checks above apply only to these existing predictions.
    detected = discover_failure_modes([
        dict(agent="manager-v2", task="collective-risk-round-6-exact-vector",
             pillar="eval", is_synthetic=False, outcome={"passed": not miss}) for miss in failures
    ])
    counts = {k: detected[k] for k in ("total_records", "real_failure_count", "synthetic_failure_count")}
    if counts != dict(total_records=len(data), real_failure_count=sum(failures), synthetic_failure_count=0):
        raise ValueError("failure classification differs from scoring")
    return dict(csv_sha256=report["source"], receipt_sha256=RECEIPTS, round=report["round"],
                paired=stats, discovery=counts, new_inference=0, added_l3=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.csv, args.directory), indent=2))
