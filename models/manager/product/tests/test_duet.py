"""One-turn human/Anicca duet. Only synthetic data and local fixtures."""
import io
import json
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product.http_api import router
from models.manager.product.interventions import ChatCompanion
from models.manager.product.performance import PERFORMANCE_CUE


def _client(companion, storage):
    async def auth(request):
        return 'private-subject'

    app = FastAPI()
    app.include_router(router(storage, auth, b'x' * 32, companion=companion,
                              twin=storage, learning=storage))
    return TestClient(app)


def _body(style):
    return {
        'message': '', 'duet_text': 'My toaster asked for a day off.',
        'context': {'duet_style': style, 'lang': 'en', 'comedy_format': 'ogiri',
                    'name': 'private-name', 'twin_profile': 'private-profile',
                    'goal': 'private-goal', 'last_chat': 'private-chat'},
        'reply_to_delivery_id': 'private-delivery', 'learning_consent': True,
    }


@pytest.mark.parametrize('style,focus', [
    ('comic', 'riff'), ('listen', 'reflect'), ('encourage', 'encourage'), ('auto', 'choose'),
])
def test_duet_uses_only_setup_style_and_language(monkeypatch, caplog, style, focus):
    calls = []

    def generate(request, timeout):
        calls.append(json.loads(request.data)['messages'])
        return io.BytesIO(json.dumps({"choices":[{"message":{"content":json.dumps(_comics() if style == "comic" else _plan())}}]}).encode())

    monkeypatch.setattr('urllib.request.urlopen', generate)
    caplog.set_level('INFO')
    storage = Mock()
    body = _body(style)
    client = _client(ChatCompanion('https://fixture.invalid', 'fixture'), storage)
    response = client.post('/manager/chat', json=body)
    assert response.status_code == 200
    result = response.json()
    assert result['duet'] and result['simulated'] and 'options' not in result
    assert result['choice'] == ('comic' if style == 'comic' else 'listen')
    assert not storage.mock_calls
    system, user = calls[0]
    assert ChatCompanion.SYSTEM in system['content']
    assert system['content'].count(PERFORMANCE_CUE) == 1
    assert focus in system['content'].lower()
    assert 'without pressure' in system['content'] and 'skip humor' in system['content']
    assert user['content'].endswith(body['duet_text'])
    assert json.dumps({'duet_style': style, 'lang': 'en', 'duet_scene':'conversation'}, sort_keys=True) in user['content']
    assert 'private-' not in str(calls) and 'ogiri' not in str(calls)
    assert 'private-' not in caplog.text and body['duet_text'] not in caplog.text
    assert 'fixture reply' not in caplog.text and 'duet_style' not in caplog.text


@pytest.mark.parametrize('bad', [None, '', 'Comic', 'comic ', ['listen'], {}, True, 1])
def test_invalid_style_cannot_fall_through_to_memory_or_legacy_comedy(bad):
    storage, companion = Mock(), Mock(return_value='unexpected')
    response = _client(companion, storage).post('/manager/chat', json=_body(bad))
    assert response.status_code == 422
    assert not storage.mock_calls and not companion.mock_calls


def test_misplaced_style_cannot_become_personal_chat():
    storage, companion = Mock(), Mock(return_value='unexpected')
    response = _client(companion, storage).post('/manager/chat', json={
        'duet_style': 'listen', 'message': 'hello'})
    assert response.status_code == 422
    assert not storage.mock_calls and not companion.mock_calls


@pytest.mark.parametrize('failure', ['timeout', 'blank'])
def test_failed_duet_has_no_playback_marker_or_storage(failure):
    received = []

    def companion(message, context):
        received.append(context)
        if failure == 'timeout':
            raise TimeoutError
        return '  '

    storage = Mock()
    body = _body('listen')
    body['context']['lang'] = 'private-lang'
    del body['context']['comedy_format']
    response = _client(companion, storage).post('/manager/chat', json=body)
    assert received == [{'duet_style': 'listen', 'duet_scene':'conversation'}]
    assert response.status_code == 200 and response.json()['degraded'] is True
    assert 'duet' not in response.json() and not storage.mock_calls


def _plan(state='ordinary'):
    return {'state': state, 'options': [['pass', '', 1, 0], ['listen', 'heard', 2, 0],
                                         ['comic', 'riff', 4, 0]]}


