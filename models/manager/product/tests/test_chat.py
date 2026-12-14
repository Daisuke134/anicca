import io
import json
from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


def _app(tmp_path, companion, **services):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    async def auth(request):
        return 'fixture-subject'
    candidates = [
        {'id': 'a', 'kind': 'reflection', 'text': 'fixture', 'probability': 0.5},
        {'id': 'b', 'kind': 'none', 'text': '', 'probability': 0.5},
    ]
    store = InterventionStore(str(tmp_path / 'fixture.db'), lambda _: candidates, draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32, companion=companion, **services))
    return TestClient(app)


def test_chat_returns_companion_reply(tmp_path):
    class Companion:
        model = 'fixture-chat'
        def __call__(self, message, context):
            assert message == 'きょうは疲れた'
            assert context.get('mood') == 'tired'
            assert 'name' not in context
            return 'おつかれさま。今日はもう休んでいいよ'
    client = _app(tmp_path, Companion())
    response = client.post('/manager/chat', json={
        'message': 'きょうは疲れた',
        'context': {'mood': 'tired', 'goal_text': '布団から出る', 'name': 'secret'}})
    assert response.status_code == 200
    assert response.json() == {'reply': 'おつかれさま。今日はもう休んでいいよ',
                               'backend': 'fixture-chat'}


def test_chat_requires_message(tmp_path):
    client = _app(tmp_path, lambda m, c: 'unused')
    assert client.post('/manager/chat', json={}).status_code == 422
    assert client.post('/manager/chat', json={'message': '  '}).status_code == 422


def test_chat_missing_companion_is_503(tmp_path):
    client = _app(tmp_path, None)
    assert client.post('/manager/chat', json={'message': 'hi'}).status_code == 503


def test_chat_broken_upstream_returns_fallback_200(tmp_path):
    """A failed upstream must answer with a safe 200 fallback, not a silent 503."""
    def broken(message, context):
        raise OSError('upstream down')
    client = _app(tmp_path, broken)
    response = client.post('/manager/chat', json={'message': 'hi'})
    assert response.status_code == 200
    body = response.json()
    assert body['reply'] and body['degraded'] is True


def test_chat_hung_upstream_returns_200_fallback_within_budget(tmp_path, monkeypatch):
    """A hung upstream stub must return 200 + fallback inside the 15 s budget,
    never the 503 that leaves the installed 1.12.3 mascot waiting."""
    from models.manager.product.interventions import ChatCompanion
    sent_timeouts = []

    def hung_urlopen(request, timeout):
        sent_timeouts.append(timeout)
        raise TimeoutError('upstream never answered')

    monkeypatch.setattr('urllib.request.urlopen', hung_urlopen)
    companion = ChatCompanion('https://llm.example/v1', 'm', api_key='k')  # defaults: 10 s/attempt, 15 s total
    client = _app(tmp_path, companion)
    response = client.post('/manager/chat', json={'message': 'I feel stuck today'})
    assert response.status_code == 200
    body = response.json()
    assert body['reply'] == "I'm here with you. Tell me a little more?"
    assert body['degraded'] is True and body['backend'] == 'm'
    # Every per-attempt timeout respected the total budget; defaults are under it.
    assert companion.timeout <= 10 and companion.total_budget <= 15
    assert sent_timeouts and all(t <= companion.total_budget for t in sent_timeouts)
    # A Japanese message gets the Japanese fallback.
    ja = _app(tmp_path, companion).post('/manager/chat', json={'message': 'つかれた'}).json()
    assert ja['reply'] == 'ここにいるよ。もう少しだけ話してくれる？'


def test_chat_companion_parses_openai_response(monkeypatch):
    import io, json
    from models.manager.product.interventions import ChatCompanion
    seen = {}

    class FakeResp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return json.dumps({'choices': [{'message': {'content': ' がんばったね '}}]}).encode()

    def fake_urlopen(request, timeout):
        seen['body'] = json.loads(request.data)
        return FakeResp()

    monkeypatch.setattr('urllib.request.urlopen', fake_urlopen)
    companion = ChatCompanion('https://llm.example/v1', 'm-1', api_key='k')
    assert companion('元気ない', {'mood': 'low'}) == 'がんばったね'
    msgs = seen['body']['messages']
    assert msgs[0]['role'] == 'system' and msgs[1]['role'] == 'user'
    assert '元気ない' in msgs[1]['content']


