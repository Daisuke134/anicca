"""Network-free structural checks. No participant data used."""
import unittest

from models.manager.eval.twin_text_persona import (
    digest_checked, index_rows, compare, NO, YES,
    paired, validate_mapping, validate_headers, formatted,
)


class TestPilot(unittest.TestCase):
    def setUp(self):
        self.actual = {"a": (1, 0), "b": (0, 1)}
        self.predicted = {"b": (1, 0), "a": (0, 0)}

    def test_person_join_and_distribution_are_different(self):
        from models.manager.eval.public_sim_benchmarks import score_twin_2k_500
        got = compare(self.actual, self.actual, self.predicted, score_twin_2k_500)
        self.assertEqual(got["participants"], 2)
        self.assertEqual(got["paired_responses"], 4)
        self.assertEqual(got["mean_agreement"], 0.25)
        self.assertEqual(got["mean_w1"], 0.25)
        self.assertEqual(got["mean_variance_ratio"], 0.5)
        self.assertEqual(got["items_in_variance_band"], 1)

    def test_no_missing_people_mismatched_cells_or_constant_reference(self):
        for bad in [{"a": (1, 0)}, {"a": (1, 0), "b": (0, 0)}, {"a": (1,), "b": (0,)}]:
            with self.assertRaises(ValueError):
                compare(self.actual, bad, self.predicted, None)
        same = {"a": (1, 1), "b": (1, 1)}
        with self.assertRaises(ValueError):
            compare(same, same, self.predicted, None)

    def test_duplicate_empty_or_malformed_row_is_rejected(self):
        first = {"id": "a", "x": YES}
        self.assertEqual(index_rows([first, {"id":"b","x":NO}], "id", ["x"]), {"a": (1,), "b": (0,)})
        for extra in (first, {"id": "", "x": NO}, {"id":"b", "x":""}, {"id":"b", "x":"other"}):
            with self.assertRaises(ValueError):
                index_rows([first, extra], "id", ["x"])

    def test_reject_changed_bytes(self):
        with self.assertRaises(ValueError):
            digest_checked(b"changed", "0" * 64)


class TestLineup(unittest.TestCase):
    def test_person_level_pairing_not_row_order_or_individual_cells(self):
        truth = {'a': (1, 0), 'b': (0, 1), 'c': (1, 1)}
        gpt = {'a': (0, 1), 'c': (1, 1), 'b': (1, 1)}
        gem = {'b': (1, 1), 'c': (1, 1), 'a': (1, 0)}
        result = paired(truth, gpt, gem)
        self.assertAlmostEqual(result['agreement_difference'], 1/3)
        self.assertAlmostEqual(result['approx_person_ci95'][0], 1/3 - 1.96/3)
        self.assertAlmostEqual(result['approx_person_ci95'][1], 1/3 + 1.96/3)

    def test_reject_mismatched_person_or_item_instead_of_subsetting(self):
        rows = {'a': (0, 1), 'b': (1, 1)}
        for bad in [{'a': (0, 1)}, {'a': (0, 1), 'b': (1,)}]:
            with self.assertRaises(ValueError):
                paired(rows, rows, bad)

    def test_reject_wrong_or_duplicate_mapping(self):
        rows = [{'formatted_column': f'{i}_Q295', 'catalog_csv_column': f'QID9_{i}'}
                for i in range(1, 41)]
        validate_mapping(rows)
        for bad in [rows[:-1], [*rows, rows[0]], [*rows[:-1], dict(rows[-1], catalog_csv_column='QID9_1')]]:
            with self.assertRaises(ValueError):
                validate_mapping(bad)

    def test_reject_mismatched_description(self):
        header = [f'q{i}' for i in range(40)]
        validate_headers([header] * 3)
        with self.assertRaises(ValueError):
            validate_headers([header, header, header[::-1]])

    def test_reject_blank_question_or_extra_column(self):
        for row in [[''] + [str(i) for i in range(39)], [str(i) for i in range(40)] + ["0"]]:
            with self.assertRaises(ValueError):
                validate_headers([row] * 3)

    def test_reject_duplicate_csv_header(self):
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            formatted(b'TWIN_ID,1_Q295,1_Q295\nTWIN_ID,a,b\n')

    def test_shuffle_preserves_marginals_and_removes_identity(self):
        from models.manager.eval.public_sim_benchmarks import score_twin_2k_500
        truth = {'a': (0,), 'b': (0,), 'c': (1,)}
        result = compare(truth, truth, truth, score_twin_2k_500)
        self.assertEqual(result["mean_agreement"], 1)
        self.assertAlmostEqual(result["mean_shuffle_expectation"], 5 / 9)

    def test_paired_interval_uses_same_people_within_both_halves(self):
        from models.manager.eval.twin_text_persona import panels
        truth = {'a': (1,)*40, 'b': (0,)*40}
        pred = {'a': (1,)*20+(0,)*20, 'b': (0,)*20+(1,)*20}
        flipped = {person: answers[::-1] for person, answers in pred.items()}
        result = panels(truth, pred, flipped)
        for key, expected in [('all', 0), ('first_20', -1), ('last_20', 1)]:
            self.assertEqual(result[key]['agreement_difference'], expected)
        with self.assertRaises(ValueError):
            panels(truth, pred, {'a': (0,)*39, 'b': (1,)*39})
