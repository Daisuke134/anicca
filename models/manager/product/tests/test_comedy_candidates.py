"""L4 (anicca-ops #1564): comedy-form candidates go through the same store and selector as any nudge.

The candidates are original (written for this test, not taken from any show or
account). The LLM is a local stub, so this proves the plumbing only: comedy
candidates are accepted by validate_candidates, scored on the twin, selected
with a logged propensity, and carry the 'humor' kind into the outcome loop.
It says nothing about whether comedy nudges work.
"""
import json
import random
import threading
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

from models.manager.product.interventions import InterventionStore, TwinSimSelector

CANDS = [
    {'id': 'c1', 'kind': 'humor', 'text': 'お題:月曜朝の布団が言いそうなこと。「いま出たら寒いよ。お互いのために」', 'probability': 0.3},
    {'id': 'c2', 'kind': 'humor', 'text': "Today's prompt: what your alarm clock says at 6:59. 'Fine, I'll wait. I have all day. You do not.'", 'probability': 0.3},
    {'id': 'c3', 'kind': 'reflection', 'text': 'How did this morning actually go?', 'probability': 0.3},
    {'id': 'none', 'kind': 'none', 'text': '', 'probability': 0.1},
]
CTX = {'time_band': 'morning', 'language': 'ja', 'desired_state': 'calm', 'source': 'notification', 'region': 'JP',
       'synthetic_user': {'answer_ids': {'tone': ['gentle']}, 'answer_version': 4}}


class Stub(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers['Content-Length']))
        out = json.dumps({'model': 'stub', 'choices': [{'message': {'content': '{"c1": 8, "c2": 6, "c3": 4}'}}],
                          'usage': {'cost': 0}}).encode()
        self.send_response(200)
        self.send_header('Content-Length', str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def test_comedy_candidates_pass_through_selector(tmp_path):
    server = HTTPServer(('127.0.0.1', 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    sel = TwinSimSelector(f'http://127.0.0.1:{server.server_port}', 'stub', api_key='k',
                          rng=random.Random(7), explore=0.0)
    store = InterventionStore(str(tmp_path / 'c.db'), lambda c: [dict(x) for x in CANDS], draw=lambda: 0.0,
                              selector=sel, selector_daily_cap_usd=1.0)
    r = store.decide('u', str(uuid.uuid4()), CTX)
    s = r['selection']
    assert s['method'] == 'twin_sim' and r['chosen']['id'] in ('c1', 'c2', 'c3')
    assert set(s['twin_sim_scores']) == {'c1', 'c2', 'c3', 'none'} and s['twin_sim_scores']['none'] == 0.0 and 0 < s['propensity'] <= 1
    assert s['eligibility'] == {'c1': True, 'c2': True, 'c3': True, 'none': False}
    assert r['context']['region'] == 'JP'
    assert {c['kind'] for c in r['candidates']} >= {'humor', 'reflection'}
