import json
from io import StringIO
from unittest.mock import patch
import unittest
from pathlib import Path

from models.manager.simulation.empirical_calibrator import (
    CalibratedSocietyEngine,
    CalibrationObservation,
    EmpiricalSurfaceCalibrator,
    canonicalize_surface,
    evaluate_walk_forward,
    load_clientwork_forecast_ledger,
    load_sns_calibration_ledger,
    run_grounded_society_simulation,
)


class TestEmpiricalSurfaceCalibrator(unittest.TestCase):
    def test_canonicalize_surface_merges_fragmented_platform_labels(self):
        self.assertEqual(canonicalize_surface('99Freelas'), '99freelas')
        self.assertEqual(canonicalize_surface('99freelas'), '99freelas')
        self.assertEqual(canonicalize_surface('NEAR'), 'near_agent_market')
        self.assertEqual(canonicalize_surface('NEAR AI Agent Market'), 'near_agent_market')
        self.assertEqual(canonicalize_surface('NEAR Agent Market'), 'near_agent_market')
        self.assertEqual(canonicalize_surface('Coconala'), 'coconala')
        self.assertEqual(canonicalize_surface('Lancers'), 'lancers')
        self.assertEqual(canonicalize_surface('SoyFreelancer'), 'soyfreelancer')
        self.assertEqual(canonicalize_surface('Bluesky Messaging'), 'bluesky_messaging')

    def test_walk_forward_fixes_surface_base_rate_inversion_without_future_leakage(self):
        # Interleaved stream reproducing the real observed SNS failure mode:
        # bluesky_messaging predicted low (0.07) but actually 25%,
        # x_messaging predicted high (0.16) but actually 0%.
        obs = []
        for i in range(48):
            if i % 4 == 0:
                obs.append(
                    CalibrationObservation(
                        source='sns',
                        surface='x_messaging',
                        p_raw=0.16,
                        y=0.0,
                        timestamp=f'2026-12-20T00:{i:02d}:00Z',
                    )
                )
            else:
                obs.append(
                    CalibrationObservation(
                        source='sns',
                        surface='bluesky_messaging',
                        p_raw=0.07 + (i % 3) * 0.004,
                        y=1.0 if (i % 3 == 1) else 0.0,
                        timestamp=f'2026-12-20T00:{i:02d}:00Z',
                    )
                )

        res = evaluate_walk_forward(obs)
        self.assertEqual(res['n'], 48)
        self.assertLess(res['calibrated_brier'], res['raw_brier'])
        self.assertLess(res['calibrated_ece'], res['raw_ece'])
        self.assertGreater(res['calibrated_roc_auc'], res['raw_roc_auc'])

    def test_batch_labels_and_delayed_outcomes_are_unavailable(self):
        t = '2026-12-20T01:00:00Z'
        a = CalibrationObservation('x', .2, 1, t)
        b = CalibrationObservation('x', .2, 0, '2026-12-20T10:00:00+09:00')
        result = evaluate_walk_forward([a, b])
        self.assertEqual(result['calibrated_mean_p'], .2)
        self.assertEqual(result, evaluate_walk_forward([b, a]))
        self.assertIsNone(result['climatology_brier'])
        self.assertIsNone(evaluate_walk_forward([])['raw_brier'])

    def test_only_resolved_prior_rows_on_the_same_surface_count(self):
        def obs(hour, read, outcome, surface='x'):
            return CalibrationObservation(surface, .2, outcome,
                timestamp=f'2026-12-20T{read:02}:00:00Z',
                decision_at=f'2026-12-20T{hour:02}:00:00Z')
        result = evaluate_walk_forward([obs(3, 6, 0), obs(0, 2, 1), obs(1, 5, 0), obs(4, 5, 1, 'other')])
        self.assertEqual(result['comparison']['n'], 1)
        self.assertEqual(result['comparison']['prior_mae'], 1)
        self.assertEqual(result['comparison']['raw_mae'], .2)
        self.assertGreater(result['comparison']['kl_nats'], 0)
        self.assertFalse(result['use_calibration'])

    def test_replay_blocks_regression_or_excess_drift_even_with_enough_rows(self):
        from datetime import datetime, timedelta, timezone
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        def play(base, endpoint=False):
            rows = [CalibrationObservation('x', min(base + .25 * (i % 20 == 0), 1),
                                           int(i % 20 == 0), (start + timedelta(minutes=i)).isoformat())
                    for i in range(100)]
            if endpoint:
                from dataclasses import replace
                rows[-1] = replace(rows[-1], p_raw=0)
            return evaluate_walk_forward(rows)
        self.assertFalse(play(.03)['use_calibration'])
        self.assertTrue(play(.12)['use_calibration'])
        self.assertFalse(play(.9)['use_calibration'])
        infinite = play(.12, endpoint=True)
        self.assertFalse(infinite['use_calibration'])
        self.assertIsNone(infinite['comparison']['kl_nats'])
        self.assertTrue(infinite['comparison']['kl_infinite'])

    def inputs(self):
        files = {'calibration-log.jsonl': [], 'social-interventions.jsonl': []}
        for i in range(20):
            event = dict(surface='bluesky_messaging', intervention_id=f'i{i}', object_id=f'o{i}',
                         horizon='1h', event='reply_or_like', predicted_outcome='author_like_or_reply',
                         ts_utc=f'2026-12-20T01:{i:02}:00Z', read_at_utc=f'2026-12-20T01:{i:02}:00Z',
                         metrics=dict(likes=int(i % 4 == 0), reply_back=False), p_event=.07, y=int(i % 4 == 0))
            action = dict(source_surface=event['surface'], object_id=event['object_id'],
                          stimulus=dict(consent_scope='public_timeline_reply'),
                          intervention=dict(intervention_id=event['intervention_id'],
                                            timestamp_utc=f'2026-12-20T00:{i:02}:00Z'),
                          predicted_response=dict(locked_before_execution=True,
                                                  predicted_outcome=event['predicted_outcome'],
                                                  probabilities=dict(reply_or_like=.07)))
            files['calibration-log.jsonl'].append(event)
            files['social-interventions.jsonl'].append(action)
        return files

    def test_x_window_starts_at_publication_but_history_stops_at_decision(self):
        files = self.inputs()
        rows, actions = files.values()
        for i in range(3):
            rows[i]['surface'] = actions[i]['source_surface'] = 'x_messaging'
            rows[i]['horizon'] = '24h'
            rows[i]['ts_utc'] = rows[i]['read_at_utc'] = '2026-12-21T00:05:00Z'
        actions[0]['real_outcome'] = dict(published_at_utc='2026-12-20T00:05:00Z')
        actions[1]['real_outcome'] = dict(published_at_utc='2026-12-20T00:06:00Z')
        with patch.object(Path, 'open', lambda p, *a, **k: StringIO(
                '\n'.join(map(json.dumps, files[p.name])))):
            result = load_sns_calibration_ledger('team/twin/calibration-log.jsonl', horizon='24h')
        self.assertEqual([(r.record_id, r.decision_at) for r in result],
                         [('i0', '2026-12-20T00:00:00+00:00')])

    def test_mismatched_or_duplicate_reads_are_not_calibration(self):
        files = self.inputs()
        rows, actions = files.values()
        actions[0]['predicted_response']['locked_before_execution'] = False
        actions[1]['intervention']['timestamp_utc'] = rows[1]['ts_utc']
        actions[2]['predicted_response']['probabilities']['reply_or_like'] = .9
        actions[3]['withdrawn'] = True
        actions.append(actions[4])
        rows.append(rows[5])
        rows[6]['object_id'] = 'wrong'
        rows[7]['y'] = .5
        rows[8]['horizon'] = '24h'
        rows[9]['metrics']['reply_back'] = True
        rows[10]['is_synthetic'] = True
        actions[12]['stimulus']['withdrawn'] = True
        actions[13]['object_id'] = rows[13]['object_id'] = rows[14]['object_id']
        rows[11]['read_at_utc'] = '2026-12-20T05:00:00Z'
        with patch.object(Path, 'open', lambda p, *a, **k: StringIO(
                '\n'.join(map(json.dumps, files[p.name])))):
            result = load_sns_calibration_ledger('team/twin/calibration-log.jsonl')
        self.assertEqual(len(result), 5)

    def test_early_positive_is_retained_but_waits_for_the_full_window(self):
        data = """forecast_id,created_at_jst,platform,p_reply_48h,actual_replied_48h,resolved_at_jst
positive,2026-12-20 09:00,NEAR,0.2,Y,2026-12-21 02:15
negative,2026-12-20 09:00,NEAR,0.2,N,2026-12-21 02:15
invalid,2026-12-20 09:00,NEAR,0.2,Y,2026-12-20 09:00
"""
        with patch.object(Path, 'open', return_value=StringIO(data)):
            rows = load_clientwork_forecast_ledger('client.csv')
        self.assertEqual([(r.record_id, r.y, r.timestamp) for r in rows],
                         [('positive', 1, '2026-12-22T00:00:00+00:00')])

    def test_loaders_and_grounded_society_simulation_end_to_end(self):
        files = {name: '\n'.join(map(json.dumps, values)) for name, values in self.inputs().items()}
        cw_lines = ['forecast_id,created_at_jst,platform,p_reply_48h,actual_replied_48h,resolved_at_jst']
        for i in range(12):
            plat = 'NEAR' if i % 2 == 0 else 'NEAR AI Agent Market'
            cw_lines.append(f'f{i},2026-12-20 00:{i:02d}:00,{plat},0.20,N,2026-12-22 00:{i:02d}:00')
        cw_lines.append('bad,2026-12-20 00:00:00,bluesky_messaging,0.1,N,2026-12-22 00:00:00')
        files['client.csv'] = '\n'.join(cw_lines)
        sns_path = Path('team/twin/calibration-log.jsonl')
        cw_path = Path('client.csv')
        with patch.object(Path, 'open', lambda p, *a, **k: StringIO(files[p.name])):
            self.assertEqual(len(load_sns_calibration_ledger(sns_path)), 20)
            cw_obs = load_clientwork_forecast_ledger(cw_path)
            self.assertEqual(len(cw_obs), 13)
            self.assertTrue(all(o.surface == 'near_agent_market' for o in cw_obs[:-1]))
            report = run_grounded_society_simulation(
                sns_ledger_path=sns_path, clientwork_ledger_path=cw_path,
                target_surface='bluesky_messaging', n_seeds=8, n_events=60)
        self.assertEqual(report['walk_forward']['sns']['n'], 20)
        self.assertEqual(report['target_replay']['n'], 20)
        self.assertIsNone(report['walk_forward']['clientwork']['climatology_brier'])
        self.assertFalse(report['calibrated_society_simulation']['calibration_applied'])
        self.assertNotIn('combined', report['walk_forward'])
        sim = report['calibrated_society_simulation']
        self.assertEqual(sim['total_simulated_events'], 8 * 4 * 60)
        self.assertIn('info_download_rate', sim['factorial_effects'])
        self.assertIn('exposure_gini', sim['factorial_effects'])
        self.assertIn('download_rate_delta_mean', sim['counterfactual_do_calm_clarity'])

    def test_calibrated_society_engine_preserves_within_surface_ordering(self):
        cal = EmpiricalSurfaceCalibrator()
        for i in range(12):
            cal.update('bluesky_messaging', 0.08, 1.0 if i < 3 else 0.0)
        engine = CalibratedSocietyEngine(calibrator=cal, surface='bluesky_messaging')
        p_low = engine.predict(('social_sensitive', 'normal', 'none'), 0.1)
        p_high = engine.predict(('social_sensitive', 'normal', 'none'), 0.9)
        self.assertGreater(p_high, p_low)
        self.assertTrue(0.0 < p_low < p_high < 1.0)


if __name__ == '__main__':
    unittest.main()
