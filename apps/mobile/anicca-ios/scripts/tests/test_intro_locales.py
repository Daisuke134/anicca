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
        buttons = re.findall(CALL, view)
        self.assertEqual(len(buttons), 13)
        source += r"""
for language in CommandLine.arguments.dropFirst() {
    L10n.lang = language
    var labels = [String](), answers = [String]()
    for step in OnboardingConfig.diagnosticSteps {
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
        source += "".join(f"    labels.append({call})\n" for call in buttons)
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
        self.assertEqual(len(positions), 70 + 13)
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
    def test_paywall_dates(self):
        # The words come from elder-script.json (test_elder_path.py checks all six languages). Here: the real day labels.
        paywall = (APP / "Onboarding/PaywallIntroSteps.swift").read_text()
        config = (APP / "V13/OnboardingConfig.swift").read_text()
        source = config.split("enum StepKind")[0]
        source += paywall[paywall.index("enum PaywallIntro"):paywall.index("    /// ストアが実際に")] + "}\n"
        source += """
let now = Date(timeIntervalSince1970: 1711796400)
for lang in CommandLine.arguments.dropFirst() {
    L10n.lang = lang
    let locale = Locale(identifier: lang == "en" ? "en_US" : lang == "ja" ? "ja_JP" : lang)
    let dates = [5, 7].map { PaywallIntro.dayLabel(after: $0, from: now) }
    let expected = [5, 7].map { offset in
        Calendar.current.date(byAdding: .day, value: offset, to: now)!.formatted(.dateTime.month(.abbreviated).day().locale(locale))
    }
    print(String(decoding: try JSONEncoder().encode([dates, expected]), as: UTF8.self))
}
"""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "main.swift"
            path.write_text(source)
            result = subprocess.check_output(["swift", str(path), *START], text=True)
        rows = list(map(json.loads, result.splitlines()))
        self.assertEqual(len(rows), len(START))
        for lang, (dates, expected) in zip(START, rows):
            with self.subTest(lang=lang):
                self.assertEqual(dates, expected)
