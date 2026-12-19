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
        self.assertIn("liveAudioConsent", ui)
        self.assertIn("guard liveAudioConsent, canStart", ui)
        self.assertIn(".onDisappear { live.stop() }", ui)
        self.assertIn("liveAudioConsent = false", ui)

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

    def test_permission_and_identity_can_never_skip_capture_gate(self):
        rtc = read("LiveVoiceSession.swift")
        self.assertLess(rtc.find("guard await microphoneGranted()"), rtc.find("factory.audioTrack"))
        self.assertIn("client.identity() == owner", rtc)
        self.assertIn("teardown(phase: .idle)", rtc)
        self.assertIn("completionHandler(nil)", rtc)

if __name__ == "__main__":
    unittest.main()
