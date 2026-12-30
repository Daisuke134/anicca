"""Source contracts only; not a substitute for provider or physical audio tests."""
from pathlib import Path
import sys
import unittest
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2] / "aniccaios" / "V13"

def read(name):
    path = ROOT / name
    return path.read_text() if path.exists() else ""

class LiveVoiceContract(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    @unittest.skipUnless(sys.platform == "darwin", "Uses Apple frameworks")
    def test_consent_response_recovery_and_no_mutation_replay(self):
        rtc = read("LiveVoiceSession.swift")
        code = rtc[rtc.index("struct LiveVoiceConsentDecision"):rtc.index("/// SDP can contain")]
        code = code.replace("URLSession(configuration:", "Transport(configuration:")
        stub = """
import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
@MainActor struct ChatClient {
    enum Owner { case member, guest }
    static var active = Owner.member
    let baseURL = URL(string: "https://example.invalid")!
    static func currentOwner() -> Owner? { .member }
    func identity() -> Owner { Self.active }
    func token(forLiveMember owner: Owner, refresh: Bool = false) async -> String? { refresh ? (Transport.responses.isEmpty ? nil : "b") : "a" }
}
struct VoiceBrokerNoRedirect {}
@MainActor struct Transport {
    static var responses = [Int]()
    static var paused = false
    static var signOut = false
    static var methods = [String]()
    init(configuration: URLSessionConfiguration, delegate: VoiceBrokerNoRedirect, delegateQueue: OperationQueue?) {}
    func finishTasksAndInvalidate() {}
    func data(for request: URLRequest) async throws -> (Data, URLResponse) {
        Self.methods.append(request.httpMethod!)
        if Self.signOut { ChatClient.active = .guest }
        #if !DEBUG && !ANICCA_INTERNAL_VOICE
        if request.httpMethod == "PUT" {
            let body = try JSONSerialization.jsonObject(with: request.httpBody!) as! [String: Any]
            precondition(body["granted"] as? Bool == false)
            precondition(body["expected_revision"] as? String == String(repeating: "a", count: 32))
        }
        #endif
        let status = Self.responses.removeFirst()
        if status == 0 { throw URLError(.timedOut) }
        let body: String
        if Self.paused && request.httpMethod == "GET" {
            body = #"{"version":"live-audio-v1","granted":true,"revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","call_available":false}"#
        } else if Self.paused {
            body = #"{"version":"live-audio-v1","granted":false,"revision":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}"#
        } else {
            body = #"{"version":"live-audio-v1","granted":false,"revision":null}"#
        }
        return (Data(body.utf8),
                HTTPURLResponse(url: request.url!, statusCode: status, httpVersion: nil, headerFields: nil)!)
    }
}
"""
        cases = """
@MainActor func check() async {
    let client = LiveVoiceConsentClient(client: ChatClient(), owner: .member)
    for statuses in [[404], [503], [401], [401,404], [401,401], [0], [200,401], [200,0], [200,409]] {
        Transport.responses = statuses
        Transport.methods = []
        do {
            if statuses[0] == 200 { _ = try await client.setByUser(true) }
            else { _ = try await client.read() }
        } catch { print(error, Transport.methods.joined(separator: ",")) }
    }
    for availability in ["", #","call_available":true"#, #","call_available":false"#] {
        let body = #"{"version":"live-audio-v1","granted":true,"revision":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa""# + availability + "}"
        let decision = try! JSONDecoder().decode(LiveVoiceConsentDecision.self, from: Data(body.utf8))
        print(LiveVoiceMemberGrant(owner: .member, decision: decision).isForCurrentMember)
    }
    Transport.paused = true
    for grant in [true, false] {
        Transport.responses = [200, 200]
        Transport.methods = []
        do {
            let decision = try await client.setByUser(grant)
            let access = LiveVoiceMemberGrant(owner: .member, decision: decision)
            precondition(decision.callAvailable == false)
            print(decision.granted, access.isForCurrentMember, Transport.methods.joined(separator: ","))
        } catch { print(error, Transport.methods.joined(separator: ",")) }
    }
}
await check()
"""
        for condition in ("DEBUG", "ANICCA_INTERNAL_VOICE"):
            with self.subTest(condition=condition):
                result = subprocess.run(["swift", f"-D{condition}", "-"], input=stub + code + cases,
                                        text=True, capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.splitlines(), [
                    "service GET", "service GET", "credential GET", "service GET,GET", "unavailable GET,GET",
                    "connection GET", "unavailable GET,PUT", "connection GET,PUT", "unavailable GET,PUT",
                    "true", "true", "false", "true false GET", "false false GET,PUT"])

        release = """
@MainActor func checkRelease() async {
    let client = LiveVoiceConsentClient(client: ChatClient(), owner: .member)
    for (grant, paused, signOut) in [(true, false, false), (false, false, false),
                                     (false, true, false), (false, true, true), (false, true, false)] {
        Transport.paused = paused
        Transport.signOut = signOut
        Transport.responses = [200, 200]
        Transport.methods = []
        do {
            let result = try await client.setByUser(grant)
            print(result.granted, Transport.methods.joined(separator: ","))
        } catch { print(error, Transport.methods.count) }
    }
}
await checkRelease()
"""
        result = subprocess.run(["swift", "-"], input=stub + code + release,
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [
            "unavailable 0", "false GET", "false GET,PUT", "unavailable 1", "credential 0"])

    def test_release_only_offers_existing_member_withdrawal(self):
        for name, marker in [("ChatView", "showVoice = true"), ("ChatView", "struct ChatVoiceSheet"),
                             ("VoiceDuet", "struct VoiceDuet:"),
                             ("LiveVoiceSession", "final class LiveVoiceSession:")]:
            source = read(name + ".swift")
            self.assertEqual(source.count(marker), 1)
            prefix = source.split(marker)[0]
            self.assertGreater(prefix.rfind("#if DEBUG || ANICCA_INTERNAL_VOICE"), max(prefix.rfind("#endif"), prefix.rfind("#else")), name)
        menu = read("MenuSheet.swift")
        self.assertIn("VoiceConsentWithdrawal(", menu)
        self.assertIn("case let .member", menu)
        before, withdrawal = read("VoiceDuet.swift").split("struct VoiceConsentWithdrawal: View", 1)
        self.assertGreater(before.rfind("#if !DEBUG"), before.rfind("#endif"))
        self.assertIn("ChatClient.currentOwner() == owner", withdrawal)
        self.assertIn("access.setByUser(false)", withdrawal)
        self.assertNotIn("setByUser(true)", withdrawal)
        self.assertNotIn(".onAppear", withdrawal)
        self.assertNotIn(".task", withdrawal)
        self.assertIn("MemberRecoveryButton()", read("ChatView.swift"))

    def test_paused_recheck_cannot_dial(self):
        ui = read("VoiceDuet.swift")
        self.assertIn("else if let pausedGrant", ui)
        paused = ui.split("else if let pausedGrant", 1)[1].split("else if failure", 1)[0]
        self.assertIn("Text(callsUnavailable)", paused)
        self.assertIn("runConsent(.recheck)", paused)
        labels = ui.split("private var availabilityLabel:", 1)[1].split("private var recheckLabel:", 1)[0]
        for key in ("ja", "en", "es", "fr", "de", "ptBR"):
            self.assertIn(key + ': "', labels)
        self.assertIn("pausedGrant || held(owner)", paused)
        self.assertIn("runConsent(.revoke)", paused)
        self.assertNotIn("runConsent(.grant)", paused)
        self.assertIn("case .recheck: decision = try await access.read()", ui)
        self.assertLess(ui.index("if decision.callAvailable == false"), ui.index("if action == .grant"))
        self.assertIn("guard action != .recheck, intent == callIntent", ui)

    def test_consent_failure_rechecks_only_and_blocks_double_taps(self):
        ui = read("VoiceDuet.swift")
        self.assertIn("guard initial || !checking else { return }", ui)
        self.assertIn("failure == .credential", ui)
        self.assertIn("case .service: return callsUnavailable", ui)
        for key in ("ja", "en", "es", "fr", "de", "ptBR"):
            labels = ui.split("private var callsUnavailable:", 1)[1].split("private var disclosure:", 1)[0]
            self.assertEqual(labels.count(key + ': "'), 3)
        self.assertNotIn("Check your account and connection", ui)
        self.assertIn("Button(recheckLabel) { runConsent(.read) }", ui)

    def test_voice_no_longer_uses_apple_recognition_or_typed_chat_transport(self):
        ui = read("VoiceDuet.swift")
        self.assertIn("LiveVoiceSession()", ui)
        for legacy in ("DuetAudio()", "speakLive(", "SFSpeechRecognizer", "DuetTransport"):
            self.assertNotIn(legacy, ui)

    def test_chat_composer_has_one_voice_entry_and_keeps_text(self):
        chat = read("ChatView.swift")
        self.assertIn("VoiceDuet(autoStart: true)", chat)
        self.assertIn('accessibilityIdentifier("v13-chat-input")', chat)
        self.assertIn('accessibilityIdentifier("v13-chat-send")', chat)
        self.assertNotIn("DuetAudio()", chat)
        self.assertNotIn("v13-chat-dictate", chat)

    def test_menu_keeps_settings_and_no_second_call(self):
        menu = read("MenuSheet.swift")
        # The words of the menu are the approved ones. Written copy from the server must not replace them.
        self.assertNotIn("UICopy", menu)
        self.assertIn('accessibilityIdentifier("v13-menu-reminders")', menu)
        self.assertIn('accessibilityIdentifier("v13-menu-pro")', menu)
        self.assertNotIn("VoiceDuet()", menu)
        self.assertNotIn("v13-duet-open", menu)

    def test_separate_consent_gates_real_audio_session_and_revocation(self):
        ui = read("VoiceDuet.swift")
        self.assertIn("OpenAI for this conversation", ui)
        self.assertNotIn("anicca.voice.provider-consent", ui)
        self.assertIn("guard canStart, let memberGrant", ui)
        self.assertIn(".onDisappear {", ui)
        self.assertIn("live.stop()", ui)
        self.assertIn("if let owner = currentMember { setHeld(true, owner) }", ui)
        self.assertIn("case .read: decision = try await access.read()", ui)
        self.assertIn("case .grant: decision = try await access.setByUser(true)", ui)
        self.assertIn("case .revoke: decision = try await access.setByUser(false)", ui)
        self.assertIn("live.start(locale: L10n.lang, grant: memberGrant)", ui)
        rtc = read("LiveVoiceSession.swift")
        self.assertLess(rtc.index("grant.isForCurrentMember"), rtc.index("await microphoneGranted()"))
        self.assertIn("client.token(forLiveMember: owner)", rtc)
        self.assertIn("client.identity() == owner", rtc)
        self.assertIn("revision != previous.revision", rtc)

    def test_native_audio_only_handshake_and_provider_broker(self):
        rtc = read("LiveVoiceSession.swift")
        self.assertIn("import WebRTC", rtc)
        for text in ('dataChannel(forLabel: "oai-events"', "factory.audioTrack", "iceGatheringState == .complete",
                     'appendingPathComponent("manager/voice/live/session")', '"live-audio-v1"', '"consent_version"',
                     'transport.close()', 'session.close', "track.isEnabled = false",
                     "setRemoteDescription", '"session.started"'):
            self.assertIn(text, rtc)
        for text in ("AVSpeechSynthesizer", "SFSpeechRecognizer", "api.openai.com", "Authorization", "videoTrack"):
            if text == "Authorization":
                self.assertIn('request.setValue("Bearer " + credential, forHTTPHeaderField: "Authorization")', rtc)
            else:
                self.assertNotIn(text, rtc)

    def test_closing_or_closed_control_channel_ends_only_its_own_call(self):
        rtc = read("LiveVoiceSession.swift")
        callback = rtc.split("func dataChannelDidChangeState(", 1)[1].split("nonisolated func dataChannel(", 1)[0]
        self.assertIn("let state = dataChannel.readyState", callback)
        self.assertIn("guard state == .closing || state == .closed else { return }", callback)
        self.assertIn("if state == .closed { closing.cleanup.cancel() }", callback)
        self.assertIn("Task { @MainActor", callback)
        self.assertLess(callback.index("self.events.map({ ObjectIdentifier($0) }) == identity else { return }"),
                        callback.index("self.fail(self.generation)"))
        failure = rtc.split("private func fail(", 1)[1].split("private func teardown(", 1)[0]
        self.assertIn("teardown(phase:", failure)
        self.assertIn(": .unavailable)", failure)
        self.assertLess(rtc.index("events = nil"), rtc.index("notify?()"))
        self.assertIn("Button(retryLabel) { runConsent(.read) }", read("VoiceDuet.swift"))

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_audio_start_failures_stop_only_the_observed_call(self):
        rtc = read("LiveVoiceSession.swift")
        self.assertTrue("private final class LiveAudioStartObserver" in rtc)
        observer = rtc[rtc.index("private final class LiveAudioStartObserver"):].split("\n}", 1)[0] + "\n}"
        failure = rtc[rtc.index("private func fail("):rtc.index("private func teardown(")]
        self.assertLess(rtc.index("guard await microphoneGranted()"), rtc.index("observeAudioInterruptions(id)"))
        cleanup = rtc.split("private func teardown(", 1)[1].split("audioInterruptions = nil", 1)[0].split("{", 1)[1]
        registration = rtc.split("private func observeAudioInterruptions", 1)[1].split("let notifications", 1)[0]
        registration = registration[registration.index("{") + 1:]
        probe = """
import Foundation
protocol RTCAudioSessionDelegate: AnyObject {}
class RTCAudioSession {
    static let instance = RTCAudioSession()
    static func sharedInstance() -> RTCAudioSession { instance }
    weak var listener: RTCAudioSessionDelegate?
    func add(_ observer: RTCAudioSessionDelegate) { listener = observer }
    func remove(_ observer: RTCAudioSessionDelegate) { if listener === observer { listener = nil } }
}
""" + observer + """
@MainActor private class Probe {
    enum Phase { case unavailable, stopPending }
    enum LiveError: Error { case stopPending }
    var generation = UUID(), stops = 0
    var audioStartObserver: LiveAudioStartObserver?
    func observe(_ id: UUID) {
""" + registration + """
    }
""" + failure + """
    func teardown(phase: Phase) {
""" + cleanup + """
        stops += 1
    }
}
func drain() async {
    await withCheckedContinuation { done in DispatchQueue.main.async { done.resume() } }
}
@MainActor func verify() async {
    let call = Probe(), rtc = RTCAudioSession.sharedInstance(), error = NSError(domain: "test", code: 1)
    call.observe(call.generation)
    let first = rtc.listener as! LiveAudioStartObserver
    first.audioSession(rtc, failedToSetActive: false, error: error)
    await drain()
    precondition(call.stops == 0)
    first.audioSession(rtc, audioUnitStartFailedWithError: error)
    first.audioSession(rtc, audioUnitStartFailedWithError: error)
    await drain()
    precondition(call.stops == 1 && rtc.listener == nil && call.audioStartObserver == nil)
    call.observe(call.generation)
    first.audioSession(rtc, failedToSetActive: true, error: error)
    await drain()
    precondition(call.stops == 1)
    (rtc.listener as! LiveAudioStartObserver).audioSession(rtc, failedToSetActive: true, error: error)
    await drain()
    precondition(call.stops == 2)
}
await verify()
"""
        result = subprocess.run(["swift", "-"], input=probe, text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_permission_and_identity_can_never_skip_capture_gate(self):
        rtc = read("LiveVoiceSession.swift")
        self.assertLess(rtc.find("guard await microphoneGranted()"), rtc.find("factory.audioTrack"))
        self.assertIn("client.identity() == owner", rtc)
        self.assertIn("teardown(phase: .idle)", rtc)
        self.assertIn("completionHandler(nil)", rtc)

if __name__ == "__main__":
    unittest.main()
