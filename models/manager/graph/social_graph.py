"""T-B3 / A-3: Directed Social Influence Graph separating Information vs Exposure edges,
with optional WAL-mode SQLite zero-PII persistence.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
import time

EDGE_TYPES = frozenset({'information', 'exposure'})


@dataclass(frozen=True)
class InfluenceEdge:
    src: str
    dst: str
    edge_type: str
    weight: float


class SocialInfluenceGraph:
    def __init__(self, *, sqlite_path: str | Path | None = None):
        self.sqlite_path = Path(sqlite_path) if sqlite_path is not None else None
        self._priors: dict[str, float] = {}
        self._edges: list[InfluenceEdge] = []
        if self.sqlite_path is not None:
            self._init_db()
            self._load_from_db()

    def _connect(self) -> sqlite3.Connection:
        assert self.sqlite_path is not None
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.sqlite_path))
        conn.execute('PRAGMA journal_mode=WAL')
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS social_nodes (
                    node_hash TEXT PRIMARY KEY,
                    prior_belief REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS social_edges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    src_hash TEXT NOT NULL,
                    dst_hash TEXT NOT NULL,
                    edge_type TEXT NOT NULL,
                    weight REAL NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )

    def _load_from_db(self) -> None:
        with self._connect() as conn:
            node_rows = conn.execute(
                'SELECT node_hash, prior_belief FROM social_nodes'
            ).fetchall()
            edge_rows = conn.execute(
                'SELECT src_hash, dst_hash, edge_type, weight FROM social_edges ORDER BY id ASC'
            ).fetchall()
        self._priors = {str(r[0]): max(0.0, min(1.0, float(r[1]))) for r in node_rows}
        self._edges = [
            InfluenceEdge(
                src=str(r[0]),
                dst=str(r[1]),
                edge_type=str(r[2]),
                weight=max(0.0, min(1.0, float(r[3]))),
            )
            for r in edge_rows
        ]

    @property
    def edges(self) -> list[InfluenceEdge]:
        return list(self._edges)

    def add_node(self, node_id: str, *, prior_belief: float = 0.0) -> None:
        if '@' in str(node_id):
            raise ValueError('node_id must be a pseudonymous hash (zero-PII)')
        val = max(0.0, min(1.0, float(prior_belief)))
        self._priors[str(node_id)] = val
        if self.sqlite_path is not None:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO social_nodes (node_hash, prior_belief, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(node_hash) DO UPDATE SET
                        prior_belief = excluded.prior_belief,
                        updated_at = excluded.updated_at
                    """,
                    (str(node_id), val, time.time()),
                )

    def add_edge(self, src: str, dst: str, *, edge_type: str, weight: float) -> None:
        if edge_type not in EDGE_TYPES:
            raise ValueError(f'Unknown edge_type: {edge_type!r}')
        if '@' in str(src) or '@' in str(dst):
            raise ValueError('src/dst must be pseudonymous hashes (zero-PII)')
        edge = InfluenceEdge(
            src=str(src),
            dst=str(dst),
            edge_type=edge_type,
            weight=max(0.0, min(1.0, float(weight))),
        )
        self._edges.append(edge)
        if self.sqlite_path is not None:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO social_edges (src_hash, dst_hash, edge_type, weight, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (edge.src, edge.dst, edge.edge_type, edge.weight, time.time()),
                )

    def delete_node_data(self, node_id: str) -> int:
        """Delete a node and all incident edges (consent withdrawal)."""
        nid = str(node_id)
        removed = 1 if self._priors.pop(nid, None) is not None else 0
        before = len(self._edges)
        self._edges = [e for e in self._edges if e.src != nid and e.dst != nid]
        removed += before - len(self._edges)
        if self.sqlite_path is None:
            return removed
        with self._connect() as conn:
            c1 = conn.execute('DELETE FROM social_nodes WHERE node_hash = ?', (nid,))
            c2 = conn.execute(
                'DELETE FROM social_edges WHERE src_hash = ? OR dst_hash = ?',
                (nid, nid),
            )
            return int(c1.rowcount) + int(c2.rowcount)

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

    def export_zero_pii_summary(self) -> dict:
        return {
            'node_count': len(self._priors),
            'edge_count': len(self._edges),
            'information_edges': sum(1 for e in self._edges if e.edge_type == 'information'),
            'exposure_edges': sum(1 for e in self._edges if e.edge_type == 'exposure'),
            'persisted': self.sqlite_path is not None,
        }
