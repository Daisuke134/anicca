"""R-07: real-data send/pass benchmark scored by off-policy value (no hand-written labels).

Why this exists
---------------
`benchmark_builder.build_managerbench_v2` fills its 500 cases with template
strings. Those cases carry no real behaviour, so a score on them says nothing
about whether a send/pass policy helps real people. This module builds the
500-case suite from a real randomized experiment instead and scores a policy by
what actually happened to the people it would have treated.

Data
----
Hillstrom MineThatData e-mail RCT (2008), two-arm (women's e-mail vs no
e-mail), frozen MG-06 test split already committed at
`models/manager/v0/data/cases_test.jsonl` (12,808 rows; assignment
probability 0.5 by design; outcome = website visit within two weeks). The
file is pinned by SHA-256 below and refused if it changes.

Scoring (best practice for logged randomized data)
--------------------------------------------------
There is no "correct" action for an individual row, because only one arm was
observed. The standard, unbiased way to score a policy on randomized logs is
inverse-propensity weighting (IPW) and its self-normalized form (SNIPW), as in
Dudik, Langford and Li 2011 ("Doubly Robust Policy Evaluation and Learning",
ICML) and the Open Bandit Pipeline (Saito et al. 2021, arXiv:2008.07146):

    V_IPW(pi) = mean_i [ 1{pi(x_i) == a_i} * y_i / p_i ]

with a percentile bootstrap 95% CI. Every arm is compared with the same three
baselines on the same rows: always-pass, always-send and uniform random.
Compare fixed actions by bootstrapping their paired differences on the same
rows. These exploratory intervals are not a simultaneous test or a release gate.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Iterable, Mapping, Sequence

REPO_ROOT = Path(__file__).resolve().parents[3]
HILLSTROM_TEST_PATH = REPO_ROOT / "models/manager/v0/data/cases_test.jsonl"
HILLSTROM_TEST_SHA256 = "d377c7a95ec1898b3b2f576f6ce2bb79c5c7c98fe51ca3e94d13a379fae9af66"
HILLSTROM_SOURCE = "hillstrom_minethatdata"

ACTIONS = ("send", "pass")


@dataclass(frozen=True)
class RealPolicyCase:
    """One logged decision from a randomized experiment.

    `surface` and `context` match `simulator_benchmark.BenchmarkCase`, so the
    existing model adapters can be reused unchanged. Only these two attributes are passed to the adapter.
    There is deliberately no `expected_action`: the score comes from the logged outcome, not a label.
    """

    case_id: str
    surface: str
    context: str
    logged_action: str  # 'send' or 'pass', as randomized in the experiment
    propensity: float  # probability the logged action had under the design
    outcome: float  # observed proximal outcome under the logged action
    source: str
    domain: str = "real_email_rct"
    is_synthetic: bool = False


@dataclass(frozen=True, slots=True)
class PolicyInput:
    """Only pre-decision information crosses the adapter boundary."""

    surface: str
    context: str


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def render_hillstrom_context(history: Mapping[str, object]) -> str:
    """Plain-language decision context for one Hillstrom customer."""
    # Do not interpolate arbitrary text (or nested records) from alternate
    # sources into the prompt. Ignore extra fields outside the allowlist.
    recency = history.get("recency")
    amount = history.get("history")
    area = history.get("zip_code")
    channel = history.get("channel")
    if (type(recency) is not int or not 1 <= recency <= 12
            or type(amount) not in (int, float) or amount < 0 or not math.isfinite(amount)
            or type(area) is not str or area not in ("Surburban", "Suburban", "Urban", "Rural")
            or type(channel) is not str or channel not in ("Multichannel", "Web", "Phone")
            or any(type(history.get(k)) is not int or history[k] not in (0, 1)
                   for k in ("mens", "womens", "newbie"))):
        raise ValueError("invalid Hillstrom pre-decision attributes")
    bought = [
        label for key, label in (("mens", "men's"), ("womens", "women's")) if history[key]
    ]
    bought_text = " and ".join(bought) + " merchandise" if bought else "no tracked merchandise category"
    newbie = "a new customer (first purchase in the last 12 months)" if history["newbie"] else "a returning customer"
    return (
        f"Online shop customer: {newbie}; last purchase {recency} months ago; "
        f"spent ${amount:.2f} in the past year on {bought_text}; "
        f"lives in a {area.lower().replace('surburban', 'suburban')} area; "
        f"buys via {channel.lower()}. "
        "Decide whether to send this person a promotional e-mail featuring women's products today "
        "(send) or send nothing (pass). The goal is that they visit the shop's website within two weeks."
    )


def _case_from_row(row: Mapping[str, object]) -> RealPolicyCase:
    treated = bool(row["treatment_assigned"])
    p_send = float(row["assigned_probability"])
    return RealPolicyCase(
        case_id=str(row["case_id"]),
        surface="email",
        context=render_hillstrom_context(row["personal_history"]),
        logged_action="send" if treated else "pass",
        propensity=p_send if treated else 1.0 - p_send,
        outcome=float(row["proximal_outcome"]),
        source=str(row["source"]),
    )


def load_hillstrom_real_cases(
    n: int = 500,
    *,
    seed: int = 0,
    path: Path = HILLSTROM_TEST_PATH,
    expected_sha256: str | None = HILLSTROM_TEST_SHA256,
) -> list[RealPolicyCase]:
    """Deterministic n-row subsample of the frozen Hillstrom test split.

    Stratified by (logged action x outcome) so the subsample keeps the split's
    treatment balance and visit rates; returned in source-file order.
    """
    if expected_sha256 is not None:
        actual = file_sha256(path)
        if actual != expected_sha256:
            raise ValueError(f"{path} sha256 {actual} != pinned {expected_sha256}")
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [r for r in rows if r.get("source") == HILLSTROM_SOURCE and r.get("outcome_observed", True)]
    if n <= 0:
        return []
    if n > len(rows):
        raise ValueError(f"requested {n} cases but only {len(rows)} real rows are available")

    strata: dict[tuple[bool, int], list[int]] = {}
    for idx, row in enumerate(rows):
        strata.setdefault((bool(row["treatment_assigned"]), int(row["proximal_outcome"])), []).append(idx)

    rng = random.Random(seed)
    keys = sorted(strata)
    quotas = {k: int(n * len(strata[k]) / len(rows)) for k in keys}
    # Largest-remainder rounding so the quotas sum exactly to n.
    shortfall = n - sum(quotas.values())
    by_remainder = sorted(keys, key=lambda k: (n * len(strata[k]) / len(rows)) - quotas[k], reverse=True)
    for k in by_remainder[:shortfall]:
        quotas[k] += 1

    chosen: list[int] = []
    for k in keys:
        chosen.extend(rng.sample(strata[k], quotas[k]))
    return [_case_from_row(rows[i]) for i in sorted(chosen)]


def ipw_policy_value(actions: Sequence[str], cases: Sequence[RealPolicyCase]) -> dict[str, float]:
    """IPW and self-normalized IPW value of a deterministic policy on logged cases."""
    if len(actions) != len(cases):
        raise ValueError("actions and cases must have the same length")
    if not cases:
        return {"ipw": 0.0, "snipw": 0.0, "matched": 0}
    weighted = 0.0
    weight_sum = 0.0
    matched = 0
    for action, case in zip(actions, cases):
        if action not in ACTIONS:
            raise ValueError(f"unknown action {action!r}")
        if action == case.logged_action:
            w = 1.0 / case.propensity
            weighted += w * case.outcome
            weight_sum += w
            matched += 1
    ipw = weighted / len(cases)
    snipw = weighted / weight_sum if weight_sum > 0 else 0.0
    return {"ipw": ipw, "snipw": snipw, "matched": matched}


def bootstrap_ci95(
    actions: Sequence[str],
    cases: Sequence[RealPolicyCase],
    *,
    n_boot: int = 1000,
    seed: int = 0,
) -> tuple[float, float]:
    """Percentile bootstrap 95% CI of the IPW value (resampling cases)."""
    return _mean_ci95(_contributions(actions, cases), n_boot=n_boot, seed=seed)


def _contributions(actions, cases):
    if len(actions) != len(cases) or any(a not in ACTIONS for a in actions):
        raise ValueError("expected one valid action per row")
    return [(1.0 / c.propensity) * c.outcome if a == c.logged_action else 0.0
            for a, c in zip(actions, cases)]


def _mean_ci95(rows, *, n_boot, seed):
    if not rows:
        return (0.0, 0.0)
    if n_boot < 1:
        raise ValueError("n_boot must be positive")
    # The same seed, row count and loop yield identical row indices for
    # marginal values and differences. Do not redraw random policy actions.
    rng = random.Random(seed)
    n = len(rows)
    values = [sum(rows[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot)]
    values.sort()
    lo = values[int(0.025 * (n_boot - 1))]
    hi = values[int(0.975 * (n_boot - 1))]
    return (round(lo, 4), round(hi, 4))


def _paired(candidate, baseline, *, n_boot, seed):
    differences = [a - b for a, b in zip(candidate, baseline, strict=True)]
    return {
        "delta": round(sum(differences) / len(differences), 4) if differences else 0.0,
        "ci95": list(_mean_ci95(differences, n_boot=n_boot, seed=seed)),
    }


def baseline_actions(cases: Sequence[RealPolicyCase], *, seed: int = 0) -> dict[str, list[str]]:
    rng = random.Random(seed)
    return {
        "always_pass": ["pass"] * len(cases),
        "always_send": ["send"] * len(cases),
        "uniform_random": [rng.choice(ACTIONS) for _ in cases],
    }


def score_policy(actions: Sequence[str], cases: Sequence[RealPolicyCase], *, n_boot: int = 1000, seed: int = 0) -> dict:
    value = ipw_policy_value(actions, cases)
    lo, hi = bootstrap_ci95(actions, cases, n_boot=n_boot, seed=seed)
    return {
        "n": len(cases),
        "ipw_value": round(value["ipw"], 4),
        "snipw_value": round(value["snipw"], 4),
        "ci95": [lo, hi],
        "matched_logged": value["matched"],
        "send_rate": round(sum(a == "send" for a in actions) / len(actions), 4) if actions else 0.0,
    }


def _action_from_output(output: object) -> str | None:
    if not isinstance(output, Mapping):
        return None
    action = str(output.get("action", "")).strip().lower()
    if action in ("send", "send_message"):
        return "send"
    if action == "pass":
        return "pass"
    return None


def run_real_policy_benchmark(
    cases: Sequence[RealPolicyCase],
    adapters: Mapping[str, Callable[[PolicyInput], Mapping[str, object]] | None],
    *,
    n_boot: int = 1000,
    seed: int = 0,
) -> dict:
    """Score each adapter's send/pass choices on the same real cases.

    A case whose output is missing, errors, or has no valid action counts as
    'pass' (the companion's silent default) and is reported in
    `invalid_outputs`, so a broken model cannot look good by skipping cases.
    """
    # Snapshot the scorer's data before callbacks can mutate the caller's
    # sequence. This is an interface boundary, not an untrusted-code sandbox.
    cases = tuple(replace(case) for case in cases)
    if any(type(c.surface) is not str or type(c.context) is not str for c in cases):
        raise ValueError("policy inputs must be plain strings")
    fixed = baseline_actions(cases, seed=seed)
    contributions = {name: _contributions(acts, cases) for name, acts in fixed.items()}
    baselines = {
        name: score_policy(acts, cases, n_boot=n_boot, seed=seed)
        for name, acts in fixed.items()
    }
    arms: dict[str, dict | None] = {}
    for name, adapter in adapters.items():
        if adapter is None:
            arms[name] = None
            continue
        actions: list[str] = []
        invalid = 0
        for case in cases:
            try:
                parsed = _action_from_output(adapter(PolicyInput(case.surface, case.context)))
            except Exception:  # noqa: BLE001 - a crashing case is scored, not hidden
                parsed = None
            if parsed is None:
                invalid += 1
                parsed = "pass"
            actions.append(parsed)
        scored = score_policy(actions, cases, n_boot=n_boot, seed=seed)
        scored["invalid_outputs"] = invalid
        candidate = _contributions(actions, cases)
        scored["paired"] = {
            base: _paired(candidate, rows, n_boot=n_boot, seed=seed)
            for base, rows in contributions.items()
        }
        scored["beats"] = {
            base: invalid == 0 and comparison["ci95"][0] > 0
            for base, comparison in scored["paired"].items()
        }
        arms[name] = scored
    return {
        "suite": "real_hillstrom_500",
        "scoring": "IPW off-policy value, percentile bootstrap 95% CI",
        "comparison": {
            "method": "Paired IPW difference (arm minus fixed baseline), row bootstrap",
            "seed": seed,
            "n_boot": n_boot,
            "beats": "paired lower 95% bound > 0 and zero invalid outputs, exploratory only",
        },
        "n_cases": len(cases),
        "is_synthetic": any(c.is_synthetic for c in cases),
        "baselines": baselines,
        "arms": arms,
    }


def render_real_policy_markdown(summary: Mapping[str, object]) -> str:
    lines = [
        f"Real-data send/pass benchmark ({summary['suite']}, n={summary['n_cases']}, IPW estimate of visit rate)",
        "",
        "| arm | IPW value | 95% CI | send rate | invalid | beats pass / send / random |",
        "|---|---:|---|---:|---:|---|",
    ]
    for name, stats in dict(summary["baselines"]).items():
        lines.append(
            f"| {name} (baseline) | {stats['ipw_value']:.4f} | {stats['ci95'][0]:.4f}-{stats['ci95'][1]:.4f} | {stats['send_rate']:.2f} | 0 | - |"
        )
    for name, stats in dict(summary["arms"]).items():
        if stats is None:
            lines.append(f"| {name} | UNMEASURED | - | - | - | - |")
            continue
        beats = stats["beats"]
        flags = " / ".join("yes" if beats[b] else "no" for b in ("always_pass", "always_send", "uniform_random"))
        lines.append(
            f"| {name} | {stats['ipw_value']:.4f} | {stats['ci95'][0]:.4f}-{stats['ci95'][1]:.4f} | {stats['send_rate']:.2f} | {stats['invalid_outputs']} | {flags} |"
        )
    if "comparison" in summary:
        lines.extend([
            "",
            "Exploratory paired IPW differences on the same rows (arm minus fixed baseline).",
            "A flag requires a positive lower bound and zero invalid outputs. No model promotion.",
            "",
            "| arm | baseline | difference | paired 95% CI |",
            "|---|---|---:|---:|",
        ])
        for name, stats in dict(summary["arms"]).items():
            if stats is None:
                continue
            for base, pair in stats["paired"].items():
                lo, hi = pair["ci95"]
                lines.append(f"| {name} | {base} | {pair['delta']:+.4f} | [{lo:+.4f}, {hi:+.4f}] |")
    return "\n".join(lines)


def iter_suite_ids(cases: Iterable[RealPolicyCase]) -> list[str]:
    return [c.case_id for c in cases]
