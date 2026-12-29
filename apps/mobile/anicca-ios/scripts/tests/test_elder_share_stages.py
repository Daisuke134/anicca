"""Source integration checks for the jar and seven-day share sheet."""
from pathlib import Path
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
SHARE = (APP / "V13/Elder/ElderShare.swift").read_text()


class ElderShareStages(unittest.TestCase):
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
        self.assertIn('guard completed, error == nil', wrapper)

    def test_events_only_add_flow_and_surface(self):
        manager = (APP / "Services/AnalyticsManager.swift").read_text()
        analytics = (APP / "V13/V13Analytics.swift").read_text()
        for stage in ('Tapped', 'Presented', 'Completed'):
            self.assertIn(f'case elderShare{stage} = "elder_share_{stage.lower()}"', manager)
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
        for stage in ('Tapped', 'Presented', 'Completed'):
            self.assertIn(f'.elderShare{stage}', launch)
