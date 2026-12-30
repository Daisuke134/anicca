"""R-12 pre-GPU tests: data-rights lanes, QLoRA plan, choice pairs, DR-weighted CORO, v6 pre-GPU gate."""
import unittest
from dataclasses import replace

from models.manager.posttrain.osim_posttrain_plan import (
    PreGpuDiagnostics,
    QLoRAPlan,
    build_permutation_augmented_pairs,
    compute_order_flip_rate,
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


class PermutationAugmentationTest(unittest.TestCase):
    def test_cyclic_permutations_remap_target_label_while_preserving_semantic_target(self):
        pairs = build_permutation_augmented_pairs(
            'User is overwhelmed at 2am.',
            [('A', 'Send gentle check-in'), ('B', 'Stay silent'), ('C', 'Play short joke')],
            'B',
        )
        self.assertEqual(len(pairs), 3)
        self.assertEqual([p['completion'] for p in pairs], ['B', 'A', 'C'])
        self.assertTrue(all(p['semantic_target'] == 'Stay silent' for p in pairs))
        self.assertIn('A: Stay silent', pairs[1]['prompt'])
        self.assertIn('C: Stay silent', pairs[2]['prompt'])

    def test_refuses_invalid_options_or_unknown_chosen_label(self):
        with self.assertRaises(ValueError):
            build_permutation_augmented_pairs('ctx', [('A', 'Only one')], 'A')
        with self.assertRaises(ValueError):
            build_permutation_augmented_pairs('ctx', [('A', 'One'), ('A', 'Dup')], 'A')
        with self.assertRaises(ValueError):
            build_permutation_augmented_pairs('ctx', [('A', 'One'), ('B', 'Two')], 'Z')

    def test_compute_order_flip_rate(self):
        self.assertAlmostEqual(
            compute_order_flip_rate(['silent', 'checkin', 'joke', 'silent'], ['silent', 'joke', 'joke', 'checkin']),
            0.5,
        )
        with self.assertRaises(ValueError):
            compute_order_flip_rate([], [])
        with self.assertRaises(ValueError):
            compute_order_flip_rate(['a'], ['a', 'b'])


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

    def test_requires_support_for_both_arms(self):
        for q in (1., .951, True, .049, float("nan")):
            with self.subTest(q=q), self.assertRaises(ValueError):
                dr_weighted_coro_targets([1., 0.], [.5, .5], [.5, q])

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

    def test_unknown_counts_are_not_zero_and_cannot_bypass_minimum(self):
        self.assertIsNone(SOURCES[-1].rows_available)
        self.assertIn("unmeasured", " ".join(preflight("commercial").blockers))
        for n in (0, 99):
            pf = preflight("commercial", sources=SOURCES[:-1] + (replace(SOURCES[-1], rows_available=n),),
                           min_real_cases_for_stage2=0, gpu_available=True)
            self.assertFalse(pf.ok)
            self.assertIn(f"have {n}", " ".join(pf.blockers))

    def test_passes_when_gpu_and_real_cases_exist(self):
        real = replace(SOURCES[-1], rows_available=120)
        pf = preflight('commercial', sources=SOURCES[:-1] + (real,), gpu_available=True)
        self.assertTrue(pf.ok, pf.blockers)
        self.assertIn('anicca-consented-v2', pf.usable_sources)

    def test_plan_base_must_match_rights_checked_base(self):
        pf = preflight('commercial', plan=QLoRAPlan(base_model='some/other-model'), gpu_available=True)
        self.assertTrue(any('rights-checked base' in b for b in pf.blockers))

    def test_v6_failure_diagnostics_block_gpu_spend(self):
        real = replace(SOURCES[-1], rows_available=120)
        bad_v6 = PreGpuDiagnostics(
            order_flip_rate=0.88,
            heldout_choice_nll=3.007,
            uniform_baseline_nll=1.099,
            ood_class_coverage=0.333,
            router_nonzero_rate=0.0,
        )
        pf = preflight(
            'commercial',
            sources=SOURCES[:-1] + (real,),
            gpu_available=True,
            v6_diagnostics=bad_v6,
        )
        self.assertFalse(pf.ok)
        self.assertEqual(len(pf.blockers), 4)
        self.assertTrue(any('order_flip_rate' in b for b in pf.blockers))
        self.assertTrue(any('discrimination collapse' in b for b in pf.blockers))
        self.assertTrue(any('ood_class_coverage' in b for b in pf.blockers))
        self.assertTrue(any('router_nonzero_rate' in b for b in pf.blockers))

    def test_clean_v6_diagnostics_pass_pre_gpu_gate(self):
        real = replace(SOURCES[-1], rows_available=120)
        good_v6 = PreGpuDiagnostics(
            order_flip_rate=0.06,
            heldout_choice_nll=0.72,
            uniform_baseline_nll=1.099,
            ood_class_coverage=0.92,
            router_nonzero_rate=0.85,
        )
        pf = preflight(
            'commercial',
            sources=SOURCES[:-1] + (real,),
            gpu_available=True,
            v6_diagnostics=good_v6,
        )
        self.assertTrue(pf.ok, pf.blockers)


if __name__ == '__main__':
    unittest.main()
