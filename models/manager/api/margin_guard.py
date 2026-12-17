"""R-18 Manager API unit-economics, margin, and quota guard.

Fail-closed checks for OpenAI-compatible Manager API billing:
- Rejects unpriced models (no silent $0 cost assumption).
- Computes per-request and aggregate cost, billed revenue, and gross margin.
- Blocks negative-margin or over-budget API keys before spend runaway.
- Excludes internal/test/review keys from external revenue reporting.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Sequence


@dataclass(frozen=True)
class ModelPricing:
    cost_input_per_1m_usd: float
    cost_output_per_1m_usd: float
    bill_input_per_1m_usd: float
    bill_output_per_1m_usd: float


@dataclass(frozen=True)
class UsageEvent:
    key_id: str
    model: str
    input_tokens: int
    output_tokens: int
    is_internal: bool = False


@dataclass(frozen=True)
class KeyQuota:
    max_requests: int
    max_cost_usd: float
    min_margin_ratio: float = 0.20


def evaluate_api_economics(
    events: Sequence[UsageEvent],
    pricing_table: Mapping[str, ModelPricing],
    quotas: Mapping[str, KeyQuota] | None = None,
) -> dict[str, object]:
    """Audit unit economics and enforce per-key quota and gross-margin guards."""
    quotas = quotas or {}
    blockers: list[str] = []
    by_key: dict[str, dict[str, float | int | bool]] = {}

    external_revenue = 0.0
    external_cost = 0.0
    external_requests = 0
    internal_requests = 0

    for ev in events:
        if ev.input_tokens < 0 or ev.output_tokens < 0:
            blockers.append(f"negative_tokens:{ev.key_id}")
            continue
        pricing = pricing_table.get(ev.model)
        if pricing is None:
            blockers.append(f"unknown_model_pricing:{ev.model}")
            continue

        cost = (
            (ev.input_tokens / 1_000_000.0) * pricing.cost_input_per_1m_usd
            + (ev.output_tokens / 1_000_000.0) * pricing.cost_output_per_1m_usd
        )
        revenue = (
            (ev.input_tokens / 1_000_000.0) * pricing.bill_input_per_1m_usd
            + (ev.output_tokens / 1_000_000.0) * pricing.bill_output_per_1m_usd
        )
        if not (math.isfinite(cost) and math.isfinite(revenue)):
            blockers.append(f"non_finite_pricing:{ev.model}")
            continue

        bucket = by_key.setdefault(
            ev.key_id,
            {"requests": 0, "cost_usd": 0.0, "revenue_usd": 0.0, "is_internal": ev.is_internal},
        )
        bucket["requests"] = int(bucket["requests"]) + 1
        bucket["cost_usd"] = float(bucket["cost_usd"]) + cost
        bucket["revenue_usd"] = float(bucket["revenue_usd"]) + revenue

        if ev.is_internal:
            internal_requests += 1
        else:
            external_requests += 1
            external_cost += cost
            external_revenue += revenue

    for key_id, stats in sorted(by_key.items()):
        quota = quotas.get(key_id)
        if not quota:
            continue
        reqs = int(stats["requests"])
        cost_usd = float(stats["cost_usd"])
        rev_usd = float(stats["revenue_usd"])
        if reqs > quota.max_requests:
            blockers.append(f"quota_requests_exceeded:{key_id}:{reqs}>{quota.max_requests}")
        if cost_usd > quota.max_cost_usd:
            blockers.append(f"quota_cost_exceeded:{key_id}:{cost_usd:.6f}>{quota.max_cost_usd:.6f}")
        if not stats["is_internal"] and rev_usd > 0:
            margin_ratio = (rev_usd - cost_usd) / rev_usd
            if margin_ratio < quota.min_margin_ratio:
                blockers.append(
                    f"margin_below_floor:{key_id}:{margin_ratio:.4f}<{quota.min_margin_ratio:.4f}"
                )
        elif not stats["is_internal"] and cost_usd > 0 and rev_usd <= 0:
            blockers.append(f"unbilled_external_cost:{key_id}")

    gross_margin = external_revenue - external_cost
    gross_margin_ratio = (gross_margin / external_revenue) if external_revenue > 0 else None

    return {
        "external_requests": external_requests,
        "internal_requests_excluded": internal_requests,
        "external_cost_usd": round(external_cost, 6),
        "external_revenue_usd": round(external_revenue, 6),
        "external_gross_margin_usd": round(gross_margin, 6),
        "external_gross_margin_ratio": round(gross_margin_ratio, 4) if gross_margin_ratio is not None else None,
        "passes": len(blockers) == 0,
        "blockers": blockers,
    }
