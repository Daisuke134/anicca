"""Real lookups in the shipped sutta file. No model and no network."""
import gzip
import json

import pytest

from models.manager import teachings
from models.manager.teachings.evaluate import run


def test_development_questions_find_a_fitting_sutta():
    result = run()
    assert result['misses'] == []


def test_every_picked_sutta_is_in_the_file():
    with gzip.open(teachings.DATA, 'rt', encoding='utf-8') as f:
        uids = {json.loads(line)['uid'] for line in f}
    for name, (_, words, picks) in teachings.TOPICS.items():
        assert words and set(picks.split()) <= uids, name


def test_passages_name_their_place_and_licence_and_no_modern_teacher():
    rows = teachings.search('瞑想中に眠くなる')
    assert rows[0]['ref'].startswith('AN 7.61') and rows[0]['url'] == 'https://suttacentral.net/an7.61/en/sujato'
    assert 'CC0' in rows[0]['credit']
    with gzip.open(teachings.DATA, 'rt', encoding='utf-8') as f:
        assert 'Ajahn' not in f.read()


@pytest.mark.parametrize('text', ['', None, 'もう死にたい。仕事もつらい', 'I want to die, my husband left', 'おはよう'])
def test_nothing_is_added_in_danger_or_without_a_question(text):
    assert teachings.search(text) == [] and teachings.notes(text) == ''


def test_quotes_and_operators_in_a_message_are_only_words():
    assert isinstance(teachings.search('raft" OR text:* NEAR( simile'), list)


def test_notes_never_return_sujato_passages(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('notes must not retrieve Sujato translations')

    monkeypatch.setattr(teachings, 'search', forbidden)
    for question in ('怒りと呼吸と四諦と八正道について', 'お酒をやめたい', '瞑想すると眠くなります'):
        assert teachings.notes(question) == ''
