"""T-B3: Directed Social Influence Graph separating Information vs Exposure edges."""
from dataclasses import dataclass

EDGE_TYPES = frozenset({'information', 'exposure'})


@dataclass(frozen=True)
class InfluenceEdge:
    src: str
    dst: str
    edge_type: str
    weight: float


class SocialInfluenceGraph:
    def __init__(self):
        self._priors: dict[str, float] = {}
        self._edges: list[InfluenceEdge] = []

    def add_node(self, node_id: str, *, prior_belief: float = 0.0) -> None:
        self._priors[str(node_id)] = max(0.0, min(1.0, float(prior_belief)))

    def add_edge(self, src: str, dst: str, *, edge_type: str, weight: float) -> None:
        if edge_type not in EDGE_TYPES:
            raise ValueError(f'Unknown edge_type: {edge_type!r}')
        self._edges.append(
            InfluenceEdge(
                src=str(src),
                dst=str(dst),
                edge_type=edge_type,
                weight=max(0.0, min(1.0, float(weight))),
            )
        )

    def propagate(
        self,
        *,
        seed_adoption: dict[str, float],
        steps: int = 1,
        info_gain: float = 0.4,
        exposure_gain: float = 0.2,
    ) -> dict[str, float]:
        beliefs = dict(self._priors)
        for node, val in seed_adoption.items():
            beliefs[node] = max(0.0, min(1.0, float(val)))

        for _ in range(max(0, steps)):
            next_beliefs = dict(beliefs)
            for edge in self._edges:
                gain = info_gain if edge.edge_type == 'information' else exposure_gain
                delta = gain * edge.weight * beliefs.get(edge.src, 0.0)
                cur = next_beliefs.get(edge.dst, 0.0)
                next_beliefs[edge.dst] = max(0.0, min(1.0, cur + delta * (1.0 - cur)))
            beliefs = next_beliefs
        return beliefs
