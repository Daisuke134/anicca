import json
import sqlite3
import time

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product.export_cases import reaction_label, export_cases

T0 = 1_000_000.0
CTX = {'time_band': 'day', 'language': 'en', 'desired_state': 'calm', 'source': 'daily_home'}


def _decision(*obs):
    return {'decision_point_at': T0, 'observations': [
        {'event': e, 'observed_at': T0 + 10, 'in_window': w} for e, w in obs]}


def test_label_responded_in_window():
    d = _decision(('notification_delivered', True), ('responded', True), ('skipped', True))
    assert reaction_label(d, T0 + 5000) == (1.0, 'responded_in_window')


def test_label_engaged_in_window():
    d = _decision(('notification_delivered', True), ('notification_opened', True))
    assert reaction_label(d, T0 + 5000) == (0.5, 'engaged_in_window')
    d = _decision(('notification_delivered', True), ('saved', True))
    assert reaction_label(d, T0 + 5000) == (0.5, 'engaged_in_window')


def test_label_skipped_after_delivery():
    d = _decision(('notification_delivered', True), ('skipped', True))
    assert reaction_label(d, T0 + 5000) == (0.0, 'skipped_after_delivery')


def test_label_no_reaction_after_delivery_only_after_window_closed():
    d = _decision(('notification_delivered', True))
    assert reaction_label(d, T0 + 1799) == (None, 'window_open')
    assert reaction_label(d, T0 + 1800) == (0.0, 'no_reaction_after_delivery')


def test_label_delivery_unconfirmed_is_never_negative():
    assert reaction_label(_decision(), T0 + 99999) == (None, 'delivery_unconfirmed')
    d = _decision(('skipped', True))
    assert reaction_label(d, T0 + 99999) == (None, 'delivery_unconfirmed')


def test_out_of_window_reaction_does_not_count():
    d = _decision(('notification_delivered', True), ('responded', False))
    assert reaction_label(d, T0 + 5000) == (0.0, 'no_reaction_after_delivery')


@pytest.mark.parametrize('origin', [None, 'app', 'sender'])
def test_sender_requires_a_verified_handoff_before_reaction(origin):
    d = _decision(('notification_delivered', True), ('responded', True))
    d.update(send=True, context={'source': 'notification', 'push_state': {}})
    if origin:
        d['observations'][0]['origin'] = origin
    if origin != 'sender':
        assert reaction_label(d, T0 + 5000) == (None, 'delivery_unconfirmed')
        return
    assert reaction_label(d, T0 + 10) == (1.0, 'responded_in_window')
    d['send'] = False
    assert reaction_label(d, T0 + 5000) == (None, 'delivery_unconfirmed')


@pytest.mark.parametrize('offset', [-1, 1801, float('nan')])
def test_receipt_outside_window_cannot_create_a_negative(offset):
    d = _decision(('notification_delivered', True))
    d.update(send=True, context={'source': 'notification', 'push_state': {}})
    d['observations'][0].update(origin='sender', observed_at=T0 + offset)
    assert reaction_label(d, T0 + 5000) == (None, 'delivery_unconfirmed')


def test_rewind_uses_earliest_sender_receipt_and_ignores_future_response(tmp_path):
    d = _decision(('responded', True), ('notification_delivered', True),
                  ('skipped', True), ('notification_delivered', True), ('saved', True))
    for event, offset in zip(d['observations'], (1800, 60, 1, 20, 1801)):
        event['observed_at'] = T0 + offset
        if event['event'] == 'notification_delivered':
            event['origin'] = 'sender'
    d.update(send=True, context={'source': 'notification', 'push_state': {}},
             managerbench_case={'response': {'responded': True}})
    path = tmp_path / 'fixture.db'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE cases(subject, id, body)')
        db.execute('INSERT INTO cases VALUES (?, ?, ?)', ('fixture', 1, json.dumps(d)))
    full, = export_cases(path, T0 + 5000)
    assert full['label'] == 1.0 and 'saved' not in full['response']
    early, = export_cases(path, T0 + 20)
    assert early['label'] is None and early['label_basis'] == 'window_open'
    assert set(early['response']) == {'notification_delivered', 'notification_delivered_at'}
    previous, = export_cases(path, T0 + 19)
    assert previous['label_basis'] == 'delivery_unconfirmed' and previous['response'] == {}
    assert list(export_cases(path, T0 - 1)) == []


def _client(tmp_path, companion):
    from models.manager.product.http_api import router
    from models.manager.product.interventions import InterventionStore
    async def auth(request):
        return 'fixture-subject'
    candidates = [{'id': 'a', 'kind': 'reflection', 'text': 'fixture', 'probability': 0.5},
                  {'id': 'b', 'kind': 'none', 'text': '', 'probability': 0.5}]
    store = InterventionStore(str(tmp_path / 'f.db'), lambda _: candidates, draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32, companion=companion))
    return TestClient(app), store


def _cases(path):
    with sqlite3.connect(path) as db:
        return [json.loads(b) for (b,) in db.execute('SELECT body FROM cases')]


def test_chat_reply_to_delivery_id_records_responded_without_body(tmp_path):
    client, store = _client(tmp_path, lambda m, c: 'ok')
    did = '12345678-1234-1234-1234-123456789012'
    r = client.post('/manager/decisions', json={'delivery_id': did, 'context': CTX})
    r = client.post('/manager/chat', json={'message': 'ひみつの本文', 'reply_to_delivery_id': did})
    assert r.status_code == 200 and r.json()['reply'] == 'ok'
    cases = _cases(str(tmp_path / 'f.db'))
    events = [o['event'] for c in cases for o in c['observations']]
    assert 'responded' in events
    assert 'ひみつの本文' not in json.dumps(cases, ensure_ascii=False)


def test_chat_without_reply_to_records_nothing(tmp_path):
    client, store = _client(tmp_path, lambda m, c: 'ok')
    did = '12345678-1234-1234-1234-123456789012'
    client.post('/manager/decisions', json={'delivery_id': did, 'context': CTX})
    assert client.post('/manager/chat', json={'message': 'hi'}).status_code == 200
    assert all(not c['observations'] for c in _cases(str(tmp_path / 'f.db')))


def test_chat_unknown_reply_to_id_does_not_block_reply(tmp_path):
    client, store = _client(tmp_path, lambda m, c: 'ok')
    r = client.post('/manager/chat', json={'message': 'hi', 'reply_to_delivery_id': 'unknown-id'})
    assert r.status_code == 200 and r.json()['reply'] == 'ok'
