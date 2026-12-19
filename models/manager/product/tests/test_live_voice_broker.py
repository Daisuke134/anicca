"""Offline coverage for GPT-Live signaling; all SDP, control and HTTP calls are fixtures."""
from contextlib import contextmanager
import io
import json
from pathlib import Path
import unittest

from models.manager.product.live_voice_broker import (
    CONSENT_VERSION, GatedLiveVoice, Lease, OpenAILiveClient, VoiceError,
)


AUDIO = 'v=0\r\nm=audio 9 UDP/TLS/RTP/SAVPF 111\r\nm=application 9 UDP/DTLS/SCTP webrtc-datachannel\r\n'
OFFER = {'offer_sdp': AUDIO, 'locale': 'ja', 'consent_version': CONSENT_VERSION}


class FakeProvider:
    def __init__(self, *, fail=False, answer=AUDIO):
        self.creates = 0
        self.fail = fail
        self.answer = answer

    def create(self, sdp):
        self.creates += 1
        if self.fail:
            raise VoiceError(502)
        return 'synthetic-opaque-session', self.answer


class FakeControls:
    def __init__(self, *, deny=None, expiry=140, arm=True, begin=True):
        self.deny = deny
        self.lease = Lease('synthetic-lease', expiry)
        self.arm_result = arm
        self.begin_result = begin
        self.begins = []
        self.reservations = []
        self.arms = []
        self.aborts = []

    def reserve(self, owner, version, max_seconds):
        self.reservations.append((owner, version, max_seconds))
        if self.deny:
            raise VoiceError(self.deny)
        return self.lease

    def begin(self, lease):
        self.begins.append(lease)
        return self.begin_result

    def arm(self, lease, session):
        self.arms.append((lease, session))
        return self.arm_result

    def abort(self, lease, session):
        self.aborts.append((lease, session))


