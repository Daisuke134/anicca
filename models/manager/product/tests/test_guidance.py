"""Tests for models/manager/product/guidance.py (walking-guidance replies).

Geocoding is injected; no network. Covers intent detection, destination
extraction, relative-direction buckets, course-from-trail fallback,
session follow-up, arrival, and every honest fallback.
"""
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from models.manager.product import guidance


def fake_geocode(name):
    return {'宮下パーク': (35.6612, 139.7022), 'Shibuya Station': (35.6580, 139.7016)}.get(name)


def loc(lat, lon, heading=None, trail=None, age_s=5):
    from datetime import datetime, timezone, timedelta
    f = {'lat': lat, 'lon': lon,
         'received_at': (datetime.now(timezone.utc) - timedelta(seconds=age_s)).isoformat()}
    if heading is not None:
        f['heading'] = heading
    if trail is not None:
        f['trail'] = trail
    return f


class TestGuidance(unittest.TestCase):
    def setUp(self):
        guidance._sessions.clear()
        guidance._GEOCODE_CACHE.clear()

    def test_no_intent_returns_none(self):
        self.assertIsNone(guidance.maybe_reply('u1', 'こんにちは', loc(35.6566, 139.6990, 0),
                                               geocode=fake_geocode))

    def test_no_location_is_honest(self):
        r = guidance.maybe_reply('u1', '宮下パークまで歩いて案内して', {}, geocode=fake_geocode)
        self.assertIn('現在地', r)
        self.assertIn('常に', r)

    def test_unknown_destination_is_honest(self):
        r = guidance.maybe_reply('u1', 'ワケワカメ王国まで案内して', loc(35.6566, 139.6990, 0),
                                 geocode=fake_geocode)
        self.assertIn('見つからなかった', r)

    def test_first_ask_without_heading_defers_direction(self):
        r = guidance.maybe_reply('u1', '宮下パークまで歩いて案内して', loc(35.6566, 139.6990),
                                 geocode=fake_geocode)
        self.assertIn('宮下パーク', r)
        self.assertIn('次は?', r)  # asks to walk first, no invented direction

    def test_straight_when_heading_toward_destination(self):
        # destination is roughly north-east of the start; heading NE (~45deg)
        r = guidance.maybe_reply('u1', '宮下パークまで歩いて案内して', loc(35.6566, 139.6990, 45),
                                 geocode=fake_geocode)
        self.assertIn('まっすぐ', r)

    def test_right_when_destination_is_right(self):
        # heading south-west (225): destination NE is behind -> 戻る方向
        r = guidance.maybe_reply('u1', '宮下パークまで歩いて案内して', loc(35.6566, 139.6990, 225),
                                 geocode=fake_geocode)
        self.assertIn('戻る方向', r)
        # heading west (270): NE is to the right
        r = guidance.maybe_reply('u2', '宮下パークまで歩いて案内して', loc(35.6566, 139.6990, 270),
                                 geocode=fake_geocode)
        self.assertIn('右', r)

    def test_course_from_trail_when_no_heading(self):
        trail = [{'lat': 35.6560, 'lon': 139.6988}, {'lat': 35.6566, 'lon': 139.6990}]
        r = guidance.maybe_reply('u3', '宮下パークまで歩いて案内して',
                                 loc(35.6566, 139.6990, trail=trail), geocode=fake_geocode)
        self.assertIn('まっすぐ', r)

    def test_followup_uses_session(self):
        guidance.maybe_reply('u4', '宮下パークまで歩いて案内して', loc(35.6566, 139.6990, 45),
                             geocode=fake_geocode)
        r = guidance.maybe_reply('u4', '次はどう進めばいい?', loc(35.6586, 139.7004, 45),
                                 geocode=fake_geocode)
        self.assertIn('宮下パーク', r)
        self.assertIn('まっすぐ', r)

    def test_followup_without_session_falls_through(self):
        self.assertIsNone(guidance.maybe_reply('u9', '次はどう進めばいい?',
                                               loc(35.6586, 139.7004, 45), geocode=fake_geocode))

    def test_stale_location_is_honest(self):
        r = guidance.maybe_reply('u1', '宮下パークまで案内して', loc(35.6566, 139.6990, 45, age_s=600),
                                 geocode=fake_geocode)
        self.assertIn('古い', r)

    def test_arrival_clears_session(self):
        dest = fake_geocode('宮下パーク')
        r = guidance.maybe_reply('u5', '宮下パークまで案内して', loc(dest[0], dest[1], 45),
                                 geocode=fake_geocode)
        self.assertIn('到着', r)
        self.assertIsNone(guidance._session('u5'))

    def test_relative_buckets(self):
        self.assertEqual(guidance._relative_word(0), 'まっすぐ')
        self.assertEqual(guidance._relative_word(90), '右')
        self.assertEqual(guidance._relative_word(-90), '左')
        self.assertEqual(guidance._relative_word(180), '戻る方向')

    def test_other_subjects_never_share_sessions(self):
        guidance.maybe_reply('u6', '宮下パークまで案内して', loc(35.6566, 139.6990, 45),
                             geocode=fake_geocode)
        self.assertIsNone(guidance._session('someone-else'))


class TestHttpWiring(unittest.TestCase):
    """End-to-end: /manager/chat with a location attached answers guidance."""

    def setUp(self):
        guidance._sessions.clear()
        guidance._GEOCODE_CACHE.clear()

    def _client(self, tmp):
        from pathlib import Path
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from models.manager.product.http_api import router
        from models.manager.product.interventions import InterventionStore

        async def auth(request):
            return 'fixture-subject'
        candidates = [{'id': 'a', 'kind': 'none', 'text': '', 'probability': 1.0}]
        store = InterventionStore(str(Path(tmp) / 'fixture.db'), lambda _: candidates, draw=lambda: 0.1)
        app = FastAPI()
        app.include_router(router(store, auth, b'x' * 32, companion=lambda m, c: 'llm-reply'))
        return TestClient(app)

    def test_chat_with_location_and_intent_uses_guidance(self):
        import tempfile
        original = guidance._geocode
        guidance._geocode = fake_geocode  # no network in tests
        try:
            with tempfile.TemporaryDirectory() as tmp:
                client = self._client(tmp)
                resp = client.post('/manager/chat', json={
                    'message': '宮下パークまで歩いて案内して',
                    'context': {},
                    'location': loc(35.6566, 139.6990, 45),
                })
                self.assertEqual(resp.status_code, 200)
                data = resp.json()
                self.assertEqual(data['backend'], 'manager-guidance')
                self.assertIn('まっすぐ', data['reply'])
        finally:
            guidance._geocode = original

    def test_chat_without_location_still_uses_llm(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            client = self._client(tmp)
            resp = client.post('/manager/chat', json={'message': 'こんにちは', 'context': {}})
            self.assertEqual(resp.json()['reply'], 'llm-reply')


if __name__ == '__main__':
    unittest.main()
