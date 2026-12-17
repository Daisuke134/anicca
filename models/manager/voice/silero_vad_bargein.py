"""MIT Silero VAD v5 ONNX streaming barge-in detector for Anicca (R-08).

Adopts snakers4/silero-vad (MIT) per RULE FREE-OSS-FIRST:
- Verifies ONNX weights by pinned SHA-256 before loading (fail-closed).
- Single-thread CPU ONNX Runtime (~0.1ms/chunk) — negligible share of the
  R-08 2,000ms mic-to-playback SLO.
- Consecutive speech frame hysteresis avoids single-frame pop false barge-ins.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

SILERO_VAD_ONNX_URL = (
    "https://raw.githubusercontent.com/snakers4/silero-vad/master/src/silero_vad/data/silero_vad.onnx"
)
SILERO_VAD_ONNX_SHA256 = "f6f4407b41e05e277e7f5cfd9b9ae957b1dfe763c6076a934734c0b448e09b31"
SUPPORTED_SAMPLE_RATES = (8000, 16000)


@dataclass(frozen=True)
class VadFrameResult:
    speech_prob: float
    is_speech: bool
    consecutive_speech_frames: int
    consecutive_silence_frames: int
    barge_in_triggered: bool
    turn_end_triggered: bool


def verify_sha256(path: Path, expected_sha256: str = SILERO_VAD_ONNX_SHA256) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    digest = h.hexdigest()
    if digest.lower() != expected_sha256.lower():
        raise ValueError(f"SHA-256 mismatch for {path}: got {digest}, expected {expected_sha256}")
    return digest


class SileroVadBargeInDetector:
    """Streaming Silero VAD v5 wrapper with barge-in and end-of-turn hysteresis."""

    def __init__(
        self,
        model_path: Path,
        *,
        sample_rate: int = 16000,
        speech_threshold: float = 0.5,
        min_speech_frames_for_bargein: int = 3,
        min_silence_frames_for_turn_end: int = 10,
        expected_sha256: str | None = SILERO_VAD_ONNX_SHA256,
        intra_op_num_threads: int = 1,
    ) -> None:
        if sample_rate not in SUPPORTED_SAMPLE_RATES:
            raise ValueError(f"Unsupported sample_rate={sample_rate}; expected one of {SUPPORTED_SAMPLE_RATES}")
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"Silero VAD ONNX model not found: {self.model_path}")
        if expected_sha256 is not None:
            verify_sha256(self.model_path, expected_sha256)

        import onnxruntime as ort

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = intra_op_num_threads
        opts.inter_op_num_threads = 1
        self._session = ort.InferenceSession(
            str(self.model_path), sess_options=opts, providers=["CPUExecutionProvider"]
        )
        self.sample_rate = sample_rate
        self.chunk_samples = 512 if sample_rate == 16000 else 256
        self.context_samples = 64 if sample_rate == 16000 else 32
        self.speech_threshold = float(speech_threshold)
        self.min_speech_frames_for_bargein = int(min_speech_frames_for_bargein)
        self.min_silence_frames_for_turn_end = int(min_silence_frames_for_turn_end)
        self.reset()

    def reset(self) -> None:
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._context = np.zeros((1, self.context_samples), dtype=np.float32)
        self._sr = np.array(self.sample_rate, dtype=np.int64)
        self._consecutive_speech = 0
        self._consecutive_silence = 0
        self._had_speech = False

    def process_chunk(self, pcm_float32: np.ndarray) -> VadFrameResult:
        arr = np.asarray(pcm_float32, dtype=np.float32).reshape(-1)
        if arr.shape[0] != self.chunk_samples:
            raise ValueError(
                f"Expected {self.chunk_samples} samples for {self.sample_rate}Hz, got {arr.shape[0]}"
            )
        window = np.concatenate([self._context, arr.reshape(1, -1)], axis=1)
        out, self._state = self._session.run(
            None, {"input": window, "state": self._state, "sr": self._sr}
        )
        self._context = window[:, -self.context_samples :]
        prob = float(out[0][0])
        is_speech = prob >= self.speech_threshold

        if is_speech:
            self._consecutive_speech += 1
            self._consecutive_silence = 0
            self._had_speech = True
        else:
            self._consecutive_speech = 0
            self._consecutive_silence += 1

        barge_in = self._consecutive_speech >= self.min_speech_frames_for_bargein
        turn_end = self._had_speech and self._consecutive_silence >= self.min_silence_frames_for_turn_end
        return VadFrameResult(
            speech_prob=round(prob, 6),
            is_speech=is_speech,
            consecutive_speech_frames=self._consecutive_speech,
            consecutive_silence_frames=self._consecutive_silence,
            barge_in_triggered=barge_in,
            turn_end_triggered=turn_end,
        )
