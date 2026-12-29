"""Sender budgets and authenticated APNs handoff, without network or delivery."""
import io
import json
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from models.manager.product import http_api, interventions as m

ID = "de722ac1-388e-40aa-bb83-eaf3a05f11a4"
ITEM = dict(subject="owner", delivery_id=ID,
            context=dict(source="notification", language="en", time_band="day", desired_state="calm"),
            push_state=dict(profile={}, recent_reactions=[], local_day="2026-12-27", slot="09:00"))
ROWS = [dict(id="a", kind="action", text="Take a breath before you answer.", probability=0.9),
        dict(id="b", kind="none", text="", probability=0.1)]
AUTH = {"authorization": "fixture-sender"}
BASE = "https://openrouter.ai/api/v1"


def client_for(tmp_path, generate, selector=None):
    async def app_auth(request):
        return "owner"

    async def sender_auth(request):
        return request.headers.get("authorization") == AUTH["authorization"]

    store = m.InterventionStore(tmp_path / "d.db", generate, draw=lambda: 0, selector=selector,
                                selector_daily_cap_usd=0.1)
    app = FastAPI()
    app.include_router(http_api.router(store, app_auth, b"x" * 32, sender_auth))
    return TestClient(app), store


def decide(client):
    return client.post("/manager/push-decisions", json={"decisions": [ITEM]}, headers=AUTH)


def response(rows):
    content = json.dumps({"candidates": rows})
    return io.BytesIO(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


def test_generator_and_selector_share_deadline(tmp_path, monkeypatch, capsys):
    elapsed = [0]
    monkeypatch.setattr(m, "time", SimpleNamespace(monotonic=lambda: elapsed[0]))
    calls = []

    def send(request, timeout):
        calls.append((json.loads(request.data), timeout))
        if len(calls) == 1:
            elapsed[0] += 8
            return response(ROWS)
        raise TimeoutError

    monkeypatch.setattr(m.urllib.request, "urlopen", send)
    gen = m.ChatLLMGenerator(BASE, "deepseek/deepseek-v4.1-flash")
    selector = m.JevSelector("https://example.invalid", "test", "test")
    _, store = client_for(tmp_path, gen, selector)
    saved = store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"])
    assert saved["selection"] == {"method": "weighted_draw", "fallback_reason": "TimeoutError"}
    assert [t for _, t in calls] == [12, 4]
    assert calls[0][0]["reasoning"] == {"effort": "none"}
    assert calls[0][0]["response_format"] == {"type": "json_object"}
    assert store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"]) == saved
    assert len(calls) == 2
    output = capsys.readouterr().out
    assert ID not in output and ROWS[0]["text"] not in output


def test_expired_generation_does_not_repair_or_start_selector(tmp_path, monkeypatch):
    now = [0]
    monkeypatch.setattr(m, "time", SimpleNamespace(monotonic=lambda: now[0]))
    calls = []

    def slow(request, timeout):
        calls.append(timeout)
        now[0] += 12.1
        return response([])

    monkeypatch.setattr(m.urllib.request, "urlopen", slow)
    _, store = client_for(tmp_path, m.ChatLLMGenerator(BASE, "unlisted"))
    with pytest.raises(TimeoutError):
        store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"])
    assert len(calls) == 1
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM cases").fetchone()[0] == 0


def test_expired_dispatch_and_busy_db_fail_closed(tmp_path, monkeypatch):
    calls = []
    client, store = client_for(tmp_path, lambda _: calls.append(None) or ROWS)
    monkeypatch.setattr(http_api, "PUSH_REPLY_SECONDS", 1.05, raising=False)
    with store.connect() as lock:
        lock.execute("BEGIN IMMEDIATE")
        assert decide(client).status_code == 503
    assert not calls
    assert decide(client).status_code == 200


def test_only_sender_receipt_has_origin(tmp_path):
    client, store = client_for(tmp_path, lambda _: ROWS)
    decision = decide(client).json()["decisions"][0]
    event = dict(delivery_id=ID, event="notification_delivered",
                 observed_at=decision["decision_point_at"] + 1)
    assert client.post("/manager/observations", json=dict(event, origin="sender")).status_code == 200
    with store.connect() as db:
        def observed():
            return json.loads(db.execute("SELECT body FROM cases").fetchone()[0])["observations"]
        assert "origin" not in observed()[0]
        for _ in range(2):
            assert client.post("/manager/push-observations", headers=AUTH,
                               json=dict(event, subject=ITEM["subject"])).status_code == 200
        assert [o.get("origin") for o in observed()] == [None, "sender"]


def test_late_valid_generation_cannot_create_assignment(tmp_path, monkeypatch):
    now = [0]
    monkeypatch.setattr(m, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def generate(_):
        now[0] += 12.1
        return ROWS

    _, store = client_for(tmp_path, generate)
    with pytest.raises(TimeoutError):
        store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"])
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM cases").fetchone()[0] == 0


def test_late_selector_preserves_expense_but_uses_local_draw(tmp_path, monkeypatch):
    now = [0]
    monkeypatch.setattr(m, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def pick(*_):
        now[0] = 12.1
        return dict(choice="b", model="test", probabilities=None, confidence=None, cost_usd=0.01)

    _, store = client_for(tmp_path, lambda _: ROWS, pick)
    result = store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"])
    assert result["selection"]["method"] == "weighted_draw"
    assert result["chosen"]["id"] == "a"
    with store.connect() as db:
        assert db.execute("SELECT sum(cost_usd) FROM selector_spend").fetchone()[0] == 0.01


def test_past_reply_deadline_commits_only_the_charge(tmp_path, monkeypatch):
    now = [0]
    monkeypatch.setattr(m, "time", SimpleNamespace(monotonic=lambda: now[0]))
    picks = []

    def pick(*_):
        picks.append(1)
        now[0] = 13.1
        return dict(choice="b", model="test", probabilities=None, confidence=None, cost_usd=0.01)

    _, store = client_for(tmp_path, lambda _: ROWS, pick)
    with pytest.raises(TimeoutError):
        store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"])
    with store.connect() as db:
        assert db.execute("SELECT count(*) FROM cases").fetchone()[0] == 0
        assert db.execute("SELECT sum(cost_usd) FROM selector_spend").fetchone()[0] == 0.01
    saved = store.decide_push("owner", ID, ITEM["context"], ITEM["push_state"])
    assert saved["selection"]["method"] == "weighted_draw"
    assert len(picks) == 1
