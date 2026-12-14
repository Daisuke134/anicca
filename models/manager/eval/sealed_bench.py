"""R-19 (pre-data): sealed L4 ManagerBench manifest, contamination canary and reusable holdout.

The L4 gate needs n >= 1,000 sealed cases whose answers no prompt, training run
or agent has seen. Real cases arrive with R-07/R-10, so this module only
provides the sealing machinery, and every check fails closed until real
sealed cases exist.

Best practice followed
----------------------
* Commit before evaluating: only per-case SHA-256 hashes and a root hash are
  kept in Git, never case text, so anyone can verify later that the set was
  not edited after results were seen (hash commitment).
* Canary string: every sealed case file carries a fixed GUID so leaked copies
  in training data or prompts can be detected, as BIG-bench does
  (Srivastava et al. 2022, arXiv:2206.04615).
* Reusable holdout: repeated scoring on the sealed set goes through
  Thresholdout with a fixed query budget (Dwork et al. 2015, Science 349:636;
  arXiv:1506.02629), so adaptive tuning cannot overfit the sealed set.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import dataclass, field
from typing import Iterable, Mapping, Sequence

CANARY_GUID = "anicca-managerbench-l4-canary 7f3c9e2a-41d5-4b8e-9c61-2d0a5e8b73f4"
L4_MIN_CASES = 1000


def case_hash(case: Mapping) -> str:
    return hashlib.sha256(json.dumps(case, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def root_hash(hashes: Iterable[str]) -> str:
    h = hashlib.sha256()
    for x in sorted(hashes):
        h.update(bytes.fromhex(x))
    return h.hexdigest()


def seal(cases: Sequence[Mapping], *, name: str) -> dict:
    """Build a manifest holding only hashes and counts (no case text)."""
    if not cases:
        raise ValueError("cannot seal an empty set")
    hashes = [case_hash(c) for c in cases]
    if len(set(hashes)) != len(hashes):
        raise ValueError("duplicate cases in sealed set")
    for c in cases:
        if c.get("canary") != CANARY_GUID:
            raise ValueError("every sealed case must carry the canary string")
        if "is_synthetic" not in c:
            raise ValueError("every sealed case must state is_synthetic")
    real = sum(1 for c in cases if c["is_synthetic"] is False)
    return {
        "name": name,
        "n_cases": len(cases),
        "n_real": real,
        "n_synthetic": len(cases) - real,
        "root_sha256": root_hash(hashes),
        "case_sha256": sorted(hashes),
        "canary": CANARY_GUID,
    }


def verify(cases: Sequence[Mapping], manifest: Mapping) -> bool:
    """True only if the cases are exactly the sealed set (no edits, adds or drops)."""
    try:
        expected = seal(cases, name=manifest["name"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return False
    return all(manifest.get(k) == v for k, v in expected.items())


def contains_canary(text: str) -> bool:
    """Leak check for prompts, training shards or model output."""
    return CANARY_GUID.split(" ", 1)[1] in text


def l4_gate(manifest: Mapping | None) -> dict:
    """Fail-closed readiness check for the L4 sealed bench."""
    blockers: list[str] = []
    if manifest is None:
        blockers.append("no_sealed_manifest")
    elif not isinstance(manifest, Mapping):
        blockers.append("invalid_manifest")
    elif any(type(manifest.get(k)) is not int or manifest[k] < 0
             for k in ("n_cases", "n_real", "n_synthetic")):
        blockers.append("invalid_manifest_counts")
    else:
        hashes = manifest.get("case_sha256")
        if manifest["n_real"] + manifest["n_synthetic"] != manifest["n_cases"]:
            blockers.append("inconsistent_manifest_counts")
        if (not isinstance(hashes, list) or len(hashes) != manifest["n_cases"]
                or not all(isinstance(h, str) and re.fullmatch("[0-9a-f]{64}", h) for h in hashes)
                or len(set(hashes)) != len(hashes) or root_hash(hashes) != manifest.get("root_sha256")):
            blockers.append("invalid_manifest_hashes")
        if manifest["n_real"] < L4_MIN_CASES:
            blockers.append(f"insufficient_real_sealed_cases:{manifest.get('n_real', 0)}<{L4_MIN_CASES}")
        if manifest.get("n_synthetic", 0) > 0:
            blockers.append(f"synthetic_cases_in_sealed_set:{manifest.get('n_synthetic')}")
        if manifest.get("canary") != CANARY_GUID:
            blockers.append("canary_missing")
    return {"eligible": not blockers, "blockers": blockers}


@dataclass
class Thresholdout:
    """Reusable holdout (Dwork et al. 2015). Answers at most `budget` queries."""

    threshold: float = 0.04
    sigma: float = 0.01
    budget: int = 20
    seed: int = 20261212
    log: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)
        self._t_hat = self.threshold + self._rng.gauss(0, 2 * self.sigma)

    def query(self, train_score: float, holdout_score: float, *, who: str) -> float:
        if self.budget <= 0:
            raise PermissionError("sealed holdout query budget exhausted")
        if abs(train_score - holdout_score) > self._t_hat + self._rng.gauss(0, 4 * self.sigma):
            self.budget -= 1
            self._t_hat = self.threshold + self._rng.gauss(0, 2 * self.sigma)
            answer = holdout_score + self._rng.gauss(0, self.sigma)
            overfit = True
        else:
            answer = train_score
            overfit = False
        self.log.append({"who": who, "overfit_flag": overfit, "budget_left": self.budget})
        return answer
