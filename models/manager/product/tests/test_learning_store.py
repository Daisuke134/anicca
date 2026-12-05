import json
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product.learning_store import LearningStore, mask, RETENTION_SECONDS


def _client(tmp_path):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    async def auth(request):
        return 'fixture-subject'
    candidates = [{'id': 'a', 'kind': 'reflection', 'text': 'fixture', 'probability': 0.5},
                  {'id': 'b', 'kind': 'none', 'text': '', 'probability': 0.5}]
    store = InterventionStore(str(tmp_path / 'f.db'), lambda _: candidates, draw=lambda: 0.1)
    learning = LearningStore(str(tmp_path / 'learning.jsonl'))
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32, companion=lambda m, c: 'ok', learning=learning))
    return TestClient(app), learning


def _rows(path):
    import os
    if not os.path.exists(path):
        return []
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def test_no_consent_nothing_stored(tmp_path):
    client, learning = _client(tmp_path)
    r = client.post('/manager/chat', json={'message': 'hello'})
    assert r.status_code == 200
    assert _rows(learning.path) == []


def test_consent_stores_masked_exchange(tmp_path):
    client, learning = _client(tmp_path)
    r = client.post('/manager/chat', json={
        'message': 'mail me at test@example.com or call 090-1234-5678',
        'learning_consent': True, 'context': {'sleep': '5-7', 'goal_text': 'run'}})
    assert r.status_code == 200
    rows = _rows(learning.path)
    assert len(rows) == 1
    assert 'test@example.com' not in rows[0]['message']
    assert '090-1234-5678' not in rows[0]['message']
    assert rows[0]['reply'] == 'ok'
    assert rows[0]['tags'] == ['goal_text', 'sleep']
    assert len(rows[0]['owner']) == 64  # pseudonym hex only


def test_mask_failure_stores_nothing(tmp_path, monkeypatch):
    client, learning = _client(tmp_path)
    import models.manager.product.learning_store as mod
    monkeypatch.setattr(mod, 'mask', lambda t: None)
    # patch the reference http_api captured at call time (module attribute lookup)
    r = client.post('/manager/chat', json={'message': 'hi', 'learning_consent': True})
    assert r.status_code == 200 and r.json()['reply'] == 'ok'
    assert _rows(learning.path) == []


def test_retention_purge(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    old = time.time() - RETENTION_SECONDS - 100
    learning.append('o1', 'old', 'old', [], at=old)
    learning.append('o1', 'new', 'new', [])
    rows = _rows(learning.path)
    assert len(rows) == 1 and rows[0]['message'] == 'new'


def test_delete_removes_only_owner(tmp_path):
    learning = LearningStore(str(tmp_path / 'l.jsonl'))
    learning.append('o1', 'a', 'b', [])
    learning.append('o2', 'c', 'd', [])
    learning.delete('o1')
    rows = _rows(learning.path)
    assert len(rows) == 1 and rows[0]['owner'] == 'o2'


def test_delete_endpoint(tmp_path):
    client, learning = _client(tmp_path)
    client.post('/manager/chat', json={'message': 'hi', 'learning_consent': True})
    assert len(_rows(learning.path)) == 1
    r = client.post('/manager/learning/delete')
    assert r.status_code == 200
    assert _rows(learning.path) == []


def test_mask_unit():
    assert mask('plain text') == 'plain text'
    assert mask('a@b.co') == '[MASKED]'
    assert mask('see https://example.com/x') == 'see [MASKED]'
    assert mask(None) is None
