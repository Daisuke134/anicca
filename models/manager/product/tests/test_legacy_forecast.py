"""No network. Test the real HTTP handler and prompt builder with fixture completions."""
import io
import json
import logging
from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from models.manager.product.http_api import router
from models.manager.product.interventions import ChatCompanion

FLAG = 'MANAGER_LEGACY_CHAT_FORECAST'
ORDINARY = {'lang': 'ja', 'time_zone': 'Asia/Tokyo'}
COMIC = {'lang': 'ja', 'comedy_format': 'ogiri'}


def forecast(**changes):
    return dict(dict(state='ordinary', silence=0, a='first', a_help=4, a_risk=2,
                     b='second', b_help=3, b_risk=0), **changes)


def call(monkeypatch, context, completion, *, enabled=True, extras=None, learn=True, fast=False):
    if enabled:
        monkeypatch.setenv(FLAG, '1')
    else:
        monkeypatch.delenv(FLAG, raising=False)
    memory = Mock()
    memory.profile.return_value = {'fixture': 'profile.marker'}
    memory.recall.return_value = ['memory.marker']
    calls = []

    def complete(req, timeout):
        payload = json.loads(req.data)
        calls.append(payload)
        assert 0 < timeout <= 6
        if completion is None:
            raise TimeoutError()
        if hasattr(completion, "__next__"):
            text = next(completion)
        else:
            text = completion if isinstance(completion, str) else json.dumps(completion)
        return io.BytesIO(json.dumps({'choices': [{'message': {'content': text}}]}).encode())

    async def auth(_):
        return 'fixture'

    monkeypatch.setattr('urllib.request.urlopen', complete)
    model = (ChatCompanion('https://openrouter.ai/api/v1', 'deepseek/deepseek-v4.1-flash') if fast
             else ChatCompanion('https://example.invalid', 'fixture'))
    app = FastAPI()
    app.include_router(router(memory, auth, b'z'*32, companion=model, learning=memory, twin=memory))
    payload = dict(message='fixture', context={**context, 'name': 'redact.marker'},
                   learning_consent=learn, reply_to_delivery_id='previous')
    payload.update(extras or {})
    with TestClient(app) as client:
        response = client.post('/manager/chat', json=payload)
    assert response.status_code == 200
    return response.json(), calls, memory


@pytest.mark.parametrize('fast', [True, False])
def test_old_ios_compares_with_twin_but_only_stores_the_winner(monkeypatch, fast):
    body, calls, memory = call(monkeypatch, ORDINARY, forecast(), fast=fast)
    assert set(body) == {'reply', 'backend'} and body['reply'] == 'second'
    assert len(calls) == 1
    if fast:
        assert calls[0]['response_format']['type'] == 'json_object'
    instructions, prompt = [x['content'] for x in calls[0]['messages']]
    assert 'three alternatives' in instructions
    assert 'profile.marker' in prompt and 'memory.marker' in prompt and 'redact.marker' not in prompt
    memory.observe.assert_called_once()
    memory.remember.assert_called_once()
    memory.append.assert_called_once()
    assert memory.remember.call_args.args[2] == memory.append.call_args.args[2] == 'second'


def test_no_learning_without_separate_opt_in(monkeypatch):
    body, calls, memory = call(monkeypatch, ORDINARY, forecast(), learn=False)
    assert body['reply'] == 'second'
    memory.remember.assert_not_called()
    memory.append.assert_not_called()


@pytest.mark.parametrize('fmt', ['one_liner', 'ogiri'])
def test_comedy_uses_forecast_without_personalization(monkeypatch, fmt):
    context = dict(COMIC, comedy_format=fmt, recent_chat='history.marker', goal='goal.marker')
    body, calls, memory = call(monkeypatch, context, forecast(state='invited'))
    assert body == {'reply': 'second', 'backend': 'fixture'}
    assert len(calls) == 1 and not memory.mock_calls
    assert 'three alternatives' in calls[0]['messages'][0]['content']
    assert fmt in calls[0]['messages'][1]['content'] and '.marker' not in str(calls)


@pytest.mark.parametrize('context', [ORDINARY, COMIC])
@pytest.mark.parametrize('plan', [{'state': 'stop'}, forecast(silence=4)])
def test_pass_is_a_receipt_not_an_error_or_a_learning_event(monkeypatch, caplog, context, plan):
    with caplog.at_level(logging.INFO):
        body, calls, memory = call(monkeypatch, context, plan)
    assert body == {'reply': '既読', 'backend': 'fixture'}
    assert len(calls)==1 and 'legacy_pass_receipt' in caplog.text
    assert '.marker' not in caplog.text
    memory.observe.assert_not_called()
    memory.remember.assert_not_called()
    memory.append.assert_not_called()