class LiveVoiceBrokerTest(unittest.TestCase):
    def test_rejects_video_empty_sdp_unknown_locale_and_missing_disclosure_before_reserve(self):
        bad = [{**OFFER, 'offer_sdp': ''}, {**OFFER, 'offer_sdp': 'v=0\n' + 'x' * 70000},
               {**OFFER, 'offer_sdp': AUDIO + 'm=video 9 UDP/TLS/RTP/SAVPF 98\r\n'},
               {**OFFER, 'locale': {'not': 'a string'}}, {**OFFER, 'owner': 'not authoritative'},
               {**OFFER, 'consent_version': 'generic-ai'}]
        controls, provider = FakeControls(), FakeProvider()
        broker = GatedLiveVoice(provider, controls, now=lambda: 100)
        for body in bad:
            with self.subTest(keys=sorted(body.keys())):
                with self.assertRaises(VoiceError):
                    broker.start('authenticated owner', body)
        self.assertEqual(controls.reservations, [])
        self.assertEqual(provider.creates, 0)

    def test_server_scoped_absent_consent_and_budget_exhausted_do_not_hit_provider(self):
        for denial in (403, 429, 503):
            controls, provider = FakeControls(deny=denial), FakeProvider()
            with self.assertRaises(VoiceError) as ctx:
                GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
            self.assertEqual(ctx.exception.status, denial)
            self.assertEqual(provider.creates, 0)
            self.assertEqual(controls.reservations, [('authenticated owner', CONSENT_VERSION, 60)])

    def test_rejects_missing_expired_or_unbounded_authoritative_reservation(self):
        for expiry in (100, 161, float('inf')):
            controls, provider = FakeControls(expiry=expiry), FakeProvider()
            with self.assertRaises(VoiceError):
                GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
            self.assertEqual(provider.creates, 0)

    def test_reservation_revoked_after_reserve_never_starts_provider(self):
        for allowed, status in ((False, 403), (None, 503), (1, 503)):
            with self.subTest(allowed=allowed):
                controls, provider = FakeControls(begin=allowed), FakeProvider()
                with self.assertRaises(VoiceError) as ctx:
                    GatedLiveVoice(provider, controls, now=lambda: 100).start('owner', OFFER)
                self.assertEqual(ctx.exception.status, status)
                self.assertEqual(provider.creates, 0)
                self.assertEqual(controls.begins, [controls.lease])
                self.assertFalse(controls.arms)

    def test_old_control_or_expiry_during_renewal_is_fail_closed(self):
        for missing in (True, False):
            with self.subTest(missing=missing):
                now = [100]
                controls, provider = FakeControls(), FakeProvider()
                def late(_lease):
                    now[0] = 141
                    return True
                controls.begin = None if missing else late
                with self.assertRaises(VoiceError) as ctx:
                    GatedLiveVoice(provider, controls, now=lambda: now[0]).start('owner', OFFER)
                self.assertEqual(ctx.exception.status, 503)
                self.assertEqual(provider.creates, 0)
                self.assertEqual(controls.aborts, [(controls.lease, None)])

    def test_provider_answer_is_returned_only_after_watchdog_is_armed(self):
        controls, provider = FakeControls(), FakeProvider()
        answer = GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
        self.assertEqual(answer, {'answer_sdp': AUDIO, 'session_id': 'synthetic-opaque-session'})
        self.assertEqual(controls.begins, [controls.lease])
        self.assertEqual(controls.arms, [(controls.lease, 'synthetic-opaque-session')])
        self.assertEqual(provider.creates, 1)
        self.assertFalse(controls.aborts)

    def test_revocation_or_invalid_answer_after_creation_does_not_release_sdp(self):
        for offer_answer, arm in ((AUDIO, False), ('invalid answer', True)):
            controls, provider = FakeControls(arm=arm), FakeProvider(answer=offer_answer)
            with self.assertRaises(VoiceError):
                GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
            self.assertEqual(controls.aborts, [(controls.lease, 'synthetic-opaque-session')])
            self.assertEqual(provider.creates, 1)

    def test_unconfirmed_provider_start_retains_reservation_without_retry(self):
        controls, provider = FakeControls(), FakeProvider(fail=True)
        with self.assertRaises(VoiceError):
            GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
        self.assertEqual(controls.aborts, [(controls.lease, None)])
        self.assertEqual(provider.creates, 1)

    def test_gpt_live_real_wire_shape_and_no_storage_or_tools(self):
        seen = []
        @contextmanager
        def fake_open(req, timeout):
            seen.append((req, timeout))
            response = io.BytesIO(json.dumps({'session': {'id': 'synthetic-id'},
                                              'transport': {'type': 'webrtc', 'sdp': AUDIO}}).encode())
            response.status = 201
            yield response
        creates = OpenAILiveClient('fixture-key', open_request=fake_open)
        self.assertEqual(creates.create(AUDIO), ('synthetic-id', AUDIO))
        self.assertEqual(len(seen), 1)
        request, timeout = seen[0]
        self.assertEqual(timeout, 8)
        self.assertEqual(request.full_url, 'https://api.openai.com/v1/live/sessions')
        self.assertEqual(request.get_header('Content-type'), 'application/json')
        self.assertEqual(request.get_header('Authorization'), 'Bearer fixture-key')
        payload = json.loads(request.data)
        self.assertEqual(payload['transport'], {'type': 'webrtc', 'sdp': AUDIO})
        self.assertEqual(payload['session']['model'], 'gpt-live-1.2')
        self.assertFalse(payload['session']['store'])
        self.assertEqual(payload['session']['delegation'], {'type': 'client'})
        self.assertNotIn('input', payload['session'])
        self.assertNotIn('turn_detection', payload['session'])

    def test_malformed_success_transports_still_abort_exact_provider_session(self):
        for transport in (None, {}, {'type': 'sip', 'sdp': AUDIO}, {'type': 'webrtc'}):
            with self.subTest(transport=transport):
                @contextmanager
                def fake_open(req, timeout):
                    response = io.BytesIO(json.dumps({
                        'session': {'id': 'synthetic-known-session'},
                        'transport': transport,
                    }).encode())
                    response.status = 201
                    yield response
                controls = FakeControls()
                provider = OpenAILiveClient('fixture-key', open_request=fake_open)
                with self.assertRaises(VoiceError) as ctx:
                    GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
                self.assertEqual(controls.aborts, [(controls.lease, 'synthetic-known-session')])
                self.assertFalse(controls.arms)
                self.assertEqual(ctx.exception.status, 502)

    def test_missing_provider_id_never_arms_and_stays_unconfirmed(self):
        for upstream_id in ('', None, 'bad\nvalue'):
            with self.subTest(upstream_id=upstream_id):
                provider = FakeProvider()
                provider.create = lambda _sdp: (upstream_id, AUDIO)
                controls = FakeControls()
                with self.assertRaises(VoiceError) as ctx:
                    GatedLiveVoice(provider, controls, now=lambda: 100).start('authenticated owner', OFFER)
                self.assertEqual(ctx.exception.status, 502)
                self.assertEqual(controls.aborts, [(controls.lease, None)])
                self.assertFalse(controls.arms)

    def test_gateway_allows_only_authenticated_route_and_makes_one_attempt(self):
        path = (Path(__file__).resolve().parents[4] /
                'products/anicca-products/apps/api/src/routes/manager.js')
        gateway = path.read_text()
        self.assertIn("'/voice/live/session': ['POST', '/voice/live/session']", gateway)
        self.assertLess(gateway.index('const user = await authenticate(req, res)'),
                        gateway.index('const liveVoice = req.path'))
        self.assertIn('const attempts = liveVoice ? 1 : 2', gateway)
        self.assertIn("'X-Manager-Subject': String(user.sub)", gateway)
        self.assertIn("res.set('Cache-Control', 'private, no-store')", gateway)


if __name__ == '__main__':
    unittest.main()
