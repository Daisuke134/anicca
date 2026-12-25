#!/usr/bin/env python3
"""Source integration guard; the companion simulator test is runtime evidence."""
from pathlib import Path
import unittest

APP = Path(__file__).resolve().parents[2]
V13 = APP / "aniccaios" / "V13"


class ExactR02UIGuard(unittest.TestCase):
    def read(self, name):
        return (V13 / (name + ".swift")).read_text(encoding="utf-8")

    def test_startup_and_phone_keep_consent_separate(self):
        config = self.read("OnboardingConfig")
        self.assertIn("return [welcomeStep]", config)
        self.assertIn('-ANICCA_DIAGNOSTIC_INTAKE', config)
        chat, voice, menu = (self.read(n) for n in ("ChatView", "VoiceDuet", "MenuSheet"))
        self.assertEqual(chat.count("VoiceDuet(autoStart: true)"), 1)
        self.assertNotIn('v13-duet-open', menu)
        for old in ("Anicca picks", "Start live conversation", "Type and play manually",
                    "30 seconds of on-device dictation"):
            self.assertNotIn(old, voice)
        self.assertNotIn('v13-chat-dictate', chat)
        self.assertNotIn("liveAudioConsent", voice)
        self.assertIn("case .member = owner", voice)
        self.assertIn("memberGrant.isForCurrentMember", voice)
        self.assertIn("Button(consentLabel) { runConsent(.grant) }", voice)
        self.assertIn("case .grant: decision = try await access.setByUser(true)", voice)
        self.assertIn("case .revoke: decision = try await access.setByUser(false)", voice)
        self.assertIn("currentMember == owner else { return }", voice)
        self.assertIn("guard decision.granted, !held(owner) else { return }", voice)
        self.assertIn("presented && canRequest && hasGrant", voice)
        self.assertIn("guard canStart, let memberGrant else { return }", voice)
        self.assertEqual(voice.count("live.start("), 1)
        self.assertIn("grant: memberGrant) { hasGrant && ConsentStore.agreed }", voice)

    def test_four_tabs_and_localized_fallbacks_do_not_depend_on_a_paid_model(self):
        tabs, copy = (self.read(n) for n in ("MainTabsView", "UICopy"))
        for tab in (0, 1, 2, 3, 4):
            self.assertIn(f'.tag({tab})', tabs)
        self.assertIn('ElderRoomView(open: { tab = $0 }).id(account.chatGeneration).tag(0)', tabs)
        self.assertIn("PracticeView(onOpenChat:", tabs)
        self.assertIn('item(2, "leaf", L10n.t6(', tabs)
        self.assertNotIn("UICopyIntent.tabFuture", tabs)
        for intent in ("tabHome", "tabInterview", "tabShare",
                       "interviewTitle", "interviewSubtitle", "interviewStart",
                       "growthTitle", "growthSubtitle", "growthShare"):
            self.assertIn(f'copy.text(UICopyIntent.{intent}, fallback: L10n.t6(', tabs)
        self.assertIn('text(_ intent: String, fallback: @autoclosure', copy)
        self.assertIn('!generated.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty', copy)
        self.assertIn('else { return fallback() }', copy)
        self.assertIn('fetchUICopy(', copy)

    def test_user_can_exit_interview_and_send_without_preemptive_plan_selection(self):
        inter, chat = (self.read(n) for n in ("InterviewView", "ChatView"))
        self.assertIn('v13-iv-exit', inter)
        self.assertIn('v13-iv-close', inter)
        self.assertNotIn('showComedy', chat)
        self.assertNotIn('dictation.stopAll()', chat)
        self.assertIn('if !crisis && quotaReached() { showQuotaNotice = true; return }', chat)
        self.assertIn('.accessibilityIdentifier("v13-chat-send")', chat)


if __name__ == "__main__":
    unittest.main()
