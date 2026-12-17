"""Step 3 / A-3: Unified Live World Pipeline wiring Ontology + persistent SQLite
TemporalPersonalGraph + SocialInfluenceGraph + AniccaWorld / LLMTwinGameMaster +
live Manager API (/v1/intervene & /v1/decisions) + sim_to_real_rsi calibration.

Design invariants (pstack principle-encode-lessons-in-structure):
1. Fail-closed Ontology validation (`validate_decision_taxonomy`) on every event.
2. Strict synthetic-vs-real separation: pre-delivery `AniccaWorld` rollouts always run
   with `is_synthetic=True` and write only to `sim_personal_graphs` (`lane='sim'`),
   never contaminating `real_personal_graphs` (`lane='real'`, updated exclusively via
   `record_real_outcome`).
3. Zero-PII enforcement: raw actor handles/text are never persisted in decision records
   or SQLite graph tables; actors are keyed by SHA-256 pseudonymous hashes.
4. Fail-closed LLM Twin mode: when `use_llm_twin=True`, a real `twin_responder` is
   required and `LLMTwinGameMaster(require_llm=True)` is used without static fallback.
5. Shadow-mode default (`shadow_mode=True`): no unsolicited outbound posting.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import time
import urllib.request
from typing import Any

from models.manager.eval.sim_to_real_rsi import SimRealPair, audit_sim_to_real_and_rsi
from models.manager.graph.personal_graph import TemporalPersonalGraph
from models.manager.graph.social_graph import SocialInfluenceGraph
from models.manager.ontology.taxonomy import (
    INTERVENTION_TYPES,
    validate_decision_taxonomy,
)
from models.manager.simulation.anicca_world import (
    AniccaWorld,
    GameMaster,
    InterventionAction,
    LLMTwinGameMaster,
    MobileAppGameMaster,
    SNSMultimodalGameMaster,
    TwinEntity,
    WorldStepOutcome,
    YouTubeLiveGameMaster,
)
from models.manager.simulation.llm_twin import LLMDigitalTwin, LLMResponder

# Map Ontology intervention types to AniccaWorld action kinds.
_ONTOLOGY_TO_WORLD_KIND: dict[str, str] = {
    'breath_reset': 'breathing',
    'cognitive_reframe': 'reflection',
    'future_self': 'reflection',
    'social_reachout': 'action',
    'comedy_spark': 'humor',
    'mindful_pause': 'breathing',
    'no_send': 'none',
}


def _hash_token(value: str, *, length: int = 16) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:length]


def _select_game_master(surface: str, *, use_llm_twin: bool = False) -> GameMaster:
    if use_llm_twin:
        return LLMTwinGameMaster(require_llm=True, latency_budget_ms=2000.0)
    if surface == 'youtube_live':
        return YouTubeLiveGameMaster(latency_budget_ms=2000.0)
    if surface == 'bluesky_stream':
        return SNSMultimodalGameMaster()
    return MobileAppGameMaster()


def _http_post_json(url: str, payload: dict[str, Any], timeout_s: float = 5.0) -> dict[str, Any]:
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode('utf-8'))


@dataclass(frozen=True)
class MultiSurfaceEvent:
    """Normalized incoming event from iOS, Bluesky, YouTube Live, Voice, or Browser."""

    actor_id: str
    surface: str
    suffering_state: str
    candidate_interventions: tuple[str, ...] = ('breath_reset', 'cognitive_reframe', 'no_send')
    catalyst_actor_id: str | None = None
    hour_of_day: int = 14
    receptive_prior: float = 0.65
    is_synthetic: bool = False
    outcome_channel: str = 'participant_benefit'
    policy_mode: str = 'stochastic'
    seed: int = 42


@dataclass(frozen=True)
class PipelineDecisionResult:
    """Result of running a single event through Ontology -> Manager API -> AniccaWorld -> Journal."""

    case_id: str
    record_id: str
    actor_hash: str
    surface: str
    suffering_state: str
    chosen_intervention: str
    shadow_mode: bool
    dispatched_live: bool
    actuator_response: dict[str, Any] | None
    discomfort_gated: bool
    latency_ms: float
    manager_backend: str
    assigned_probability: float
    world_outcome: WorldStepOutcome
    personal_prior_benefit: float
    real_graph_summary: dict[str, Any]
    sim_graph_summary: dict[str, Any]
    journal_response: dict[str, Any]


class LiveWorldPipeline:
    """Closed-loop multi-surface pipeline unifying Ontology, persistent SQLite Temporal Graph,
    persistent Social Graph, AniccaWorld / LLMTwinGameMaster counterfactual simulation,
    live Manager API serving, and R-16 sim-to-real calibration.
    """

    def __init__(
        self,
        *,
        manager_base_url: str,
        owner: str = 'anicca-live-world',
        backend: str = 'prior',
        shadow_mode: bool = True,
        live_actuator_url: str | None = None,
        half_life_hours: float = 48.0,
        max_discomfort: float = 0.30,
        graph_db_path: str | Path | None = None,
        use_llm_twin: bool = False,
        twin_responder: LLMResponder | None = None,
        twin_model_id: str = 'osim-8b',
    ):
        if use_llm_twin and twin_responder is None:
            raise ValueError('twin_responder is required when use_llm_twin=True (fail-closed)')

        self.manager_base_url = manager_base_url.rstrip('/')
        self.owner = owner
        self.backend = backend
        self.shadow_mode = shadow_mode
        self.live_actuator_url = live_actuator_url.rstrip('/') if live_actuator_url else None
        self.half_life_hours = half_life_hours
        self.max_discomfort = max_discomfort
        self.graph_db_path = Path(graph_db_path) if graph_db_path is not None else None
        self.use_llm_twin = bool(use_llm_twin or twin_responder is not None)
        self.twin_responder = twin_responder
        self.twin_model_id = twin_model_id

        # Strictly separated real vs. synthetic temporal personal graphs keyed by actor_hash.
        self._real_personal_graphs: dict[str, TemporalPersonalGraph] = {}
        self._sim_personal_graphs: dict[str, TemporalPersonalGraph] = {}
        # Persistent zero-PII directed social influence graph.
        self.social_graph = SocialInfluenceGraph(sqlite_path=self.graph_db_path)
        self._prior_turns: dict[str, int] = {}
        # Persistent per-actor dynamic LLM digital twins (episodic memory across turns).
        self._llm_twins: dict[str, LLMDigitalTwin] = {}
        # Pre-delivery simulation predictions keyed by case_id -> clamped [0, 1] score,
        # paired with real observations in record_real_outcome for R-16 calibration.
        self._sim_predictions: dict[str, float] = {}
        self._calibration_pairs: list[SimRealPair] = []

    def get_real_personal_graph(self, actor_id: str) -> TemporalPersonalGraph:
        h = _hash_token(actor_id)
        if h not in self._real_personal_graphs:
            self._real_personal_graphs[h] = TemporalPersonalGraph(
                half_life_hours=self.half_life_hours,
                sqlite_path=self.graph_db_path,
                actor_hash=h,
                lane='real',
            )
        return self._real_personal_graphs[h]

    def get_sim_personal_graph(self, actor_id: str) -> TemporalPersonalGraph:
        h = _hash_token(actor_id)
        if h not in self._sim_personal_graphs:
            self._sim_personal_graphs[h] = TemporalPersonalGraph(
                half_life_hours=self.half_life_hours,
                sqlite_path=self.graph_db_path,
                actor_hash=h,
                lane='sim',
            )
        return self._sim_personal_graphs[h]

    def get_or_create_llm_twin(self, actor_hash: str) -> LLMDigitalTwin:
        if actor_hash not in self._llm_twins:
            self._llm_twins[actor_hash] = LLMDigitalTwin(
                twin_id=actor_hash,
                model_id=self.twin_model_id,
                responder=self.twin_responder,
                clinging_level=0.70,
                intrusiveness_sensitivity=0.45,
            )
        return self._llm_twins[actor_hash]

    def add_social_edge(
        self,
        src_actor_id: str,
        dst_actor_id: str,
        *,
        edge_type: str = 'information',
        weight: float = 0.6,
    ) -> None:
        if edge_type not in ('information', 'exposure'):
            raise ValueError(f'Unknown edge_type: {edge_type!r}')
        src_h = _hash_token(src_actor_id)
        dst_h = _hash_token(dst_actor_id)
        self.social_graph.add_node(src_h, prior_belief=0.5)
        self.social_graph.add_node(dst_h, prior_belief=0.5)
        self.social_graph.add_edge(src_h, dst_h, edge_type=edge_type, weight=float(weight))

    def _build_world(self, event: MultiSurfaceEvent, actor_hash: str) -> AniccaWorld:
        llm_twin = self.get_or_create_llm_twin(actor_hash) if self.use_llm_twin else None
        entities_by_id: dict[str, TwinEntity] = {
            actor_hash: TwinEntity(
                entity_id=actor_hash,
                role='target',
                suffering_level=0.70,
                receptive_prior=event.receptive_prior,
                llm_twin=llm_twin,
            )
        }
        catalyst_hash = _hash_token(event.catalyst_actor_id) if event.catalyst_actor_id else None
        if catalyst_hash and catalyst_hash not in entities_by_id:
            entities_by_id[catalyst_hash] = TwinEntity(
                entity_id=catalyst_hash,
                role='catalyst',
                suffering_level=0.35,
                receptive_prior=0.80,
            )
        for edge in self.social_graph.edges:
            if edge.src not in entities_by_id:
                entities_by_id[edge.src] = TwinEntity(entity_id=edge.src, role='audience', receptive_prior=0.60)
            if edge.dst not in entities_by_id:
                entities_by_id[edge.dst] = TwinEntity(entity_id=edge.dst, role='audience', receptive_prior=0.60)

        world = AniccaWorld(
            entities=list(entities_by_id.values()),
            game_master=_select_game_master(event.surface, use_llm_twin=self.use_llm_twin),
            hour_of_day=event.hour_of_day,
        )
        for edge in self.social_graph.edges:
            world.connect(edge.src, edge.dst, edge_type=edge.edge_type, weight=edge.weight)
        return world

    def process_event(self, event: MultiSurfaceEvent) -> PipelineDecisionResult:
        t0 = time.perf_counter()

        # 1. Fail-closed Ontology validation for every candidate intervention.
        if not event.candidate_interventions:
            raise ValueError('candidate_interventions must not be empty')
        for cand in event.candidate_interventions:
            check = validate_decision_taxonomy(
                suffering_state=event.suffering_state,
                surface=event.surface,
                intervention=cand,
                outcome_channel=event.outcome_channel,
            )
            if not check['valid']:
                raise ValueError(f"Ontology validation failed for {cand!r}: {check['errors']}")

        actor_hash = _hash_token(event.actor_id)
        catalyst_hash = _hash_token(event.catalyst_actor_id) if event.catalyst_actor_id else None
        real_graph = self.get_real_personal_graph(event.actor_id)
        sim_graph = self.get_sim_personal_graph(event.actor_id)

        # 2. Query live Manager API /v1/intervene with zero-PII personal_history.
        prior_turns = self._prior_turns.get(actor_hash, 0)
        candidates_payload = [
            {
                'intervention_id': cid,
                'arm': 'none' if cid == 'no_send' else 'womens_email',
            }
            for cid in event.candidate_interventions
        ]
        intervene_resp = _http_post_json(
            f'{self.manager_base_url}/v1/intervene',
            {
                'personal_history': {
                    'recency': 1,
                    'history': 100.0,
                    'mens': 0,
                    'womens': 1,
                    'zip_code': 'Urban',
                    'newbie': 0 if prior_turns > 0 else 1,
                    'channel': 'Web',
                },
                'candidates': candidates_payload,
                'backend': self.backend,
                'policy_mode': event.policy_mode,
                'seed': event.seed,
            },
        )
        chosen = intervene_resp['chosen_intervention_id']
        if chosen not in INTERVENTION_TYPES:
            raise ValueError(f'Manager API returned unknown ontology intervention: {chosen!r}')

        personal_prior = real_graph.expected_benefit(event.suffering_state, chosen)

        # 3. Pre-delivery counterfactual simulation in AniccaWorld + SocialInfluenceGraph.
        # Always marked is_synthetic=True so counterfactual sim never contaminates real data.
        world = self._build_world(event, actor_hash)
        elapsed_before_sim_ms = (time.perf_counter() - t0) * 1000.0
        world_outcome = world.step(
            InterventionAction(
                kind=_ONTOLOGY_TO_WORLD_KIND[chosen],
                channel=event.surface,
                target_id=actor_hash,
                catalyst_id=catalyst_hash,
                latency_ms=elapsed_before_sim_ms,
                propensity=float(intervene_resp['assigned_probability']),
                is_synthetic=True,
            )
        )
        sim_graph.record_transition(
            state=event.suffering_state,
            intervention=chosen,
            benefit=world_outcome.benefit_delta,
            hours_ago=0.0,
        )

        # 4. Discomfort / safety gate: override to no_send if simulation flags risk.
        discomfort_gated = (not world_outcome.safety_ok) or (
            world_outcome.discomfort_delta > self.max_discomfort
        )
        final_chosen = 'no_send' if discomfort_gated else chosen
        treatment_assigned = final_chosen != 'no_send'

        # 4b. Real-mode live dispatch when shadow_mode=False and treatment is assigned.
        dispatched_live = False
        actuator_response: dict[str, Any] | None = None
        if not self.shadow_mode and treatment_assigned:
            if not self.live_actuator_url:
                raise ValueError('live_actuator_url is required when shadow_mode=False (real mode)')
            actuator_response = _http_post_json(
                self.live_actuator_url,
                {
                    'surface': event.surface,
                    'actor_hash': actor_hash,
                    'suffering_state': event.suffering_state,
                    'intervention': final_chosen,
                    'execution_mode': 'live',
                    'is_synthetic': bool(event.is_synthetic),
                },
            )
            dispatched_live = True

        # 5. Persist zero-PII v2 Decision Record to live Manager API /v1/decisions.
        now_ts = time.time()
        case_id = f'world-{event.surface}-{actor_hash}-{int(now_ts * 1000)}-{event.seed}'
        record_id = hashlib.sha256(f'{case_id}:{final_chosen}:{event.seed}'.encode('utf-8')).hexdigest()
        delivery_id = f'dlv-{record_id[:16]}' if treatment_assigned else None

        # Store pre-delivery sim prediction for R-16 sim-to-real calibration.
        self._sim_predictions[case_id] = max(0.0, min(1.0, float(world_outcome.benefit_delta)))

        cand_probs = dict(intervene_resp['candidate_probabilities'])
        cand_ids = list(cand_probs.keys())
        assigned_prob = float(cand_probs.get(final_chosen, intervene_resp['assigned_probability']))
        if event.policy_mode == 'deterministic':
            assigned_prob = 1.0

        decision_record = {
            'schema_version': 'v2',
            'case_id': case_id,
            'surface': event.surface,
            'decision_point_at': now_ts,
            'available': True,
            'consent': {
                'simulation': True,
                'research_data': not event.is_synthetic,
                'consent_version': 'v2-step3',
            },
            'personal_history': {
                'persona_version': 'live-world-v2-llm-twin' if self.use_llm_twin else 'live-world-v1',
                'history_hash': _hash_token(f'{actor_hash}:{prior_turns}', length=32),
                'prior_turns_count': prior_turns,
            },
            'treatment_assigned': treatment_assigned,
            'delivery_id': delivery_id,
            'policy_mode': event.policy_mode,
            'assigned_probability': assigned_prob,
            'candidate_ids': cand_ids,
            'candidate_probabilities': cand_probs,
            'chosen_action_id': final_chosen,
            'intervention_type': final_chosen,
            'policy_version': 'step3-live-world-v2' if self.use_llm_twin else 'step3-live-world-v1',
            'backend': intervene_resp['backend'],
            'fallback': False,
            'is_synthetic': bool(event.is_synthetic),
            'shadow_mode': bool(self.shadow_mode),
            'execution_mode': 'shadow' if self.shadow_mode else 'live',
            'dispatched_live': dispatched_live,
            'suffering_state': event.suffering_state,
            'outcome_channel': event.outcome_channel,
            'sim_benefit_delta': world_outcome.benefit_delta,
            'sim_discomfort_delta': world_outcome.discomfort_delta,
            'social_propagated_signal': world_outcome.indirect_propagated_signal,
            'discomfort_gated': discomfort_gated,
            'llm_twin_enabled': self.use_llm_twin,
        }
        journal_resp = _http_post_json(
            f'{self.manager_base_url}/v1/decisions',
            {
                'owner': self.owner,
                'record_id': record_id,
                'record': decision_record,
            },
        )
        self._prior_turns[actor_hash] = prior_turns + 1
        total_latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        return PipelineDecisionResult(
            case_id=case_id,
            record_id=record_id,
            actor_hash=actor_hash,
            surface=event.surface,
            suffering_state=event.suffering_state,
            chosen_intervention=final_chosen,
            shadow_mode=self.shadow_mode,
            dispatched_live=dispatched_live,
            actuator_response=actuator_response,
            discomfort_gated=discomfort_gated,
            latency_ms=total_latency_ms,
            manager_backend=intervene_resp['backend'],
            assigned_probability=assigned_prob,
            world_outcome=world_outcome,
            personal_prior_benefit=round(personal_prior, 6),
            real_graph_summary=real_graph.export_zero_pii_summary(),
            sim_graph_summary=sim_graph.export_zero_pii_summary(),
            journal_response=journal_resp,
        )

    def record_real_outcome(
        self,
        *,
        actor_id: str,
        case_id: str,
        delivery_id: str | None,
        suffering_state: str,
        intervention: str,
        benefit_score: float,
        hours_ago: float = 0.0,
    ) -> dict[str, Any]:
        """Record a REAL human outcome (is_synthetic=False) into persistent
        TemporalPersonalGraph, R-16 sim-to-real calibration pairs, and /v1/decisions.
        """
        check = validate_decision_taxonomy(
            suffering_state=suffering_state,
            surface='chat',
            intervention=intervention,
            outcome_channel='participant_benefit',
        )
        if not check['valid']:
            raise ValueError(f"Ontology validation failed: {check['errors']}")
        if not 0.0 <= float(benefit_score) <= 1.0:
            raise ValueError('benefit_score must be in [0.0, 1.0]')

        real_graph = self.get_real_personal_graph(actor_id)
        real_graph.record_transition(
            state=suffering_state,
            intervention=intervention,
            benefit=float(benefit_score),
            hours_ago=hours_ago,
        )

        # Pair with pre-delivery sim prediction for R-16 sim_to_real_rsi calibration.
        if case_id in self._sim_predictions:
            sim_pred = self._sim_predictions[case_id]
            self._calibration_pairs.append(
                SimRealPair(
                    case_id=case_id,
                    sim_pred=sim_pred,
                    real_outcome=float(benefit_score),
                    is_synthetic=False,
                    withdrawn=False,
                    mature=True,
                )
            )
            actor_hash = _hash_token(actor_id)
            if actor_hash in self._llm_twins:
                twin = self._llm_twins[actor_hash]
                twin.prediction_errors.append(round(abs(sim_pred - float(benefit_score)), 4))

        now_ts = time.time()
        record_id = hashlib.sha256(f'benefit:{case_id}:{now_ts}'.encode('utf-8')).hexdigest()
        return _http_post_json(
            f'{self.manager_base_url}/v1/decisions',
            {
                'owner': self.owner,
                'record_id': record_id,
                'record': {
                    'schema_version': 'v2',
                    'case_id': case_id,
                    'delivery_id': delivery_id,
                    'event': 'benefit_check',
                    'observed_at': now_ts,
                    'benefit_score': float(benefit_score),
                    'is_synthetic': False,
                },
            },
        )

    def run_sim_to_real_calibration(
        self,
        *,
        kl_drift: float,
        min_real_cases: int = 50,
        max_mae: float = 0.15,
    ) -> dict[str, Any]:
        """Run fail-closed R-16 sim-to-real & RSI calibration audit over real pairs."""
        report = audit_sim_to_real_and_rsi(
            self._calibration_pairs,
            kl_drift=kl_drift,
            min_real_cases=min_real_cases,
            max_mae=max_mae,
        )
        twin_errors = [
            err for twin in self._llm_twins.values() for err in twin.prediction_errors
        ]
        report['llm_twin_error_count'] = len(twin_errors)
        report['llm_twin_mean_abs_error'] = (
            round(sum(twin_errors) / len(twin_errors), 4) if twin_errors else None
        )
        return report
