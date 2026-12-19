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

    def test_native_voice_actions_are_localized(self):
        source = (VIEWS / "VoiceDuet.swift").read_text(encoding="utf-8")
        for name, expected in [("consentLabel", "Allow and call"), ("hangUpLabel", "End call"),
                               ("retryLabel", "Call"), ("revokeLabel", "Withdraw live-audio consent")]:
            with self.subTest(name=name):
                body = re.search(r"private var " + name + r": String \{([\s\S]*?)\n    \}", source)
                self.assertIsNotNone(body)
                self.check_control({name: body.group(1)}, name, expected)
        for selector in ("v13-duet-live-start", "v13-duet-live-stop"):
            self.assertIn(selector, controls("VoiceDuet.swift"))

if __name__ == "__main__":
    unittest.main()