def test_predict_then_rank_before_returning_any_line():
    from models.manager.product.duet import select
    data = _plan()
    assert select(json.dumps(data), 'auto') == ('listen', 'heard')
    data['options'][1][2] = 1
    assert select(json.dumps(data), 'auto') == ('pass', '')
    assert select(json.dumps(_plan('support')), 'comic') == ('listen', 'heard')
    assert select(json.dumps(_plan('danger')), 'comic') == ('listen', 'heard')
    assert select(json.dumps(_plan('stop')), 'comic') == ('pass', '')
    assert select(json.dumps(_plan()), 'listen') == ('listen', 'heard')


@pytest.mark.parametrize('raw', ['{}', 'line', '[]', json.dumps(_plan()).replace('4, 0','true, 0'),
                                json.dumps(_plan()).replace('"pass"', '"bad"')])
def test_invalid_simulation_cannot_be_spoken(raw):
    storage = Mock()
    body = _body('comic')
    result = _client(lambda *_: raw, storage).post('/manager/chat', json=body).json()
    assert result.get('degraded') and 'duet' not in result and not storage.mock_calls


def test_chat_and_voice_share_policy_while_private_history_stays_in_this_turn():
    calls = []
    def respond(message, context):
        calls.append((message, context))
        return json.dumps(_comics('invited'))
    storage = Mock()
    client = _client(respond, storage)
    chat = client.post('/manager/chat',json={'message':'hello','context':{'intervention_channel':'chat'}})
    assert chat.json()['choice']=='comic' and chat.json()['simulated'] and 'duet' not in chat.json()
    body = dict(_body('comic'),duet_history='Human: setup',duet_scene='duo')
    voice=client.post('/manager/chat',json=body)
    assert voice.json()['reply']==chat.json()['reply']=='riff'
    assert calls[-1][1]['duet_history']=='Human: setup' and not storage.mock_calls
    assert client.post('/manager/chat', json=dict(body,message='bad')).status_code==422
    assert client.post('/manager/chat', json=dict(body,duet_history='a'*801)).status_code==422


def test_direct_contact_guidance_only_reaches_typed_auto_chat(monkeypatch):
    systems = []

    def generate(request, timeout):
        systems.append(json.loads(request.data)['messages'][0]['content'])
        return io.BytesIO(json.dumps({'choices': [{'message': {'content': json.dumps(_plan())}}]}).encode())

    monkeypatch.setattr('urllib.request.urlopen', generate)
    companion = ChatCompanion('https://fixture.invalid', 'fixture')
    storage = Mock()
    client = _client(companion, storage)
    for text, history in [('Got a moment?', ''), ('また話せる？', 'U: 雲の話')]:
        context = {'intervention_channel': 'chat', 'recent_chat': history}
        result = client.post('/manager/chat', json={'message': text, 'context': context})
        assert result.json()['choice'] == 'listen'
        assert 'direct bid for contact' in systems[-1] and 'optional question' in systems[-1]
        assert text not in systems[-1] and (not history or history not in systems[-1])
    assert len(systems) == 2 and not storage.mock_calls

    for scene in ('conversation', 'duo', 'solo', 'viewers', 'ad'):
        companion('Ready?', {'duet_style': 'auto', 'duet_scene': scene})
    companion.reply('Ready?', {}, legacy_style='auto')
    assert len(systems) == 8
    assert all('direct bid for contact' not in system for system in systems[2:])


def _comics(state='ordinary'):
    return {'state': state, 'options': [['pass', '', 4, 0], ['comic', 'alt', 3, 1],
                                         ['comic', 'riff', 4, 0]]}


@pytest.mark.parametrize('style,state', [('comic', 'ordinary'), ('auto', 'invited')])
def test_playful_premise_keeps_the_role_and_respects_intrusion(style, state):
    from models.manager.product.duet import select
    plan = _comics(state)
    assert select(json.dumps(plan), style) == ('comic', 'riff')
    plan['options'][2][3] = 3
    plan['options'][0][2] = 0
    assert select(json.dumps(plan), style) == ('comic', 'alt')
    plan['options'][1][3] = 4
    assert select(json.dumps(plan), style) == ('pass', '')
    plan['options'][1][1] = ' Riff! '
    assert select(json.dumps(plan), style) is None
    assert select(json.dumps(_plan(state)), style) is None


def test_uninvited_comic_plans_cannot_override_safety():
    from models.manager.product.duet import select
    assert select(json.dumps(_comics()), 'auto') is None
    assert select(json.dumps(_comics('stop')), 'comic') == ('pass', '')
    for state in ('support', 'danger'):
        assert select(json.dumps(_comics(state)), 'comic') is None
        assert select(json.dumps(_plan(state)), 'comic') == ('listen', 'heard')


