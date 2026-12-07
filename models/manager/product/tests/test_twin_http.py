import pytest
pytest.importorskip('mem0')
pytest.importorskip('fastembed')
from fastapi import FastAPI
from fastapi.testclient import TestClient

ANS = {'b5_e1': '5', 'b5_e2': '1', 'b5_a1': '3', 'b5_a2': '3', 'b5_c1': '2', 'b5_c2': '4',
       'b5_n1': '1', 'b5_n2': '5', 'b5_o1': '4', 'b5_o2': '2', 'goal_text': 'wake up', 'name': 'secret'}


def _client(tmp_path, subject_holder, seen):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    from models.manager.product.twin_memory import TwinMemory
    async def auth(request):
        return request.headers['x-subj']
    class Companion:
        model = 'fixture'
        def __call__(self, message, context):
            seen.append(dict(context))
            return 'ok'
    store = InterventionStore(str(tmp_path / 'f.db'), lambda _: [], draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32, companion=Companion(),
                              twin=TwinMemory.from_env(str(tmp_path / 'twin'))))
    return TestClient(app)


def test_twin_http_one_twin_per_subject_and_chat_uses_own_memory(tmp_path):
    seen = []
    c = _client(tmp_path, None, seen)
    A, B = {'x-subj': 'A'}, {'x-subj': 'B'}
    r = c.post('/manager/twin', json={'answers': ANS}, headers=A).json()
    assert r['profiles'] == 1 and r['profile']['big_five']['extraversion'] == 5.0
    assert 'name' not in str(r)
    assert c.post('/manager/twin', json={'answers': ANS}, headers=A).json()['profiles'] == 1
    assert c.get('/manager/twin', headers=B).json()['profile'] is None
    c.post('/manager/chat', json={'message': '猫の名前はミケ', 'learning_consent': True, 'context': {'b5_e1': '5'}}, headers=A)
    c.post('/manager/chat', json={'message': '猫の名前は?', 'context': {}}, headers=A)
    assert 'ミケ' in seen[-1].get('twin_memories', '')
    assert 'twin_profile' in seen[-1]
    c.post('/manager/chat', json={'message': '猫の名前は?', 'context': {}}, headers=B)
    assert 'ミケ' not in seen[-1].get('twin_memories', '')
    assert 'twin_profile' not in seen[-1]


def test_twin_forget_keeps_profile_and_new_consent_flag(tmp_path):
    seen = []
    c = _client(tmp_path, None, seen)
    A = {'x-subj': 'A'}
    c.post('/manager/twin', json={'answers': ANS}, headers=A)
    c.post('/manager/chat', json={'message': '猫の名前はミケ', 'twin_learning_consent': True, 'context': {}}, headers=A)
    assert c.get('/manager/twin', headers=A).json()['memories'] >= 2
    r = c.post('/manager/twin/forget', json={}, headers=A).json()
    assert r['forgotten'] >= 1 and r['profiles'] == 1 and r['memories'] == 1
