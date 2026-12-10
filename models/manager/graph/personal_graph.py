"""T-B2: Temporal Personal Causal Graph with exponential time decay and zero-PII export."""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class CausalEdge:
    state: str
    intervention: str
    benefit: float
    hours_ago: float


class TemporalPersonalGraph:
    def __init__(self, *, half_life_hours: float = 48.0):
        if half_life_hours <= 0:
            raise ValueError('half_life_hours must be positive')
        self.half_life_hours = float(half_life_hours)
        self._edges: list[CausalEdge] = []

    def record_transition(
        self,
        *,
        state: str,
        intervention: str,
        benefit: float,
        hours_ago: float = 0.0,
    ) -> None:
        self._edges.append(
            CausalEdge(
                state=str(state),
                intervention=str(intervention),
                benefit=float(benefit),
                hours_ago=max(0.0, float(hours_ago)),
            )
        )

    def _decay_weight(self, hours_ago: float) -> float:
        lam = math.log(2.0) / self.half_life_hours
        return math.exp(-lam * max(0.0, hours_ago))

    def expected_benefit(self, state: str, intervention: str) -> float:
        weighted_sum = 0.0
        total_w = 0.0
        for edge in self._edges:
            if edge.state == state and edge.intervention == intervention:
                w = self._decay_weight(edge.hours_ago)
                weighted_sum += w * edge.benefit
                total_w += w
        return weighted_sum / total_w if total_w > 0.0 else 0.0

    def export_zero_pii_summary(self) -> dict:
        pairs = sorted({(e.state, e.intervention) for e in self._edges})
        return {
            'edge_count': len(self._edges),
            'half_life_hours': self.half_life_hours,
            'expected_benefits': {
                f'{s}::{a}': round(self.expected_benefit(s, a), 6)
                for s, a in pairs
            },
        }
