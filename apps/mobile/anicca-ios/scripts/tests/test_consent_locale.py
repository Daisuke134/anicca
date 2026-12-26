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
LOCALES = {
    "ja-JP": ("同意して始める", "同意しない", "任意", "ハッシュ"),
    "en-US": ("Agree and start", "Not now", "optional", "hash"),
    "es-ES": ("Aceptar y empezar", "Ahora no", "opcional", "hash"),
    "fr-FR": ("Accepter et commencer", "Pas maintenant", "facultatif", "empreinte"),
    "de-DE": ("Zustimmen und starten", "Jetzt nicht", "freiwillig", "Hashwert"),
    "pt_BR": ("Aceitar e começar", "Agora não", "opcional", "hash"),
}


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

    def test_member_withdrawal_needs_a_separate_current_login_confirmation(self):
        src = (V13 / "ConsentView.swift").read_text()
        self.assertIn('accessibilityIdentifier("v13-research-withdraw")', src)
        self.assertIn("selection == nil, let owner = recorder.memberWithdrawalScope", src)
        self.assertIn("request.id == account.chatGeneration", src)
        self.assertIn("secondaryButton: .cancel", src)
        self.assertEqual(src.count("recorder.withdrawResearch("), 1)
        self.assertIn("recorder.withdrawResearch(for: request.owner)", src.split(".destructive(", 1)[1])

    def test_reminders_are_optional_and_only_requested_after_agreement(self):
        src = (V13 / "ConsentView.swift").read_text().split("private struct AccountConsentView")[1]
        self.assertIn("@State private var wantsReminders = false", src)
        self.assertIn("settings.authorizationStatus == .notDetermined", src)
        self.assertIn("Toggle(isOn: $wantsReminders)", src)
        self.assertIn('.accessibilityIdentifier("v13-consent-reminders")', src)
        self.assertEqual(src.count("requestAuthorizationIfNeeded()"), 1)
        agreement = src.split("ConsentStore.agree()", 1)[1].split("} label:", 1)[0]
        self.assertIn("if canRequestReminders && wantsReminders", agreement)
        granted = agreement.split("await NotificationScheduler.shared.requestAuthorizationIfNeeded(),", 1)[1]
        self.assertIn("generation == AppState.shared.chatGeneration", granted)
        self.assertIn("ConsentStore.agreed else { return }", granted)
        self.assertIn('ReminderPlanner.scheduleNextDays(name: "", goal: "")', granted)

    def test_visible_consent_and_audio_errors_are_localized(self):
        consent = (V13 / "ConsentView.swift").read_text()
        audio = (V13 / "DuetAudio.swift").read_text()
        for control in ["v13-consent-agree", "v13-consent-decline", "v13-research-consent"]:
            self.assertIn(f'.accessibilityIdentifier("{control}")', consent)
        for scope, labels, count in [
            ("consent", re.findall(CALL, consent), 23),
            ("audio errors", re.findall(AUDIO, audio), 4),
        ]:
            with self.subTest(scope=scope):
                self.assertEqual(len(labels), count)
                self.assertTrue(all(label.startswith("L10n.t6(") for label in labels))

    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_rendered_controls_and_disclosures_in_six_locales(self):
        definitions = (V13 / "OnboardingConfig.swift").read_text().split("enum StepKind")[0]
        consent = re.findall(CALL, (V13 / "ConsentView.swift").read_text())
        errors = re.findall(AUDIO, (V13 / "DuetAudio.swift").read_text())
        fixture = definitions + """
for locale in CommandLine.arguments.dropFirst() {
    let lang = L10n.resolveLocale(locale)
    L10n.lang = lang
    let texts: [String] = [
""" + ",\n".join(consent + errors) + """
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
        for row, (locale, (agree, decline, optional, history)) in zip(rows, LOCALES.items()):
            with self.subTest(locale=locale):
                disclosure, reminders = {
                    "ja-JP": ("未選択", "通知"), "en-US": ("unspecified", "notifications"),
                    "es-ES": ("sin especificar", "notificaciones"), "fr-FR": ("non précisé", "notifications"),
                    "de-DE": ("nicht angegeben", "Benachrichtigungen"), "pt_BR": ("não informado", "notificações"),
                }[locale]
                self.assertTrue(any(disclosure in text for text in row))
                self.assertTrue(any(reminders in text for text in row))
                self.assertIn(agree, row)
                self.assertIn(decline, row)
                self.assertTrue(any(optional in text for text in row))
                self.assertTrue(any(history in text for text in row))
                self.assertTrue(all(text.strip() for text in row))
                if not locale.startswith("ja"):
                    self.assertNotRegex("".join(row), r"[ぁ-ヿ一-鿿]")
                if locale[:2] not in {"en", "ja"}:
                    self.assertFalse(set(rows[1]).intersection(row), locale)


if __name__ == "__main__":
    unittest.main()
