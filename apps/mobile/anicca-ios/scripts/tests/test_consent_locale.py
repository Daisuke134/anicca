"""Exercise the actual V13 consent and audio error strings without requesting permissions."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile
import unittest


V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"
# Match static strings, including parentheses in the consent copy.
CALL = r'L10n\.t6?\((?:[^()"]|"[^"]*")*\)'
AUDIO = r'(?:errorMessage|let unavailable)\s*=\s*(' + CALL + r'|lang == "ja"\s*\? "[^"]*"\s*: "[^"]*")'
LOCALES = ["ja-JP", "en-US", "es-ES", "fr-FR", "de-DE", "pt_BR"]


class ConsentLocaleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_listen_and_speak_use_the_same_six_locales(self):
        audio = (V13 / "DuetAudio.swift").read_text()
        self.assertIn("Locale(identifier: DuetLocale.identifier(lang))", audio)
        self.assertIn("guard let voice = AVSpeechSynthesisVoice(language: DuetLocale.identifier(lang))", audio)
        self.assertIn("line.voice = voice", audio)
        self.assertIn("request.requiresOnDeviceRecognition = true", audio)
        definitions = (V13 / "OnboardingConfig.swift").read_text().split("enum StepKind")[0]
        locale = audio[audio.index("enum DuetLocale {"):].split("\n}", 1)[0] + "\n}"
        fixture = definitions + "\n" + locale + """
for name in CommandLine.arguments.dropFirst() { print(DuetLocale.identifier(name)) }
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.swift"
            path.write_text(fixture)
            out = subprocess.check_output(["swift", str(path), *LOCALES, "es-MX", "pt-BR", "xx"], text=True)
        expected = [key.replace("_", "-") for key in LOCALES]
        self.assertEqual(out.splitlines(), expected + ["es-ES", "pt-BR", "en-US"])

    def test_notifications_are_asked_only_after_yes_come(self):
        src = (V13 / "Elder/ElderFirstMinuteView.swift").read_text()
        self.assertEqual(src.count("requestAuthorizationIfNeeded()"), 1)
        promise = src.split("case .promise(let line):", 1)[1]
        self.assertIn('button: ui("yes")', promise)
        self.assertLess(promise.index("guard granted"), promise.index("await ReminderPlanner.scheduleNextDays().value"))
        self.assertIn("Self.movesToTomorrow(line, first: first)", promise)
        self.assertEqual(src.count("ReminderPlanner.scheduleNextDays()"), 1)
        self.assertIn('declineButton: ui("notnow"), onDecline: {', promise)
        self.assertNotIn("requestAuthorizationIfNeeded", promise.split("onDecline:", 1)[1])

    def test_visible_audio_errors_are_localized(self):
        audio = (V13 / "DuetAudio.swift").read_text()
        for scope, labels, count in [
            ("audio errors", re.findall(AUDIO, audio), 4),
        ]:
            with self.subTest(scope=scope):
                self.assertEqual(len(labels), count)
                self.assertTrue(all(label.startswith("L10n.t6(") for label in labels))

    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_rendered_controls_and_disclosures_in_six_locales(self):
        definitions = (V13 / "OnboardingConfig.swift").read_text().split("enum StepKind")[0]
        errors = re.findall(AUDIO, (V13 / "DuetAudio.swift").read_text())
        fixture = definitions + """
for locale in CommandLine.arguments.dropFirst() {
    let lang = L10n.resolveLocale(locale)
    L10n.lang = lang
    let texts: [String] = [
""" + ",\n".join(errors) + """
    ]
    print(String(decoding: try JSONEncoder().encode(texts), as: UTF8.self))
}
"""
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "ConsentLocale.swift"
            script.write_text(fixture)
            result = subprocess.run(["swift", str(script), *LOCALES], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(rows), len(LOCALES))
        for row, locale in zip(rows, LOCALES):
            with self.subTest(locale=locale):
                self.assertTrue(all(text.strip() for text in row))
                if not locale.startswith("ja"):
                    self.assertNotRegex("".join(row), r"[ぁ-ヿ一-鿿]")
                if locale[:2] not in {"en", "ja"}:
                    self.assertFalse(set(rows[1]).intersection(row), locale)


if __name__ == "__main__":
    unittest.main()
