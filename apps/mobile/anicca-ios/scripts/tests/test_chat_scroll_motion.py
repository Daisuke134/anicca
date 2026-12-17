"""Offline contract and wiring checks for ChatView scroll history preservation and Reduce Motion."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


APP = Path(__file__).resolve().parents[2]
CHAT_VIEW = APP / "aniccaios/V13/ChatView.swift"
SCROLL_TESTS = APP / "aniccaiosTests/ChatScrollPolicyTests.swift"
PBXPROJ = APP / "aniccaios.xcodeproj/project.pbxproj"


class ChatScrollMotionContracts(unittest.TestCase):
    def setUp(self):
        self.source = CHAT_VIEW.read_text(encoding="utf-8")

    def test_no_unconditional_animated_scroll_or_card_dismissal(self):
        # Every animation in ChatView must be gated by accessibilityReduceMotion.
        self.assertIn("@Environment(\\.accessibilityReduceMotion) private var reduceMotion", self.source)
        self.assertNotRegex(
            self.source,
            r'\.onChange\(of:\s*messages\)[^\n]*withAnimation\s*\{\s*proxy\.scrollTo',
        )
        self.assertNotRegex(
            self.source,
            r'\.onChange\(of:\s*pending\)[^\n]*withAnimation\s*\{\s*proxy\.scrollTo',
        )
        self.assertNotIn("withAnimation { showFeedbackInvite = false }", self.source)
        self.assertNotIn("withAnimation { showClingingSurvey = false }", self.source)

    def test_all_scroll_triggers_route_through_policy_and_apply_scroll(self):
        # Only applyScroll may call proxy.scrollTo("bottom", ...).
        direct_scroll_calls = re.findall(r'proxy\.scrollTo\("bottom",\s*anchor:\s*\.bottom\)', self.source)
        self.assertEqual(
            len(direct_scroll_calls),
            2,
            "proxy.scrollTo(\"bottom\") should only exist in the animated and reduced-motion branches of applyScroll",
        )
        self.assertRegex(self.source, r'applyScroll\(\s*scrollTracker\.onAppear\(')
        self.assertRegex(self.source, r'applyScroll\(\s*scrollTracker\.onInviteAnchorChanged\(\),\s*with:\s*proxy\s*\)')
        self.assertRegex(self.source, r'applyScroll\(\s*scrollTracker\.onPendingChanged\(')
        self.assertRegex(self.source, r'applyScroll\(\s*scrollTracker\.onKeyboardOrFocus\(')
        self.assertIn("scrollTracker.onMessagesChanged(", self.source)
        self.assertIn("scrollTracker.jumpToLatest(reduceMotion: reduceMotion)", self.source)

    def test_reduced_motion_disables_animations_explicitly(self):
        self.assertIn("transaction.disablesAnimations = true", self.source)
        self.assertIn("ChatScrollPolicy.shouldAnimate(reduceMotion: reduceMotion)", self.source)
        self.assertIn("withTransaction(transaction)", self.source)
        self.assertIn("performMotion { showFeedbackInvite = false }", self.source)
        self.assertIn("performMotion { showClingingSurvey = false }", self.source)

    def test_scroll_geometry_tracks_viewport_and_content_in_named_space(self):
        self.assertIn(".coordinateSpace(name: Self.scrollSpaceName)", self.source)
        self.assertIn("scrollTracker.updateContentFrame(", self.source)
        self.assertIn("scrollTracker.updateViewportHeight(", self.source)
        self.assertIn("v13-chat-jump-latest", self.source)

    def test_swift_unit_tests_are_registered_in_xcode_project(self):
        self.assertTrue(SCROLL_TESTS.is_file())
        pbx = PBXPROJ.read_text(encoding="utf-8")
        self.assertIn("ChatScrollPolicyTests.swift in Sources", pbx)
        self.assertIn("/* ChatScrollPolicyTests.swift */ = {isa = PBXFileReference;", pbx)
        self.assertGreaterEqual(pbx.count("ChatScrollPolicyTests.swift"), 4)

    def test_delivery_waits_for_visible_bubble_and_consent(self):
        delivery = self.source.split("private func deliver(", 1)[1].split("private var chatInFront", 1)[0]
        self.assertNotIn("chatReplyShown(", delivery)
        self.assertNotIn("chatReplyDelivered(", delivery)
        self.assertIn("unseen.removeValue(forKey: id)", self.source)
        self.assertIn("!showFeedbackSheet && !showSurveySheet", self.source)
        self.assertIn("FeedbackInviteCard(showSheet: $showFeedbackSheet)", self.source)
        self.assertIn("ClingingSurveyCard(showSheet: $showSurveySheet)", self.source)
        self.assertIn("if productionVerified == nil", self.source)
        self.assertIn("permission == recorder.surveyPermission", self.source)

    def test_ios16_compatibility_no_ios17_only_scroll_apis(self):
        # Deployment target is iOS 16.6; avoid unguarded iOS 17/18-only scroll modifiers.
        for forbidden in (
            ".scrollPosition(",
            ".defaultScrollAnchor(",
            ".onScrollGeometryChange(",
            ".onScrollPhaseChange(",
        ):
            self.assertNotIn(forbidden, self.source)

    @unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "SwiftUI SDK required")
    def test_swiftui_motion_helper_typechecks(self):
        start = self.source.index("    private func performMotion(")
        end = self.source.index("    private func applyScroll(", start)
        code = """import SwiftUI
