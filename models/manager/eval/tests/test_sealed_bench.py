"""Structural tests for the R-19 sealed L4 machinery (no real cases yet)."""
import pytest

from models.manager.eval.sealed_bench import (
    CANARY_GUID, Thresholdout, contains_canary, l4_gate, seal, verify,
)


def _cases(n, synthetic=False):
    return [{"id": i, "prompt": f"p{i}", "label": "pass", "canary": CANARY_GUID, "is_synthetic": synthetic}
            for i in range(n)]


def test_manifest_has_no_case_text():
    m = seal(_cases(3), name="t")
    blob = str(m)
    assert "p1" not in blob and m["n_cases"] == 3 and len(m["case_sha256"]) == 3


def test_verify_detects_edit_add_drop():
    cs = _cases(5)
    m = seal(cs, name="t")
    assert verify(cs, m)
    assert verify(list(reversed(cs)), m)  # order does not matter
    edited = [dict(c) for c in cs]
    edited[2]["label"] = "send"
    assert not verify(edited, m)
    assert not verify(cs[:-1], m)
    assert not verify(cs + _cases(6)[5:], m)


def test_seal_rejects_missing_canary_and_duplicates():
    bad = _cases(2)
    bad[0].pop("canary")
    with pytest.raises(ValueError):
        seal(bad, name="t")
    with pytest.raises(ValueError):
        seal(_cases(1) * 2, name="t")


def test_canary_leak_check():
    assert contains_canary("prefix 7f3c9e2a-41d5-4b8e-9c61-2d0a5e8b73f4 suffix")
    assert not contains_canary("clean training text")


def test_l4_gate_fails_closed():
    assert l4_gate(None)["blockers"] == ["no_sealed_manifest"]
    small = l4_gate(seal(_cases(10), name="t"))
    assert not small["eligible"] and small["blockers"][0].startswith("insufficient_real_sealed_cases")
    syn = l4_gate(seal(_cases(1000, synthetic=True), name="t"))
    assert any(b.startswith("synthetic_cases_in_sealed_set") for b in syn["blockers"])
    ok = l4_gate(seal(_cases(1000), name="t"))
    assert ok["eligible"]


def test_thresholdout_budget_and_logging():
    t = Thresholdout(budget=2, sigma=0.0, threshold=0.05)
    assert t.query(0.80, 0.79, who="a") == 0.80  # close: train answer, budget kept
    assert t.budget == 2
    t.query(0.95, 0.60, who="a")  # overfit: holdout answer, budget spent
    t.query(0.95, 0.60, who="b")
    assert t.budget == 0 and len(t.log) == 3
    with pytest.raises(PermissionError):
        t.query(0.9, 0.5, who="c")
