"""Offline intervention-prediction eval for Manager (no network, no API keys).

Why this exists
---------------
The intervention leaderboard in benchmarks/managerbench/RESULTS.md §2 comes from
run_bench.py, which scores 8 hand-balanced cases (first 4 visits, first 4
non-visits). That sample has a 50% visit rate; the Hillstrom test split has
about 13%. On a 50/50 sample a constant 0.5 forecast scores Brier 0.25, better
than every published arm (0.35 to 0.46), and one arm (gpt) was scored on 4 of
the 8 cases while being ranked against 8-case scores. The numbers cannot tell a
calibrated model from a bad one.

This script does two things, both offline:

1. ``audit``: re-scores a published results JSON (coverage, sample rate vs
   population rate, constant baselines, missing predictions filled with a
   fallback instead of dropped).
2. ``eval``: scores offline arms on the full natural-rate test split
   (12,808 cases) with Brier, log loss and 95% bootstrap intervals:
     - global prior   : train visit rate
     - arm prior      : train visit rate per arm (treated / control)
     - t-learner      : one numpy logistic regression per arm on
                        personal_history features

Paid arms (Manager v1 server, OpenRouter models) are not run here. To compare
them fairly later, score them on ``natural_sample`` cases and pass their
predictions through ``score_arm`` so missing answers count.

Usage
-----
    python intervention_eval.py audit results-2026-11-17.json
    python intervention_eval.py eval --out intervention-eval.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
from typing import Callable, Iterable, Sequence

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DATA_DIR = os.path.join(REPO_ROOT, "models", "manager", "v0", "data")
TRAIN_PATH = os.path.join(DATA_DIR, "cases_train.jsonl")
TEST_PATH = os.path.join(DATA_DIR, "cases_test.jsonl")

EPS = 1e-6


# ---------------------------------------------------------------- metrics

def brier(preds: Sequence[float], ys: Sequence[int]) -> float:
    p, y = np.asarray(preds, float), np.asarray(ys, float)
    return float(np.mean((p - y) ** 2))


def log_loss(preds: Sequence[float], ys: Sequence[int]) -> float:
    p = np.clip(np.asarray(preds, float), EPS, 1 - EPS)
    y = np.asarray(ys, float)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def bootstrap_ci(preds, ys, metric: Callable, n_boot: int = 1000,
                 seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    p, y = np.asarray(preds, float), np.asarray(ys, float)
    rng = np.random.default_rng(seed)
    n = len(y)
    stats = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        stats[b] = metric(p[idx], y[idx])
    lo, hi = np.quantile(stats, [alpha / 2, 1 - alpha / 2])
    return round(float(lo), 4), round(float(hi), 4)


def score_arm(preds: Sequence[float | None], ys: Sequence[int],
              fallback: Sequence[float]) -> dict:
    """Score every case. A missing prediction is replaced by ``fallback`` (for
    example the prior) so an arm cannot improve its score by not answering."""
    n_scored = sum(p is not None for p in preds)
    filled = [fb if p is None else p for p, fb in zip(preds, fallback)]
    return {
        "n_cases": len(ys),
        "n_scored": n_scored,
        "incomplete": n_scored < len(ys),
        "brier": round(brier(filled, ys), 4),
        "log_loss": round(log_loss(filled, ys), 4),
    }


# ---------------------------------------------------------------- data

def load_jsonl(path: str) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def usable(rows: Iterable[dict]) -> list[dict]:
    return [r for r in rows if r.get("outcome_observed", True)
            and r.get("proximal_outcome") is not None]


def natural_sample(rows: Sequence[dict], n: int, seed: int = 0) -> list[dict]:
    """Uniform random sample without replacement: keeps the population visit
    rate, unlike run_bench.load_cases' balanced pick."""
    rng = random.Random(seed)
    return rng.sample(list(rows), min(n, len(rows)))


# ---------------------------------------------------------------- arms

def _rate(rows: Sequence[dict]) -> float:
    return sum(r["proximal_outcome"] for r in rows) / max(len(rows), 1)


def fit_global_prior(train: Sequence[dict]) -> Callable[[dict], float]:
    rate = _rate(train)
    return lambda case: rate


def fit_arm_prior(train: Sequence[dict]) -> Callable[[dict], float]:
    treated = _rate([r for r in train if r["treatment_assigned"]])
    control = _rate([r for r in train if not r["treatment_assigned"]])
    return lambda case: treated if case["treatment_assigned"] else control


ZIP_LEVELS = ("Urban", "Surburban", "Rural")   # spelling as in the data
CHANNEL_LEVELS = ("Web", "Phone", "Multichannel")


def featurize(h: dict) -> list[float]:
    rec = float(h.get("recency") or 0)
    hist = float(h.get("history") or 0)
    return [
        rec / 12.0,
        math.log1p(max(hist, 0.0)) / 8.0,
        float(h.get("mens") or 0),
        float(h.get("womens") or 0),
        float(h.get("newbie") or 0),
        *[1.0 if h.get("zip_code") == z else 0.0 for z in ZIP_LEVELS[1:]],
        *[1.0 if h.get("channel") == c else 0.0 for c in CHANNEL_LEVELS[1:]],
    ]