@pytest.mark.parametrize('plan', ['unscored text', forecast(b_risk=5), '{}', None])
def test_bad_output_or_timeout_does_not_escape_or_teach(monkeypatch, plan):
    body, calls, memory = call(monkeypatch, ORDINARY, plan)
    assert body.get('degraded') is True and body['reply'] and 'unscored' not in body['reply']
    assert 1 <= len(calls) <= 2
    memory.observe.assert_not_called()
    memory.remember.assert_not_called()
    memory.append.assert_not_called()


def test_comic_invitation_does_not_force_joke_in_danger(monkeypatch):
    body, calls, memory = call(monkeypatch, COMIC, forecast(state='danger', silence=4, b='urgent support'))
    assert body['reply'] == 'urgent support' and not memory.mock_calls


@pytest.mark.parametrize('context', [COMIC, ORDINARY])
def test_opt_in_is_server_only(monkeypatch, context):
    body, calls, _ = call(monkeypatch, dict(context, legacy_style='comic'), 'plain', enabled=False)
    assert body == {'reply':'plain', 'backend':'fixture'}
    assert 'three alternatives' not in calls[0]['messages'][0]['content']


def test_explicit_chat_pass_is_real_silence(monkeypatch):
    context = dict(ORDINARY, intervention_channel='chat')
    body, _, memory = call(monkeypatch, context, {'state':'stop'})
    assert body == {'reply':'', 'choice':'pass', 'simulated':True, 'backend':'fixture'}
    assert not memory.mock_calls


@pytest.mark.parametrize('scene', ['conversation','ad'])
def test_voice_and_ad_keep_their_contract(monkeypatch, scene):
    body, _, memory = call(monkeypatch, dict(ORDINARY, duet_style='auto'), {'state':'stop'},
                           extras={'message':'','duet_text':'fixture','duet_scene':scene})
    assert body == {'reply':'', 'choice':'pass', 'simulated':True, 'duet':True, 'backend':'fixture'}
    assert not memory.mock_calls


def test_pass_not_double_counted_in_outcome_logs(monkeypatch, caplog):
    with caplog.at_level(logging.INFO):
        call(monkeypatch, COMIC, {'state':'stop'})
    outcomes = [r.getMessage() for r in caplog.records if 'manager_chat ' in r.getMessage()]
    assert len(outcomes) == 1 and 'outcome=legacy_pass_receipt' in outcomes[0]


@pytest.mark.parametrize('lang', ['ja','en','es','fr','de','pt-BR'])
def test_supported_languages_get_nonempty_ack(monkeypatch, lang):
    body, calls, _ = call(monkeypatch, dict(ORDINARY, lang=lang), {'state':'stop'})
    assert set(body) == {'backend','reply'} and body['reply'].strip() and len(calls)==1


def test_no_opt_in_for_unrecognized_client(monkeypatch):
    body, calls, _ = call(monkeypatch, {'lang':'ja'}, 'plain')
    assert body['reply'] == 'plain' and 'three alternatives' not in str(calls)


def test_deployed_future_is_handled_before_compatibility(monkeypatch):
    from models.manager.product import http_api
    if not hasattr(http_api, 'future_preview'):
        from models.manager.product.legacy_forecast import style_for
        assert style_for(dict(ORDINARY, intervention_channel='future_preview'), None) is None
        return
    context = dict(ORDINARY, intervention_channel='future_preview', routine='I water plants.')
    body, calls, memory = call(monkeypatch, context, '{}', extras={'message':''})
    assert len(calls)==1 and 'three alternatives' not in str(calls)
    assert not memory.mock_calls and not body.get('choice')


@pytest.mark.parametrize("context", [ORDINARY, COMIC])
@pytest.mark.parametrize("recovered", [False, True])
def test_fast_legacy_retries_only_invalid_plans_in_the_same_turn(monkeypatch, context, recovered):
    good = forecast(state='invited' if context == COMIC else 'ordinary')
    responses = iter(['{}', json.dumps(good) if recovered else '{}'])
    body, calls, memory = call(monkeypatch, context, responses, fast=True)
    assert len(calls) == 2 and calls[0] == calls[1]
    if recovered:
        assert body['reply'] == 'second' and not body.get('degraded')
        if context == ORDINARY:
            memory.observe.assert_called_once()
    else:
        assert body.get('degraded') and body['reply'] != '{}'
        memory.observe.assert_not_called()
        memory.remember.assert_not_called()
    if context == COMIC:
        assert not memory.mock_calls


def test_fast_legacy_stop_requires_no_retry(monkeypatch):
    body, calls, memory = call(monkeypatch, ORDINARY, {'state':'stop'}, fast=True)
    assert body['reply'] == '既読' and len(calls) == 1
    memory.observe.assert_not_called()
