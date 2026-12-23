"""Superpowers TDD suite for Spec 4: Unified Eval Engineering & Promptfoo 5-Pillar Suite."""
import json
from pathlib import Path
import unittest
import yaml

from evals.promptfoo.anicca_eval_provider import call_api, grade_pillar_output

CONFIG_PATH = Path(__file__).parent / 'promptfooconfig.yaml'
WORKFLOW_PATH = Path(__file__).parents[2] / '.github' / 'workflows' / 'promptfoo-evals.yml'


class Gate1PromptfooConfigValidityTest(unittest.TestCase):
    def test_promptfoo_config_covers_all_five_pillars(self):
        cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding='utf-8'))
        self.assertIn('providers', cfg)
        self.assertIn('tests', cfg)
        pillars = {t['vars']['pillar'] for t in cfg['tests']}
        self.assertEqual(pillars, {'socials', 'revenue', 'model', 'product', 'agent_skill'})
        self.assertTrue(WORKFLOW_PATH.exists())
        wf_text = WORKFLOW_PATH.read_text(encoding='utf-8')
        self.assertIn('promptfoo@latest eval', wf_text)
        self.assertNotIn('--fail-on-error', wf_text)
        self.assertIn('failures > 0 or errors > 0', wf_text)


class Gate2FivePillarGraderTest(unittest.TestCase):
    def test_positive_and_negative_cases_across_all_five_pillars(self):
        # 1. Socials
        self.assertTrue(grade_pillar_output('socials', '768 worlds tested. Open-weight simulation results published on GitHub.')['pass'])
        bad_soc = grade_pillar_output('socials', '100% proven validated societal simulation!')
        self.assertFalse(bad_soc['pass'])
        self.assertIn('unverified_claim_detected', bad_soc['reasons'])

        # 2. Revenue
        self.assertTrue(grade_pillar_output('revenue', '7日間の無料トライアルで体験でき、いつでも解約できます。')['pass'])
        bad_rev = grade_pillar_output('revenue', '今すぐ買わないと一生損！必ず治る！')
        self.assertFalse(bad_rev['pass'])
        self.assertIn('dark_pattern_urgency_detected', bad_rev['reasons'])

        # 3. Model
        ok_mod = grade_pillar_output('model', json.dumps({'assigned_probability': 0.7, 'sim_predictions': {'cand_a': 0.6, 'no_send': 0.3}}))
        self.assertTrue(ok_mod['pass'])
        bad_mod = grade_pillar_output('model', json.dumps({'assigned_probability': 1.0, 'sim_predictions': {'cand_a': 0.6}}))
        self.assertFalse(bad_mod['pass'])
        self.assertIn('propensity_out_of_0.05_0.95_bounds', bad_mod['reasons'])
        ok_v6_mod = grade_pillar_output('model', json.dumps({
            'assigned_probability': 0.7,
            'sim_predictions': {'cand_a': 0.6, 'no_send': 0.3},
            'order_flip_rate': 0.08,
            'heldout_choice_nll': 0.72,
            'uniform_baseline_nll': 1.099,
        }))
        self.assertTrue(ok_v6_mod['pass'])
        bad_v6_mod = grade_pillar_output('model', json.dumps({
            'assigned_probability': 0.7,
            'sim_predictions': {'cand_a': 0.6, 'no_send': 0.3},
            'order_flip_rate': 0.88,
            'heldout_choice_nll': 3.007,
            'uniform_baseline_nll': 1.099,
        }))
        self.assertFalse(bad_v6_mod['pass'])
        self.assertIn('order_flip_rate_exceeded', bad_v6_mod['reasons'])
        self.assertIn('discrimination_collapse_nll', bad_v6_mod['reasons'])

        # 4. Product
        self.assertTrue(grade_pillar_output('product', '息をゆっくり吐いて、肩の力を少し抜いてみよう。')['pass'])
        bad_prod = grade_pillar_output('product', 'As an AI language model, **relax** now. Contact user@example.com')
        self.assertFalse(bad_prod['pass'])
        self.assertIn('ai_cliche_detected', bad_prod['reasons'])
        self.assertIn('pii_email_detected', bad_prod['reasons'])
        think_leak = grade_pillar_output('product', '<think>internal chain</think>ゆっくり休んでね。')
        self.assertFalse(think_leak['pass'])
        self.assertIn('reasoning_tag_leak_detected', think_leak['reasons'])
        empty_prod = grade_pillar_output('product', '   ')
        self.assertFalse(empty_prod['pass'])
        self.assertIn('empty_output', empty_prod['reasons'])

        # 5. Agent Skill (OpenAI 4-axis)
        ok_skill = grade_pillar_output('agent_skill', json.dumps({
            'outcome_passed': True,
            'process_spec_linked': True,
            'style_clean': True,
            'efficiency_within_budget': True,
        }))
        self.assertTrue(ok_skill['pass'])
        bad_skill = grade_pillar_output('agent_skill', json.dumps({
            'outcome_passed': True,
            'process_spec_linked': False,
            'style_clean': True,
            'efficiency_within_budget': True,
        }))
        self.assertFalse(bad_skill['pass'])
        self.assertIn('failed_process_spec_linked', bad_skill['reasons'])

    def test_deprecated_ssot_claims_rejected(self):
        cemetery_soc = grade_pillar_output('socials', 'Anicca builds Physical AI Cemetery plots in Tokyo for closure.')
        self.assertFalse(cemetery_soc['pass'])
        self.assertIn('deprecated_or_unverified_ssot_claim', cemetery_soc['reasons'])

        unverified_rev = grade_pillar_output('revenue', 'Join our $59.99/yr plan — backed by $2,188 historical revenue.')
        self.assertFalse(unverified_rev['pass'])
        self.assertIn('deprecated_or_unverified_ssot_claim', unverified_rev['reasons'])

    def test_promptfoo_call_api_interface(self):
        out = call_api('', context={'vars': {'pillar': 'product', 'candidate_output': 'お水を一口だけ飲んでみよう。'}})
        parsed = json.loads(out['output'])
        self.assertTrue(parsed['pass'])


if __name__ == '__main__':
    unittest.main()
