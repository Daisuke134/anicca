"""Superpowers TDD suite for R-4: Loop Observability & 4-Axis Skill Eval."""
from pathlib import Path
import tempfile
import unittest

from runtime.loop.observability import (
    LoopCycleMetric,
    append_cycle_metric,
    evaluate_skill_4axes,
    summarize_loop_health,
)


class LoopObservabilityTest(unittest.TestCase):
    def test_tracks_five_observability_metrics_and_halts_on_anomaly(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / 'loop-observability.jsonl'
            append_cycle_metric(
                log_path,
                LoopCycleMetric(
                    cycle_id='c1',
                    ratchet_kept=True,
                    ci_passed=True,
                    tokens_used=12000,
                    duration_sec=45.0,
                    verifier_tpr=0.92,
                    verifier_tnr=0.90,
                    dr_ci95_lower=0.02,
                ),
            )
            append_cycle_metric(
                log_path,
                LoopCycleMetric(
                    cycle_id='c2',
                    ratchet_kept=False,
                    ci_passed=False,
                    tokens_used=18000,
                    duration_sec=60.0,
                    verifier_tpr=0.55,
                    verifier_tnr=0.60,
                    dr_ci95_lower=-0.05,
                ),
            )
            summary = summarize_loop_health(log_path)
            self.assertEqual(summary['total_cycles'], 2)
            self.assertAlmostEqual(summary['ratchet_keep_rate'], 0.5)
            self.assertAlmostEqual(summary['ci_pass_rate'], 0.5)
            self.assertAlmostEqual(summary['avg_tokens_per_cycle'], 15000.0)
            self.assertTrue(summary['halt_recommended'])
            self.assertIn('low_verifier_accuracy', summary['halt_reasons'])
            self.assertIn('low_ci_pass_rate', summary['halt_reasons'])

    def test_evaluates_openai_four_axis_skill_rubric(self):
        score = evaluate_skill_4axes(
            outcome_pass=True,
            process_pass=True,
            style_pass=True,
            efficiency_pass=False,
        )
        self.assertAlmostEqual(score['overall_score'], 0.75)
        self.assertFalse(score['all_pass'])
        self.assertEqual(score['failed_axes'], ['efficiency'])


if __name__ == '__main__':
    unittest.main()
