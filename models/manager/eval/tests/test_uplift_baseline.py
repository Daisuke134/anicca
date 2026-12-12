"""R-07: learned uplift baseline on the real Hillstrom suite."""
import json

import numpy as np
import pytest

from models.manager.eval.real_policy_bench import load_hillstrom_real_cases
from models.manager.eval.uplift_baseline import (
    evaluate_uplift_baseline,
    featurize,
    fit_logistic,
    random_fraction_policy,
    render_uplift_markdown,
    threshold_policy,
    top_fraction_policy,
)


def test_featurize_is_fixed_length_and_handles_the_source_typo():
    a = featurize({"recency": 3, "history": 100.0, "mens": 1, "womens": 0, "zip_code": "Surburban", "newbie": 1, "channel": "Web"})
    b = featurize({"recency": 3, "history": 100.0, "mens": 1, "womens": 0, "zip_code": "Rural", "newbie": 1, "channel": "Phone"})
    assert len(a) == len(b) == 9
    assert a[5:7] == [1.0, 0.0]  # suburban one-hot
    assert b[5:7] == [0.0, 0.0]  # rural is the dropped level


def test_logistic_recovers_a_known_direction():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(4000, 2))
    y = (rng.random(4000) < 1 / (1 + np.exp(-(2.0 * X[:, 0] - 1.0 * X[:, 1])))).astype(float)
    model = fit_logistic(X, y, l2=0.1)
    assert model.coef[1] > 1.5 and model.coef[2] < -0.5


def test_policies_respect_budget_and_ranking():
    tau = np.array([0.3, -0.1, 0.2, 0.0])
    assert threshold_policy(tau) == ["send", "pass", "send", "pass"]
    assert top_fraction_policy(tau, 0.5) == ["send", "pass", "send", "pass"]
    assert top_fraction_policy(tau, 0.0) == ["pass"] * 4
    assert random_fraction_policy(100, 0.3, seed=1).count("send") == 30
    with pytest.raises(ValueError):
        top_fraction_policy(tau, 1.5)


def _write(path, rows):
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def _row(i, treated, outcome):
    return {
        "case_id": f"hillstrom-{i}",
        "person_id": f"hillstrom-{i}",
        "personal_history": {"recency": 1 + i % 12, "history": 50.0 + i, "mens": i % 2, "womens": 1 - i % 2, "zip_code": "Urban", "newbie": i % 3 == 0, "channel": "Web"},
        "treatment_assigned": treated,
        "assigned_probability": 0.5,
        "proximal_outcome": outcome,
        "outcome_observed": True,
        "source": "hillstrom_minethatdata",
    }


def test_refuses_train_test_leakage(tmp_path):
    rows = [_row(i, i % 2 == 0, i % 5 == 0) for i in range(40)]
    _write(tmp_path / "train.jsonl", rows)
    _write(tmp_path / "test.jsonl", rows[:10])
    with pytest.raises(ValueError, match="share"):
        evaluate_uplift_baseline(train_path=tmp_path / "train.jsonl", test_path=tmp_path / "test.jsonl", train_sha256=None, test_sha256=None, n_boot=10)


def test_real_500_suite_is_scored_on_the_same_rows_without_leakage():
    ids = [c.case_id for c in load_hillstrom_real_cases(500, seed=0)]
    summary = evaluate_uplift_baseline(suite_case_ids=ids, n_boot=50)
    assert summary["n_cases"] == 500
    assert summary["n_train"] == 29885
    assert summary["is_synthetic"] is False
    pols = summary["policies"]
    # The trivial baselines must match real_policy_bench on the same rows (run 48912076624).
    assert pols["always_pass"]["ipw_value"] == pytest.approx(0.104, abs=1e-6)
    assert pols["always_send"]["ipw_value"] == pytest.approx(0.152, abs=1e-6)
    assert pols["tlearner_top50pct"]["send_rate"] == 0.5
    assert pols["random_50pct"]["send_rate"] == 0.5
    assert "beats_random_same_budget" in pols["tlearner_top50pct"]
    table = render_uplift_markdown(summary)
    assert "tlearner_uplift_gt0" in table and "random_50pct" in table
