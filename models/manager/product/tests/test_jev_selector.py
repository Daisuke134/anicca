"""JevSelector: typed candidate selection with weighted-draw fallback.

A local stub Decisions endpoint answers the typed choice question, so the
real store provably picks Jev's choice over the draw, falls back on endpoint
failure, and stops calling Jev once the daily cost cap is spent.
"""
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

from models.manager.product.interventions import InterventionStore, JevSelector

CALLS = []


class StubDecisions(BaseHTTPRequestHandler):
    pick = 'b'
    cost = 0.00003
    status = 200

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        CALLS.append(body)
        ids = list(body['questions']['pick']['criteria'])
        if self.status != 200:
            self.send_response(self.status)
            self.end_headers()
            return
        pick = self.pick if self.pick in ids else ids[0]
        probs = {i: 0.05 for i in ids}
        probs[pick] = 0.85
        out = json.dumps({'model': 'typesafe/jev-1.13-test',
                          'answers': {'pick': {'type': 'choice', 'choice': pick,
                                               'probabilities': probs, 'confidence': 0.7}},
                          'usage': {'input_tokens': 700, 'output_tokens': 0, 'cost': self.cost}}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *args):
        pass


def stub_url():
    server = HTTPServer(('127.0.0.1', 0), StubDecisions)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{server.server_port}'


CANDIDATES = [
    {'id': 'a', 'kind': 'reflection', 'text': 'How did this morning actually go?', 'probability': 0.7},
    {'id': 'b', 'kind': 'action', 'text': 'Open the curtains ten centimeters now.', 'probability': 0.2},
    {'id': 'none', 'kind': 'none', 'text': '', 'probability': 0.1},
]
CONTEXT = {'time_band': 'morning', 'language': 'en', 'desired_state': 'calm', 'source': 'daily_home'}


def make_store(tmp_path, cap=0.10, draw=lambda: 0.0):
    url = stub_url()
    selector = JevSelector(url, 'typesafe/jev-1.13', api_key='stub')
    store = InterventionStore(str(tmp_path / 'cases.db'), lambda context: list(CANDIDATES),
                              draw=draw, selector=selector, selector_daily_cap_usd=cap)
    return store, url


def test_jev_choice_overrides_draw(tmp_path):
    # draw=0.0 would pick candidate a; the stub picks b.
    StubDecisions.pick, StubDecisions.status = 'b', 200
    store, _ = make_store(tmp_path)
    result = store.decide('user-1', str(uuid.uuid4()), CONTEXT)
    assert result['chosen']['id'] == 'b'
    assert result['selection']['method'] == 'jev'
    assert result['selection']['jev_confidence'] == 0.7
    assert result['assigned_probability'] == 0.85  # Jev's calibrated probability, not the generator's 0.2
    assert result['send'] is True
    assert result['managerbench_case']['stimulus']['selection_reason'] == 'jev_choice'


def test_jev_failure_falls_back_to_draw(tmp_path):
    StubDecisions.status = 500
    store, _ = make_store(tmp_path)
    result = store.decide('user-2', str(uuid.uuid4()), CONTEXT)
    assert result['chosen']['id'] == 'a'  # draw=0.0
    assert result['selection']['method'] == 'weighted_draw'
    assert result['selection']['fallback_reason']
    assert result['managerbench_case']['stimulus']['selection_reason'] == 'model_generated_weighted_draw'
    StubDecisions.status = 200


def test_daily_cap_stops_jev_calls(tmp_path):
    StubDecisions.pick, StubDecisions.status = 'b', 200
    store, _ = make_store(tmp_path, cap=0.00001)  # one stub call ($0.00003) exceeds it
    before = len(CALLS)
    first = store.decide('user-3', str(uuid.uuid4()), CONTEXT)
    second = store.decide('user-3', str(uuid.uuid4()), CONTEXT)
    assert first['selection']['method'] == 'jev'
    assert second['selection']['method'] == 'weighted_draw'
    assert second['selection']['fallback_reason'] == 'daily_cap_reached'
    assert len(CALLS) == before + 1  # no second HTTP call once the cap is spent


