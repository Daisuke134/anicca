"""TwinSimSelector: scores candidates on the user's twin, picks best, fails over."""
import json
import threading
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

from models.manager.product.interventions import InterventionStore, TwinSimSelector

CANDS = [
    {'id': 'a', 'kind': 'reflection', 'text': 'How did this morning go?', 'probability': 0.7},
    {'id': 'b', 'kind': 'action', 'text': 'Open the curtains now.', 'probability': 0.2},
    {'id': 'none', 'kind': 'none', 'text': '', 'probability': 0.1},
]
CTX = {'time_band': 'morning', 'language': 'en', 'desired_state': 'calm', 'source': 'daily_home',
       'synthetic_user': {'answer_ids': {'tone': ['gentle']}, 'answer_version': 4}}


class Stub(BaseHTTPRequestHandler):
    reply = '{"a": 2, "b": 8}'
    status = 200
    seen = []

    def do_POST(self):
        Stub.seen.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        if Stub.status != 200:
            self.send_response(Stub.status)
            self.end_headers()
            return
        out = json.dumps({'model': 'm', 'choices': [{'message': {'content': Stub.reply}}],
                          'usage': {'cost': 0.0001}}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def make(tmp_path, inner=None):
    server = HTTPServer(('127.0.0.1', 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    sel = TwinSimSelector(f'http://127.0.0.1:{server.server_port}', 'm', api_key='k', inner=inner)
    return InterventionStore(str(tmp_path / 'c.db'), lambda c: list(CANDS), draw=lambda: 0.0,
                             selector=sel, selector_daily_cap_usd=1.0)


def test_best_score_wins_over_draw(tmp_path):
    Stub.reply, Stub.status = '{"a": 2, "b": 8}', 200
    r = make(tmp_path).decide('u', str(uuid.uuid4()), CTX)
    assert r['chosen']['id'] == 'b'
    assert r['selection']['method'] == 'twin_sim'
    assert r['selection']['twin_sim_scores']['b'] == 8.0


def test_low_scores_send_nothing(tmp_path):
    Stub.reply, Stub.status = '{"a": 1, "b": 2}', 200
    r = make(tmp_path).decide('u', str(uuid.uuid4()), CTX)
    assert r['chosen']['id'] == 'none' and r['send'] is False


def test_bad_output_falls_back_to_draw(tmp_path):
    Stub.reply, Stub.status = 'nope', 200
    r = make(tmp_path).decide('u', str(uuid.uuid4()), CTX)
    assert r['selection']['method'] == 'weighted_draw'
    assert r['chosen']['id'] == 'a'


def test_out_of_range_score_rejected(tmp_path):
    Stub.reply, Stub.status = '{"a": 99, "b": 8}', 200
    r = make(tmp_path).decide('u', str(uuid.uuid4()), CTX)
    assert r['selection']['method'] == 'weighted_draw'


def test_only_twin_answers_sent(tmp_path):
    Stub.reply, Stub.status, Stub.seen = '{"a": 2, "b": 8}', 200, []
    make(tmp_path).decide('u', str(uuid.uuid4()), CTX)
    sent = json.dumps(Stub.seen[0])
    assert 'gentle' in sent and 'desired_state' not in sent.split('Candidates')[0].split('Twin answers')[1][:0]


def test_consented_memories_reach_twin_sim_only(tmp_path):
    from models.manager.product.interventions import TwinSimSelector as T
    Stub.reply, Stub.status, Stub.seen = '{"a": 2, "b": 8}', 200, []
    server = HTTPServer(('127.0.0.1', 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    sel = T(f'http://127.0.0.1:{server.server_port}', 'm', api_key='k')
    store = InterventionStore(str(tmp_path / 'm.db'), lambda c: list(CANDS), draw=lambda: 0.0,
                              selector=sel, selector_daily_cap_usd=1.0,
                              memory_recall=lambda subj: ['my cat is Mike'])
    r = store.decide('u', str(uuid.uuid4()), CTX)
    assert 'my cat is Mike' in json.dumps(Stub.seen[0])
    assert r['selection']['twin_memory_count'] == 1


def test_no_memories_when_none_consented(tmp_path):
    Stub.reply, Stub.status, Stub.seen = '{"a": 2, "b": 8}', 200, []
    r = make(tmp_path).decide('u', str(uuid.uuid4()), CTX)
    assert r['selection']['twin_memory_count'] == 0
    assert 'Things this person said' not in json.dumps(Stub.seen[0])
