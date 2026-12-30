"""Exercise the proxy-authenticated routes with two synthetic subjects."""
import hmac
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from models.manager.product.habits import HabitInference, HabitStore
from models.manager.product.http_api import create_app
from models.manager.product.twin_memory import LocalTwinMemory


KEY = b'test-only-pseudonym-key-for-habits'
A, B = (hmac.new(KEY, s.encode(), 'sha256').hexdigest() for s in ('a', 'b'))
HEADERS = {'authorization': 'Bearer fixture', 'x-manager-subject': 'a'}


@pytest.fixture
def service(tmp_path):
    store = HabitStore(':memory:')
    habits = HabitInference('https://unused.invalid', 'fixture', store=store)
    habits.infer_and_store = Mock(return_value=[])
    twin = LocalTwinMemory(str(tmp_path / 'twin.sqlite'))
    app = create_app(str(tmp_path / 'manager'), KEY, 'fixture', twin=twin, habits=habits)
    with TestClient(app) as client:
        yield client, habits, twin
    store._conn.close()
    twin._conn.close()


@pytest.mark.parametrize('signals', [[{'source': s, 'text': 'fixture'}]
                                     for s in ('chat', 'voice', 'interview')] + [None])
def test_no_secondary_inference_or_partial_write(service, signals):
    client, habits, twin = service
    body = {'habit_signals': signals, 'answers': {'b5_e1': '5'},
            'memory_consent': False, 'habit_consent': True}
    assert client.post('/manager/twin', json=body).status_code == 401
    for payload in ({'habit_signals': signals}, body):
        assert client.post('/manager/twin', headers=HEADERS, json=payload).status_code == 403
    habits.infer_and_store.assert_not_called()
    assert twin.profile(A) is None
    assert client.post('/manager/twin', headers=HEADERS,
                       json={'answers': body['answers']}).status_code == 200


def test_delete_only_authenticated_subject_twice(service):
    client, habits, twin = service
    for owner in (A, B):
        habits.store.save(owner, [{'id': 'fixture'}])
        twin.create(owner, {'b5_e1': '5'})
    assert client.post('/manager/learning/delete').status_code == 401
    for _ in range(2):
        response = client.post('/manager/learning/delete', headers=HEADERS, json={'subject': 'b'})
        assert response.json() == {'deleted': True}
        assert habits.list(A) == [] and twin.profile(A) is None
        assert habits.list(B) == [{'id': 'fixture'}] and twin.profile(B) is not None


def test_storage_failure_does_not_acknowledge_deletion(service):
    client, habits, _ = service
    habits.store._conn.execute('DROP TABLE habits')
    assert client.post('/manager/learning/delete', headers=HEADERS).status_code == 503


def test_keyless_deletion_only_opens_existing_store(tmp_path, monkeypatch):
    from models.manager.product.http_api import app_from_env

    for key in ('MANAGER_LLM_API_KEY', 'OPENROUTER_API_KEY', 'MANAGER_LLM_BASE_URL'):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv('MANAGER_STORE_PATH', str(tmp_path / 'manager'))
    monkeypatch.setenv('MANAGER_PSEUDONYM_KEY', KEY.decode())
    monkeypatch.setenv('MANAGER_SERVICE_TOKEN', 'fixture')
    monkeypatch.setenv('MANAGER_TWIN_ENABLED', '0')
    path = tmp_path / 'manager.habits.sqlite'
    with TestClient(app_from_env()) as client:
        assert client.post('/manager/learning/delete', headers=HEADERS).status_code == 200
        assert not path.exists()
        store = HabitStore(str(path))
        store.save(A, [{'id': 'a'}])
        store.save(B, [{'id': 'b'}])
        assert client.get('/manager/twin', headers=HEADERS).status_code == 503
        assert client.post('/manager/learning/delete', headers=HEADERS).status_code == 200
        assert store.get(A) == [] and store.get(B) == [{'id': 'b'}]
        store._conn.close()