enum ChatScrollPolicy {
    static func shouldAnimate(reduceMotion: Bool) -> Bool { !reduceMotion }
}
@MainActor struct MotionCheck {
    let reduceMotion: Bool
""" + self.source[start:end] + "}"
        run = subprocess.run(["swiftc", "-typecheck", "-"], input=code, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)

    @unittest.skipUnless(shutil.which("swift"), "Swift toolchain unavailable")
    def test_swift_policy_standalone_execution(self):
        start = self.source.index("enum ChatScrollCommand:")
        end = self.source.index("@MainActor\nfinal class ChatScrollTracker:")
        policy_src = self.source[start:end]
        harness = (
            "import Foundation\nimport CoreGraphics\n"
            + policy_src
            + """
let m1 = UUID(), m2 = UUID(), m3 = UUID()
var p = ChatScrollPolicy()
let reply = CGRect(x: 0, y: 100, width: 180, height: 40)
precondition(ChatExposure.visible(reply, header: 120, height: 600, foreground: true))
precondition(!ChatExposure.visible(reply, header: 120, height: 600, foreground: false))
precondition(!ChatExposure.visible(reply, header: 121, height: 600, foreground: true))
precondition(!ChatExposure.visible(reply, header: 0, height: 110, foreground: true))
precondition(!ChatExposure.visible(.zero, header: 0, height: 600, foreground: true))
precondition(ChatExposure.visible(reply.offsetBy(dx: 0, dy: 460), header: 120, height: 600, foreground: true))
precondition(p.onAppear(hasMessages: true) == .scrollToBottom(animated: false))
p.updateGeometry(contentHeight: 1600, contentMaxY: 700, viewportHeight: 700)
p.updateGeometry(contentHeight: 1600, contentMaxY: 960, viewportHeight: 700)
precondition(!p.isPinnedToBottom)
precondition(p.onAppear(hasMessages: true) == .none)
precondition(p.onMessagesChanged(previousCount: 10, newCount: 11, previousLastID: m1, newLastID: m2, newLastFromUser: false, reduceMotion: false) == .none)
precondition(p.showJumpToLatest)
precondition(p.onPendingChanged(pending: 1, reduceMotion: false) == .none)
precondition(p.jumpToLatest(reduceMotion: true) == .scrollToBottom(animated: false))
precondition(p.isPinnedToBottom && !p.showJumpToLatest)
precondition(p.onMessagesChanged(previousCount: 11, newCount: 12, previousLastID: m2, newLastID: m3, newLastFromUser: false, reduceMotion: true) == .scrollToBottom(animated: false))
precondition(p.onMessagesChanged(previousCount: 12, newCount: 13, previousLastID: m3, newLastID: UUID(), newLastFromUser: false, reduceMotion: false) == .scrollToBottom(animated: true))
"""
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "CheckScrollPolicy.swift"
            path.write_text(harness, encoding="utf-8")
            run = subprocess.run(["swift", str(path)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
