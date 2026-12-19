"""TDD tests for P1 consent-gated permitted memory recall & no-memory vs with-memory ablation."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from models.manager.product.twin_memory import (
    LocalTwinMemory,
    build_memory_ablation_arms,
    recall_permitted_memories,
)


class TestPermittedMemoryAblation(unittest.TestCase):
    def test_consent_false_fails_closed_without_touching_twin(self) -> None:
        mock_twin = Mock()
        res = recall_permitted_memories(
            mock_twin,
            'subj-1',
            '深夜のSNSで落ち込んだ',
            memory_consent=False,
        )
        self.assertFalse(res['memory_used'])
        self.assertEqual(res['reason'], 'consent_not_granted')
        self.assertEqual(res['context_patch'], {})
        mock_twin.profile.assert_not_called()
        mock_twin.recall.assert_not_called()

    def test_permitted_recall_scrubs_pii_and_builds_paired_ablation_arms(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            twin = LocalTwinMemory.from_env(str(Path(tmp) / 'twin'))
            twin.create('subj-2', {'b5_e1': 2, 'b5_e2': 4, 'sleep': '57'})
            twin.remember('subj-2', '朝7時に起きると気分が安定する')
            twin.remember('subj-2', '連絡先は user@example.com です')

            base_ctx = {
                'lang': 'ja',
                'name': 'secret-name',
                'b5_e1': 2,
                'surface': 'chat',
            }
            arms = build_memory_ablation_arms(
                base_ctx,
                twin=twin,
                subject='subj-2',
                query='朝7時の気分',
                memory_consent=True,
                limit=5,
            )
            self.assertTrue(arms['memory_consent'])
            self.assertTrue(arms['memory_used'])
            self.assertEqual(arms['pii_redacted_count'], 1)

            # No-memory arm strips PII & has zero twin keys
            self.assertNotIn('name', arms['no_memory_arm'])
            self.assertNotIn('twin_profile', arms['no_memory_arm'])
            self.assertNotIn('twin_memories', arms['no_memory_arm'])

            # With-memory arm includes scrubbed memory & profile, strips raw b5_*
            self.assertIn('twin_profile', arms['with_memory_arm'])
            self.assertIn('twin_memories', arms['with_memory_arm'])
            self.assertNotIn('b5_e1', arms['with_memory_arm'])
            self.assertNotIn('user@example.com', arms['with_memory_arm']['twin_memories'])
            self.assertIn('朝7時に起きると気分が安定する', arms['with_memory_arm']['twin_memories'])
            # Original caller context was not mutated
            self.assertIn('name', base_ctx)


if __name__ == '__main__':
    unittest.main()
