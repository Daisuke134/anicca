"""Source contract for on-device duplex. Does not measure acoustic AEC, latency or speech quality."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2] / "aniccaios" / "V13"

def get(name):
    return (ROOT / name).read_text(encoding="utf-8")

@unittest.skipIf((ROOT / "LiveVoiceSession.swift").exists(), "Legacy Apple speech call replaced by native audio transport")
class OnDeviceDuplexContract(unittest.TestCase):
    def test_live_route_enables_same_graph_before_engine_start(self):
        audio = get("DuetAudio.swift")
        graph = get("DuetDuplexPlayer.swift")
        self.assertIn("setCategory(.playAndRecord, mode: .voiceChat", audio)
        self.assertLess(audio.index("setVoiceProcessingEnabled(true)"), audio.index("try engine.start()"))
        self.assertIn("DuetDuplexPlayer(engine: engine", audio)
        self.assertIn("Self.installTap(input, request: request)", audio)
        self.assertIn("engine.attach(player)", graph)
        self.assertIn("engine.connect(player, to: engine.mainMixerNode", graph)
        self.assertIn("synthesizer.write(utterance)", graph)
        self.assertIn("player.scheduleBuffer", graph)

    def test_capture_can_outlive_playback_on_a_speech_interrupt(self):
        view = get("VoiceDuet.swift")
        audio = get("DuetAudio.swift")
        self.assertIn("audio.speakLive(", view)
        self.assertRegex(view, r"onBargeIn:\s*\{[\s\S]*?gate.playbackEnded\(completed: false\)")
        gate = audio.split("overlap.onBargeIn()", 1)[-1].split("self.partial = line", 1)[0]
        self.assertIn("self.cancelDuplexPlaybackOnly()", gate)
        self.assertNotIn("stopListening()", gate)
        self.assertIn("request.requiresOnDeviceRecognition = true", audio)

    def test_all_six_locales_and_quality_preference(self):
        audio = get("DuetAudio.swift")
        for locale in ("ja-JP", "en-US", "es-ES", "fr-FR", "de-DE", "pt-BR"):
            self.assertIn('"'+locale+'"', audio)
        self.assertIn("AVSpeechSynthesisVoice.speechVoices()", audio)
        self.assertIn("quality.rawValue", audio)

    def test_late_renderer_callbacks_are_invalidated(self):
        graph = get("DuetDuplexPlayer.swift")
        self.assertIn("guard generation == id", graph)
        self.assertIn("generation = UUID()", graph)
        self.assertIn("player.stop()", graph)
        self.assertIn("synthesizer.stopSpeaking(at: .immediate)", graph)

    def test_direct_phone_entry_without_redundant_style_selection(self):
        chat, voice = get("ChatView.swift"), get("VoiceDuet.swift")
        self.assertRegex(chat, r"\.sheet\(isPresented: \$showVoice[^\n]*\n\s*NavigationStack \{\s*VoiceDuet\(autoStart: true\)")
        self.assertIn("guard autoStart, voiceAutoSendAgreed, !didAttemptAutoStart else { return }", voice)
        self.assertIn("guard voiceAutoSendAgreed, canContinue, !gate.pending else {", voice)
        self.assertNotIn("v13-duet-style", voice)

    def test_voice_retains_its_existing_consented_text_purpose_only(self):
        voice = get("VoiceDuet.swift")
        self.assertNotIn(".inferHabits(", voice)
        self.assertIn('appendingPathComponent("manager/chat")', voice)
        self.assertIn("ConsentStore.agreed && UIApplication.shared.applicationState == .active", voice)
        self.assertIn("voiceAutoSendAgreed = false", voice)
        self.assertIn("if phase == .background { reset() }", voice)

    def test_interrupted_reply_is_not_retained_as_fully_heard(self):
        policy = get("DuetPolicy.swift")
        self.assertIn("playbackEnded(completed: Bool = true)", policy)
        self.assertIn("if !completed, let index = exchanges.indices.last", policy)
        self.assertIn("exchanges[index] = String(exchanges[index][..<assistantBoundary])", policy)

if __name__ == "__main__":
    unittest.main()
