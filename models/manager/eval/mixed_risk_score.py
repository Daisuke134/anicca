"""Offline scoring of already locked forecasts. Human and agent seats are never pooled."""
import argparse
import hashlib
import json
import random
from statistics import fmean
from pathlib import Path

from . import collective_risk as cr
from . import mixed_risk as m
from .mixed_risk import require


def outcomes(path):
    # Preserve the order of first appearances in the prefix, never rely on
    # the order in which the records happen to appear in round six.
    teams = {}
    labels = {}
    for row in m.source(path):
        t = int(row["round"])
        key = (row["group"], row["player"])
        if t <= 5:
            teams.setdefault(key[0], {}).setdefault(key[1], None)
        if t == 6:
            require(key not in labels and row["human"] in {"TRUE", "FALSE"})
            action = int(row["actions"])
            require(action in cr.ACTIONS)
            labels[key] = (action, row["human"] == "TRUE")
    require(len(teams) == 16 and len(labels) == 96)
    truth, roles = [], []
    for i, (group, people) in enumerate(teams.items()):
        require(len(people) == 6 and all((group, p) in labels for p in people))
        team = [labels[group, list(people)[j]] for j in m.order(i)]
        truth.append([v for v, _ in team])
        roles.append([role for _, role in team])
        require(sum(roles[-1]) == 3)
    return truth, roles


def check_receipt(record, histories, adapter):
    require(set(record) == {"source", "prompts", "base", "adapter", "runtime", "forecasts"})
    require(record["source"] == m.SOURCE and record["base"] == cr.BASE)
    require(record["runtime"] == "0.3.38" and record["adapter"] == adapter)
    require(record["prompts"] == m.fingerprint(histories))
    rows = record["forecasts"]
    require(type(rows) is list and len(rows) == len(histories))
    for row in rows:
        require(type(row) is list and len(row) == 6)
        require(all(type(v) is int and v in cr.ACTIONS for v in row))
    return rows


def shrink(estimate, last):
    return [x if x == y else 2 for x, y in zip(estimate, last, strict=True)]


def evaluate(truth, predictions, roles, human):
    correct = 0
    errors, totals, references, forecasts = [], [], [], []
    for actual, predicted, mask in zip(truth, predictions, roles, strict=True):
        pairs = [(t, p) for t, p, role in zip(actual, predicted, mask, strict=True) if role is human]
        require(len(pairs) == 3)
        correct += sum(t == p for t, p in pairs)
        errors.append(sum(abs(t-p) for t, p in pairs) / 3)
        totals.append(abs(sum(t-p for t, p in pairs)))
        references.extend(t for t, _ in pairs)
        forecasts.extend(p for _, p in pairs)
    # Equal numbers of observations, equally weighted: W1 is the average
    # absolute difference between the two sorted samples.
    gap = fmean(abs(t-p) for t, p in zip(sorted(references), sorted(forecasts), strict=True))
    return dict(mae=fmean(errors), correct=correct, trio_total_mae=fmean(totals),
                wasserstein=gap, errors=errors)


def interval(group_diffs):
    require(len(group_diffs) == 16)
    rng = random.Random(6561426)
    draws = sorted(fmean(rng.choices(group_diffs, k=16)) for _ in range(20000))
    return [draws[499], draws[19499]]


def report(path, folder):
    histories = m.inputs(m.source(path))
    digests, predictions = {}, {}
    for name, adapter in (("base", None), ("manager", cr.ADAPTER)):
        raw = (folder / (name + ".json")).read_bytes()
        digests[name] = hashlib.sha256(raw).hexdigest()
        predictions[name] = check_receipt(json.loads(raw), histories, adapter)
    predictions["equal"] = [[2] * 6 for _ in histories]
    predictions["repeat"] = [past[-1] for past in histories]
    predictions["guarded"] = [shrink(row, last) for row, last in
                              zip(predictions["manager"], predictions["repeat"], strict=True)]
    truth, roles = outcomes(path)
    result = dict(source=m.SOURCE, prompts=m.fingerprint(histories), digests=digests,
                  groups=len(histories), seats_per_role=48, round=6, added_l3=0)
    for human, label in ((True, "human"), (False, "programmed")):
        scores = {name: evaluate(truth, pred, roles, human) for name, pred in predictions.items()}
        errors = {name: score.pop("errors") for name, score in scores.items()}
        paired = [a-b for a, b in zip(errors["guarded"], errors["manager"], strict=True)]
        result[label] = dict(scores=scores, guarded_minus_manager=dict(
            mae=fmean(paired), ci95=interval(paired),
            better=sum(x < 0 for x in paired), worse=sum(x > 0 for x in paired),
            equal=sum(x == 0 for x in paired)))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(report(args.csv, args.directory), indent=2))
