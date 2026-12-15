"""Run the production permission and activation path with deterministic OS transitions."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[2] / "aniccaios/V13/DuetAudio.swift"

STUBS = """
import Foundation
@MainActor final class UIApplication {
    enum State { case active, inactive, background }
    static let shared = UIApplication()
    var applicationState = State.active
}
@MainActor final class AVAudioSession {
    enum Permission { case undetermined, granted }
    static let instance = AVAudioSession()
    static func sharedInstance() -> AVAudioSession { instance }
    var recordPermission = Permission.undetermined
    var grant = true
    var after = UIApplication.State.active
    func requestRecordPermission(_ f: @Sendable (Bool) -> Void) {
        UIApplication.shared.applicationState = after
        f(grant)
    }
}
@MainActor enum SFSpeechRecognizer {
    enum Status { case notDetermined, authorized, denied }
    static var status = Status.notDetermined
    static var result = Status.authorized
    static var after = UIApplication.State.active
    static var calls = 0
    static func authorizationStatus() -> Status { status }
    static func requestAuthorization(_ f: @Sendable (Status) -> Void) {
        calls += 1
        UIApplication.shared.applicationState = after
        f(result)
    }
}
@MainActor final class DuetAudio {
    var turn = UUID(), busy = false, starts = 0, ends = 0, denied = 0
    var capture: Task<Void,Never>?
    var onCaptureEnd: ((String?) -> Void)?
    var onTranscript: ((String) -> Void)?
    func stopAll() { turn = UUID(); capture?.cancel(); busy = false }
    func permissionDenied(_ lang: String) { denied += 1; endCapture(nil) }
    func endCapture(_ text: String?) { ends += 1; stopAll() }
    func startCapture(id: UUID, lang: String) {
        precondition(id == turn && UIApplication.shared.applicationState == .active)
        starts += 1
        busy = false
    }
"""

MAIN = """
}
@main struct Main {
    @MainActor static func main() async {
        let mic = AVAudioSession.sharedInstance(), app = UIApplication.shared
        for scenario in ["active", "mic", "speech", "denied", "background", "cancel", "expire", "existing", "switch", "noMic"] {
            app.applicationState = .active
            let audio = DuetAudio()
            mic.grant = scenario != "noMic"
            mic.recordPermission = scenario == "existing" ? .granted : .undetermined
            mic.after = scenario == "mic" ? .inactive : .active
            SFSpeechRecognizer.calls = 0
            SFSpeechRecognizer.status = scenario == "existing" ? .authorized : .notDetermined
            SFSpeechRecognizer.result = scenario == "denied" ? .denied : .authorized
            SFSpeechRecognizer.after = ["active","mic"].contains(scenario) ? .active : .inactive
            audio.listen(lang: "ja") { _ in }
            for _ in 0..<200 {
                if !audio.busy || app.applicationState == .inactive { break }
                try? await Task.sleep(for: .milliseconds(2))
            }
            try? await Task.sleep(for: .milliseconds(10))
            var ok = true
            if scenario == "mic" { ok = SFSpeechRecognizer.calls == 0 && audio.busy }
            if scenario == "speech" { ok = audio.busy && audio.starts == 0 }
            if scenario == "cancel" { audio.stopAll() }
            if scenario == "background" { app.applicationState = .background }
            if scenario == "switch" {
                SFSpeechRecognizer.after = .active
                app.applicationState = .active
                audio.listen(lang: "ja") { _ in }
            }
            if !["expire","background"].contains(scenario) { app.applicationState = .active }
            for _ in 0..<350 {
                if !audio.busy { break }
                try? await Task.sleep(for: .milliseconds(2))
            }
            app.applicationState = .active
            try? await Task.sleep(for: .milliseconds(60))
            let succeeds = ["active","mic","speech","switch"].contains(scenario)
            ok = ok && !audio.busy && audio.starts == (succeeds ? 1 : 0)
                && audio.ends == (succeeds || scenario == "cancel" ? 0 : 1)
                && audio.denied == (["noMic","denied"].contains(scenario) ? 1 : 0)
            if scenario == "noMic" { ok = ok && SFSpeechRecognizer.calls == 0 }
            print(scenario,ok ? "PASS" : "FAIL")
            audio.stopAll()
        }
    }
}
"""


class VoicePermissionTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "Swift compiler is unavailable")
    def test_transition(self):
        text = SOURCE.read_text()
        methods = text[text.index("    func listen("):text.index("    private func permissionDenied(")]
        methods = methods.replace(".seconds(2)", ".milliseconds(250)")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "Capture.swift"
            path.write_text(STUBS + methods + MAIN)
            exe = Path(d) / "capture"
            subprocess.run(["swiftc", "-parse-as-library", str(path), "-o", str(exe)], check=True, timeout=90)
            logs = subprocess.check_output([str(exe)], text=True, timeout=15)
        self.assertEqual(len(logs.splitlines()), 10)
        self.assertNotIn("FAIL", logs)