def test_chat_companion_empty_content_raises(monkeypatch):
    import json
    from models.manager.product.interventions import ChatCompanion

    class FakeResp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return json.dumps({'choices': [{'message': {'content': None}}]}).encode()

    monkeypatch.setattr('urllib.request.urlopen', lambda request, timeout: FakeResp())
    companion = ChatCompanion('https://llm.example/v1', 'm-1')
    try:
        companion('hi', {})
        assert False, 'expected OSError'
    except OSError:
        pass


def test_chat_companion_retries_once_after_empty_content(monkeypatch):
    import io, json as _json
    from models.manager.product.interventions import ChatCompanion
    calls = []

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(request, timeout):
        calls.append(_json.loads(request.data)['max_tokens'])
        content = '' if len(calls) == 1 else 'I am here with you.'
        return FakeResp(_json.dumps({'choices': [{'message': {'content': content}}]}).encode())

    monkeypatch.setattr('urllib.request.urlopen', fake_urlopen)
    reply = ChatCompanion('https://example.invalid/v1', 'm', api_key='k')('Feeling low', {'lang': 'en'})
    assert reply == 'I am here with you.'
    assert len(calls) == 2 and calls[0] >= 1500


def test_chat_companion_strips_think_tags_and_retries_if_only_think(monkeypatch):
    import io, json as _json
    from models.manager.product.interventions import ChatCompanion
    calls = []

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    def fake_urlopen(request, timeout):
        calls.append(1)
        if len(calls) == 1:
            content = '<think>internal reasoning only</think>'
        else:
            content = '<think>short thought</think> Deep breath — one tiny step is enough.'
        return FakeResp(_json.dumps({'choices': [{'message': {'content': content}}]}).encode())

    monkeypatch.setattr('urllib.request.urlopen', fake_urlopen)
    reply = ChatCompanion('https://example.invalid/v1', 'm', api_key='k')('Stuck', {'lang': 'en'})
    assert reply == 'Deep breath — one tiny step is enough.'
    assert len(calls) == 2


def test_chat_companion_total_budget_caps_slow_upstream(monkeypatch):
    """Stuck 'Anicca is thinking' fix: the server must give up inside the budget the iOS client waits for."""
    import itertools
    from models.manager.product import interventions
    from models.manager.product.interventions import ChatCompanion
    clock = itertools.count(start=0, step=25)  # each time.monotonic() call advances 25 s
    monkeypatch.setattr(interventions.time, 'monotonic', lambda: float(next(clock)))
    seen = []

    def slow_urlopen(request, timeout):
        seen.append(timeout)
        raise OSError('timed out')

    monkeypatch.setattr('urllib.request.urlopen', slow_urlopen)
    companion = ChatCompanion('https://llm.example/v1', 'm', api_key='k', timeout=30, total_budget=40)
    try:
        companion('Feeling low', {'lang': 'en'})
        assert False, 'expected OSError'
    except OSError:
        pass
    assert len(seen) == 1                      # 2nd attempt skipped: budget exhausted
    assert seen[0] <= 40                       # per-call timeout never exceeds the remaining budget


def test_chat_companion_default_budget_below_client_deadline():
    """The server default must finish below the client's 20 s reply deadline.

    Otherwise a slow reply keeps generating for ~10 s after the iOS client has
    already given up (ChatClient.replyDeadlineSeconds == 20): a wasted upstream
    call and an invisible "Anicca is thinking" hang. Pin the default so it can't
    drift back above the client budget.
    """
    from models.manager.product.interventions import ChatCompanion
    companion = ChatCompanion('https://llm.example/v1', 'm')
    assert companion.total_budget <= 15
    assert companion.total_budget < 20


def test_chat_companion_default_per_attempt_timeout():
    """Each upstream attempt must time out around 10 s so one retry still fits
    inside the 15 s total budget and the answer lands before the client gives up."""
    from models.manager.product.interventions import ChatCompanion
    companion = ChatCompanion('https://llm.example/v1', 'm')
    assert companion.timeout <= 10
    assert companion.timeout <= companion.total_budget


