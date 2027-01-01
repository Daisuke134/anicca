import argparse
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import verify_manager_step6 as step6

class VerifierTests(unittest.TestCase):
    def test_full_immutable_pins(self):
        self.assertEqual(step6.pin("a"*40), "a"*40)
        for invalid in ("main", "a"*39, "-a"*20, "A"*40):
            with self.subTest(invalid=invalid), self.assertRaises(argparse.ArgumentTypeError):
                step6.pin(invalid)

    def test_surface_union_must_include_legacy_and_new(self):
        step6.assert_surfaces("_V2_SURFACES = " + repr(step6.SURFACES))
        for lost in ("home", "voice_stream"):
            with self.subTest(lost=lost), self.assertRaises(ValueError):
                step6.assert_surfaces("_V2_SURFACES = " + repr(step6.SURFACES-{lost}))

    def test_wrong_vad_hash_never_creates_fixed_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"vad.onnx"
            source.write_bytes(b"wrong")
            alias = Path(tmp)/"alias"
            with patch.object(step6,"SILERO_CACHE",alias), self.assertRaises(ValueError):
                with step6.pinned_silero(source):
                    self.fail("accepted wrong artifact")
            self.assertFalse(alias.exists())

    def test_existing_vad_directory_remains_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            alias = Path(tmp)/"alias"
            alias.mkdir()
            sentinel = alias/"silero_vad.onnx"
            sentinel.write_bytes(b"unowned")
            with patch.object(step6,"SILERO_CACHE",alias), self.assertRaises(FileExistsError):
                with step6.pinned_silero(None):
                    self.fail("accepted unowned artifact")
            self.assertEqual(sentinel.read_bytes(),b"unowned")

    def test_verified_vad_is_available_only_inside_context(self):
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"official.onnx"
            source.write_bytes(b"fixture")
            expected = sha256(b"fixture").hexdigest()
            alias = Path(tmp)/"alias"
            with patch.object(step6,"SILERO_CACHE",alias), patch.object(step6,"SILERO_SHA256",expected):
                with step6.pinned_silero(source) as actual:
                    self.assertEqual(actual,expected)
                    self.assertEqual((alias/"silero_vad.onnx").read_bytes(),b"fixture")
            self.assertFalse(alias.exists())

if __name__ == "__main__":
    unittest.main()
