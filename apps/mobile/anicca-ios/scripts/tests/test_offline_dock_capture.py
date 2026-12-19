"""Static safety and evidence contract for the explicit simulator-only fixture."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"


class OfflineDockCaptureTests(unittest.TestCase):
    def test_fixture_requires_debug_simulator_build_and_launch_argument(self):
        root = (APP / "V13/V13Root.swift").read_text()
        self.assertIn("#if DEBUG && OFFLINE_DOCK_CAPTURE && targetEnvironment(simulator)", root)
        self.assertIn('arguments.contains("-offlineDockCapture")', root)
        self.assertRegex(root, r"if OfflineDockCapture.enabled \{\s+MainTabsView\(\)")

    def test_fixture_blocks_known_startup_and_tab_side_effects(self):
        for name, count in {
            "AppDelegate.swift": 3,
            "AppState.swift": 1,
            "aniccaiosApp.swift": 2,
            "V13/ChatView.swift": 3,
            "Services/AnalyticsManager.swift": 1,
        }.items():
            self.assertEqual((APP / name).read_text().count("!OfflineDockCapture.enabled"), count, name)

    def test_capture_selectors_and_synthetic_actions(self):
        flow = (ROOT / "maestro/dock-evidence/ja.yaml").read_text()
        self.assertEqual(re.findall(r"takeScreenshot: (.+)", flow),
                         ["ja-04-share", "ja-01-interview", "ja-02-future", "ja-00-home"])
        self.assertEqual(flow.count('ANICCA_LANG: ja'), 2)
        self.assertIn('tapOn: { id: "v13-gift"', flow)
        self.assertIn('tapOn: { id: "v13-chat-dismiss-keyboard"', flow)
        self.assertIn("stopApp", flow)
        self.assertEqual(flow.count(\'id: "offline-dock-active"\'), 2)
        for path in ("Config.swift", "V13/ManagerClient.swift"):
            self.assertIn(\'if OfflineDockCapture.enabled { return URL(string: "http://127.0.0.1:9")\', (APP / path).read_text())
        self.assertNotRegex(flow, r'tapOn: [^\n]*(tab-3|chat-send|voice-call|growth-share|future-generate)')
