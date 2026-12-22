"""Offline contracts for the manual, fresh-install listing capture."""
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2]


class ChatShots(unittest.TestCase):
    def test_fresh_guest_captures_one_reply_before_opening_call(self):
        swift = (APP / "aniccaiosUITests/ScreenshotTests.swift").read_text()
        self.assertIn("final class ChatListingTests: XCTestCase", swift)
        listing = swift.split("final class ChatListingTests: XCTestCase", 1)[1]
        self.assertIn("func testNewChat()", listing)
        self.assertIn('"ANICCA_LISTING_LOCALE"', listing)
        self.assertIn("XCUIScreen.main.screenshot().pngRepresentation", listing)
        self.assertIn(".keepAlways", listing)
        for locale in ("ja", "en", "es", "fr", "de", "pt-BR"):
            self.assertIn(f'"{locale}"', listing)
        for marker in ("v13-s00-continue", "v13-consent-agree", "v13-chat-first-message",
                       "v13-chat-input", "v13-chat-reply", "v13-chat-retry", "v13-chat-offline",
                       "v13-chat-typing", "v13-duet-sign-in", "v13-duet-live-start"):
            self.assertIn(f'"{marker}"', listing)
        for forbidden in ("ANICCA_DIAGNOSTIC_INTAKE", "UITESTING", "addUIInterruptionMonitor",
                          "restorePurchases", "sleep(", "SKTestSession", "launchEnvironment["):
            self.assertNotIn(forbidden, listing)
        self.assertEqual(listing.count('"v13-chat-send"'), 1)
        markers = ['"15-chat-landing"', '"v13-chat-send"', '"16b-chat-reply"', '"v13-voice-call"']
        positions = [listing.index(marker) for marker in markers]
        self.assertEqual(positions, sorted(positions))

    def test_recover_only_named_native_pngs(self):
        import json
        import struct
        import subprocess
        import sys
        import tempfile
        import zlib
        from uuid import uuid4

        def chunk(name, data):
            return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

        def png(width):
            hdr = struct.pack(">IIBBBBB", width, 2796, 8, 0, 0, 0, 0)
            data = zlib.compress(bytes((width + 1) * 2796))
            return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", hdr) + chunk(b"IDAT", data) + chunk(b"IEND", b"")

        names = ("15-chat-landing", "16b-chat-reply")
        with tempfile.TemporaryDirectory() as base:
            folder = Path(base)
            images = []
            correct = png(1290)
            for name in (*names, "unrelated"):
                path = folder / f"{uuid4()}.png"
                path.write_bytes(correct)
                images.append({"suggestedHumanReadableName": f"{name}_1_{uuid4()}.png",
                               "exportedFileName": path.name})
            cases = {"valid": images, "missing": images[1:], "duplicate": images + images[:1],
                     "escape": [dict(images[0], exportedFileName="../outside"), images[1]],
                     "wrong": images}
            for case, assets in cases.items():
                with self.subTest(case=case):
                    if case == "wrong":
                        (folder / images[1]["exportedFileName"]).write_bytes(png(1289))
                    (folder / "manifest.json").write_text(json.dumps([{"attachments": assets}]))
                    out = folder / case
                    run = subprocess.run([sys.executable, APP / "scripts/export-chat-shots.py", folder, out],
                                         capture_output=True, text=True)
                    if case == "valid":
                        self.assertEqual(run.returncode, 0, run.stderr)
                        self.assertEqual(sorted(p.name for p in out.iterdir()), [f"{n}.png" for n in names])
                        self.assertEqual((out / f"{names[0]}.png").read_bytes(), correct)
                    else:
                        self.assertNotEqual(run.returncode, 0)
                        self.assertFalse(out.exists())

    def test_only_explicit_listing_dispatch_uses_native_release(self):
        workflow = (APP.parents[2] / ".github/workflows/anicca-v13-live-capture.yml").read_text()
        self.assertIn("inputs.store_chat", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        inputs, jobs = workflow.split("\njobs:", 1)
        self.assertRegex(inputs, r"(?m)^      store_intel:\n(?:        [^\n]+\n)*"
                                 r"        type: boolean\n        default: false$")
        diagnostic, listing = jobs.split("\n  store-chat:", 1)
        self.assertIn("runs-on: macos-15-intel", diagnostic)
        self.assertIn("runs-on: ${{ inputs.store_intel && 'macos-15-intel' || 'macos-15' }}", listing)
        script = (APP / "scripts/capture-chat-shots.sh").read_text()
        for piece in ("-configuration Release", "-testPlan OnboardingTap", "build-for-testing",
                      "test-without-building", "iPhone-15-Pro-Max", "TEST_RUNNER_ANICCA_LISTING_LOCALE",
                      "ChatListingTests/testNewChat", "verify-onboarding-result.py",
                      "xcresulttool export attachments", "export-chat-shots.py"):
            self.assertIn(piece, script)
        self.assertNotIn("recordVideo", script)
        self.assertNotIn("retry-tests-on-failure", script)
