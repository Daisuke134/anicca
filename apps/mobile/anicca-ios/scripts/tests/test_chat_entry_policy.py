"""Source-only release invariants for plain chat, not native UI evidence."""
from pathlib import Path
import re
import unittest

APP = Path(__file__).resolve().parents[2]


class ChatEntryPolicyTests(unittest.TestCase):
    def setUp(self):
        self.chat = (APP / "aniccaios/V13/ChatView.swift").read_text()
        self.config = (APP / "aniccaios/V13/OnboardingConfig.swift").read_text()
        self.ordinary_steps = self.config.split("static var steps:", 1)[1].split("static var diagnosticSteps:", 1)[0]
        self.send = self.chat.split("private func send(editor:", 1)[1].split("private func submit(", 1)[0]

    def test_standard_entry_has_one_welcome_not_intake_or_plans(self):
        self.assertIn("return [welcomeStep]", self.ordinary_steps)
        self.assertNotIn('key: "goal"', self.ordinary_steps)
        self.assertNotIn(".paywall(index:", self.ordinary_steps)

    def test_the_elder_starts_in_chat_without_a_question_catalog(self):
        greeting = self.chat.split("private var greeting: String {", 1)[1].split("private var headerHeight", 1)[0]
        for locale, ai, tradition in (
            ("ja", "AI長老", "テーラワーダ"), ("en", "AI", "Theravada"),
            ("es", "IA", "theravada"), ("fr", "IA", "theravāda"),
            ("de", "KI", "Theravada"), ("ptBR", "IA", "theravada"),
        ):
            with self.subTest(locale=locale):
                line = greeting.rsplit(f'{locale}: "', 1)[1].split('"', 1)[0]
                self.assertIn(ai, line)
                self.assertIn(tradition, line)
                self.assertNotRegex(line, r"[?？]")
        self.assertIn("InterviewView()", self.chat)
        self.assertIn("await offerOpening()", self.chat)
        opening = self.chat.split("func offerOpening()", 1)[1].split("\n    }", 1)[0]
        self.assertIn("ConsentStore.revision()", opening)
        self.assertIn("messages.append(ChatMessage", opening)
        self.assertIn("fromUser: false", opening)
        self.assertIn("persist()", opening)
        client = (APP / "aniccaios/V13/ChatClient.swift").read_text().split("func opening(", 1)[1]
        self.assertLess(opening.index(".opening(id:"), opening.index("history.claimOpening("))
        self.assertLess(opening.index("history.canClaimOpening("), opening.index(".opening(id:"))
        gate = opening.split("authorized: { firstAttempt in", 1)[1].split("}),", 1)[0]
        for check in ("!Task.isCancelled", "canOpenConversation", "ConsentStore.revision() == revision",
                      "Calendar.current.isDateInToday(now)", "messages.last?.id == prior",
                      "!firstAttempt || history.claimOpening("):
            self.assertIn(check, gate)
        self.assertLess(client.index("await credential("), client.index("authorized(attempt == 0)"))
        self.assertLess(client.index("authorized(attempt == 0)"), client.index("chatSession.data(for: req)"))
        self.assertNotRegex(opening, r"quotaCount|\.reply\(|submit\(|\.recordConversation\(")
        self.assertIn('ctx["recent_chat"] = recent', self.send)

    def test_practice_examples_are_still_available_in_the_plus_menu(self):
        replies = self.chat.split("private var quickReplies:", 1)[1].split("\n    }", 1)[0]
        self.assertEqual(re.findall(r'L10n.t\("([^"]+)"', replies), ["いまから行ってくる", "あとでやる", "ちょっとつらい"])
        self.assertLess(replies.rfind("L10n.t("), replies.find("L10n.t6("))
        for locale in ("ja", "en", "es", "fr", "de", "ptBR"):
            with self.subTest(locale=locale):
                self.assertEqual(len(set(re.findall(f'{locale}: "([^"]+)"', replies))), 2)

    def test_pause_and_optional_permission_work_before_the_first_send(self):
        menu = (APP / "aniccaios/V13/MenuSheet.swift").read_text()
        self.assertIn('accessibilityIdentifier("v13-menu-proactive")', menu)
        self.assertIn('ReminderPlanner.setPaused(!enabled)', menu)
        self.assertIn('!ReminderPlanner.isPaused', self.chat)
        action = menu.split('private func notificationSettings()', 1)[1].split('\n    }', 1)[0]
        self.assertLess(action.index('== .notDetermined'), action.index('requestAuthorizationIfNeeded()'))
        self.assertLess(action.index('requestAuthorizationIfNeeded()'), action.index('scheduleNextDays('))
        self.assertIn('UIApplication.openSettingsURLString', action)
        self.assertGreaterEqual(action.count('generation == AppState.shared.chatGeneration'), 2)
        # Bells are written on the phone. They wait for iOS permission, not for AI consent.
        self.assertNotIn('ConsentStore.agreed', action)

    def test_notification_status_reads_without_prompt_and_refreshes_after_settings(self):
        menu = (APP / "aniccaios/V13/MenuSheet.swift").read_text()
        self.assertIn(".task(id: scenePhase == .active && !askingForNotifications)", menu)
        task = menu.split(".task(id:", 1)[1].split("\n        }", 1)[0]
        self.assertIn("await UNUserNotificationCenter.current().notificationSettings()", task)
        self.assertIn("guard !Task.isCancelled", task)
        self.assertIn("authorization = settings.authorizationStatus", task)
        self.assertNotRegex(task, r"requestAuthorization|scheduleNextDays|UIApplication|await notificationSettings\(")
        self.assertEqual(menu.count('accessibilityIdentifier("v13-menu-reminders")'), 1)
        self.assertIn("value: authorization.map(permissionText)", menu)
        mapping = menu.split("func permissionText(", 1)[1].split("\n    }", 1)[0]
        # On only where iOS really lets a bell through. Refused, not asked and unknown all read Off.
        self.assertIn("case .authorized, .provisional, .ephemeral:", mapping)
        self.assertEqual(mapping.count("case ."), 1)
        self.assertLess(mapping.index('en: "On"'), mapping.index("default:"))
        self.assertLess(mapping.index("default:"), mapping.index('en: "Off"'))
        for locale in ("ja", "en", "es", "fr", "de", "ptBR"):
            labels = re.findall(f'{locale}: "([^"]+)"', mapping)
            self.assertEqual(len(set(labels)), 2)
            if locale != "ja":
                self.assertNotRegex("".join(labels), r"[ぁ-んァ-ヶ一-龯]")

    def test_capped_typed_send_keeps_composer_and_does_not_open_plans(self):
        self.assertNotIn("showGate = true", self.send)
        self.assertIn("if !urgent && quotaReached() { showQuotaNotice = true; return }", self.send)
        before, after = self.send.split("if outbox.consumeStop(text) {")
        stop, normal = after.split("}", 1)
        self.assertNotIn('draft = ""', before)
        self.assertEqual(" ".join(stop.split()), 'composerID = UUID() draft = "" return')
        self.assertLess(normal.index("quotaReached()"), normal.index('draft = ""'))
        self.assertIn('accessibilityIdentifier("v13-chat-limit")', self.chat)

    def test_typed_comedy_stays_in_one_chat_with_no_format_picker(self):
        self.assertNotIn('accessibilityIdentifier("v13-comedy")', self.chat)
        self.assertNotIn("requestComedy(", self.chat)
        self.assertIn('"intervention_channel": "chat"', self.send)


if __name__ == "__main__":
    unittest.main()
