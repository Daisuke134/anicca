"""Recompute every score against a pinned public CSV without model weights."""
import argparse
import json
from pathlib import Path

from . import collective_risk as cr


def build(data, base, manager):
    predictions = {"repeat": [past[-1] for past, _ in data],
                   "equal": [[2]*6 for _ in data]}
    for name, receipt, expected in (("base", base, None), ("manager", manager, cr.ADAPTER)):
        if (set(receipt) != {"source", "base", "adapter", "runtime", "forecasts", "metrics"}
                or receipt["source"] != cr.SHA256 or receipt["runtime"] != "0.3.38"
                or receipt["base"] != cr.BASE or receipt["adapter"] != expected):
            raise ValueError(f"unrecognized {name} receipt")
        predictions[name] = receipt["forecasts"]
    scores = {name: cr.evaluate(data, rows, name) for name, rows in predictions.items()}
    if scores["base"] != base["metrics"] or scores["manager"] != manager["metrics"]:
        raise ValueError("published scores differ from recomputation")
    return dict(source=cr.SHA256, groups=12, decisions=72, round=6, judge="transition_counts",
                scores=scores, manager_minus={name: cr.compare(data, predictions["manager"], rows)
                                              for name, rows in predictions.items() if name != "manager"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    receipts = [json.loads((args.directory / f"{name}.json").read_text()) for name in ("base", "manager")]
    print(json.dumps(build(cr.read(args.csv), *receipts), indent=2))


if __name__ == "__main__":
    main()
