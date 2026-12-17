"""A-4: ASR -> Manager API -> Kokoro TTS (<2.0s SLO) Realtime Voice Pipeline.

Connects:
1. ASR callable (e.g., faster-whisper / Whisper) on 16kHz PCM audio.
2. Live Manager API (/v1/intervene + /v1/decisions) with zero-PII actor hashing.
3. Apache-2.0 Kokoro TTS (`hexgrad/kokoro`, 82M params) lazy adapter or injected TTS callable.
4. Immediate barge-in & `no_send` TTS suppression to prevent unwanted speech.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import time
from typing import Any, Callable
import urllib.request

USER_AGENT = (
    'Mozilla/5.0 (compatible; Google-Agent; '
    '+https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)'
)

ASRFn = Callable[[bytes], str]
TTSFn = Callable[[str, str], bytes]


def _hash_token(value: str, *, length: int = 16) -> str:
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:length]


def _post_json(url: str, payload: dict[str, Any], *, timeout_s: float = 5.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': USER_AGENT},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode('utf-8'))


def make_kokoro_tts_callable(*, lang_code: str = 'a') -> TTSFn:
    """Return a Kokoro-82M (Apache-2.0) TTS callable returning 16-bit PCM bytes."""

    def _synthesize(text: str, voice: str) -> bytes:
        try:
            import numpy as np
            from kokoro import KPipeline  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                'kokoro package is not installed; install `kokoro` (Apache-2.0) '
                'or inject a custom `tts_fn`.'
            ) from exc

        pipeline = KPipeline(lang_code=lang_code)
        chunks = []
        for _, _, audio in pipeline(text, voice=voice):
            pcm16 = (np.clip(audio, -1.0, 1.0) * 32767.0).astype('<i2').tobytes()
            chunks.append(pcm16)
        return b''.join(chunks)

    return _synthesize


@dataclass(frozen=True)
class VoiceTurnInput:
    actor_id: str
    audio_pcm: bytes
    suffering_state: str = 'rumination'
    candidate_interventions: tuple[str, ...] = ('breath_reset', 'cognitive_reframe', 'no_send')
    barge_in_detected: bool = False
    is_synthetic: bool = False
    seed: int = 42


@dataclass(frozen=True)
class VoicePipelineReceipt:
    case_id: str
    actor_hash: str
    chosen_action: str
    spoke: bool
    barge_in_detected: bool
    asr_ms: float
    manager_ms: float
    tts_ms: float
    total_e2e_ms: float
    slo_under_2000ms: bool
    audio_bytes_len: int
    journal_ok: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class RealtimeVoiceKokoroPipeline:
    """Closed-loop ASR -> Manager API -> Kokoro TTS pipeline with stage-wise latency tracking."""

    SLO_BUDGET_MS = 2000.0

    def __init__(
        self,
        *,
        manager_base_url: str,
        asr_fn: ASRFn,
        tts_fn: TTSFn | None = None,
        kokoro_voice: str = 'af_heart',
        kokoro_lang_code: str = 'a',
        owner: str = 'anicca-voice-kokoro',
        backend: str = 'prior',
    ):
        self.manager_base_url = manager_base_url.rstrip('/')
        self.asr_fn = asr_fn
        self.tts_fn = tts_fn or make_kokoro_tts_callable(lang_code=kokoro_lang_code)
        self.kokoro_voice = kokoro_voice
        self.owner = owner
        self.backend = backend

    def process_turn(self, turn: VoiceTurnInput) -> VoicePipelineReceipt:
        t_start = time.perf_counter()
        actor_hash = _hash_token(turn.actor_id)
        now_ts = time.time()
        case_id = f'voice-{actor_hash}-{int(now_ts * 1000)}-{turn.seed}'

        # 1. ASR stage
        t_asr0 = time.perf_counter()
        transcript = self.asr_fn(turn.audio_pcm)
        asr_ms = round((time.perf_counter() - t_asr0) * 1000.0, 3)

        # 2. Manager API /v1/intervene stage
        t_mgr0 = time.perf_counter()
        if turn.barge_in_detected:
            chosen_action = 'no_send'
            assigned_prob = 1.0
            intervention_text = ''
            cand_probs = {cid: (1.0 if cid == 'no_send' else 0.0) for cid in turn.candidate_interventions}
        else:
            intervene_resp = _post_json(
                f'{self.manager_base_url}/v1/intervene',
                {
                    'personal_history': {
                        'recency': 1,
                        'history': float(min(max(len(transcript), 1), 500)),
                        'mens': 0,
                        'womens': 1,
                        'zip_code': 'Urban',
                        'newbie': 0,
                        'channel': 'Phone',
                    },
                    'candidates': [
                        {'intervention_id': cid, 'arm': 'none' if cid == 'no_send' else 'womens_email'}
                        for cid in turn.candidate_interventions
                    ],
                    'backend': self.backend,
                    'seed': turn.seed,
                },
            )
            chosen_action = str(intervene_resp['chosen_intervention_id'])
            assigned_prob = float(intervene_resp['assigned_probability'])
            cand_probs = dict(intervene_resp.get('candidate_probabilities', {}))
            intervention_text = str(
                intervene_resp.get('intervention_text')
                or 'Take one slow breath and notice your shoulders drop.'
            )
        manager_ms = round((time.perf_counter() - t_mgr0) * 1000.0, 3)

        # 3. Kokoro TTS stage (suppressed on barge-in or no_send)
        spoke = False
        tts_ms = 0.0
        audio_bytes = b''
        if (not turn.barge_in_detected) and chosen_action != 'no_send':
            t_tts0 = time.perf_counter()
            audio_bytes = self.tts_fn(intervention_text, self.kokoro_voice)
            tts_ms = round((time.perf_counter() - t_tts0) * 1000.0, 3)
            spoke = len(audio_bytes) > 0

        total_e2e_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
        slo_ok = total_e2e_ms < self.SLO_BUDGET_MS

        # 4. Zero-PII v2 Decision Record journal
        record_id = hashlib.sha256(f'{case_id}:{chosen_action}:{turn.seed}'.encode('utf-8')).hexdigest()
        journal_resp = _post_json(
            f'{self.manager_base_url}/v1/decisions',
            {
                'owner': self.owner,
                'record_id': record_id,
                'record': {
                    'schema_version': 'v2',
                    'case_id': case_id,
                    'surface': 'voice',
                    'decision_point_at': now_ts,
                    'available': True,
                    'treatment_assigned': spoke,
                    'chosen_action_id': chosen_action,
                    'assigned_probability': assigned_prob,
                    'candidate_probabilities': cand_probs,
                    'suffering_state': turn.suffering_state,
                    'barge_in_detected': bool(turn.barge_in_detected),
                    'asr_ms': asr_ms,
                    'manager_ms': manager_ms,
                    'tts_ms': tts_ms,
                    'total_e2e_ms': total_e2e_ms,
                    'slo_under_2000ms': slo_ok,
                    'is_synthetic': bool(turn.is_synthetic),
                    'personal_history': {
                        'history_hash': _hash_token(f'{actor_hash}:{len(transcript)}', length=32),
                    },
                },
            },
        )

        return VoicePipelineReceipt(
            case_id=case_id,
            actor_hash=actor_hash,
            chosen_action=chosen_action,
            spoke=spoke,
            barge_in_detected=bool(turn.barge_in_detected),
            asr_ms=asr_ms,
            manager_ms=manager_ms,
            tts_ms=tts_ms,
            total_e2e_ms=total_e2e_ms,
            slo_under_2000ms=slo_ok,
            audio_bytes_len=len(audio_bytes),
            journal_ok=bool(journal_resp.get('ok', True)),
        )