@pytest.mark.parametrize('approved', [None, False, 'true', True])
def test_ad_draft_requires_explicit_safety_check(approved, monkeypatch):
    plan = _comics()
    if approved is not None:
        plan['ad_safe'] = approved
    prompts = []

    def generate(request, timeout):
        prompts.append(json.loads(request.data)['messages'][0]['content'])
        return io.BytesIO(json.dumps({'choices': [{'message': {'content': json.dumps(plan)}}]}).encode())

    monkeypatch.setattr('urllib.request.urlopen', generate)
    storage = Mock()
    body = dict(_body('comic'), duet_scene='ad')
    result = _client(ChatCompanion('https://fixture.invalid', 'fixture'), storage).post(
        '/manager/chat', json=body)
    assert result.status_code == 200 and not storage.mock_calls
    assert 'personal targeting' in prompts[0] and 'efficacy' in prompts[0]
    if approved is True:
        assert result.json()['reply'] == 'riff' and result.json()['duet']
    else:
        assert not result.json().get('reply') or result.json().get('degraded')


def test_humor_invitation_does_not_force_a_worse_intervention():
    from models.manager.product.duet import select
    plan = _comics('invited')
    plan['options'][2][2] = 2
    assert select(json.dumps(plan), 'auto') == ('pass', '')
    assert select(json.dumps(plan), 'comic', 'duo') == ('pass', '')


@pytest.mark.parametrize('url,model,sim,fast', [
    ('https://openrouter.ai/api/v1', 'deepseek/deepseek-v4.1-flash', True, True),
    ('https://openrouter.ai/api/v1', 'deepseek/deepseek-v4.1-flash-1017', True, True),
    ('https://openrouter.ai/api/v1', 'deepseek/deepseek-v4.1-flash', False, False),
    ('https://fixture.invalid', 'deepseek/deepseek-v4.1-flash', True, False),
    ('https://openrouter.ai/api/v1', 'another-model', True, False),
])
def test_interactive_forecasts_only_on_supported_route(monkeypatch, url, model, sim, fast):
    calls = []
    def generate(request, timeout):
        calls.append(json.loads(request.data))
        content = json.dumps(_plan()) if len(calls) == 2 or not fast else 'bad plan'
        return io.BytesIO(json.dumps({'choices':[{'message':{'content':content}}]}).encode())
    monkeypatch.setattr('urllib.request.urlopen', generate)
    ChatCompanion(url, model)('hello', {'duet_style':'auto'} if sim else {})
    assert len(calls) == (2 if fast else 1)
    for call in calls:
        assert call.get('reasoning') == ({'effort':'none'} if fast else None)
        assert call.get('response_format') == ({'type':'json_object'} if fast else None)


def test_compact_stop_never_needs_a_spoken_candidate():
    from models.manager.product.duet import select
    assert select('{"state":"stop"}', 'comic') == ('pass', '')
    assert select('{"state":"stop","ad_safe":false}', 'auto', 'ad') == ('pass', '')
    assert select('{"state":"ordinary"}', 'auto') is None


@pytest.mark.parametrize('state,style,scene,action', [
    ('ordinary','auto','chat','encourage'), ('ordinary','listen','conversation','listen'),
    ('ordinary','comic','solo','comic'), ('invited','auto','conversation','comic'),
    ('suggest','comic','duo','comic'),
    ('suggest','auto','chat','encourage'), ('support','comic','duo','listen'),
    ('danger','auto','chat','listen'), ('ordinary','encourage','ad','encourage'),
])
def test_short_forecast_scored_before_delivery(state, style, scene, action):
    from models.manager.product.duet import select
    data = dict(state=state, silence=1, a='one', a_help=3, a_risk=1,
                b='two', b_help=4, b_risk=0, ad_safe=True)
    assert select(json.dumps(data), style, scene) == (action, 'two')
    data['b_help'] = False
    assert select(json.dumps(data), style, scene) is None
    data['b_help'] = 2
    data['b'] = data['a']
    assert select(json.dumps(data), style, scene) is None
    del data['silence']
    assert select(json.dumps(data), style, scene) is None


def test_no_ad_for_distress_or_unsafe_draft():
    from models.manager.product.duet import select
    data = dict(state='support', silence=1, a='one', a_help=3, a_risk=1,
                b='two', b_help=4, b_risk=0, ad_safe=True)
    assert select(json.dumps(data), 'auto', 'ad') == ('pass','')
    data.update(state='ordinary', ad_safe=False)
    assert select(json.dumps(data), 'auto', 'ad') == ('pass','')