def test_jev_none_pick_respected(tmp_path):
    StubDecisions.pick, StubDecisions.status = 'none', 200
    store, _ = make_store(tmp_path)
    result = store.decide('user-4', str(uuid.uuid4()), CONTEXT)
    assert result['chosen']['kind'] == 'none'
    assert result['send'] is False
    assert result['selection']['method'] == 'jev'
    StubDecisions.pick = 'b'


def test_idempotent_replay_makes_no_second_jev_call(tmp_path):
    StubDecisions.pick, StubDecisions.status = 'b', 200
    store, _ = make_store(tmp_path)
    decision_id = str(uuid.uuid4())
    before = len(CALLS)
    first = store.decide('user-5', decision_id, CONTEXT)
    again = store.decide('user-5', decision_id, CONTEXT)
    assert again == first
    assert len(CALLS) == before + 1


def test_push_decisions_path_uses_jev(tmp_path):
    # Production nudges go through /manager/push-decisions -> store.decide_push -> store.decide.
    # Prove the same Jev selection (and cap fallback) applies on that path.
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from models.manager.product.http_api import router
    StubDecisions.pick, StubDecisions.status = 'b', 200
    store, _ = make_store(tmp_path, cap=0.00002)

    async def app_auth(request):
        return 'app-user'

    async def sender_auth(request):
        return request.headers.get('authorization') == 'Bearer test-only'

    app = FastAPI()
    app.include_router(router(store, app_auth, b'x' * 32, sender_auth))
    client = TestClient(app)
    ctx = dict(CONTEXT, source='notification')

    def item(subject):
        return dict(subject=subject, delivery_id=str(uuid.uuid4()), context=ctx,
                    push_state=dict(profile={'goal': 'wake up'}, recent_reactions=[],
                                    local_day='2026-12-06', slot='09:00'))
    r = client.post('/manager/push-decisions', json={'decisions': [item('u1')]},
                    headers={'authorization': 'Bearer test-only'})
    assert r.status_code == 200, r.text
    rec = r.json()['decisions'][0]
    assert rec['selection']['method'] == 'jev'
    assert rec['chosen']['id'] == 'b'
    # second call exceeds the tiny daily cap: falls back to the weighted draw
    r2 = client.post('/manager/push-decisions', json={'decisions': [item('u2')]},
                     headers={'authorization': 'Bearer test-only'})
    assert r2.json()['decisions'][0]['selection']['method'] == 'weighted_draw'


def test_push_observations_records_delivered_for_sender_only(tmp_path):
    import hashlib, hmac, sqlite3, time
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from models.manager.product.http_api import router
    StubDecisions.pick, StubDecisions.status = 'b', 200
    store, _ = make_store(tmp_path)

    async def app_auth(request):
        return 'app-user'

    async def sender_auth(request):
        return request.headers.get('authorization') == 'Bearer test-only'
    app = FastAPI()
    app.include_router(router(store, app_auth, b'x' * 32, sender_auth))
    client = TestClient(app)
    hdr = {'authorization': 'Bearer test-only'}
    did = str(uuid.uuid4())
    item = dict(subject='u1', delivery_id=did, context=dict(CONTEXT, source='notification'),
                push_state=dict(profile={}, recent_reactions=[], local_day='2026-12-06', slot='09:00'))
    assert client.post('/manager/push-decisions', json={'decisions': [item]}, headers=hdr).status_code == 200
    ob = dict(subject='u1', delivery_id=did, event='notification_delivered', observed_at=time.time())
    assert client.post('/manager/push-observations', json=ob).status_code == 401
    assert client.post('/manager/push-observations', json=dict(ob, event='responded'), headers=hdr).status_code == 422
    assert client.post('/manager/push-observations', json=dict(ob, delivery_id=str(uuid.uuid4())), headers=hdr).status_code == 409
    assert client.post('/manager/push-observations', json=ob, headers=hdr).status_code == 200
    assert client.post('/manager/push-observations', json=ob, headers=hdr).status_code == 200
    owner = hmac.new(b'x' * 32, b'u1', hashlib.sha256).hexdigest()
    body = json.loads(sqlite3.connect(str(tmp_path / 'cases.db')).execute(
        'select body from cases where subject=? and id=?', (owner, did)).fetchone()[0])
    assert [o['event'] for o in body['observations']] == ['notification_delivered']
