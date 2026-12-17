"""A-4: Production Stream Actuators for Bluesky ATProto & YouTube Live Chat.

Design invariants:
1. Shadow-mode default (`shadow_mode=True`): never dispatches unsolicited external posts.
2. Strict `no_send` restraint: never posts when Manager chooses `no_send`.
3. Per-surface length & rate-limit guards: Bluesky <= 300 chars, YouTube Live Chat <= 200 chars,
   configurable cooldown (`min_interval_s`) to prevent thread/chat flooding.
4. Zero-PII & zero-secret receipts: actor IDs are SHA-256 hashed; tokens never appear in receipts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import time
from typing import Any, Callable
import urllib.request

USER_AGENT = (
    'Mozilla/5.0 (compatible; Google-Agent; '
    '+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)'
)

HttpPostFn = Callable[[str, dict[str, Any], dict[str, str]], dict[str, Any]]


def _hash_actor(actor_id: str, *, length: int = 16) -> str:
    return hashlib.sha256(actor_id.encode('utf-8')).hexdigest()[:length]


def _default_http_post(url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
    merged_headers = {'Content-Type': 'application/json', 'User-Agent': USER_AGENT}
    merged_headers.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers=merged_headers,
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _truncate_text(text: str, max_chars: int) -> str:
    clean = ' '.join(str(text).split())
    if len(clean) <= max_chars:
        return clean
    return clean[: max(0, max_chars - 1)].rstrip() + '…'


@dataclass(frozen=True)
class ActuatorReceipt:
    surface: str
    actor_hash: str
    intervention_id: str
    shadow_mode: bool
    dispatched: bool
    skipped_reason: str | None
    external_id: str | None
    latency_ms: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class BlueskyATProtoActuator:
    """Bluesky ATProto actuator via `com.atproto.repo.createRecord` (or `atproto` SDK)."""

    MAX_CHARS = 300

    def __init__(
        self,
        *,
        pds_url: str = 'https://bsky.social',
        repo_did: str,
        access_jwt: str,
        shadow_mode: bool = True,
        min_interval_s: float = 30.0,
        http_post: HttpPostFn | None = None,
        clock: Callable[[], float] | None = None,
    ):
        self.pds_url = pds_url.rstrip('/')
        self.repo_did = str(repo_did)
        self._access_jwt = str(access_jwt)
        self.shadow_mode = bool(shadow_mode)
        self.min_interval_s = max(0.0, float(min_interval_s))
        self._http_post = http_post or _default_http_post
        self._clock = clock or time.monotonic
        self._last_dispatch_ts: float | None = None

    def dispatch(
        self,
        *,
        actor_id: str,
        intervention_id: str,
        text: str,
        reply_root: dict[str, str] | None = None,
        reply_parent: dict[str, str] | None = None,
        langs: tuple[str, ...] = ('en',),
    ) -> ActuatorReceipt:
        t0 = time.perf_counter()
        actor_hash = _hash_actor(actor_id)

        if intervention_id == 'no_send':
            return ActuatorReceipt(
                surface='bluesky_stream',
                actor_hash=actor_hash,
                intervention_id=intervention_id,
                shadow_mode=self.shadow_mode,
                dispatched=False,
                skipped_reason='no_send',
                external_id=None,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        if self.shadow_mode:
            return ActuatorReceipt(
                surface='bluesky_stream',
                actor_hash=actor_hash,
                intervention_id=intervention_id,
                shadow_mode=True,
                dispatched=False,
                skipped_reason='shadow_mode',
                external_id=None,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        now = self._clock()
        if self._last_dispatch_ts is not None and (now - self._last_dispatch_ts) < self.min_interval_s:
            return ActuatorReceipt(
                surface='bluesky_stream',
                actor_hash=actor_hash,
                intervention_id=intervention_id,
                shadow_mode=False,
                dispatched=False,
                skipped_reason='rate_limited',
                external_id=None,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        record: dict[str, Any] = {
            '$type': 'app.bsky.feed.post',
            'text': _truncate_text(text, self.MAX_CHARS),
            'createdAt': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            'langs': list(langs),
        }
        if reply_root and reply_parent:
            record['reply'] = {'root': dict(reply_root), 'parent': dict(reply_parent)}

        resp = self._http_post(
            f'{self.pds_url}/xrpc/com.atproto.repo.createRecord',
            {
                'repo': self.repo_did,
                'collection': 'app.bsky.feed.post',
                'record': record,
            },
            {'Authorization': f'Bearer {self._access_jwt}'},
        )
        self._last_dispatch_ts = now
        return ActuatorReceipt(
            surface='bluesky_stream',
            actor_hash=actor_hash,
            intervention_id=intervention_id,
            shadow_mode=False,
            dispatched=True,
            skipped_reason=None,
            external_id=str(resp.get('uri') or resp.get('cid') or ''),
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
        )


class YouTubeLiveChatActuator:
    """YouTube Data API v3 `liveChatMessages.insert` actuator."""

    MAX_CHARS = 200
    ENDPOINT = 'https://www.googleapis.com/youtube/v3/liveChat/messages?part=snippet'

    def __init__(
        self,
        *,
        live_chat_id: str,
        oauth_access_token: str,
        shadow_mode: bool = True,
        min_interval_s: float = 10.0,
        http_post: HttpPostFn | None = None,
        clock: Callable[[], float] | None = None,
    ):
        self.live_chat_id = str(live_chat_id)
        self._oauth_access_token = str(oauth_access_token)
        self.shadow_mode = bool(shadow_mode)
        self.min_interval_s = max(0.0, float(min_interval_s))
        self._http_post = http_post or _default_http_post
        self._clock = clock or time.monotonic
        self._last_dispatch_ts: float | None = None

    def dispatch(
        self,
        *,
        actor_id: str,
        intervention_id: str,
        text: str,
    ) -> ActuatorReceipt:
        t0 = time.perf_counter()
        actor_hash = _hash_actor(actor_id)

        if intervention_id == 'no_send':
            return ActuatorReceipt(
                surface='youtube_live',
                actor_hash=actor_hash,
                intervention_id=intervention_id,
                shadow_mode=self.shadow_mode,
                dispatched=False,
                skipped_reason='no_send',
                external_id=None,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        if self.shadow_mode:
            return ActuatorReceipt(
                surface='youtube_live',
                actor_hash=actor_hash,
                intervention_id=intervention_id,
                shadow_mode=True,
                dispatched=False,
                skipped_reason='shadow_mode',
                external_id=None,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        now = self._clock()
        if self._last_dispatch_ts is not None and (now - self._last_dispatch_ts) < self.min_interval_s:
            return ActuatorReceipt(
                surface='youtube_live',
                actor_hash=actor_hash,
                intervention_id=intervention_id,
                shadow_mode=False,
                dispatched=False,
                skipped_reason='rate_limited',
                external_id=None,
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        payload = {
            'snippet': {
                'liveChatId': self.live_chat_id,
                'type': 'textMessageEvent',
                'textMessageDetails': {
                    'messageText': _truncate_text(text, self.MAX_CHARS),
                },
            }
        }
        resp = self._http_post(
            self.ENDPOINT,
            payload,
            {'Authorization': f'Bearer {self._oauth_access_token}'},
        )
        self._last_dispatch_ts = now
        return ActuatorReceipt(
            surface='youtube_live',
            actor_hash=actor_hash,
            intervention_id=intervention_id,
            shadow_mode=False,
            dispatched=True,
            skipped_reason=None,
            external_id=str(resp.get('id') or ''),
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
        )
