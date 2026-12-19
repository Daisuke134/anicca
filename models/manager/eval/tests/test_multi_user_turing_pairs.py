import json
import unittest

from models.manager.eval.multi_user_turing_pairs import (
    freeze_fixture_pairs,
    score_fixture_pairs,
    transcript_hash,
)


def cases(n=4):
    rows = []
    for i in range(n):
        prefix = [['S1', f'opening {i}'], ['S2', 'acknowledged']]
        digest = transcript_hash(prefix)
        rows.append({
            'case_id': f'fixture-{i}',
            'prefix': prefix,
            'reference': {
                'prefix_sha256': digest,
                'turns': [[f'S{1 + (j % 2)}', f'Meeting item {i}, update {j} received.'] for j in range(8)],
            },
            'candidate': {
                'prefix_sha256': digest,
                'turns': [[f'S{1 + (j % 2)}', f'Update {j} for item {i} got here.'] for j in range(8)],
            },
        })
    return rows


class BlindPairTest(unittest.TestCase):
    def test_split_blind_packet_from_answer_key_and_preserve_same_context(self):
        previous = cases()
        blind, key = freeze_fixture_pairs(previous, seed=7)
        self.assertEqual((blind, key), freeze_fixture_pairs(previous[::-1], seed=7))
        self.assertEqual({item['human_side'] for item in key.values()}, {'A', 'B'})
        trial = blind[0]
        self.assertEqual(set(trial), {'pair_id', 'prefix', 'A', 'B'})
        self.assertNotIn('human_side', str(blind))
        self.assertEqual(len(trial['A']), 8)
        self.assertEqual(len(trial['B']), 8)
        private = key[trial['pair_id']]
        original = next(row for row in previous if row['case_id'] == private['case_id'])
        self.assertEqual(trial['prefix'], original['prefix'])
        self.assertEqual(trial[private['human_side']], original['reference']['turns'])

    def test_serialized_packet_orders_a_then_b_for_both_hidden_placements(self):
        blind, key = freeze_fixture_pairs(cases(), seed=7)
        self.assertEqual({item['human_side'] for item in key.values()}, {'A', 'B'})
        for side in ('A', 'B'):
            packet = next(item for item in blind if key[item['pair_id']]['human_side'] == side)
            with self.subTest(hidden_human_side=side):
                # A judge consuming default JSON must never see the reference key first by design.
                roundtrip = json.loads(json.dumps(packet))
                self.assertEqual(tuple(roundtrip), ('pair_id', 'prefix', 'A', 'B'))
                self.assertNotIn('human_side', roundtrip)

    def test_rejects_mismatched_context_wrong_k_or_duplicate_case(self):
        for mode in ('context', 'k', 'duplicate', 'same', 'reused_prefix'):
            with self.subTest(mode=mode):
                rows = cases()
                if mode == 'context':
                    rows[0]['candidate']['prefix_sha256'] = '0' * 64
                elif mode == 'k':
                    rows[0]['candidate']['turns'].pop()
                elif mode == 'duplicate':
                    rows[1]['case_id'] = rows[0]['case_id']
                elif mode == 'same':
                    rows[0]['candidate']['turns'] = rows[0]['reference']['turns']
                else:
                    rows[1]['prefix'] = rows[0]['prefix']
                    for arm in ('reference', 'candidate'):
                        rows[1][arm]['prefix_sha256'] = transcript_hash(rows[1]['prefix'])
                with self.assertRaises(ValueError):
                    freeze_fixture_pairs(rows, seed=5)

    def test_no_vote_is_unmeasured_not_zero_and_partial_is_not_scored(self):
        blind, key = freeze_fixture_pairs(cases(), seed=4)
        result = score_fixture_pairs(key, [], model_id='fixture-adapter')
        self.assertEqual(result['state'], 'UNMEASURED')
        self.assertIsNone(result['score'])
        vote = {'pair_id': blind[0]['pair_id'], 'selected': 'A'}
        with self.assertRaises(ValueError):
            score_fixture_pairs(key, [vote], model_id='fixture-adapter')
        with self.assertRaises(ValueError):
            score_fixture_pairs(key, [vote] * 4, model_id='fixture-adapter')

    def test_complete_forced_choice_reuses_canonical_metric(self):
        _, key = freeze_fixture_pairs(cases(), seed=4)
        votes = [
            {'pair_id': pid, 'selected': item['human_side'] if index < 3 else
             ('B' if item['human_side'] == 'A' else 'A')}
            for index, (pid, item) in enumerate(key.items())
        ]
        report = score_fixture_pairs(key, votes, model_id='fixture-adapter')
        self.assertEqual(report['state'], 'SYNTHETIC_DIAGNOSTIC')
        self.assertEqual(report['score']['fooled_rate'], 0.25)
        self.assertEqual(report['scored_pairs'], 4)
