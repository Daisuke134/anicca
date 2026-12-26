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

    def test_history_starts_below_fixed_header(self):
        history = self.source.split("struct ChatView: View {", 1)[1].split("var body: some View {", 1)[1].split("inputBar", 1)[0]
        self.assertRegex(history, r"VStack\(spacing: 0\)\s*\{\s*header\s+streakStrip\s+ScrollViewReader")
        self.assertNotIn(".overlay(alignment: .top) { header }", history)
        self.assertNotIn("headerHeight", history)
        self.assertIn(".padding(.top, 10)", history)

    def test_bubble_exposure_uses_the_scroll_viewport_only(self):
        probe = self.source.split("private func exposureProbe(", 1)[1].split("private func recordExposure(", 1)[0]
        self.assertIn("geo.frame(in: .named(Self.scrollSpaceName))", probe)
        self.assertIn("header: 0, height: scrollTracker.viewportHeight, foreground: chatInFront", probe)

    def test_swift_unit_tests_are_registered_in_xcode_project(self):
        self.assertTrue(SCROLL_TESTS.is_file())
        pbx = PBXPROJ.read_text(encoding="utf-8")
        self.assertIn("ChatScrollPolicyTests.swift in Sources", pbx)
        self.assertIn("/* ChatScrollPolicyTests.swift */ = {isa = PBXFileReference;", pbx)
        self.assertGreaterEqual(pbx.count("ChatScrollPolicyTests.swift"), 4)

    def test_voice_sheet_and_tab_exit_hold_exposure(self):
        self.assertIn("@Binding private var showVoice: Bool", self.source)
        gate = self.source.split("private var chatInFront: Bool", 1)[1].split("@ViewBuilder", 1)[0]
        view = self.source.split("struct ChatView: View {", 1)[1].split("@MainActor init(", 1)[0]
        self.assertIn(r"@Environment(\.scenePhase) private var scenePhase", view)
        self.assertIn("scenePhase == .active", gate)
        self.assertNotIn("showComedy", gate)
        self.assertIn("!showVoice", gate)
        self.assertIn("chatPresented", gate)
        self.assertIn(".onDisappear { chatPresented = false; focused = false; V13Analytics.chatClosed() }", self.source)

    def test_history_is_captured_before_the_request(self):
        delivery = self.source.split("private func deliver(", 1)[1].split("private var chatInFront", 1)[0]
        before, after = delivery.split("Task { @MainActor", 1)
        self.assertIn("let priorTurns = messages.filter", before)
        self.assertNotIn("priorTurns: messages.filter", after)
        self.assertEqual(after.count("priorTurns: priorTurns"), 2)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_response_during_verification_uses_original_time_and_bubble(self):
        source = self.source
        start = source.index("    private struct PendingExposure")
        pending = source[start:source.index("    @State private var unseen", start)]
        waiting = next(line for line in source.splitlines() if "var awaitingVerification:" in line)
        methods = source[source.index("    private func submitResearchDecision("):source.index("    private func retryCard(")]
        drain = source[source.index("            productionVerified = verified"):source.index("            ReminderPlanner.logDeliveredOnOpen")]
        send = source[source.index("        if let researchReplyID {"):source.index("        var ctx =", source.index("        if let researchReplyID {"))]
        harness = """import Foundation
struct ChatDecisionReceipt { let choice, caseID: String; let issuedMS: Int64 = 123 }
class DecisionRecorder {
    static let shared = DecisionRecorder()
    typealias SurveyPermission = Int
    var surveyPermission: Int? = 1
    var events: [String] = []
    var time: Date?
    func recordSignedChat(_ proof: ChatDecisionReceipt, priorTurns: Int, answers: Int,
                          at: Date, production: Bool, permission: Int) { events.append(proof.caseID) }
    func chatReplyShown(caseId: String, priorTurns: Int, answers: Int, at: Date, production: Bool) { events.append(caseId) }
    func record(_ event: String, caseId: String, at: Date = Date()) { events.append(event + caseId); time = at }
    func benefitInvitation(caseId: String, at: Date, issuedMS: Int64?) -> Int? {
        precondition(issuedMS == 123)
        return 1
    }
}
struct Bubble { let id = UUID() }
class Probe {
    let state = (answers: 1, other: 0)
    var messages = [Bubble()]
    var active = true
    var productionVerified: Bool?
    var researchReplyID: String?
    var benefit: (UUID, Int)?
""" + pending + waiting.replace("@State ", "") + "\n" + methods + """
    func verify(_ verified: Bool) {
""" + drain + """
    }
    func send() {
""" + send + """
        messages.append(Bubble())
    }
    func expose(_ key: String, choice: String = "listen") {
        submitResearchDecision(messages.last!.id, pending: PendingExposure(permission: 1,
            proof: ChatDecisionReceipt(choice: choice, caseID: key), priorTurns: 1))
    }
}
let r = DecisionRecorder.shared
let p = Probe()
p.expose("first")
p.messages.append(Bubble())
p.expose("second")
let start = Date()
p.send()
let end = Date()
p.send()
precondition(r.events.isEmpty)
p.verify(true)
precondition(r.events == ["first", "second", "respondedsecond"])
precondition(r.time! >= start && r.time! <= end && p.benefit == nil)
r.events = []
let q = Probe()
q.expose("pass", choice: "pass")
q.send()
q.verify(true)
precondition(r.events == ["pass"])
r.events = []
for scenario in 0...2 {
    let s = Probe()
    s.expose("ignored")
    s.send()
    if scenario == 1 { r.surveyPermission = 2 }
    if scenario == 2 { s.active = false }
    s.verify(scenario != 0)
    r.surveyPermission = 1
    precondition(r.events.isEmpty)
}
"""
        run = subprocess.run(["swift", "-"], input=harness, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr[:1000])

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
    @unittest.skipUnless(sys.platform == "darwin", "Uses Apple frameworks")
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
precondition(ChatExposure.visible(reply.offsetBy(dx: 0, dy: -120), header: 0, height: 600, foreground: true))
precondition(!ChatExposure.visible(reply.offsetBy(dx: 0, dy: -121), header: 0, height: 600, foreground: true))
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
