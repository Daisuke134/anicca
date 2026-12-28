import tempfile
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

    def test_loaders_and_grounded_society_simulation_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            sns_path = Path(tmp) / 'calibration-log.jsonl'
            cw_path = Path(tmp) / 'clientwork-forecast-ledger.csv'

            sns_lines = []
            for i in range(20):
                y = 1 if i % 4 == 0 else 0
                sns_lines.append(
                    f'{{"ts_utc":"2026-12-20T00:{i:02d}:00Z","surface":"bluesky_messaging",'
                    f'"p_event":0.07,"y":{y}}}'
                )
            sns_path.write_text('\n'.join(sns_lines) + '\n', encoding='utf-8')

            cw_lines = ['forecast_id,timestamp,platform,p_reply_48h,actual_replied_48h,resolved_at']
            for i in range(12):
                plat = 'NEAR' if i % 2 == 0 else 'NEAR AI Agent Market'
                cw_lines.append(f'f{i},2026-12-20 00:{i:02d}:00,{plat},0.20,N,2026-12-22 00:{i:02d}:00')
            cw_path.write_text('\n'.join(cw_lines) + '\n', encoding='utf-8')

            self.assertEqual(len(load_sns_calibration_ledger(sns_path)), 20)
            cw_obs = load_clientwork_forecast_ledger(cw_path)
            self.assertEqual(len(cw_obs), 12)
            self.assertTrue(all(o.surface == 'near_agent_market' for o in cw_obs))

            report = run_grounded_society_simulation(
                sns_ledger_path=sns_path,
                clientwork_ledger_path=cw_path,
                target_surface='bluesky_messaging',
                n_seeds=8,
                n_events=60,
            )
            self.assertIn('sns', report['walk_forward'])
            self.assertIn('clientwork', report['walk_forward'])
            self.assertLess(
                report['walk_forward']['clientwork']['calibrated_brier'],
                report['walk_forward']['clientwork']['raw_brier'],
            )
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
