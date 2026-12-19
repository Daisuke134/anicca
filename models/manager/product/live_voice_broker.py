"""GPT-Live WebRTC signaling. Never carry or log media, transcripts, or keys.

No production router constructs this broker. Enablement requires an approved
durable VoiceControls implementation, separate purpose-specific consent,
atomic billing admission, and a provider-sideband stop watchdog.
"""
from dataclasses import dataclass
from http.client import HTTPException
import json
import math
import time
import urllib.error
import urllib.request

CONSENT_VERSION = 'live-audio-v1'
DEFAULT_LOCALES = frozenset({'ja', 'en', 'es', 'fr', 'de', 'pt-BR'})
_MODEL = 'gpt-live-1.2'
_ORIGIN = 'https://api.openai.com/v1/live/sessions'
_MAX_BYTES = 65536
_MAX_SECONDS = 60
_SUPPORTED_MEDIA = frozenset({'audio', 'application'})
_PROMPT = ('You are Anicca, a supportive, non-clinical conversation partner. '
           'Reply briefly in the language the person speaks, and follow any language switch. '
           'Do not claim to be a clinician or emergency service.')


class VoiceError(Exception):
    def __init__(self, status: int):
        self.status = status


@dataclass(frozen=True)
class Lease:
    """Opaque durable control reference plus reserved deadline in epoch seconds."""
    reference: str
    expires_at: float


def _sdp(value):
    if not isinstance(value, str):
        raise VoiceError(422)
    try:
        size = len(value.encode('utf-8'))
    except UnicodeError as exc:
        raise VoiceError(422) from exc
    if not 1 <= size <= _MAX_BYTES or '\x00' in value:
        raise VoiceError(422)
    lines = value.splitlines()
    if not lines or lines[0] != 'v=0':
        raise VoiceError(422)
    media = []
    for line in lines:
        if line.startswith('m='):
            parts = line[2:].split()
            if len(parts) < 4 or parts[0] not in _SUPPORTED_MEDIA:
                raise VoiceError(422)
            media.append(parts[0])
            if parts[0] == 'audio' and parts[1] == '0':
                raise VoiceError(422)
    if media.count('audio') != 1 or media.count('application') > 1:
        raise VoiceError(422)
    return value


def client_offer(body):
    if not isinstance(body, dict) or set(body) != {'offer_sdp', 'locale', 'consent_version'}:
        raise VoiceError(422)
    if body['consent_version'] != CONSENT_VERSION:
        raise VoiceError(403)
    locale = body['locale']
    if not isinstance(locale, str) or locale not in DEFAULT_LOCALES:
        raise VoiceError(422)
    return _sdp(body['offer_sdp'])


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _provider_id(value):
    # Opaque provider ID: preserve unchanged, never accept controls or whitespace.
    return (isinstance(value, str) and 0 < len(value) <= 256
            and value.isascii() and value.isprintable() and not any(c.isspace() for c in value))


class OpenAILiveClient:
    def __init__(self, project_key, *, open_request=None):
        if not isinstance(project_key, str) or not project_key.strip():
            raise ValueError('server-side Live project key required')
        self._key = project_key
        self._open = open_request or urllib.request.build_opener(_NoRedirect).open

    def create(self, sdp):
        body = {'session': {'model': _MODEL, 'store': False,
                            'instructions': _PROMPT, 'delegation': {'type': 'client'}},
                'transport': {'type': 'webrtc', 'sdp': sdp}}
        request = urllib.request.Request(
            _ORIGIN, json.dumps(body).encode(),
            {'Authorization': 'Bearer ' + self._key, 'Content-Type': 'application/json',
             'Accept': 'application/json'},
            method='POST')
        # Do not retry: session creation can be billable even if a reply is lost.
        try:
            with self._open(request, timeout=8) as response:
                if response.status != 201:
                    raise VoiceError(502)
                raw = response.read(_MAX_BYTES + 4097)
            if len(raw) > _MAX_BYTES + 4096:
                raise VoiceError(502)
            result = json.loads(raw)
            session_id = result['session']['id']
            if not _provider_id(session_id):
                raise VoiceError(502)
            transport = result.get('transport')
            if not isinstance(transport, dict) or transport.get('type') != 'webrtc':
                # We received a real provider ID; retain it for stop/reconcile even
                # when the success envelope is invalid. Never release an SDP.
                return session_id, None
            # The SDP answer is returned only after the watchdog is armed.
            return session_id, transport.get('sdp')
        except (OSError, HTTPException, KeyError, TypeError, ValueError) as exc:
            # Do not propagate raw provider messages or credentials to logs/UI.
            raise VoiceError(502) from None


class GatedLiveVoice:
    """Signal only after trusted consent and cost enforcement are available.

    controls.reserve(owner, consent_version, max_seconds) MUST atomically
      enforce versioned server-owned affirmative consent, revocation state,
      one active session per subject, and funded worst-case account/global
      caps; it returns a durable finite lease or raises a sanitized
      VoiceError(403/429/503). A request flag alone is never permission.
    controls.begin(lease) MUST atomically recheck the reserved subject, current
      affirmative consent revision, and reservation/deadline immediately before
      provider creation. A one-use durable transition records possible exposure.
      True means admission, False means revoked/denied, and missing or non-bool
      results fail closed. Admission is not proof that the provider started.
    controls.arm(lease, provider_id) MUST recheck the same consent/reservation
      and arm an enforced provider-sideband stop by lease expiry or on
      revocation. It returns True only after readback. Merely scheduling an
      in-process or client timer is not sufficient for deployment.
    controls.abort(lease, provider_id) MUST stop known sessions (even if arm
      failed) and keep unconfirmed startup costs reserved for reconciliation;
      it receives None if there is no known provider ID; only its own durable
      state may prove that creation was never admitted.
    """
    def __init__(self, provider, controls, *, now=time.time):
        self._provider = provider
        self._controls = controls
        self._now = now

    def start(self, owner, body):
        sdp = client_offer(body)
        lease = self._controls.reserve(owner, CONSENT_VERSION, _MAX_SECONDS)
        if lease is None:
            raise VoiceError(403)
        session_id = None
        try:
            if (not isinstance(lease, Lease) or not isinstance(lease.reference, str)
                    or not lease.reference or type(lease.expires_at) not in (int, float)
                    or not math.isfinite(lease.expires_at)
                    or not 0 < lease.expires_at - self._now() <= _MAX_SECONDS):
                raise VoiceError(503)
            begin = getattr(self._controls, 'begin', None)
            if not callable(begin):
                raise VoiceError(503)
            admitted = begin(lease)
            if admitted is False:
                raise VoiceError(403)
            if admitted is not True or self._now() >= lease.expires_at:
                raise VoiceError(503)
            upstream_id, answer = self._provider.create(sdp)
            if not _provider_id(upstream_id):
                raise VoiceError(502)
            session_id = upstream_id
            try:
                answer = _sdp(answer)
            except VoiceError:
                raise VoiceError(502) from None
            if not (self._now() < lease.expires_at and self._controls.arm(lease, session_id) is True):
                raise VoiceError(403)
            if self._now() >= lease.expires_at:
                raise VoiceError(503)
            return {'answer_sdp': answer, 'session_id': session_id}
        except Exception as exc:
            self._controls.abort(lease, session_id)
            if isinstance(exc, VoiceError):
                raise
            raise VoiceError(503) from None
