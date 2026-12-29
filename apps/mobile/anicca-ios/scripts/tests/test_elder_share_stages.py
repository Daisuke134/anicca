"""Source integration checks for the jar and seven-day share sheet."""
from pathlib import Path
import shutil
import subprocess
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
SHARE = (APP / "V13/Elder/ElderShare.swift").read_text()


class ElderShareStages(unittest.TestCase):
    def test_shown_only_on_the_ready_button_and_inside_menu_viewport(self):
        menu = (APP / "V13/MenuSheet.swift").read_text()
        self.assertIn("ElderShareProbe(surface: surface", SHARE.split("if let picture {", 1)[1].split(".onAppear", 1)[0])
        self.assertIn("ElderShareProbe(surface: .friend", menu)
        self.assertIn("@State private var inviteExposure", menu)
        self.assertIn("proxy.safeAreaInsets", menu)
        self.assertIn("!showDailyWords && !showFeedbackSheet", menu)
        self.assertIn("scenePhase == .active && enabled", SHARE)
        self.assertEqual(SHARE.count("V13Analytics.shareButtonShown("), 1)

    def test_fixed_buttons_use_the_uncovered_room_safe_area(self):
        room = (APP / "V13/Elder/ElderRoomView.swift").read_text()
        self.assertNotIn("UIScreen.main.bounds", SHARE.split("if let picture {", 1)[1].split(".onAppear", 1)[0])
        self.assertIn(r"@Environment(\.elderShareViewport)", SHARE)
        self.assertIn("ElderShareProbe(surface: surface, viewport: viewport,", SHARE)
        self.assertIn("static let defaultValue = CGRect.zero", SHARE)
        self.assertIn("proxy.safeAreaInsets", room)
        self.assertIn("proxy.frame(in: .global).inset(by: UIEdgeInsets(", room)
        self.assertIn(".onChange(of: frame) { roomViewport = $0 }", room)
        viewport = room.split(r".environment(\.elderShareViewport,", 1)[1].split(")", 1)[0]
        for cover in ("showMenu", "showBell", "bellAfterMenu", "showPlans", "plansAfterMenu", "choosingLength"):
            self.assertIn("!" + cover, viewport)
        self.assertIn("? roomViewport : .zero", viewport)

    @unittest.skipUnless(shutil.which("swift"), "Swift required")
    def test_visible_once_across_redraw_and_sheet_return(self):
        start = SHARE.index("struct ElderShareExposure {")
        policy = SHARE[start:SHARE.index("\n}", start) + 2]
        harness = """
#if canImport(CoreGraphics)
import CoreGraphics
#else
import Foundation
#endif
""" + policy + """
var exposure = ElderShareExposure()
let viewport = CGRect(x: 0, y: 100, width: 320, height: 400)
let row = CGRect(x: 10, y: 150, width: 300, height: 44)
func show(_ frame: CGRect, _ active: Bool = true, _ surface: String = "friend") -> Bool {
    let visible = ElderShareExposure.visible(frame: frame, viewport: viewport, active: active)
    return exposure.record(visible ? surface : nil)
}
precondition(!show(.zero))
precondition(!ElderShareExposure.visible(frame: row, viewport: .zero, active: true))
precondition(!show(row.offsetBy(dx: 11, dy: 0)))
precondition(!show(row.offsetBy(dx: 0, dy: 307)))
precondition(!show(row.offsetBy(dx: 0, dy: -100)))
precondition(!show(row.offsetBy(dx: 0, dy: -51)))
precondition(!show(row.offsetBy(dx: 0, dy: 350)))
precondition(!show(row, false))
precondition(show(row))
precondition(!show(row))
precondition(!show(row, false))
precondition(!show(row))
precondition(show(row, true, "seven"))
precondition(!show(row, true, "seven"))
precondition(show(row, true, "jar"))
"""
        run = subprocess.run(["swift", "-"], input=harness, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)

    def test_button_and_sheet_report_separate_stages(self):
        self.assertIn('Button {', SHARE)
        action, sheet = SHARE.split('.sheet(isPresented: $sharing)', 1)
        self.assertIn('guard !sharing else { return }', action)
        self.assertIn('V13Analytics.shareTapped(surface.rawValue)', action)
        self.assertIn('sharing = true', action)
        self.assertNotIn('simultaneousGesture', SHARE)
        self.assertIn('ShareSheet(items: items, onComplete:', sheet)
        self.assertIn('return [picture, ElderShareButton.message(for: surface)]', SHARE)
        self.assertIn('return [url, ElderShareButton.friendPrompt]', SHARE)
        self.assertEqual(SHARE.count("ElderShareAction(surface: surface, picture: picture)"), 2)
        self.assertNotIn("ShareLink(", SHARE)
        complete, presented = sheet.split('onPresented:', 1)
        self.assertIn('V13Analytics.shareCompleted(surface.rawValue)', complete)
        self.assertIn('V13Analytics.sharePresented(surface.rawValue)', presented)
        for stage in ('Tapped', 'Presented', 'Completed'):
            self.assertEqual(SHARE.count(f'V13Analytics.share{stage}('), 1)
        wrapper = (APP / "Views/Feed/QuoteCardView.swift").read_text()
        self.assertIn('guard !didRecordPresentation else { return }', wrapper)
        self.assertIn('if completed && error == nil', wrapper)

    def test_events_only_add_flow_and_surface(self):
        manager = (APP / "Services/AnalyticsManager.swift").read_text()
        analytics = (APP / "V13/V13Analytics.swift").read_text()
        for stage in ('ButtonShown', 'Tapped', 'Presented', 'Completed'):
            suffix = "button_shown" if stage == "ButtonShown" else stage.lower()
            self.assertIn(f'case elderShare{stage} = "elder_share_{suffix}"', manager)
            method = analytics.split(f'func share{stage}(', 1)[1].split('\n    }', 1)[0]
            self.assertIn(f'track(.elderShare{stage}, properties: ["flow": flow, "surface": surface])', method)

    def test_existing_picture_link_and_button(self):
        self.assertIn('func render() -> Image?', SHARE)
        self.assertIn(r'https://aniccaai.com/go/anicca?ct=app_\(rawValue)', SHARE)
        self.assertIn(r'+ "\n" + surface.link', SHARE)
        self.assertIn('surface == .friend ? "elder-share-friend" : "elder-share"', SHARE)
        self.assertIn('.accessibilityIdentifier(buttonID)', SHARE)
        self.assertIn('.accessibilityIdentifier("v13-menu-friend")', SHARE)

    def test_launch_buffers_share_stages_until_store_context(self):
        manager = (APP / "Services/AnalyticsManager.swift").read_text()
        launch = manager.split('func isLaunchMeasurement(', 1)[1].split('default:', 1)[0]
        for stage in ('ButtonShown', 'Tapped', 'Presented', 'Completed'):
            self.assertIn(f'.elderShare{stage}', launch)
