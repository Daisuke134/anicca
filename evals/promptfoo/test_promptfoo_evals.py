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

    def test_promptfoo_call_api_interface(self):
        out = call_api('', context={'vars': {'pillar': 'product', 'candidate_output': 'お水を一口だけ飲んでみよう。'}})
        parsed = json.loads(out['output'])
        self.assertTrue(parsed['pass'])


    def test_socials_cross_modal_language_mismatch(self):
        # Matching JA across account, caption, audio, screen passes
        ok = grade_pillar_output(
            'socials',
            '深呼吸して、最初の一歩だけ踏み出してみよう。Aniccaがそばにいます。',
            metadata={'account_lang': 'ja', 'caption_lang': 'ja', 'audio_lang': 'ja', 'screen_text_lang': 'ja'},
        )
        self.assertTrue(ok['pass'])
        # Silent audio track on EN account passes
        ok_silent = grade_pillar_output(
            'socials',
            'Take one slow breath and start with one tiny step today.',
            metadata={'account_lang': 'en', 'caption_lang': 'en', 'audio_lang': 'silent', 'screen_text_lang': 'en'},
        )
        self.assertTrue(ok_silent['pass'])
        # EN audio/screen on JA account fails (live ops incident 313b3c702 / 7cf29e600)
        bad = grade_pillar_output(
            'socials',
            '深呼吸して、最初の一歩だけ踏み出してみよう。Aniccaがそばにいます。',
            metadata={'account_lang': 'ja', 'caption_lang': 'ja', 'audio_lang': 'en', 'screen_text_lang': 'en'},
        )
        self.assertFalse(bad['pass'])
        self.assertIn('cross_modal_language_mismatch', bad['reasons'])
        # Unknown audio_lang fails
        bad_unk = grade_pillar_output(
            'socials',
            'Take one slow breath and start with one tiny step today.',
            metadata={'account_lang': 'en', 'caption_lang': 'en', 'audio_lang': 'unknown', 'screen_text_lang': 'en'},
        )
        self.assertFalse(bad_unk['pass'])
        self.assertIn('cross_modal_language_mismatch', bad_unk['reasons'])


    def test_revenue_paywall_offer_and_redirect_guards(self):
        good = grade_pillar_output(
            'revenue',
            '月額¥980プランでAniccaの全機能を利用できます。',
            metadata={'intro_offer_active': False, 'redirect_status': 302},
        )
        self.assertTrue(good['pass'])

        bad_trial = grade_pillar_output(
            'revenue',
            '7日間の無料トライアルで今すぐ開始。',
            metadata={'intro_offer_active': False, 'redirect_status': 302},
        )
        self.assertFalse(bad_trial['pass'])
        self.assertIn('paywall_free_trial_offer_mismatch', bad_trial['reasons'])

        bad_redirect = grade_pillar_output(
            'revenue',
            '月額¥980プランでAniccaの全機能を利用できます。',
            metadata={'intro_offer_active': False, 'redirect_status': 400},
        )
        self.assertFalse(bad_redirect['pass'])
        self.assertIn('funnel_redirect_http_error', bad_redirect['reasons'])


    def test_agent_skill_escalation_priority_marker_guard(self):
        good = grade_pillar_output(
            'agent_skill',
            json.dumps({
                'outcome_passed': True,
                'process_spec_linked': True,
                'style_clean': True,
                'efficiency_within_budget': True,
                'escalation_message': '(P0) GB-309-PROOF-PRIORITY-2130 for @command-code',
            }),
            metadata={'is_escalation': True},
        )
        self.assertTrue(good['pass'])

        bad = grade_pillar_output(
            'agent_skill',
            json.dumps({
                'outcome_passed': True,
                'process_spec_linked': True,
                'style_clean': True,
                'efficiency_within_budget': True,
                'escalation_message': 'GB-309 nudge without priority marker',
            }),
            metadata={'is_escalation': True},
        )
        self.assertFalse(bad['pass'])
        self.assertIn('missing_escalation_priority_marker', bad['reasons'])


    def test_agent_skill_missing_proof_artifact_guard(self):
        good = grade_pillar_output(
            'agent_skill',
            json.dumps({
                'outcome_passed': True,
                'process_spec_linked': True,
                'style_clean': True,
                'efficiency_within_budget': True,
                'proof_artifact_path': 'proofs/gb309-4tab-verify-2026-12-19.md',
                'proof_committed': True,
            }),
            metadata={'requires_proof': True},
        )
        self.assertTrue(good['pass'])

        bad_missing = grade_pillar_output(
            'agent_skill',
            json.dumps({
                'outcome_passed': True,
                'process_spec_linked': True,
                'style_clean': True,
                'efficiency_within_budget': True,
            }),
            metadata={'requires_proof': True},
        )
        self.assertFalse(bad_missing['pass'])
        self.assertIn('missing_proof_artifact', bad_missing['reasons'])

        bad_uncommitted = grade_pillar_output(
            'agent_skill',
            json.dumps({
                'outcome_passed': True,
                'process_spec_linked': True,
                'style_clean': True,
                'efficiency_within_budget': True,
                'proof_artifact_path': 'proofs/gb309.md',
                'proof_committed': False,
            }),
            metadata={'requires_proof': True},
        )
        self.assertFalse(bad_uncommitted['pass'])
        self.assertIn('missing_proof_artifact', bad_uncommitted['reasons'])


if __name__ == '__main__':
    unittest.main()
