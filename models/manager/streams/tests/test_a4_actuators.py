"""TDD tests for A-4: Production Bluesky ATProto & YouTube Live Chat actuators."""
from __future__ import annotations

import unittest

from models.manager.streams.actuators import (
    BlueskyATProtoActuator,
    YouTubeLiveChatActuator,
)


class TestA4StreamActuators(unittest.TestCase):
    def test_bluesky_actuator_shadow_and_no_send_restraint(self):
        sent_requests: list[dict] = []

        def fake_post(url: str, payload: dict, headers: dict) -> dict:
            sent_requests.append({'url': url, 'payload': payload, 'headers': headers})
            return {'uri': 'at://did:plc:abc/app.bsky.feed.post/123', 'cid': 'bafy123'}

        # Shadow mode default: never posts externally.
        shadow_act = BlueskyATProtoActuator(
            pds_url='https://bsky.social',
            repo_did='did:plc:abc',
            access_jwt='secret-jwt-token',
            shadow_mode=True,
            http_post=fake_post,
        )
        r_shadow = shadow_act.dispatch(
            actor_id='alice.bsky.social',
            intervention_id='breath_reset',
            text='Take one slow breath.',
        )
        self.assertFalse(r_shadow.dispatched)
        self.assertTrue(r_shadow.shadow_mode)
        self.assertEqual(r_shadow.skipped_reason, 'shadow_mode')
        self.assertEqual(len(sent_requests), 0)

        # Live mode + no_send: must stay silent.
        live_act = BlueskyATProtoActuator(
            pds_url='https://bsky.social',
            repo_did='did:plc:abc',
            access_jwt='secret-jwt-token',
            shadow_mode=False,
            min_interval_s=0.0,
            http_post=fake_post,
        )
        r_pass = live_act.dispatch(
            actor_id='alice.bsky.social',
            intervention_id='no_send',
            text='Should not send',
        )
        self.assertFalse(r_pass.dispatched)
        self.assertEqual(r_pass.skipped_reason, 'no_send')
        self.assertEqual(len(sent_requests), 0)

    def test_bluesky_actuator_live_xrpc_post_and_rate_limit(self):
        sent_requests: list[dict] = []
        now_box = [1000.0]

        def fake_post(url: str, payload: dict, headers: dict) -> dict:
            sent_requests.append({'url': url, 'payload': payload, 'headers': headers})
            return {'uri': 'at://did:plc:abc/app.bsky.feed.post/999', 'cid': 'bafy999'}

        act = BlueskyATProtoActuator(
            pds_url='https://bsky.social',
            repo_did='did:plc:abc',
            access_jwt='secret-jwt-token',
            shadow_mode=False,
            min_interval_s=30.0,
            http_post=fake_post,
            clock=lambda: now_box[0],
        )
        r1 = act.dispatch(
            actor_id='alice.bsky.social',
            intervention_id='comedy_spark',
            text='A' * 350,  # exceeds 300-char Bluesky limit -> truncated safely
            reply_root={'uri': 'at://root', 'cid': 'cidroot'},
            reply_parent={'uri': 'at://parent', 'cid': 'cidparent'},
        )
        self.assertTrue(r1.dispatched)
        self.assertEqual(r1.external_id, 'at://did:plc:abc/app.bsky.feed.post/999')
        self.assertEqual(len(sent_requests), 1)
        self.assertIn('/xrpc/com.atproto.repo.createRecord', sent_requests[0]['url'])
        record = sent_requests[0]['payload']['record']
        self.assertEqual(record['$type'], 'app.bsky.feed.post')
        self.assertLessEqual(len(record['text']), 300)
        self.assertIn('reply', record)
        # Zero-PII & zero-secret check on receipt
        receipt_str = str(r1.to_dict())
        self.assertNotIn('alice.bsky.social', receipt_str)
        self.assertNotIn('secret-jwt-token', receipt_str)

        # Immediate second dispatch within cooldown -> rate-limited.
        now_box[0] = 1005.0
        r2 = act.dispatch(
            actor_id='alice.bsky.social',
            intervention_id='breath_reset',
            text='Second post too soon',
        )
        self.assertFalse(r2.dispatched)
        self.assertEqual(r2.skipped_reason, 'rate_limited')
        self.assertEqual(len(sent_requests), 1)

    def test_youtube_live_chat_actuator_live_insert_and_limits(self):
        sent_requests: list[dict] = []

        def fake_post(url: str, payload: dict, headers: dict) -> dict:
            sent_requests.append({'url': url, 'payload': payload, 'headers': headers})
            return {'id': 'LCC.test_msg_001'}

        yt = YouTubeLiveChatActuator(
            live_chat_id='Cg0KC2xpdmVfY2hhdF8x',
            oauth_access_token='yt-secret-token',
            shadow_mode=False,
            min_interval_s=0.0,
            http_post=fake_post,
        )
        r = yt.dispatch(
            actor_id='viewer_42',
            intervention_id='comedy_spark',
            text='B' * 250,  # exceeds 200-char YouTube Live Chat limit -> truncated
        )
        self.assertTrue(r.dispatched)
        self.assertEqual(r.external_id, 'LCC.test_msg_001')
        self.assertEqual(len(sent_requests), 1)
        self.assertIn('youtube/v3/liveChat/messages?part=snippet', sent_requests[0]['url'])
        msg_text = sent_requests[0]['payload']['snippet']['textMessageDetails']['messageText']
        self.assertLessEqual(len(msg_text), 200)
        self.assertNotIn('yt-secret-token', str(r.to_dict()))
        self.assertNotIn('viewer_42', str(r.to_dict()))


if __name__ == '__main__':
    unittest.main()
