"""Test the exact Swift response decoder on the host, not an iPhone voice test."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/LiveVoiceSession.swift"


@unittest.skipUnless(shutil.which("swiftc"), "host Swift toolchain not available")
class LiveConsentDecoderTest(unittest.TestCase):
    def test_member_consent_decision_decodes_required_response_fields(self):
        code = SOURCE.read_text()
        start = code.index("struct LiveVoiceConsentDecision: Decodable {")
        end = code.index("\n}\n", start) + len("\n}\n")
        driver = r'''
import Foundation
@main struct Probe {
 static func main() throws {
   func decode(_ v: String) throws -> LiveVoiceConsentDecision {
     try JSONDecoder().decode(LiveVoiceConsentDecision.self, from: Data(v.utf8))
   }
   let grant = try decode(#"{"version":"live-audio-v1","granted":true,"revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}"#)
   precondition(grant.isValid && grant.granted)
   let denied = try decode(#"{"version":"live-audio-v1","granted":false,"revision":null}"#)
   precondition(denied.isValid && !denied.granted)
   let invalid = try decode(#"{"version":"live-audio-v1","granted":true,"revision":null}"#)
   precondition(!invalid.isValid)
   let invalidRev = try decode(#"{"version":"live-audio-v1","granted":true,"revision":"x"}"#)
   precondition(!invalidRev.isValid)
   let wrongVersion = try decode(#"{"version":"voice-audio-v0","granted":true,"revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}"#)
   precondition(!wrongVersion.isValid)
   precondition((try? decode(#"{"version":"live-audio-v1","granted":false}"#)) == nil)
 }
}
''' + code[start:end]
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "Main.swift"
            executable = Path(tmp) / "probe"
            file.write_text(driver)
            subprocess.run(["swiftc", "-parse-as-library", str(file), "-o", str(executable)], check=True, timeout=60)
            subprocess.run([str(executable)], check=True, timeout=10)