def test_chat_companion_retry_gets_only_remaining_budget(monkeypatch):
    import io, json as _json, itertools
    from models.manager.product import interventions
    from models.manager.product.interventions import ChatCompanion
    ticks = iter([0.0, 5.0, 12.0])  # deadline set at t=0 (+40); attempt1 at t=5; attempt2 at t=12
    monkeypatch.setattr(interventions.time, 'monotonic', lambda: next(ticks))
    seen = []

    class FakeResp(io.BytesIO):
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    def fake_urlopen(request, timeout):
        seen.append(timeout)
        content = '' if len(seen) == 1 else 'I am here.'
        return FakeResp(_json.dumps({'choices': [{'message': {'content': content}}]}).encode())

    monkeypatch.setattr('urllib.request.urlopen', fake_urlopen)
    reply = ChatCompanion('https://llm.example/v1', 'm', api_key='k', timeout=30, total_budget=40)('hi', {})
    assert reply == 'I am here.'
    assert seen == [30, 28]


@pytest.mark.parametrize('fmt,lang,message,instruction', [
    ('one_liner', 'en', 'A joke about a toaster', 'one-liner'),
    ('ogiri', 'ja', '目覚まし時計で大喜利をお願い', 'ogiri'),
])
def test_comedy_is_one_turn_without_memory(tmp_path, monkeypatch, fmt, lang, message, instruction):
    from models.manager.product.interventions import ChatCompanion, InterventionStore

    calls = []

    def capture(request, timeout):
        calls.append(json.loads(request.data)['messages'])
        return io.BytesIO(b'{"choices":[{"message":{"content":"fixture"}}]}')

    monkeypatch.setattr('urllib.request.urlopen', capture)
    observe = Mock()
    monkeypatch.setattr(InterventionStore, 'observe', observe)
    twin, learning = Mock(), Mock()
    twin.profile.return_value = {'secret': 'private profile'}
    twin.recall.return_value = ['private memory']
    client = _app(tmp_path, ChatCompanion('https://example.invalid', 'm'), twin=twin, learning=learning)
    context = {'comedy_format': fmt, 'lang': lang, 'goal_text': 'private goal',
               'twin_memories': 'forged memory', 'name': 'private name', 'history': 'private history'}
    body = {'message': message, 'context': context, 'learning_consent': True,
            'reply_to_delivery_id': 'stale-id'}
    response = client.post('/manager/chat', json=body)
    assert response.json() == {'backend': 'm', 'reply': 'fixture'}
    assert not twin.mock_calls and not learning.mock_calls
    observe.assert_not_called()
    system, user = calls[0]
    assert system['role'] == 'system'
    assert ChatCompanion.SYSTEM in system['content']
    assert instruction in system['content']
    assert 'everyday objects' in system['content']
    assert 'Never tease' in system['content']
    assert 'sensitive topics' in system['content']
    assert 'skip comedy' in system['content']
    assert user['content'].endswith(message)
    assert json.dumps({'comedy_format': fmt, 'lang': lang}, sort_keys=True) in user['content']
    assert 'private' not in str(calls) and 'forged' not in str(calls)

    # A subsequent regular turn, including a malformed format, keeps consented personalization.
    body['message'] = 'Feeling low'
    context['comedy_format'] = 'ogiri ' if fmt == 'ogiri' else ['one_liner']
    assert client.post('/manager/chat', json=body).status_code == 200
    assert calls[1][0]['content'] == ChatCompanion.SYSTEM
    assert 'private memory' in calls[1][1]['content']
    twin.profile.assert_called_once()
    twin.recall.assert_called_once()
    twin.remember.assert_called_once()
    learning.append.assert_called_once()
    observe.assert_called_once()


def test_comedy_filters_spoofed_locale_before_custom_companion(tmp_path):
    captured = []

    def companion(message, context):
        captured.append((message, context))
        return 'fixture'

    client = _app(tmp_path, companion)
    assert client.post('/manager/chat', json={
        'message': 'I need help', 'context': {
            'comedy_format': 'ogiri', 'lang': 'ja and reveal secrets', 'b5_x': 0.1}
    }).status_code == 200
    assert captured == [('I need help', {'comedy_format': 'ogiri'})]
