"""ツインスコア (個別化スコア) エンドポイントの honesty gate テスト (#1708 A2)。

点数が出るのは scorer が配線され、かつ k >= K_min のときだけ。
それ以外は learning / pending を返し、スコアらしき値を一切含めない。
"""
import pytest
fastapi = pytest.importorskip('fastapi')
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product.http_api import router, INDIVIDUATION_MIN_ANSWERS
from models.manager.product.interventions import InterventionStore


def _client(tmp_path, scorer=None):
    async def auth(request):
        return request.headers.get('x-subj')
    store = InterventionStore(str(tmp_path / 'f.db'), lambda _: [], draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32, individuation_scorer=scorer))
    return TestClient(app)


def _answers(k):
    return {f'q{i}': [f'a{i}'] for i in range(k)}


H = {'x-subj': 'A'}


def test_learning_below_min_and_no_score_fields(tmp_path):
    c = _client(tmp_path)
    r = c.post('/manager/individuation', json={'answers': _answers(3)}, headers=H)
    assert r.status_code == 200
    body = r.json()
    assert body == {'status': 'learning', 'answered': 3, 'min': INDIVIDUATION_MIN_ANSWERS}
    assert 'score' not in body and 'accuracy' not in body


def test_pending_at_min_without_scorer(tmp_path):
    c = _client(tmp_path)
    r = c.post('/manager/individuation',
               json={'answers': _answers(INDIVIDUATION_MIN_ANSWERS)}, headers=H)
    assert r.status_code == 200
    body = r.json()
    assert body['status'] == 'pending'
    assert 'score' not in body


def test_measured_with_scorer(tmp_path):
    seen = []

    def scorer(owner, answers):
        seen.append((owner, len(answers)))
        return {'score': 0.5, 'n': 10}

    c = _client(tmp_path, scorer=scorer)
    r = c.post('/manager/individuation', json={'answers': _answers(12)}, headers=H)
    assert r.status_code == 200
    body = r.json()
    assert body['status'] == 'measured' and body['score'] == 0.5
    assert seen and seen[0][1] == 12  # scorer は実回答数を受け取る


def test_empty_and_blank_answers_do_not_count(tmp_path):
    c = _client(tmp_path)
    answers = {f'q{i}': [] for i in range(INDIVIDUATION_MIN_ANSWERS)}
    answers['q_extra'] = '   '
    r = c.post('/manager/individuation', json={'answers': answers}, headers=H)
    assert r.json()['status'] == 'learning'
    assert r.json()['answered'] == 0


def test_requires_auth_and_validates_body(tmp_path):
    c = _client(tmp_path)
    assert c.post('/manager/individuation', json={'answers': _answers(3)}).status_code == 401
    assert c.post('/manager/individuation', json={'answers': 'nope'}, headers=H).status_code == 422
