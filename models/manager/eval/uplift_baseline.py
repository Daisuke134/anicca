"""R-07: learned uplift baseline on the real Hillstrom suite (the bar an LLM arm must clear).

Why this exists
---------------
`real_policy_bench` scores send/pass policies on real randomized logs by IPW,
but only against three trivial baselines (always-pass, always-send, random).
Run 48912076624 showed mimesis-4b at 0.140 vs always-send 0.152 on n=500, so
the open question is whether *any* per-person targeting beats always-send on
this data, and how much headroom a model can hope for. This module answers it
with the standard non-LLM method and reports it on the same rows.

Method (best practice, cited)
-----------------------------
* T-learner (Kunzel, Sekhon, Bickel, Yu 2019, "Metalearners for estimating
  heterogeneous treatment effects using machine learning", PNAS 116(10)):
  fit one outcome model per arm on the *train* split, uplift
  tau(x) = mu_send(x) - mu_pass(x).
* Base learner: L2-regularised logistic regression fitted by IRLS / Newton
  (Hastie, Tibshirani, Friedman, ESL 2nd ed., section 4.4.1).
* Policy: send iff tau(x) > threshold (0 by default); the top-k% targeting
  curve (send to the k% with the highest tau) is the policy-value form of the
  Qini / uplift curve (Radcliffe 2007; Gutierrez & Gerardy 2017, PMLR 67).
* Scoring: the existing IPW value + percentile bootstrap CI from
  `real_policy_bench` (Dudik, Langford, Li 2011), on the test split only.
  The model never sees a test row: train and test are the frozen MG-06 split
  (see models/manager/v0/data/manifest.json) and disjointness is asserted.

Everything here is real logged data; nothing is synthetic.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np

from models.manager.eval.real_policy_bench import (
    HILLSTROM_SOURCE,
    HILLSTROM_TEST_PATH,
    HILLSTROM_TEST_SHA256,
    RealPolicyCase,
    _case_from_row,
    file_sha256,
    score_policy,
)

HILLSTROM_TRAIN_PATH = HILLSTROM_TEST_PATH.with_name("cases_train.jsonl")
HILLSTROM_TRAIN_SHA256 = "a85657a25a3a12519f01b1e8e02b2b3f0731c9b79ada4606b20222bd8d4976db"

ZIP_LEVELS = ("rural", "suburban", "urban")
CHANNEL_LEVELS = ("multichannel", "phone", "web")


def _norm(value: object) -> str:
    return str(value or "").strip().lower().replace("surburban", "suburban")


def featurize(history: Mapping[str, object]) -> list[float]:
    """Fixed, documented feature vector for one Hillstrom customer.

    recency (1-12 months), log1p(spend), the two category flags, newbie, and
    one-hot zip/channel with the first level dropped. The intercept is added
    by the fitter.
    """
    zip_code = _norm(history.get("zip_code"))
    channel = _norm(history.get("channel"))
    return [
        float(history.get("recency", 0) or 0),
        math.log1p(float(history.get("history", 0.0) or 0.0)),
        float(int(history.get("mens", 0) or 0)),
        float(int(history.get("womens", 0) or 0)),
        float(int(history.get("newbie", 0) or 0)),
        *[1.0 if zip_code == level else 0.0 for level in ZIP_LEVELS[1:]],
        *[1.0 if channel == level else 0.0 for level in CHANNEL_LEVELS[1:]],
    ]


@dataclass
class LogisticModel:
    mean: np.ndarray
    scale: np.ndarray
    coef: np.ndarray  # intercept first

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        Z = np.hstack([np.ones((X.shape[0], 1)), (X - self.mean) / self.scale])
        return 1.0 / (1.0 + np.exp(-(Z @ self.coef)))


def fit_logistic(X: np.ndarray, y: np.ndarray, *, l2: float = 1.0, max_iter: int = 50, tol: float = 1e-8) -> LogisticModel:
    """L2-regularised logistic regression by Newton/IRLS (intercept unpenalised)."""
    if X.shape[0] == 0:
        raise ValueError("cannot fit on zero rows")
    mean = X.mean(axis=0)
    scale = X.std(axis=0)
    scale[scale == 0] = 1.0
    Z = np.hstack([np.ones((X.shape[0], 1)), (X - mean) / scale])
    beta = np.zeros(Z.shape[1])
    penalty = np.full(Z.shape[1], l2)
    penalty[0] = 0.0
    for _ in range(max_iter):
        p = 1.0 / (1.0 + np.exp(-(Z @ beta)))
        grad = Z.T @ (p - y) + penalty * beta
        w = p * (1.0 - p)
        hess = (Z * w[:, None]).T @ Z + np.diag(penalty) + 1e-9 * np.eye(Z.shape[1])
        step = np.linalg.solve(hess, grad)
        beta -= step
        if float(np.max(np.abs(step))) < tol:
            break
    return LogisticModel(mean=mean, scale=scale, coef=beta)


@dataclass
class TLearner:
    send_model: LogisticModel
    pass_model: LogisticModel

    def uplift(self, X: np.ndarray) -> np.ndarray:
        return self.send_model.predict_proba(X) - self.pass_model.predict_proba(X)


def _rows(path: Path, expected_sha256: str | None) -> list[dict]:
    if expected_sha256 is not None:
        actual = file_sha256(path)
        if actual != expected_sha256:
            raise ValueError(f"{path} sha256 {actual} != pinned {expected_sha256}")
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r.get("source") == HILLSTROM_SOURCE and r.get("outcome_observed", True)]


def fit_tlearner(train_rows: Sequence[Mapping[str, object]], *, l2: float = 1.0) -> TLearner:
    X = np.array([featurize(r["personal_history"]) for r in train_rows], dtype=float)
    y = np.array([float(r["proximal_outcome"]) for r in train_rows], dtype=float)
    t = np.array([bool(r["treatment_assigned"]) for r in train_rows])
    if t.all() or (~t).all():
        raise ValueError("train rows must contain both arms")
    return TLearner(
        send_model=fit_logistic(X[t], y[t], l2=l2),
        pass_model=fit_logistic(X[~t], y[~t], l2=l2),
    )


def uplift_for_rows(model: TLearner, rows: Sequence[Mapping[str, object]]) -> np.ndarray:
    X = np.array([featurize(r["personal_history"]) for r in rows], dtype=float)
    return model.uplift(X)


def threshold_policy(uplift: np.ndarray, threshold: float = 0.0) -> list[str]:
    return ["send" if u > threshold else "pass" for u in uplift]


def top_fraction_policy(uplift: np.ndarray, fraction: float) -> list[str]:
    """Send to the `fraction` of people with the highest predicted uplift (ties by index)."""
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be in [0, 1]")
    k = int(round(fraction * len(uplift)))
    order = sorted(range(len(uplift)), key=lambda i: (-float(uplift[i]), i))
    chosen = set(order[:k])
    return ["send" if i in chosen else "pass" for i in range(len(uplift))]


def random_fraction_policy(n: int, fraction: float, *, seed: int = 0) -> list[str]:
    """Budget-matched random targeting: send to a random `fraction` of people."""
    import random

    k = int(round(fraction * n))
    chosen = set(random.Random(seed).sample(range(n), k))
    return ["send" if i in chosen else "pass" for i in range(n)]


def evaluate_uplift_baseline(
    *,
    suite_case_ids: Sequence[str] | None = None,
    train_path: Path = HILLSTROM_TRAIN_PATH,
    test_path: Path = HILLSTROM_TEST_PATH,
    train_sha256: str | None = HILLSTROM_TRAIN_SHA256,
    test_sha256: str | None = HILLSTROM_TEST_SHA256,
    fractions: Sequence[float] = (0.25, 0.5, 0.75, 1.0),
    n_boot: int = 1000,
    seed: int = 0,
    l2: float = 1.0,
) -> dict:
    """Fit on train, score on test (optionally restricted to a suite's case ids)."""
    train_rows = _rows(train_path, train_sha256)
    test_rows = _rows(test_path, test_sha256)
    overlap = {r["person_id"] for r in train_rows} & {r["person_id"] for r in test_rows}
    if overlap:
        raise ValueError(f"train/test share {len(overlap)} people; refusing a leaky evaluation")
    if suite_case_ids is not None:
        wanted = set(suite_case_ids)
        test_rows = [r for r in test_rows if r["case_id"] in wanted]
        if len(test_rows) != len(wanted):
            raise ValueError("some suite case ids are not in the test split")

    model = fit_tlearner(train_rows, l2=l2)
    tau = uplift_for_rows(model, test_rows)
    cases: list[RealPolicyCase] = [_case_from_row(r) for r in test_rows]

    policies: dict[str, list[str]] = {
        "always_pass": ["pass"] * len(cases),
        "always_send": ["send"] * len(cases),
        "tlearner_uplift_gt0": threshold_policy(tau, 0.0),
    }
    for frac in fractions:
        pct = int(round(frac * 100))
        policies[f"tlearner_top{pct}pct"] = top_fraction_policy(tau, frac)
        policies[f"random_{pct}pct"] = random_fraction_policy(len(cases), frac, seed=seed)

    scored = {name: score_policy(acts, cases, n_boot=n_boot, seed=seed) for name, acts in policies.items()}
    send_ref = scored["always_send"]["ipw_value"]
    for name, stats in scored.items():
        stats["beats_always_send"] = stats["ci95"][0] > send_ref and name != "always_send"
        if name.startswith("tlearner_top"):
            # Same send budget, random targeting: does the uplift ranking add value?
            ref = scored[name.replace("tlearner_top", "random_")]["ipw_value"]
            stats["beats_random_same_budget"] = stats["ci95"][0] > ref
    return {
        "suite": "real_hillstrom_500" if suite_case_ids is not None else "real_hillstrom_test_full",
        "n_train": len(train_rows),
        "n_cases": len(cases),
        "is_synthetic": False,
        "method": "T-learner, L2 logistic regression per arm (IRLS), IPW scoring with bootstrap 95% CI",
        "predicted_uplift": {
            "mean": round(float(np.mean(tau)), 4),
            "min": round(float(np.min(tau)), 4),
            "max": round(float(np.max(tau)), 4),
            "share_positive": round(float(np.mean(tau > 0)), 4),
        },
        "policies": scored,
    }


def render_uplift_markdown(summary: Mapping[str, object]) -> str:
    lines = [
        f"Learned uplift baseline ({summary['suite']}, n={summary['n_cases']}, trained on {summary['n_train']} real train rows)",
        "",
        "| policy | IPW value | 95% CI | send rate | CI above always-send | CI above random, same budget |",
        "|---|---:|---|---:|---|---|",
    ]
    for name, stats in dict(summary["policies"]).items():
        same_budget = stats.get("beats_random_same_budget")
        lines.append(
            f"| {name} | {stats['ipw_value']:.4f} | {stats['ci95'][0]:.4f}-{stats['ci95'][1]:.4f} | "
            f"{stats['send_rate']:.2f} | {'yes' if stats['beats_always_send'] else 'no'} | "
            f"{'-' if same_budget is None else ('yes' if same_budget else 'no')} |"
        )
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    import argparse

    from models.manager.eval.real_policy_bench import load_hillstrom_real_cases

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--suite", choices=("real_hillstrom_500", "full_test"), default="real_hillstrom_500")
    parser.add_argument("--n-boot", type=int, default=1000)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    ids = [c.case_id for c in load_hillstrom_real_cases(500, seed=0)] if args.suite == "real_hillstrom_500" else None
    summary = evaluate_uplift_baseline(suite_case_ids=ids, n_boot=args.n_boot)
    print(json.dumps(summary, indent=1) if args.json else render_uplift_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
