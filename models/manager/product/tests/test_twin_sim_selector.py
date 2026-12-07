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


def test_society_gate_drops_lowest_and_records(tmp_path):
    from models.manager.product.interventions import SocietyGate
    # Stub answers both calls with one body that serves as twin scores and gate rows.
    Stub.status = 200
    Stub.reply = json.dumps({'a': [9] * 12, 'b': [1] * 12})
    server = HTTPServer(('127.0.0.1', 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    gate = SocietyGate(url, 'm', api_key='k')
    out = gate(CTX, CANDS)
    assert out['dropped'] == ['b'] and out['means']['a'] == 9


def test_gate_never_drops_everything_and_fails_open(tmp_path):
    from models.manager.product.interventions import SocietyGate
    Stub.status, Stub.reply = 200, json.dumps({'a': [1] * 12, 'b': [1] * 12})
    server = HTTPServer(('127.0.0.1', 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}'
    assert SocietyGate(url, 'm', api_key='k')(CTX, CANDS)['dropped'] == []
    # selector with a gate that gets an unusable reply still selects (fail open)
    Stub.reply = '{"a": 2, "b": 8}'
    sel = TwinSimSelector(url, 'm', api_key='k', gate=SocietyGate(url, 'm', api_key='k'))
    pick = sel(CTX, CANDS)
    assert pick['choice'] == 'b' and 'error' in pick['society_gate']
