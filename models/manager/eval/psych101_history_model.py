"""Train a small non-LLM comparator for the unsealed R-07 Psych-101 suite.

Run from the repo root with scikit-learn 1.8.0 installed:
    python -m models.manager.eval.psych101_history_model

Fit a single ranker on separate transcripts. It scores previous response labels
from visible history only. The target may be novel: count that as a miss.
No task-specific label dictionary, test feedback, or participant ID as input.
The gate uses paired study-family intervals. Row-level intervals describe
this development sample. Neither establishes held-study or intervention effects.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .psych101_choice_bench import (
    CHOICE_RE, ChoiceCase, _norm, _paired_results, baseline_predictions, cases_from_rows,
    fetch_sample_rows, parse_transcript, score_predictions,
)

SAMPLE = "8b8ae2165df442a4341585e0386a70604392a23f84a745b3835a965bfbb6a21d"


def verify_sample(provenance: dict) -> None:
    if provenance["sampled_bytes_sha256"] != SAMPLE:
        raise ValueError("Sample changed; compare against a newly reviewed baseline.")


def split_rows(rows: list[dict], test: list[ChoiceCase]) -> list[ChoiceCase]:
    """Conservatively block even local identifiers shared across experiments."""
    held_ids = {c.participant for c in test}
    contexts = {_norm(c.context) for c in test}
    train = []
    seen = set()
    for row in rows:
        key = (str(row["experiment"]), str(row["participant"]))
        if key[1] in held_ids or not all(key) or key in seen:
            continue
        parsed = parse_transcript(row["text"])
        if parsed is None or _norm(parsed[0]) in contexts:
            continue
        seen.add(key)
        contexts.add(_norm(parsed[0]))
        train.append(cases_from_rows([row], n=1)[0])
    return train


def _cue(text: str) -> str:
    # The visible prompt immediately before a choice, excluding past outcomes
    # on other lines. Shared suffixes also capture recurring task formats.
    return _norm(text.split("\n")[-1][-120:])


def candidates(context: str) -> dict[str, list[float]]:
    """Score features for each action in first-seen order (ties are stable)."""
    matches = list(CHOICE_RE.finditer(context))
    if not matches or any(not m[1].strip() for m in matches):
        raise ValueError("invalid history")
    history = [m[1].strip() for m in matches]
    cues = [_cue(context[matches[i-1].end() if i else 0:m.start()])
            for i, m in enumerate(matches)]
    query = _cue(context[matches[-1].end():])
    groups = [history[-k:] for k in (3, 10, 30)] + [history]
    groups.append([b for a, b in zip(history, history[1:]) if a == history[-1]])
    for k in (12, 32, 120):
        groups.append([v for v, cue in zip(history, cues) if cue[-k:] == query[-k:]])
    result = {}
    for v in dict.fromkeys(history):
        features = [len(history), len(set(history)), len(query), history[::-1].index(v)]
        for values in groups:
            features.extend((len(values), values.count(v) / max(1, len(values)),
                             int(bool(values) and values[-1] == v)))
        result[v] = features
    return result


def fit(train: list[ChoiceCase]):
    from sklearn.ensemble import ExtraTreesClassifier

    x, y = [], []
    for case in train:
        for label, features in candidates(case.context).items():
            x.append(features)
            y.append(_norm(label) == _norm(case.gold_choice))
    if len(set(y)) != 2:
        raise ValueError("training requires both hits and misses")
    return ExtraTreesClassifier(n_estimators=128, min_samples_leaf=4,
                                random_state=0, n_jobs=1).fit(x, y)


def predict(model, context: str) -> str:
    choices = candidates(context)
    probs = model.predict_proba(list(choices.values()))[:, 1]
    return list(choices)[int(probs.argmax())]


def summarize(cases: list[ChoiceCase], preds: list[str]) -> dict:
    references = baseline_predictions(cases)
    invalid = sum(not isinstance(p, str) or not p.strip() for p in preds)
    preds = [p if isinstance(p, str) else "" for p in preds]
    score = score_predictions(cases, preds)
    paired = _paired_results(cases, preds, references)
    last = references.pop("last_choice_repeat")
    baseline = score_predictions(cases, last)
    other = {k: score_predictions(cases, v)["accuracy"]
             for k, v in references.items()}
    misses, tasks = [], {}
    for c, pred, repeat in zip(cases, preds, last):
        hit = _norm(pred) == _norm(c.gold_choice)
        counts = tasks.setdefault(c.experiment, {"n": 0, "hits": 0, "repeat_hits": 0})
        counts["n"] += 1
        counts["hits"] += int(hit)
        counts["repeat_hits"] += int(_norm(repeat) == _norm(c.gold_choice))
        if not hit:
            # Rejoin to the pinned sample locally without publishing a participant
            # identifier, raw context, or potentially free-text response.
            misses.append(hashlib.sha256(c.context.encode()).hexdigest())
    return {
        "score": score, "last_choice_repeat": baseline, "other_baselines": other,
        "paired": paired, "invalid_outputs": invalid,
        "passed_history_gate": invalid == 0 and all(
            pair["ci95"] is not None and pair["ci95"][0] > 0 for pair in paired.values()
        ),
        "by_experiment": tasks, "misses": misses,
    }


def matches_archive(run: dict, archive: dict) -> bool:
    """Use only measurements with unchanged semantics across protocol versions."""
    return all(run[k] == archive[k] for k in (
        "n_train", "score", "last_choice_repeat", "by_experiment", "misses",
    ))


def run() -> dict:
    import sklearn

    from .psych101_blind_sequence import SOURCE

    rows, provenance = fetch_sample_rows(url=SOURCE)
    verify_sample(provenance)
    held = cases_from_rows(rows, n=500, seed=0)
    train = split_rows(rows, held)
    model = fit(train)
    results = summarize(held, [predict(model, c.context) for c in held])
    results["n_train"] = len(train)
    archive = Path(__file__).parent / "results" / "psych101_history_2026-12-14.json"
    return {
        "matches_archive": matches_archive(results, json.loads(archive.read_text())),
        "suite": "real_psych101_500", "is_synthetic": False,
        "arm": "history_extra_trees_v1", "sklearn": sklearn.__version__,
        "scope": "unsealed development rows; same studies possible; no LLM or intervention claim",
        "provenance": provenance, **results,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