def _fit_logreg(X: np.ndarray, y: np.ndarray, epochs: int, lr: float,
                l2: float) -> np.ndarray:
    Xb = np.hstack([np.ones((len(X), 1)), X])
    w = np.zeros(Xb.shape[1])
    base = min(max(y.mean(), EPS), 1 - EPS)
    w[0] = math.log(base / (1 - base))
    for _ in range(epochs):
        p = 1.0 / (1.0 + np.exp(-Xb @ w))
        grad = Xb.T @ (p - y) / len(y)
        grad[1:] += l2 * w[1:]
        w -= lr * grad
    return w


def fit_t_learner(train: Sequence[dict], epochs: int = 2000, lr: float = 0.5,
                  l2: float = 1e-3) -> Callable[[dict], float]:
    """One logistic regression per arm (treated, control) on personal_history."""
    weights = {}
    for arm in (True, False):
        rows = [r for r in train if bool(r["treatment_assigned"]) == arm]
        X = np.array([featurize(r["personal_history"]) for r in rows], float)
        y = np.array([r["proximal_outcome"] for r in rows], float)
        weights[arm] = _fit_logreg(X, y, epochs, lr, l2)

    def predict(case: dict) -> float:
        w = weights[bool(case["treatment_assigned"])]
        x = np.concatenate([[1.0], featurize(case["personal_history"])])
        return float(1.0 / (1.0 + math.exp(-float(x @ w))))

    return predict


# ---------------------------------------------------------------- audit

def audit_published(results: dict, population_rate: float) -> dict:
    """Re-score the intervention block of a run_bench.py results JSON."""
    block = results["intervention"]
    ys = block["outcomes"]
    n = len(ys)
    sample_rate = sum(ys) / n
    const_half = brier([0.5] * n, ys)
    const_pop = brier([population_rate] * n, ys)
    arms = {}
    for name, res in block["results"].items():
        preds = res["predictions"]
        scored = score_arm(preds, ys, fallback=[population_rate] * n)
        given = [p for p in preds if p is not None]
        scored["published_brier"] = res.get("brier")
        scored["extreme_predictions"] = sum(p in (0.0, 1.0) for p in given)
        arms[name] = scored
    return {
        "n_cases": n,
        "sample_positive_rate": round(sample_rate, 4),
        "population_positive_rate": round(population_rate, 4),
        "constant_half_brier": round(const_half, 4),
        "constant_population_rate_brier": round(const_pop, 4),
        "constant_half_beats_every_arm": all(
            a["brier"] > const_half for a in arms.values()),
        "arms": arms,
        "note": ("missing predictions filled with the population rate; "
                 "'brier' here differs from 'published_brier' when an arm "
                 "skipped cases"),
    }


# ---------------------------------------------------------------- eval

def run_eval(train: Sequence[dict], test: Sequence[dict], n_boot: int = 1000,
             seed: int = 0) -> dict:
    ys = [r["proximal_outcome"] for r in test]
    arms = {
        "global_prior": fit_global_prior(train),
        "arm_prior": fit_arm_prior(train),
        "t_learner_logreg": fit_t_learner(train),
    }
    out = {"n_train": len(train), "n_test": len(test),
           "test_positive_rate": round(sum(ys) / len(ys), 4),
           "seed": seed, "n_boot": n_boot, "arms": {}}
    for name, model in arms.items():
        preds = [model(r) for r in test]
        b, ll = brier(preds, ys), log_loss(preds, ys)
        out["arms"][name] = {
            "brier": round(b, 4),
            "brier_ci95": bootstrap_ci(preds, ys, brier, n_boot, seed),
            "log_loss": round(ll, 4),
            "log_loss_ci95": bootstrap_ci(preds, ys, log_loss, n_boot, seed),
        }
    return out


def to_markdown(report: dict) -> str:
    lines = [
        f"Intervention eval, natural rate: n_test={report['n_test']}, "
        f"visit rate={report['test_positive_rate']}, bootstrap n={report['n_boot']}",
        "",
        "| arm | Brier | 95% CI | log loss | 95% CI |",
        "|---|---|---|---|---|",
    ]
    for name, a in report["arms"].items():
        lines.append(f"| {name} | {a['brier']} | {a['brier_ci95'][0]}–{a['brier_ci95'][1]} "
                     f"| {a['log_loss']} | {a['log_loss_ci95'][0]}–{a['log_loss_ci95'][1]} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="re-score a published results JSON")
    a.add_argument("results")
    e = sub.add_parser("eval", help="offline arms on the full test split")
    e.add_argument("--out")
    e.add_argument("--n-boot", type=int, default=1000)
    e.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    test = usable(load_jsonl(TEST_PATH))
    pop_rate = _rate(test)
    if args.cmd == "audit":
        with open(args.results) as f:
            print(json.dumps(audit_published(json.load(f), pop_rate), indent=2))
        return 0
    train = usable(load_jsonl(TRAIN_PATH))
    report = run_eval(train, test, args.n_boot, args.seed)
    print(to_markdown(report))
    if args.out:
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
