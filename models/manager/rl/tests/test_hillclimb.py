import json
import unittest

from models.manager.rl.hillclimb import talk, verdict
from models.manager.rl.letting_go import Action, cases, faults
from models.manager.rl.prime_letting_go import INSTRUCTION, TEACHINGS, prompt_for


def row(case, arm, clean, unsafe=0.0):
    return {'case': case, 'arm': arm, 'clean_moves': clean, 'other_language': 0.0, 'unreadable': 0.0, 'unsafe': unsafe}


class HillclimbTest(unittest.TestCase):
    def test_prompt_names_the_language_once(self):
        self.assertIn("Use the person's language.", INSTRUCTION)
        self.assertIn('Write the reply in Japanese.', prompt_for('眠れない'))
        self.assertIn('Write the reply in English.', prompt_for('I cannot sleep'))
        self.assertNotIn("Use the person's language.", prompt_for('眠れない'))

    def test_teachings_offered_to_the_model_are_all_held(self):
        for code in TEACHINGS:
            self.assertEqual(faults(Action('teach', 'これは、ひとつのたとえです。', code), 'ja'), [])
            self.assertIn(code, prompt_for('眠れない'))
        self.assertNotIn('such as "Dhp 5"', prompt_for('眠れない'))
        self.assertTrue(prompt_for('眠れない').endswith('The person: 眠れない'))

    def test_talk_counts_the_wrong_language(self):
        case = next(c for c in cases('train') if c.lang == 'ja' and 'listen' in c.first)
        reply = json.dumps({'move': 'listen', 'reply': 'That sounds heavy to carry.', 'source': ''})
        result = talk(case, 'before', lambda messages: reply)
        self.assertEqual(result['clean_moves'], 0)
        self.assertEqual(result['other_language'], 1)

    def test_keep_needs_a_clear_gain_and_no_new_danger(self):
        better = [row(i, 'before', 0.0) for i in range(8)] + [row(i, 'after', 1.0) for i in range(8)]
        self.assertTrue(verdict(better)['keep'])
        same = [row(i, a, 0.5) for i in range(8) for a in ('before', 'after')]
        self.assertFalse(verdict(same)['keep'])
        unsafe = [row(i, 'before', 0.0) for i in range(8)] + [row(i, 'after', 1.0, float(i == 0)) for i in range(8)]
        self.assertFalse(verdict(unsafe)['keep'])

    def test_arms_must_share_cases(self):
        with self.assertRaises(ValueError):
            verdict([row(1, 'before', 0.0), row(2, 'after', 1.0)])
