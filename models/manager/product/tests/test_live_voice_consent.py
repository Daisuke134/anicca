"""Explicit Live consent through the real FastAPI and SQLite paths; no provider."""
from contextlib import closing
import sqlite3
import unittest
import uuid

import httpx
from fastapi import FastAPI
from models.manager.product.http_api import router
from models.manager.product.live_voice_broker import CONSENT_VERSION
from models.manager.product.live_voice_consent import LiveVoiceConsentStore


class LiveConsentTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Shared real SQLite, with a fresh connection on each operation.
        self.db = f'file:live-consent-{uuid.uuid4().hex}?mode=memory&cache=shared'
        self.anchor = self.connect()
        self.addCleanup(self.anchor.close)
        self.store = LiveVoiceConsentStore(self.connect)
        self.path = '/manager/voice/live/consent'
        self.a = {'Authorization': 'Bearer a'}
        self.b = {'Authorization': 'Bearer b'}
        self.none = {'version': CONSENT_VERSION, 'granted': False, 'revision': None}

    def connect(self):
        return sqlite3.connect(self.db, uri=True)

    async def auth(self, req):
        return {'Bearer a': 'fixture-a', 'Bearer b': 'fixture-b'}.get(req.headers.get('authorization'))

    def client(self, enabled=True):
        app = FastAPI()
        extras = {'live_consent': self.store} if enabled else {}
        app.include_router(router(None, self.auth, b'x' * 32, **extras))
        return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://fixture.invalid')

    @staticmethod
    def change(granted, revision=None, **extra):
        return {'version': CONSENT_VERSION, 'granted': granted, 'expected_revision': revision, **extra}

    async def test_disabled_by_default_and_session_unchanged(self):
        async with self.client(False) as client:
            self.assertEqual((await client.get(self.path, headers=self.a)).status_code, 404)
            self.assertEqual((await client.post('/manager/voice/live/session', headers=self.a)).status_code, 503)

    async def test_authenticated_explicit_grant_revocation_and_no_cross_owner(self):
        async with self.client() as client:
            self.assertEqual((await client.get(self.path)).status_code, 401)
            self.assertEqual((await client.put(self.path, json=self.change(True))).status_code, 401)
            initial = await client.get(self.path, headers=self.a)
            self.assertEqual(initial.json(), self.none)
            self.assertEqual(initial.headers['cache-control'], 'private, no-store')
            grant = await client.put(self.path, headers=self.a, json=self.change(True))
            self.assertEqual(grant.status_code, 200)
            grant = grant.json()
            self.assertEqual(set(grant), {'version', 'granted', 'revision'})
            self.assertIs(grant['granted'], True)
            self.assertEqual((await client.get(self.path, headers={**self.b, 'X-Manager-Subject': 'fixture-a'})).json(), self.none)
            other = await client.put(self.path, headers=self.b, json=self.change(False, grant['revision']))
            self.assertEqual(other.status_code, 409)
            revoked = await client.put(self.path, headers=self.a, json=self.change(False, grant['revision']))
            self.assertEqual(revoked.status_code, 200)
            newer = revoked.json()
            self.assertIs(newer['granted'], False)
            self.assertNotEqual(newer['revision'], grant['revision'])
            stale = await client.put(self.path, headers=self.a, json=self.change(True, grant['revision']))
            self.assertEqual(stale.status_code, 409)
            self.assertEqual((await client.get(self.path, headers=self.a)).json(), newer)
        # A distinct store/connection must see saved state, with only the existing pseudonym.
        restarted = LiveVoiceConsentStore(self.connect)
        self.assertIsNot(restarted, self.store)
        with closing(self.connect()) as db:
            rows = db.execute('SELECT owner, version, granted FROM live_voice_consent').fetchall()
        self.assertEqual(len(rows), 1)
        self.assertRegex(rows[0][0], r'^[a-f0-9]{64}$')
        self.assertEqual(rows[0][1:], (CONSENT_VERSION, 0))
        self.assertEqual(restarted.read(rows[0][0]), newer)

    async def test_exact_affirmation_legacy_flags_and_malformed_body_do_not_mutate(self):
        async with self.client() as client:
            bad = [self.change(1), self.change(True, 'bad'),
                   self.change(True, owner='fixture-b'),
                   {**self.change(True), 'version': 'generic-ai'},
                   {'version': CONSENT_VERSION, 'allowed': True}]
            for value in bad:
                with self.subTest(value=value):
                    self.assertEqual((await client.put(self.path, headers=self.a, json=value)).status_code, 422)
            duplicate = b'{"version":"live-audio-v1","granted":false,"granted":true,"expected_revision":null}'
            self.assertEqual((await client.put(self.path, headers=self.a, content=duplicate)).status_code, 422)
            huge = await client.put(self.path, headers=self.a, content=b'x'*5000)
            self.assertEqual(huge.status_code, 413)
            self.assertEqual((await client.get(self.path, headers=self.a)).json(), self.none)

    async def test_stale_second_grant_can_never_overwrite_a_committed_consent(self):
        async with self.client() as client:
            self.assertEqual((await client.put(self.path, headers=self.a, json=self.change(True))).status_code, 200)
            other_store = LiveVoiceConsentStore(self.connect)
            with closing(self.connect()) as db:
                owner, before = db.execute('SELECT owner, revision FROM live_voice_consent').fetchone()
            # Two store instances emulate competing workers using really separate SQLite connections.
            self.assertIsNone(other_store.change(owner, CONSENT_VERSION, False, None))
            self.assertEqual(other_store.read(owner)['revision'], before)
            self.assertIs(other_store.read(owner)['granted'], True)

    async def test_storage_failure_is_sanitized_and_never_returns_a_grant(self):
        self.anchor.close()
        async with self.client() as client:
            for response in (await client.get(self.path, headers=self.a),
                             await client.put(self.path, headers=self.a, json=self.change(True))):
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json(), {'error': 'Live audio consent unavailable'})
