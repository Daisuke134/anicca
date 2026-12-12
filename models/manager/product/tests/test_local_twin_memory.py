import os
from fastapi import FastAPI
from fastapi.testclient import TestClient


ANS = {
    'b5_e1': '5',
    'b5_e2': '1',
    'b5_a1': '3',
    'b5_a2': '3',
    'b5_c1': '2',
    'b5_c2': '4',
    'b5_n1': '1',
    'b5_n2': '5',
    'b5_o1': '4',
    'b5_o2': '2',
    'goal_text': 'wake up on time',
    'name': 'secret',
}


def _client(tmp_path, seen):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    from models.manager.product.twin_memory import LocalTwinMemory

    async def auth(request):
        return request.headers['x-subj']

    class Companion:
        model = 'fixture'

        def __call__(self, message, context):
            seen.append(dict(context))
            return 'ok'

    store = InterventionStore(str(tmp_path / 'f.db'), lambda _: [], draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(
        router(
            store,
            auth,
            b'x' * 32,
            companion=Companion(),
            twin=LocalTwinMemory.from_env(str(tmp_path / 'twin')),
        )
    )
    return TestClient(app)


def test_local_twin_http_crud_idempotent_and_isolated(tmp_path):
    seen = []
    c = _client(tmp_path, seen)
    A, B = {'x-subj': 'A'}, {'x-subj': 'B'}

    resp = c.post('/manager/twin', json={'answers': ANS}, headers=A)
    assert resp.status_code == 200
    body = resp.json()
    assert body['profiles'] == 1
    assert body['memories'] == 1
    assert body['profile']['big_five']['extraversion'] == 5.0
    assert 'name' not in str(body)

    # Idempotent profile update
    resp2 = c.post('/manager/twin', json={'answers': ANS}, headers=A)
    assert resp2.status_code == 200
    assert resp2.json()['profiles'] == 1

    # Read-back verification (used by InterviewView.swift syncTwin)
    rb_a = c.get('/manager/twin', headers=A)
    assert rb_a.status_code == 200
    assert rb_a.json()['profile']['big_five']['extraversion'] == 5.0
    assert rb_a.json()['memories'] == 1

    # Subject isolation
    rb_b = c.get('/manager/twin', headers=B)
    assert rb_b.status_code == 200
    assert rb_b.json()['profile'] is None
    assert rb_b.json()['memories'] == 0

    # Consent-gated chat memory recall
    c.post(
        '/manager/chat',
        json={'message': '猫の名前はミケ', 'learning_consent': True, 'context': {'b5_e1': '5'}},
        headers=A,
    )
    c.post('/manager/chat', json={'message': '猫の名前は?', 'context': {}}, headers=A)
    assert 'ミケ' in seen[-1].get('twin_memories', '')
    assert 'twin_profile' in seen[-1]

    c.post('/manager/chat', json={'message': '猫の名前は?', 'context': {}}, headers=B)
    assert 'ミケ' not in seen[-1].get('twin_memories', '')
    assert 'twin_profile' not in seen[-1]


def test_twin_from_env_defaults_to_available_and_respects_disable(tmp_path, monkeypatch):
    from models.manager.product.http_api import _twin_from_env
    from models.manager.product.twin_memory import LocalTwinMemory

    monkeypatch.setenv('MANAGER_TWIN_DIR', str(tmp_path / 'env_twin'))
    monkeypatch.delenv('MANAGER_TWIN_ENABLED', raising=False)
    twin = _twin_from_env()
    assert twin is not None

    monkeypatch.setenv('MANAGER_TWIN_ENABLED', 'local')
    twin_local = _twin_from_env()
    assert isinstance(twin_local, LocalTwinMemory)

    monkeypatch.setenv('MANAGER_TWIN_ENABLED', '0')
    assert _twin_from_env() is None
