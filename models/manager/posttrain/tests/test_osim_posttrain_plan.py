"""R-12 pre-GPU tests: data-rights lanes, QLoRA plan, choice pairs, DR-weighted CORO."""
import unittest
from dataclasses import replace

from models.manager.posttrain.osim_posttrain_plan import (
    QLoRAPlan,
    dr_weighted_coro_targets,
    preflight,
    split_choice_text,
)
from models.manager.posttrain.training_sources import SOURCES, assemble_lane, manifest_rows


class DataRightsLaneTest(unittest.TestCase):
    def test_commercial_lane_only_takes_verified_permissive_sources(self):
        r = assemble_lane('commercial')
        self.assertIn('osim-8b-mid', r.usable)
        self.assertIn('psych-101', r.usable)
        for unknown in ('socsci210', 'odyssim-corpus', 'mame-re'):
            self.assertIn(unknown, r.excluded)
        self.assertEqual(r.weights_release, 'MIT-compatible (all inputs commercial_ok)')
        self.assertTrue(r.ready)

    def test_research_lane_marks_weights_research_only_when_unknown_sources_used(self):
        r = assemble_lane('research')
        self.assertIn('socsci210', r.usable)
        self.assertTrue(r.weights_release.startswith('research-only'))

    def test_consented_logs_excluded_while_zero_real_records(self):
        r = assemble_lane('commercial')
        self.assertIn('anicca-consented-v2', r.excluded)

    def test_unknown_lane_and_missing_evidence_are_refused(self):
        with self.assertRaises(ValueError):
            assemble_lane('production')
        no_evidence = replace(SOURCES[1], license_evidence='')
        self.assertEqual(no_evidence.license_status(), 'unknown')

    def test_commercial_lane_blocks_if_base_license_unknown(self):
        base = replace(SOURCES[0], license='unknown', license_evidence='')
        r = assemble_lane('commercial', (base,) + SOURCES[1:])
        self.assertFalse(r.ready)

    def test_manifest_has_evidence_for_every_known_license(self):
        for row in manifest_rows():
            if row['status'] in ('commercial_ok', 'non_commercial'):
                self.assertTrue(row['evidence'].startswith('https://'))


class ChoicePairsTest(unittest.TestCase):
    def test_each_choice_becomes_completion_with_prior_choices_in_context(self):
        text = 'You see A or B. You press <<A>>. Reward 1. You press <<B>>.'
        pairs = split_choice_text(text)
        self.assertEqual([p['completion'] for p in pairs], ['A', 'B'])
        self.assertEqual(pairs[0]['prompt'], 'You see A or B. You press ')
        self.assertEqual(pairs[1]['prompt'], 'You see A or B. You press A. Reward 1. You press ')
        self.assertNotIn('<<', pairs[1]['prompt'])

    def test_refuses_transcripts_without_choice_or_with_empty_choice(self):
        with self.assertRaises(ValueError):
            split_choice_text('no choices here')
        with self.assertRaises(ValueError):
            split_choice_text('press << >>')


class QLoRAPlanTest(unittest.TestCase):
    def test_default_plan_follows_qlora_recipe(self):
        plan = QLoRAPlan()
        self.assertEqual(plan.validate(), [])
        kw = plan.hf_kwargs()
        self.assertEqual(kw['bnb']['bnb_4bit_quant_type'], 'nf4')
        self.assertTrue(kw['sft']['completion_only_loss'])
        self.assertEqual(len(kw['lora']['target_modules']), 7)

    def test_bad_plans_are_flagged(self):
        self.assertTrue(QLoRAPlan(completion_only_loss=False).validate())
        self.assertTrue(QLoRAPlan(target_modules=('q_proj', 'v_proj')).validate())
        self.assertTrue(QLoRAPlan(learning_rate=1e-2).validate())


class DrWeightedCoroTest(unittest.TestCase):
    def test_weights_are_advantage_times_clipped_ratio(self):
        out = dr_weighted_coro_targets([1.0, 0.0], [0.5, 0.5], [0.5, 0.05], clip=5.0)
        self.assertAlmostEqual(out[0], 1.0)  # adv +1, ratio 1
        self.assertAlmostEqual(out[1], -5.0)  # adv -1, ratio 10 clipped to 5

    def test_broken_logs_refused(self):
        with self.assertRaises(ValueError):
            dr_weighted_coro_targets([1.0, 0.0], [0.5, 0.5], [0.5, 0.0])
        with self.assertRaises(ValueError):
            dr_weighted_coro_targets([1.0], [0.5, 0.5], [0.5])


class PreflightTest(unittest.TestCase):
    def test_today_blocked_on_gpu_and_real_cases_only(self):
        pf = preflight('commercial')
        self.assertFalse(pf.ok)
        self.assertEqual(len(pf.blockers), 2)
        self.assertTrue(any('GPU' in b for b in pf.blockers))
        self.assertTrue(any('consented real cases' in b for b in pf.blockers))

    def test_passes_when_gpu_and_real_cases_exist(self):
        real = replace(SOURCES[-1], rows_available=120)
        pf = preflight('commercial', sources=SOURCES[:-1] + (real,), gpu_available=True)
        self.assertTrue(pf.ok, pf.blockers)
        self.assertIn('anicca-consented-v2', pf.usable_sources)

    def test_plan_base_must_match_rights_checked_base(self):
        pf = preflight('commercial', plan=QLoRAPlan(base_model='some/other-model'), gpu_available=True)
        self.assertTrue(any('rights-checked base' in b for b in pf.blockers))


if __name__ == '__main__':
    unittest.main()
