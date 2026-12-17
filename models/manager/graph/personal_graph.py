"""T-B2 / A-3: Temporal Personal Causal Graph with exponential time decay,
optional WAL-mode SQLite zero-PII persistence, and strict real-vs-sim lane isolation.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sqlite3
import time

VALID_LANES = frozenset({'real', 'sim'})


@dataclass(frozen=True)
class CausalEdge:
    state: str
    intervention: str
    benefit: float
    hours_ago: float


class TemporalPersonalGraph:
    def __init__(
        self,
        *,
        half_life_hours: float = 48.0,
        sqlite_path: str | Path | None = None,
        actor_hash: str = 'default',
        lane: str = 'real',
    ):
        if half_life_hours <= 0:
            raise ValueError('half_life_hours must be positive')
        if lane not in VALID_LANES:
            raise ValueError(f'Unknown lane: {lane!r} (expected one of {sorted(VALID_LANES)})')
        if not actor_hash or '@' in actor_hash:
            raise ValueError('actor_hash must be a non-empty pseudonymous hash (zero-PII)')

        self.half_life_hours = float(half_life_hours)
        self.sqlite_path = Path(sqlite_path) if sqlite_path is not None else None
        self.actor_hash = str(actor_hash)
        self.lane = str(lane)
        self._edges: list[CausalEdge] = []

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
                CREATE TABLE IF NOT EXISTS personal_causal_edges (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    actor_hash TEXT NOT NULL,
                    lane TEXT NOT NULL,
                    state TEXT NOT NULL,
                    intervention TEXT NOT NULL,
                    benefit REAL NOT NULL,
                    hours_ago REAL NOT NULL,
                    recorded_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_personal_edges_actor_lane
                ON personal_causal_edges (actor_hash, lane)
                """
            )

    def _load_from_db(self) -> None:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT state, intervention, benefit, hours_ago
                FROM personal_causal_edges
                WHERE actor_hash = ? AND lane = ?
                ORDER BY id ASC
                """,
                (self.actor_hash, self.lane),
            ).fetchall()
        self._edges = [
            CausalEdge(
                state=str(r[0]),
                intervention=str(r[1]),
                benefit=float(r[2]),
                hours_ago=max(0.0, float(r[3])),
            )
            for r in rows
        ]

    def record_transition(
        self,
        *,
        state: str,
        intervention: str,
        benefit: float,
        hours_ago: float = 0.0,
    ) -> None:
        edge = CausalEdge(
            state=str(state),
            intervention=str(intervention),
            benefit=float(benefit),
            hours_ago=max(0.0, float(hours_ago)),
        )
        self._edges.append(edge)
        if self.sqlite_path is not None:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO personal_causal_edges
                    (actor_hash, lane, state, intervention, benefit, hours_ago, recorded_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        self.actor_hash,
                        self.lane,
                        edge.state,
                        edge.intervention,
                        edge.benefit,
                        edge.hours_ago,
                        time.time(),
                    ),
                )

    def delete_actor_data(self) -> int:
        """Delete persisted and in-memory edges for this actor_hash (consent withdrawal)."""
        removed_in_mem = len(self._edges)
        self._edges.clear()
        if self.sqlite_path is None:
            return removed_in_mem
        with self._connect() as conn:
            cur = conn.execute(
                """
                DELETE FROM personal_causal_edges
                WHERE actor_hash = ? AND lane = ?
                """,
                (self.actor_hash, self.lane),
            )
            return int(cur.rowcount)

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
            'lane': self.lane,
            'persisted': self.sqlite_path is not None,
            'expected_benefits': {
                f'{s}::{a}': round(self.expected_benefit(s, a), 6)
                for s, a in pairs
            },
        }
