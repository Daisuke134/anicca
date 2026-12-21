"""Source contracts only; not a substitute for provider or physical audio tests."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2] / "aniccaios" / "V13"

def read(name):
    path = ROOT / name
    return path.read_text() if path.exists() else ""

class LiveVoiceContract(unittest.TestCase):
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

    def test_dynamic_menu_keeps_settings_and_no_second_call(self):
        menu = read("MenuSheet.swift")
        self.assertIn("UICopyStore.shared", menu)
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

    def test_permission_and_identity_can_never_skip_capture_gate(self):
        rtc = read("LiveVoiceSession.swift")
        self.assertLess(rtc.find("guard await microphoneGranted()"), rtc.find("factory.audioTrack"))
        self.assertIn("client.identity() == owner", rtc)
        self.assertIn("teardown(phase: .idle)", rtc)
        self.assertIn("completionHandler(nil)", rtc)

if __name__ == "__main__":
    unittest.main()
