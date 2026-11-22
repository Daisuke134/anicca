import uuid
from fastapi.testclient import TestClient
from models.manager.product.http_api import create_app
from models.manager.product.tests.test_model_words import Generator, context


def test_guest_context_replay_and_auth_boundary(tmp_path):
    generator = Generator()
    client = TestClient(create_app(str(tmp_path / 'cases.db'), b'x'*32, 'service', generator))
    body = {'guest_id': str(uuid.uuid4()), 'delivery_id': str(uuid.uuid4()), 'context': context()}
    response = client.post('/manager/guest/decisions', json=body)
    assert response.status_code == 200
    decision = response.json()
    assert decision['generator_model'] == 'fixture-model'
    assert generator.context['synthetic_user'] == context()['synthetic_user']
    assert decision['managerbench_case']['stimulus']['text'] == decision['chosen']['text']
    assert client.post('/manager/guest/decisions', json=body).json() == decision
    assert client.post('/manager/decisions', json=body).status_code == 401
    assert client.delete('/manager/evidence').status_code == 401


def test_guest_limit_survives_app_restart_and_identity_rotation(tmp_path):
    path = str(tmp_path / 'cases.db')
    for index in range(11):
        client = TestClient(create_app(path, b'x'*32, 'service', Generator()))
        response = client.post('/manager/guest/decisions', json={
            'guest_id': str(uuid.uuid4()), 'delivery_id': str(uuid.uuid4()), 'context': context()})
        assert response.status_code == (200 if index < 10 else 429)


def test_guest_rejects_bad_identity_and_notification_context(tmp_path):
    client = TestClient(create_app(str(tmp_path / 'cases.db'), b'x'*32, 'service', Generator()))
    body = {'guest_id': 'account', 'delivery_id': str(uuid.uuid4()), 'context': context()}
    assert client.post('/manager/guest/decisions', json=body).status_code == 422
    body['guest_id'] = str(uuid.uuid4())
    body['context']['source'] = 'notification'
    assert client.post('/manager/guest/decisions', json=body).status_code == 422


def test_guest_chat_http_to_committed_home_word(tmp_path, monkeypatch):
    from models.manager.product.tests.test_llm_generator import stub_url, WORDS
    from models.manager.product.interventions import ChatLLMGenerator
    import secrets
    monkeypatch.setattr(secrets.SystemRandom, 'random', lambda self: .1)
    client = TestClient(create_app(str(tmp_path / 'cases.db'), b'x'*32, 'service',
                                  ChatLLMGenerator(stub_url(), 'stub-model')))
    for state in ('calm', 'confidence'):
        ctx = context()
        ctx['desired_state'] = state
        ctx['synthetic_user']['answer_ids']['desired_state'] = [state]
        response = client.post('/manager/guest/decisions', json={
            'guest_id': str(uuid.uuid4()), 'delivery_id': str(uuid.uuid4()), 'context': ctx})
        assert response.status_code == 200
        decision = response.json()
        assert decision['send'] is True
        assert decision['chosen']['text'] == WORDS[state]
        assert decision['managerbench_case']['stimulus']['text'] == WORDS[state]


def test_guest_failure_and_body_limit(tmp_path):
    client = TestClient(create_app(str(tmp_path / 'cases.db'), b'x'*32, 'service'))
    assert client.post('/manager/guest/decisions', content='x'*16385).status_code == 413
    assert client.post('/manager/guest/decisions', json=[]).status_code == 422
    assert client.post('/manager/guest/decisions', json={
        'guest_id': str(uuid.uuid4()), 'delivery_id': str(uuid.uuid4()), 'context': context()
    }).status_code == 503


def test_guests_cannot_replay_another_guests_assignment(tmp_path):
    generator = Generator()
    client = TestClient(create_app(str(tmp_path / 'cases.db'), b'x'*32, 'service', generator))
    delivery = str(uuid.uuid4())
    results = []
    for state in ('calm', 'confidence'):
        ctx = context()
        ctx['desired_state'] = state
        ctx['synthetic_user']['answer_ids']['desired_state'] = [state]
        result = client.post('/manager/guest/decisions', json={
            'guest_id': str(uuid.uuid4()), 'delivery_id': delivery, 'context': ctx})
        assert result.status_code == 200
        assert generator.context['desired_state'] == state
        results.append(result.json()['managerbench_case']['person_id'])
    assert results[0] != results[1]
