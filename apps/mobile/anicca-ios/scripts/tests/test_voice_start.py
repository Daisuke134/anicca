"""Run DuetAudio's playback methods against a controllable speech synthesizer."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/DuetAudio.swift"

STUBS = """
import Foundation
enum UIApplication {
    enum State { case active }
    static let shared = UIApplication.State.active
}
extension UIApplication.State { var applicationState: Self { self } }
enum L10n {
    static func resolveLocale(_ s: String) -> String { s }
    static func t6(ko: String? = nil, ja: String, en: String, es: String, fr: String, de: String, ptBR: String) -> String { en }
}
enum DuetLocale { static func identifier(_ s: String) -> String { s } }
struct AVSpeechSynthesisVoice {
    var language: String
    init?(language: String) { self.language = language }
}
final class AVSpeechUtterance: @unchecked Sendable {
    init(string: String) {}
    var voice: AVSpeechSynthesisVoice?
}
final class AVSpeechSynthesizer {
    enum Mode { case immediate }
    var line: AVSpeechUtterance?
    func speak(_ line: AVSpeechUtterance) { self.line = line }
    func stopSpeaking(at: Mode) { line = nil }
}
struct Session {
    enum Category { case playback }
    enum Mode { case spokenAudio }
    enum Options { case notifyOthersOnDeactivation }
    func setActive(_ active: Bool, options: Options? = nil) throws {}
    func setCategory(_ category: Category, mode: Mode) throws {}
}
@MainActor final class DuetAudio {
    let session = Session()
    let speaker = AVSpeechSynthesizer()
    var active = false
    var speaking = false
    var errorMessage: String?
    var onPlaybackEnd: ((Bool) -> Void)?
    func stopListening() { deactivate() }
"""

CHECKS = """
@main struct Test {
    @MainActor static func main() async throws {
        let d = DuetAudio()
        var outcomes: [Bool] = []
        func send() -> AVSpeechUtterance {
            d.speak("hi", lang: "en") { outcomes.append($0) }
            return d.speaker.line!
        }
        let old = send()
        try await Task.sleep(nanoseconds: 180_000_000)
        print("timeout", outcomes == [false] && !d.active && !d.speaking && d.errorMessage != nil)
        outcomes = []
        let current = send()
        d.speechSynthesizer(d.speaker, didStart: old)
        d.speechSynthesizer(d.speaker, didFinish: old)
        d.speechSynthesizer(d.speaker, didStart: current)
        try await Task.sleep(nanoseconds: 180_000_000)
        print("started", outcomes.isEmpty && d.active && d.speaking && d.errorMessage == nil)
        d.speechSynthesizer(d.speaker, didFinish: current)
        d.speechSynthesizer(d.speaker, didCancel: current)
        try await Task.sleep(nanoseconds: 30_000_000)
        print("finished", outcomes == [true] && !d.speaking)
        outcomes = []
        let silent = send()
        d.speechSynthesizer(d.speaker, didFinish: silent)
        try await Task.sleep(nanoseconds: 30_000_000)
        print("no-start", outcomes == [false] && d.errorMessage != nil)
        outcomes = []
        let stopped = send()
        d.stopAll()
        d.speechSynthesizer(d.speaker, didStart: stopped)
        d.speechSynthesizer(d.speaker, didCancel: stopped)
        try await Task.sleep(nanoseconds: 180_000_000)
        print("stopped", outcomes.isEmpty && !d.speaking && d.errorMessage == nil)
        let late = send()
        _ = send()
        d.speechSynthesizer(d.speaker, didStart: late)
        try await Task.sleep(nanoseconds: 180_000_000)
        print("stale", outcomes == [false] && d.speaker.line == nil)
        outcomes = []
        let stalled = send()
        d.speechSynthesizer(d.speaker, didStart: stalled)
        try await Task.sleep(nanoseconds: 700_000_000)
        print("upper-limit", outcomes == [false] && !d.speaking && d.errorMessage != nil)
    }
}
"""


class VoiceStartTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Requires Swift")
    def test_delegate_and_deadlines(self):
        src = SOURCE.read_text()
        declarations = "".join(line for line in src.splitlines(keepends=True)
                               if line.startswith(("    private var utterance", "    private var speech")))
        methods = src[src.index("    func speak("):]
        # Unmodified legacy iOS playback ignored didStart.
        if "didStart " not in methods:
            methods = methods.rsplit("}", 1)[0] + """
    func speechSynthesizer(_ s: AVSpeechSynthesizer, didStart line: AVSpeechUtterance) {}
}
"""
        swift = STUBS + declarations + methods + CHECKS
        swift = swift.replace("5_000_000_000", "80_000_000").replace("90_000_000_000", "500_000_000")
        with tempfile.TemporaryDirectory() as folder:
            main = Path(folder) / "test.swift"
            main.write_text(swift)
            binary = main.with_suffix("")
            subprocess.run(["swiftc", "-parse-as-library", str(main), "-o", str(binary)], check=True)
            result = subprocess.check_output([str(binary)], text=True, timeout=10)
        self.assertEqual(result.splitlines(), [key + " true" for key in (
            "timeout", "started", "finished", "no-start", "stopped", "stale", "upper-limit")])


if __name__ == "__main__":
    unittest.main()
