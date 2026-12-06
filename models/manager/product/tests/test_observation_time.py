"""Observation timestamp parsing for /manager/observations.

The v13 iOS app (ManagerContract.swift) sends the key `at` as an ISO-8601
string. Before this, the route read only `observed_at`, so the app's body raised
KeyError inside the try. Because KeyError subclasses LookupError and the route
caught LookupError first, that became a 409 "sender assignment pending" instead
of a 422. These tests pin the correct contract: both keys accepted, both numeric
epoch and ISO-8601 accepted, and a missing timestamp defaults to now.
"""
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product.http_api import _observed_at, router
from models.manager.product.interventions import InterventionStore


def test_observed_at_iso_string_z_suffix():
    # 2026-12-06T09:30:00Z == 1796549400 (UTC)
    assert _observed_at({'at': '2026-12-06T09:30:00Z'}) == 1796549400.0


def test_observed_at_iso_string_offset():
    assert _observed_at({'observed_at': '2026-12-06T18:30:00+09:00'}) == 1796549400.0


def test_observed_at_numeric_epoch_both_keys():
    assert _observed_at({'observed_at': 1796549400}) == 1796549400.0
    assert _observed_at({'at': '1796549400'}) == 1796549400.0


def test_observed_at_missing_defaults_to_now():
    before = time.time()
    got = _observed_at({})
    assert before <= got <= time.time() + 1


def test_observed_at_invalid_raises_value_error():
    with pytest.raises(ValueError):
        _observed_at({'at': 'not-a-date'})


def _client(tmp_path):
    async def auth(request):
        return 'fixture-subject'
    candidates = [
        {'id': 'a', 'kind': 'reflection', 'text': 'fixture', 'probability': 0.5},
        {'id': 'b', 'kind': 'none', 'text': '', 'probability': 0.5},
    ]
    store = InterventionStore(str(tmp_path / 'fixture.db'), lambda _: candidates, draw=lambda: 0.1)
    app = FastAPI()
    app.include_router(router(store, auth, b'x' * 32))
    return TestClient(app)


def test_app_shape_at_key_is_accepted(tmp_path):
    """/manager/observations with the app's `at` ISO key succeeds (not 409/422)."""
    client = _client(tmp_path)
    decision = client.post('/manager/decisions', json={
        'delivery_id': '12345678-1234-1234-1234-123456789012',
        'context': {'time_band': 'day', 'language': 'en', 'desired_state': 'calm',
                    'source': 'daily_home'}}).json()
    body = {'delivery_id': decision['delivery_id'], 'event': 'saved',
            'at': '2026-12-06T09:30:00Z'}
    r = client.post('/manager/observations', json=body)
    assert r.status_code == 200, r.text
    assert r.json() == {'delivery_id': decision['delivery_id'], 'accepted': True}


def test_missing_delivery_id_is_422_not_409(tmp_path):
    """A KeyError must be 422, never the LookupError 409 branch."""
    client = _client(tmp_path)
    r = client.post('/manager/observations', json={'event': 'saved', 'at': '2026-12-06T09:30:00Z'})
    assert r.status_code == 422, r.text


def test_unknown_delivery_id_is_409(tmp_path):
    """A real missing case (LookupError from the store) still maps to 409."""
    client = _client(tmp_path)
    r = client.post('/manager/observations', json={
        'delivery_id': 'no-such-case', 'event': 'saved', 'at': '2026-12-06T09:30:00Z'})
    assert r.status_code == 409, r.text


def test_invalid_at_string_is_422(tmp_path):
    """A malformed `at` must be rejected, not silently replaced by now.

    main ignored `at` entirely (observed_at defaulted to time.time()), so the
    same request returned 200. Parsing `at` turns a bad timestamp into 422.
    """
    client = _client(tmp_path)
    decision = client.post('/manager/decisions', json={
        'delivery_id': '12345678-1234-1234-1234-123456789012',
        'context': {'time_band': 'day', 'language': 'en', 'desired_state': 'calm',
                    'source': 'daily_home'}}).json()
    r = client.post('/manager/observations', json={
        'delivery_id': decision['delivery_id'], 'event': 'saved', 'at': 'not-a-date'})
    assert r.status_code == 422, r.text
