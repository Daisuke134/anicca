import hashlib
import unittest

from models.manager.simulation.whole_society_engine import (
    DEFAULT_LLM_PROTOCOLS,
    STAGE2_REGISTRY,
    run_llm_twin_protocol,
    run_stage2_suite,
)


class TestWholeSocietyEngineStage2(unittest.TestCase):
    def test_all_nine_stage2_experiments_replicate_direction_and_human_band(self):
        report = run_stage2_suite(n_seeds=16)
        summary = report['summary']
        self.assertEqual(summary['total_stage2_experiments'], 9)
        self.assertEqual(len(STAGE2_REGISTRY), 9)
        self.assertEqual(summary['direction_replicated'], 9, f"Failures: {report['experiments']}")
        self.assertEqual(summary['human_band_replicated'], 9, f"Band misses: {report['experiments']}")
        self.assertEqual(summary['variance_collapse_warnings'], 0)

    def test_llm_twin_protocol_runner_passes_heterogeneous_and_flags_collapsed_llm(self):
        proto = DEFAULT_LLM_PROTOCOLS[1]  # Prospect Theory Framing

        def heterogeneous_llm(prompt: str, context: dict) -> dict:
            # Deterministic persona-dependent spread matching human variance
            h = int(hashlib.sha256(prompt.encode('utf-8')).hexdigest()[:8], 16) / 0xFFFFFFFF
            jitter = (h - 0.5) * 0.65
            is_gain = 'Gain Frame' in prompt
            base = 0.72 if is_gain else 0.22
            val = max(0.02, min(0.98, base + jitter))
            return {
                'response_text': f'choice_prob={val:.2f}',
                'clinging_after': val,
                'intrusiveness': 0.1,
            }

        def collapsed_llm(prompt: str, context: dict) -> dict:
            # Classic Twin-2K-500 / Centaur failure: right mean, near-zero variance!
            val = 0.72 if 'Gain Frame' in prompt else 0.22
            return {
                'response_text': f'choice_prob={val:.2f}',
                'clinging_after': val,
                'intrusiveness': 0.1,
            }

        res_ok = run_llm_twin_protocol(proto, responder=heterogeneous_llm, model_id='test-hetero-llm', n_twins=30)
        self.assertTrue(res_ok['replicated_direction'])
        self.assertTrue(res_ok['replicated_within_human_band'])
        self.assertFalse(res_ok['variance_collapse_detected'])
        self.assertGreaterEqual(res_ok['variance_ratio'], 0.50)

        res_bad = run_llm_twin_protocol(proto, responder=collapsed_llm, model_id='test-collapsed-llm', n_twins=30)
        self.assertTrue(res_bad['replicated_direction'])
        self.assertTrue(res_bad['variance_collapse_detected'])
        self.assertLess(res_bad['variance_ratio'], 0.50)


if __name__ == '__main__':
    unittest.main()
