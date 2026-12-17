import tempfile
import unittest
from pathlib import Path

import numpy as np

from models.manager.voice.silero_vad_bargein import (
    SILERO_VAD_ONNX_SHA256,
    SileroVadBargeInDetector,
    verify_sha256,
)

CACHED_MODEL = Path("/tmp/silero_test/silero_vad.onnx")


class SileroVadBargeInTests(unittest.TestCase):
    def test_verify_sha256_fails_closed_on_tampered_file(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "fake.onnx"
            p.write_bytes(b"not-a-real-model")
            with self.assertRaises(ValueError):
                verify_sha256(p, SILERO_VAD_ONNX_SHA256)

    @unittest.skipUnless(CACHED_MODEL.exists(), "requires downloaded silero_vad.onnx")
    def test_real_onnx_silence_never_triggers_false_bargein(self):
        det = SileroVadBargeInDetector(CACHED_MODEL, sample_rate=16000)
        silence = np.zeros(512, dtype=np.float32)
        for _ in range(10):
            res = det.process_chunk(silence)
            self.assertFalse(res.is_speech)
            self.assertFalse(res.barge_in_triggered)
            self.assertLess(res.speech_prob, 0.2)

    @unittest.skipUnless(CACHED_MODEL.exists(), "requires downloaded silero_vad.onnx")
    def test_rejects_wrong_chunk_length(self):
        det = SileroVadBargeInDetector(CACHED_MODEL, sample_rate=16000)
        with self.assertRaises(ValueError):
            det.process_chunk(np.zeros(256, dtype=np.float32))


if __name__ == "__main__":
    unittest.main()
