"""V13 chat and voice labels attached to the controls used by Maestro."""
from pathlib import Path
import re
import unittest


VIEWS = Path(__file__).resolve().parents[2] / "aniccaios" / "V13"
LANGUAGES = {"ja", "en", "es", "fr", "de", "ptBR"}


def controls(view):
    """Bound each lookup to the preceding view, so an unrelated translation cannot satisfy it."""
    source = (VIEWS / view).read_text(encoding="utf-8")
    pieces = re.split(r'\.accessibilityIdentifier\("([^"]+)"\)', source)
    return dict(zip(pieces[1::2], pieces[::2]))


class VoiceLocaleTests(unittest.TestCase):
    def check_control(self, views, selector, *english):
        self.assertIn(selector, views)
        # Only static labels are in scope. Keep the order of conditional
        # choices so a Retry/Send or Stop/Speak swap is detected.
        calls = re.findall(r'L10n\.t6?\(([^()]*)\)', views[selector])
        self.assertGreaterEqual(len(calls), len(english))
        for args, expected in zip(calls[-len(english):], english):
            labels = dict(re.findall(r'(\w+):\s*"([^"]*)"', args))
            self.assertEqual(set(labels), LANGUAGES, selector)
            self.assertEqual(labels["en"], expected)
            self.assertTrue(all(label.strip() for label in labels.values()))
            for lang in LANGUAGES - {"ja", "en"}:
                self.assertNotIn(labels[lang], [labels["ja"], expected], (selector, lang))
                self.assertNotRegex(labels[lang], r"[ぁ-ヿ一-鿿]")

    def test_waiting_and_failure_have_distinct_controls(self):
        chat = controls("ChatView.swift")
        self.check_control(chat, "v13-chat-typing", "Anicca is thinking")
        self.check_control(chat, "v13-chat-retry", "Couldn't get a reply just now.", "Retry")
        self.assertIn("v13-chat-offline", chat)

    def test_live_and_manual_actions(self):
        voice = controls("VoiceDuet.swift")
        for selector, labels in [
            ("v13-duet-live-start", ["Talk to Anicca", "Allow and talk"]),
            ("v13-duet-live-stop", ["Stop live conversation"]),
            ("v13-duet-live-take-turn", ["Speak now"]),
            ("v13-duet-mic", ["Stop", "Speak"]),
            ("v13-duet-send", ["Retry", "Send"]),
            ("v13-duet-play", ["Stop speaking", "Play voice"]),
        ]:
            with self.subTest(selector=selector):
                self.check_control(voice, selector, *labels)
        self.assertIn("v13-duet-input", voice)


    def test_voice_does_not_ask_user_to_select_response_style(self):
        voice = (VIEWS / "VoiceDuet.swift").read_text(encoding="utf-8")
        self.assertNotIn("v13-duet-style", voice)
        self.assertNotIn("Text(title(", voice)
        self.assertIn("DuetInput(text: liveText ?? text, style: .auto", voice)

    def test_direct_launch_respects_first_time_voice_consent(self):
        voice = (VIEWS / "VoiceDuet.swift").read_text(encoding="utf-8")
        self.assertIn("init(autoStart: Bool = false)", voice)
        self.assertRegex(voice, r"\.onAppear\s*\{\s*guard autoStart, voiceAutoSendAgreed, !didAttemptAutoStart")
        self.assertIn("voiceAutoSendAgreed = true", voice)
        self.assertIn("guard voiceAutoSendAgreed, canContinue", voice)
        self.assertIn("Get consent from everyone nearby.", voice)

    def test_speaking_can_yield_to_the_microphone(self):
        voice = (VIEWS / "VoiceDuet.swift").read_text(encoding="utf-8")
        self.assertRegex(voice, r"Button\s*\{\s*takeLiveTurn\(\)\s*\}")
        take_turn = voice.split("private func takeLiveTurn()", 1)[-1].split("private func listenLive()", 1)[0]
        for line in ("guard gate.live == .speaking", "guard canContinue", "task?.cancel()", "audio.stopAll()", "gate.playbackEnded(completed: false)", "listenLive()"):
            self.assertIn(line, take_turn)
        self.assertLess(take_turn.index("audio.stopAll()"), take_turn.index("listenLive()"))

if __name__ == "__main__":
    unittest.main()
