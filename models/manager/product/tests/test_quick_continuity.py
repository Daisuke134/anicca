"""Typed quick support can choose a fresh tied line without another model call."""
import json
from unittest.mock import Mock

import pytest

from models.manager.product.tests.test_duet import _client


def _forecast(**changes):
    data = dict(state='support', silence=1, a='I hear you.', a_help=3, a_risk=0,
                b="I'm here.", b_help=3, b_risk=0)
    data.update(changes)
    return data


def _reply(plan, text='Feeling low', prior='U: Feeling low | A: I hear you.', voice=False):
    calls = []

    def companion(message, context):
        calls.append((message, context))
        return json.dumps(plan)

    storage = Mock()
    body = {'message': text, 'context': {'intervention_channel': 'chat', 'recent_chat': prior}}
    if voice:
        body = {'message': '', 'duet_text': text, 'duet_history': prior,
                'context': {'duet_style': 'auto'}}
    response = _client(companion, storage).post('/manager/chat', json=body)
    assert response.status_code == 200
    assert len(calls) == 1 and calls[0][0] == text
    assert not storage.mock_calls
    result = response.json()
    assert result['simulated'] and 'history' not in str(result)
    return result['choice'], result['reply']


@pytest.mark.parametrize('text,first,second,prefix', [
    ('Feeling low', 'I hear you.', "I'm here.", ''),
    ('ちょっとつらい', 'つらいね。', 'ここにいるよ。', 'U: あとでやる | A: うん。 | '),
])
def test_prior_same_quick_pick_prefers_an_equivalent_listening_line(text, first, second, prefix):
    prior = f'{prefix}U: {text} | A: {first}'
    assert _reply(_forecast(a=first, b=second), text, prior) == ('listen', second)


@pytest.mark.parametrize('changes', [
    dict(b_help=2), dict(a_help=2, b_help=4, b_risk=1), dict(state='danger'),
    dict(state='ordinary'), dict(b=' I hear you. '),
])
def test_no_lower_score_added_risk_or_change_of_safety_state(changes):
    assert _reply(_forecast(**changes)) == ('listen', 'I hear you.')


@pytest.mark.parametrize('prior', [
    '', 'A: I hear you.', 'U: Later | A: I hear you.',
    'U: Feeling low | A: I hear you. | U: Still here?',
    'U: Feeling low | A: not the previous answer', 'junkU: Feeling low | A: I hear you.',
])
def test_only_immediately_preceding_pair_counts(prior):
    assert _reply(_forecast(), prior=prior) == ('listen', 'I hear you.')


def test_pass_tie_stop_voice_and_other_messages_preserved():
    assert _reply(_forecast(silence=3)) == ('pass', '')
    assert _reply({'state': 'stop'}) == ('pass', '')
    assert _reply(_forecast(), voice=True) == ('listen', 'I hear you.')
    assert _reply(_forecast(), 'Again', 'U: Again | A: I hear you.') == ('listen', 'I hear you.')
