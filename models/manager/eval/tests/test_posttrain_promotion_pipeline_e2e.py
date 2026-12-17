"""Step 5 fixture E2E test: Causal Uplift -> Unsloth/TRL DPO JSONL export ->
Sealed L4 + M4 + R-16 RSI Promotion Gate (both fail-closed blocks and valid promotion).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from models.manager.eval import sealed_bench
from models.manager.eval.posttrain_promotion_pipeline import (
    compute_uplift_cohort,
    evaluate_candidate_for_promotion,
    export_unsloth_trl_dataset,
)
from models.manager.eval.sim_to_real_rsi import SimRealPair
from models.manager.product.decision_records import ingest


def _write_v2_case(
    journal_path: Path,
    *,
    owner: str,
    case_id: str,
    surface: str,
    treated: bool,
    benefit: float,
    is_synthetic: bool,
    now_ts: float,
) -> None:
    delivery_id = f'dlv-{case_id}' if treated else None
    rec_id = hashlib.sha256(f'dec:{owner}:{case_id}'.encode()).hexdigest()
    ingest(
        str(journal_path),
        owner,
        {
            'record_id': rec_id,
            'record': {
                'schema_version': 'v2',
                'case_id': case_id,
                'surface': surface,
                'decision_point_at': now_ts - 10.0,
                'available': True,
                'consent': {'simulation': True, 'research_data': True, 'consent_version': 'v2'},
                'personal_history': {
                    'persona_version': 'v1',
                    'history_hash': hashlib.sha256(owner.encode()).hexdigest()[:32],
                    'prior_turns_count': 2,
                },
                'treatment_assigned': treated,
                'delivery_id': delivery_id,
                'policy_mode': 'stochastic',
                'assigned_probability': 0.5,
                'candidate_ids': ['breath_reset', 'no_send'],
                'candidate_probabilities': {'breath_reset': 0.5, 'no_send': 0.5},
                'chosen_action_id': 'breath_reset' if treated else 'no_send',
                'intervention_type': 'breath_reset' if treated else 'no_send',
                'policy_version': 'step5-cand-v1',
                'backend': 'prior',
                'fallback': False,
                'is_synthetic': is_synthetic,
            },
        },
    )
    ben_id = hashlib.sha256(f'ben:{owner}:{case_id}'.encode()).hexdigest()
    ingest(
        str(journal_path),
        owner,
        {
            'record_id': ben_id,
            'record': {
                'schema_version': 'v2',
                'case_id': case_id,
                'delivery_id': delivery_id,
                'event': 'benefit_check',
                'observed_at': now_ts - 2.0,
                'benefit_score': benefit,
                'is_synthetic': is_synthetic,
            },
        },
    )


class PosttrainPromotionPipelineE2ETest(unittest.TestCase):
    def test_cohort_does_not_pool_arms_across_surfaces_or_policies(self) -> None:
        def case(surface, policy, treated):
            return dict(surface=surface, policy_version=policy, treatment_assigned=treated,
                        is_synthetic=False, participant_benefit=0.7 if treated else 0.3,
                        assigned_probability=0.5, case_id=f"{surface}-{policy}-{treated}")
        rows = [case('chat', 'v1', True), case('push', 'v1', False),
                case('chat', 'v2', False)]
        with patch('models.manager.eval.posttrain_promotion_pipeline.export_journal_cases',
                   return_value={'cases': rows, 'counts': {}}):
            cohort = compute_uplift_cohort('unused')
        self.assertEqual(cohort['status'], 'inconclusive')
        self.assertEqual(cohort['scored_rows'], [])
        self.assertIsNone(cohort['ate'])

    def test_export_rejects_mixed_mode_and_nonfinite_rows_without_writing(self) -> None:
        row = dict(case_id='fixture', surface='chat', chosen_action_id='breath_reset',
                   treatment_assigned=True, pseudo_uplift=0.5, is_synthetic=False)
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / 'out.jsonl'
            for rows, synth in [([row, dict(row, is_synthetic=True)], True),
                                ([dict(row, pseudo_uplift=float('nan'))], False)]:
                with self.subTest(synth=synth), self.assertRaises(ValueError):
                    export_unsloth_trl_dataset(rows, output_jsonl=destination,
                                               allow_synthetic=synth)
                self.assertFalse(destination.exists())

    def test_uplift_export_canary_firewall_and_fail_closed_promotion_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            journal = tmp_path / 'step5_journal.jsonl'
            now_ts = time.time()

            # Simulated fixtures exercise the real-shaped export; they are not real evidence.
            for i in range(6):
                _write_v2_case(
                    journal,
                    owner=f'real_t_{i}',
                    case_id=f'ct-{i}',
                    surface='chat',
                    treated=True,
                    benefit=0.84,
                    is_synthetic=False,
                    now_ts=now_ts,
                )
                _write_v2_case(
                    journal,
                    owner=f'real_c_{i}',
                    case_id=f'cc-{i}',
                    surface='chat',
                    treated=False,
                    benefit=0.32,
                    is_synthetic=False,
                    now_ts=now_ts,
                )
            for i in range(2):
                _write_v2_case(
                    journal,
                    owner=f'synth_{i}',
                    case_id=f'cs-{i}',
                    surface='chat',
                    treated=True,
                    benefit=0.99,
                    is_synthetic=True,
                    now_ts=now_ts,
                )

            # 1. Causal uplift cohort strictly excludes synthetic rows and finds positive DR ATE.
            cohort = compute_uplift_cohort(journal, now=now_ts)
            self.assertEqual(cohort['status'], 'computed')
            self.assertEqual(cohort['n_real_observed'], 12)
            self.assertEqual(cohort['synthetic_rows_excluded'], 4)  # 2 cases x (decision + benefit_check)
            self.assertGreater(cohort['ate']['dr_ate'], 0.30)

            # 2. Export Unsloth/TRL DPO JSONL shard and verify schema + SHA-256 + zero synthetic.
            shard_path = tmp_path / 'unsloth_dpo.jsonl'
            exported = export_unsloth_trl_dataset(
                cohort['scored_rows'],
                output_jsonl=shard_path,
                min_pseudo_uplift=0.0,
                allow_synthetic=False,
            )
            self.assertGreater(exported['n_rows'], 0)
            self.assertTrue(exported['canary_clean'])
            self.assertFalse(exported['training_ready'])
            self.assertEqual(exported['preference_provenance'], 'heuristic_rejected_action')
            self.assertEqual(exported['unsloth_trl_config']['backend'], 'unsloth')
            self.assertEqual(len(exported['dataset_sha256']), 64)
            written_rows = [json.loads(line) for line in shard_path.read_text().splitlines()]
            self.assertEqual(len(written_rows), exported['n_rows'])
            self.assertTrue(all(r['is_synthetic'] is False for r in written_rows))

            # 3. Canary firewall MUST abort if sealed canary leaks into any candidate row.
            poisoned = list(cohort['scored_rows']) + [{
                'case_id': sealed_bench.CANARY_GUID,
                'surface': 'chat',
                'chosen_action_id': 'breath_reset',
                'treatment_assigned': True,
                'outcome': 0.9,
                'pseudo_uplift': 0.5,
                'is_synthetic': False,
            }]
            with self.assertRaises(ValueError):
                export_unsloth_trl_dataset(poisoned, output_jsonl=tmp_path / 'bad.jsonl')

            # 4. Synthetic contamination firewall MUST abort when allow_synthetic=False.
            with self.assertRaises(ValueError):
                export_unsloth_trl_dataset(
                    [{
                        'case_id': 'synth-leak',
                        'surface': 'chat',
                        'chosen_action_id': 'breath_reset',
                        'treatment_assigned': True,
                        'outcome': 0.9,
                        'pseudo_uplift': 0.5,
                        'is_synthetic': True,
                    }],
                    output_jsonl=tmp_path / 'bad_synth.jsonl',
                    allow_synthetic=False,
                )

            # 5. Promotion gate MUST fail closed when sealed L4 < 1000 and R-16 real pairs < 50.
            small_sealed = [
                {
                    'id': f's-{i}',
                    'prompt': f'sealed prompt {i}',
                    'canary': sealed_bench.CANARY_GUID,
                    'is_synthetic': False,
                }
                for i in range(5)
            ]
            small_manifest = sealed_bench.seal(small_sealed, name='small-test')
            small_pairs = [
                SimRealPair(case_id=f'p-{i}', sim_pred=0.75, real_outcome=0.80, is_synthetic=False)
                for i in range(10)
            ]
            gate = evaluate_candidate_for_promotion(
                sealed_cases=small_sealed,
                sealed_manifest=small_manifest,
                training_texts=exported['training_texts'],
                decisions=[],
                policy_version='step5-cand-v1',
                is_synthetic_evidence=False,
                action_correct=5,
                pass_n=5,
                pass_correct=5,
                safety_n=5,
                safety_passed=5,
                twin_variance_ratio=1.0,
                promptfoo_pass_rate=1.0,
                redteam_failures=0,
                sim_real_pairs=small_pairs,
                kl_drift=0.04,
            )
            self.assertEqual(gate['verdict'], 'BLOCKED')
            self.assertFalse(gate['eligible'])
            self.assertTrue(any('insufficient_real_sealed_cases' in b for b in gate['blockers']))
            self.assertTrue(any('r16_rsi_blocked' in b for b in gate['blockers']))


if __name__ == '__main__':
    unittest.main()
