"""TDD tests for T-D2: Centaur Choice-Token Loss Masking (<<choice>>)."""
import unittest

from models.manager.posttrain.choice_mask_dataset import build_choice_masked_labels


class ChoiceMaskDatasetTest(unittest.TestCase):
    def test_masks_non_choice_tokens_and_keeps_choice_span_tokens(self):
        tokens = ['User', ':', ' ', '<<', 'breath_reset', '>>', ' ', 'Done']
        token_ids = [10, 11, 12, 13, 14, 15, 16, 17]
        labels = build_choice_masked_labels(tokens, token_ids)
        self.assertEqual(labels, [-100, -100, -100, -100, 14, -100, -100, -100])

    def test_raises_if_no_choice_span_present(self):
        with self.assertRaises(ValueError):
            build_choice_masked_labels(['plain', 'text'], [1, 2])


if __name__ == '__main__':
    unittest.main()
