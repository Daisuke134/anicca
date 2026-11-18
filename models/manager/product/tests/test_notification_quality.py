import unittest
from unittest.mock import patch
from models.manager.product.interventions import ChatLLMGenerator, validate_candidates


def candidates(text='今できそうな小さな一歩は何ですか？', kind='question'):
    return [dict(id='a', kind=kind, text=text, probability=.8),
            dict(id='b', kind='none', text='', probability=.2)]


class QualityTests(unittest.TestCase):
    def test_reject_corruption_and_humor(self):
        for text, kind in [(' ', 'question'), ('壊れた\ufffd文', 'question'),
                           ('」発言「', 'reflection'), ('hello', 'humor')]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                validate_candidates(candidates(text, kind))

    def test_valid_question(self):
        validate_candidates(candidates())

    def test_retry_recovers(self):
        generator = ChatLLMGenerator('https://example.invalid', 'test')
        with patch.object(generator, '_generate', side_effect=[candidates(' ', 'question'), candidates()]) as call:
            self.assertEqual(generator({}), candidates())
            self.assertEqual(call.call_count, 2)

    def test_retry_exhausts_without_fallback(self):
        generator = ChatLLMGenerator('https://example.invalid', 'test')
        with patch.object(generator, '_generate', return_value=candidates(' ', 'question')) as call:
            with self.assertRaises(ValueError):
                generator({})
            self.assertEqual(call.call_count, 2)
