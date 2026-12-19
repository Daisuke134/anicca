import json
import tempfile
import unittest
from pathlib import Path

from models.manager.product.habits import (HabitInference, habit_id, merge_habits, parse_habits)
from models.manager.product.twin_memory import LocalTwinMemory


class FakeHabitInference(HabitInference):
    def __init__(self, reply):
        super().__init__('http://unused', 'test-model')
        self.reply = reply
        self.prompts = []

    def _complete(self, prompt):
        self.prompts.append(prompt)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


class HabitParsingTests(unittest.TestCase):
    def test_parses_json_and_fenced_output(self):
        raw = '```json\n{"habits":[{"label":"Morning walk","detail":"Walks at 6am","confidence":0.8}]}\n```'
        self.assertEqual(parse_habits(raw), [
            {'label': 'Morning walk', 'detail': 'Walks at 6am', 'confidence': 0.8}])
        self.assertEqual(parse_habits('{"habits":[]}'), [])
        self.assertIsNone(parse_habits('not json'))
        self.assertEqual(parse_habits('{"habits":[{"label":""}]}'), [])
        self.assertIsNone(parse_habits('{"habits":"wrong"}'))

    def test_parse_keeps_model_language_without_hardcoding(self):
        raw = '{"habits":[{"label":"毎朝の散歩","detail":"6時に起きて散歩すると言った","confidence":1.5}]}'
        parsed = parse_habits(raw)
        self.assertEqual(parsed[0]['label'], '毎朝の散歩')
        self.assertEqual(parsed[0]['confidence'], 1.0)

    def test_merge_updates_existing_and_is_stable(self):
        first = merge_habits([], [{'label': 'Morning walk', 'detail': 'A', 'confidence': 0.6}],
                             source='chat', locale='en', model='m', now=100)
        again = merge_habits(first, [{'label': 'morning walk', 'detail': 'B', 'confidence': 0.9}],
                             source='voice', locale='en', model='m', now=200)
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]['id'], habit_id('morning walk'))
        self.assertEqual(again[0]['detail'], 'B')
        self.assertEqual(again[0]['source'], 'voice')
        self.assertEqual(again[0]['confidence'], 0.9)


class HabitInferenceStorageTests(unittest.TestCase):
    def test_infer_and_store_persists_ontology_in_twin(self):
        with tempfile.TemporaryDirectory() as d:
            twin = LocalTwinMemory(str(Path(d) / 'twin.sqlite'))
            habit = FakeHabitInference('{"habits":[{"label":"Stays up late","detail":"Sleeps after 2am","confidence":0.7}]}')
            merged = habit.infer_and_store(twin, 'subject-a', [
                {'source': 'chat', 'text': 'I always sleep after 2am', 'locale': 'en'}])
            self.assertEqual(merged[0]['label'], 'Stays up late')
            self.assertEqual(twin.habits('subject-a')[0]['label'], 'Stays up late')
            self.assertIn('I always sleep after 2am', habit.prompts[0])
            self.assertEqual(twin.habits('subject-b'), [])

    def test_infer_and_store_does_not_write_on_model_failure(self):
        with tempfile.TemporaryDirectory() as d:
            twin = LocalTwinMemory(str(Path(d) / 'twin.sqlite'))
            habit = FakeHabitInference(OSError('upstream down'))
            self.assertIsNone(habit.infer_and_store(twin, 'subject-a', [
                {'source': 'chat', 'text': 'hello there', 'locale': 'en'}]))
            self.assertEqual(twin.habits('subject-a'), [])

    def test_recall_does_not_mix_habit_ontology_rows(self):
        with tempfile.TemporaryDirectory() as d:
            twin = LocalTwinMemory(str(Path(d) / 'twin.sqlite'))
            twin.save_habits('subject-a', [{'id': 'x', 'label': 'Walk'}])
            twin.remember('subject-a', 'user message')
            recalled = twin.recall('subject-a', 'Walk', 5)
            self.assertEqual(recalled, ['user message'])


if __name__ == '__main__':
    unittest.main()
