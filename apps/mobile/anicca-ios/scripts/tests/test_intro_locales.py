"""Exercise V13 questions and the labels actually used by the SwiftUI views."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


APP = Path(__file__).resolve().parents[2] / "aniccaios"
START = {
    "ja": "はじめる", "en": "Get started", "es": "Empezar",
    "fr": "Commencer", "de": "Los geht’s", "pt-BR": "Começar",
}
CALL = r'L10n\.t6?\((?:[^()"]|"(?:\\.|[^"\\])*")*\)'


class IntroLocaleTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_translation_and_answers(self):
        source = (APP / "V13/OnboardingConfig.swift").read_text()
        view = (APP / "V13/OnboardingView.swift").read_text()
        paywall = (APP / "Onboarding/PaywallIntroSteps.swift").read_text()
        entry = paywall.split("struct PaywallEntryStepView:")[1].split("struct PaywallReminderStepView:")[0]
        buttons, plans = re.findall(CALL, view), re.findall(CALL, entry)
        self.assertEqual((len(buttons), len(plans)), (13, 16))
        source += r"""
for language in CommandLine.arguments.dropFirst() {
    L10n.lang = language
    var labels = [String](), answers = [String]()
    for step in OnboardingConfig.steps {
        labels += [step.title, step.subtitle]
        switch step.kind {
        case .input(let key, let example, let optional):
            answers.append("\(key):\(optional)")
            labels.append(example)
        case .choice(let key, let multi, let optional, let options):
            answers.append("\(key):\(multi):\(optional)")
            answers += options.map { $0.id }
            labels += options.map { $0.title }
        case .scenario(let key, let options):
            answers.append(key)
            for option in options {
                answers.append(option.id)
                answers += option.values.keys.sorted().map { "\($0)=\(option.values[$0]!)" }
                labels.append(option.title)
            }
        case .notification: answers.append("notification")
        case .welcome: answers.append("welcome")
        case .paywall(let index): answers.append("paywall:\(index)")
        }
    }
"""
        source += "".join(f"    labels.append({call})\n" for call in buttons + plans)
        source += """
    print(String(decoding: try JSONEncoder().encode([labels, answers]), as: UTF8.self))
}
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.swift"
            path.write_text(source)
            result = subprocess.check_output(["swift", str(path), *START], text=True)
        rows = list(map(json.loads, result.splitlines()))
        self.assertEqual(len(rows), len(START))
        (ja, schema), (en, _) = rows[:2]
        positions = [i for i, text in enumerate(ja) if text != en[i]]
        self.assertEqual(len(positions), 69 + 13 + 16)
        for lang, (labels, answers) in zip(START, rows):
            with self.subTest(lang=lang):
                self.assertIn(START[lang], labels)
                self.assertEqual(answers, schema)
                self.assertEqual(len(labels), len(en))
                if lang not in ("en", "ja"):
                    missing = [i for i in positions if not labels[i].strip()
                               or labels[i] == ja[i] or (labels[i] == en[i] and en[i] != "Premium")]
                    self.assertEqual(missing, [])

    @unittest.skipUnless(shutil.which("swift"), "Swift runtime is unavailable")
    def test_reminder_labels_and_dates(self):
        paywall = (APP / "Onboarding/PaywallIntroSteps.swift").read_text()
        notifications = re.findall(CALL, paywall.split("private struct IntroScaffold")[0])
        screen = re.findall(CALL, paywall.split("struct PaywallReminderStepView:")[1])
        self.assertEqual((len(notifications), len(screen)), (2, 5))
        config = (APP / "V13/OnboardingConfig.swift").read_text()
        source = config.split("enum StepKind")[0]
        # Exercise the actual day formatter with a fixed clock, without scheduling a notification.
        source += paywall[paywall.index("enum PaywallIntro"):paywall.index("    static func scheduleReminder")]
        source += paywall[paywall.index("    static func dayLabel"):paywall.index("private struct IntroScaffold")]
        source = source.replace("from now: Date = Date()", "from now: Date = Date(timeIntervalSince1970: 1711796400)")
        source += """
for lang in CommandLine.arguments.dropFirst() {
    L10n.lang = lang
    let labels = [
""" + ",\n".join(notifications + screen) + """
    ]
    let locale = Locale(identifier: lang == "en" ? "en_US" : lang == "ja" ? "ja_JP" : lang)
    let dates = [2, 1].map { PaywallIntro.dayLabel(daysBefore: $0) }
    let expected = [1, 2].map { offset in
        let date = Calendar.current.date(byAdding: .day, value: offset, to: Date(timeIntervalSince1970: 1711796400))!
        return date.formatted(.dateTime.month(.abbreviated).day().locale(locale))
    }
    print(String(decoding: try JSONEncoder().encode([labels, dates, expected]), as: UTF8.self))
}
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.swift"
            path.write_text(source)
            result = subprocess.check_output(["swift", str(path), *START], text=True)
        rows = list(map(json.loads, result.splitlines()))
        days = {
            "ja": ["2日前", "1日前"], "en": ["2 days before", "1 day before"],
            "es": ["2 días antes", "1 día antes"], "fr": ["2 jours avant", "1 jour avant"],
            "de": ["2 Tage vorher", "1 Tag vorher"], "pt-BR": ["2 dias antes", "1 dia antes"],
        }
        self.assertEqual(len(rows), len(days))
        for lang, (labels, dates, expected) in zip(START, rows):
            with self.subTest(lang=lang, field="dates"):
                self.assertEqual(dates, expected)
            with self.subTest(lang=lang, field="copy"):
                self.assertEqual(labels[4:6], days[lang])
                self.assertIn("3", labels[3])
                for i, text in enumerate(labels):
                    self.assertTrue(text.strip())
                    if lang not in ("ja", "en"):
                        self.assertNotIn(text, [rows[0][0][i], rows[1][0][i]])
