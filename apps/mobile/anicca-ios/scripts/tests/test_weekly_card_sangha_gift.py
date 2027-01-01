"""Source integration checks for the weekly insight card and Sangha Gift referral links."""
from pathlib import Path
import re
import json
import shutil
import subprocess
import sys
import unittest

APP = Path(__file__).resolve().parents[2] / "aniccaios"
GIFT = (APP / "V13/Elder/SanghaGift.swift").read_text()
CARD = (APP / "V13/Elder/ElderWeeklyCard.swift").read_text()
ROOT = (APP / "V13/V13Root.swift").read_text()
MENU = (APP / "V13/MenuSheet.swift").read_text()
ONBOARDING = (APP / "V13/OnboardingState.swift").read_text()
ANALYTICS = (APP / "V13/V13Analytics.swift").read_text()
MANAGER = (APP / "Services/AnalyticsManager.swift").read_text()


class SanghaGiftLinks(unittest.TestCase):
    def test_code_is_random_alphanumeric_and_stable(self):
        self.assertIn('static let codeKey = "v13.sanghaGift.code"', GIFT)
        self.assertIn('static let codeLength = 10', GIFT)
        self.assertIn('static let minCodeLength = 6', GIFT)
        self.assertIn('static let maxCodeLength = 20', GIFT)
        self.assertIn('(minCodeLength...maxCodeLength).contains(code.count)', GIFT)
        self.assertIn('(48...57).contains(scalar.value) || (65...90).contains(scalar.value)', GIFT)
        self.assertIn('defaults.set(code, forKey: codeKey)', GIFT)

    def test_share_link_uses_the_existing_go_route_and_gift_ct(self):
        self.assertIn('static let ctPrefix = "gift_"', GIFT)
        self.assertIn('components.path = "/go/anicca"', GIFT)
        self.assertIn('URLQueryItem(name: "ct", value: ctPrefix + code)', GIFT)
        self.assertIn('components.scheme = "anicca"', GIFT)
        self.assertIn('components.host = "gift"', GIFT)
        self.assertIn('URLQueryItem(name: "ref", value: code)', GIFT)
        # The shared message is the card text plus the working link.
        self.assertIn('SanghaGift.shareLink(code: code)', CARD)
        self.assertIn("SanghaGift.deepLink(code: code)", CARD)

    def test_parse_accepts_scheme_web_and_go_links_only(self):
        for piece in (
            'guard scheme == "https", hosts.contains(host) else { return nil }',
            'if path == "/gift" || path == "/gift/"',
            'if path == "/go/anicca"',
            'guard ct.lowercased().hasPrefix(ctPrefix) else { return nil }',
            'String(ct.dropFirst(ctPrefix.count))',
            'if path.hasPrefix("/gift/")',
            'guard host == "gift" else { return nil }',
            'return SanghaGiftLink(code: code, source: "scheme")',
            'return SanghaGiftLink(code: code, source: "link")',
            'return SanghaGiftLink(code: code, source: "go")',
            'normalize(query["ref"] ?? query["code"] ?? firstPath)',
        ):
            self.assertIn(piece, GIFT)
        self.assertIn('let scheme = components.scheme?.lowercased()', GIFT)
        self.assertIn('let host = components.host?.lowercased()', GIFT)
        # Only https is accepted for web links; invalid/unknown paths fall through to nil.
        self.assertIn('guard scheme == "https"', GIFT)
        self.assertNotIn('scheme == "http"', GIFT)
        self.assertTrue(GIFT.rstrip().endswith("}"))
        self.assertIn("return nil\n    }", GIFT)

    def test_pending_join_clears_and_expires(self):
        self.assertIn('static let pendingJoinCode = "v13.sanghaGift.pending"', GIFT)
        self.assertIn('static let pendingJoinAt = "v13.sanghaGift.pendingAt"', GIFT)
        self.assertIn('static let pendingLifetime: TimeInterval = 14 * 24 * 60 * 60', GIFT)
        take = GIFT.split("static func takePendingJoin(")[1].split("\n    }", 1)[0]
        self.assertLess(take.index("defaults.removeObject(forKey: pendingJoinCode)"), take.index("guard let code = normalize(stored)"))
        self.assertIn("age >= 0, age <= pendingLifetime", take)

    def test_deep_link_is_handled_before_the_legacy_scheme_guard(self):
        body = ROOT.split(".onOpenURL { url in", 1)[1].split("} else if url.host", 1)[0]
        self.assertIn("SanghaGift.handle(url, onboarding: state.step < OnboardingConfig.steps.count)", body)
        self.assertLess(body.index("SanghaGift.handle(url, onboarding: state.step < OnboardingConfig.steps.count)"), body.index('guard url.scheme == "anicca" else { return }'))


class WeeklyCard(unittest.TestCase):
    def test_insight_uses_seven_civil_days_like_practice_progress(self):
        self.assertIn("static let window = 7", CARD)
        self.assertIn("return (-(window - 1)...0).compactMap", CARD)
        practice = CARD.split("static func isPractice(", 1)[1].split("\n    }", 1)[0]
        for piece in ("(0...1440).contains(value)", "value > 0", "day.deeds", "day.aware", "(0..<5).contains($0)"):
            self.assertIn(piece, practice)
        init = CARD.split("init(days: [String: PracticeLog.Day], today: String)", 1)[1].split("\n    }", 1)[0]
        self.assertIn("guard let day = days[key] else { continue }", init)
        self.assertIn("if Self.isPractice(day) { practiced += 1 }", init)
        self.assertIn("aware += max(0, day.aware ?? 0)", init)
        self.assertIn("if let value = day.minutes, (0...1440).contains(value) { total += value }", init)

    def test_card_is_a_fixed_portrait_share_image(self):
        self.assertIn("static let size = CGSize(width: 360, height: 640)", CARD)
        self.assertIn("renderer.scale = 3", CARD)
        self.assertIn("renderer.isOpaque = true", CARD)
        self.assertIn("astryx-exception-file:", CARD)
        self.assertIn("ElderWeeklyCardCopy.title(surface)", CARD)
        self.assertIn("aniccaai.com", CARD)

    def test_menu_offers_both_cards_and_counts_only_real_sends(self):
        self.assertEqual(MENU.count("WeeklyCardShareRow(surface: .week)"), 1)
        self.assertEqual(MENU.count("WeeklyCardShareRow(surface: .gift)"), 1)
        self.assertIn('surface == .week ? "v13-menu-weekly-card" : "v13-menu-gift"', CARD)
        row = CARD.split("struct WeeklyCardShareRow", 1)[1]
        self.assertIn("ShareSheet(items: items", row)
        self.assertIn("onSent:", row)
        self.assertIn("V13Analytics.weeklyCardShared(code, surface: surface.rawValue)", row)
        self.assertIn("V13Analytics.sanghaGiftShared(code, surface: surface.rawValue)", row)
        sheet = row.split(".sheet(isPresented: $sharing", 1)[1]
        self.assertLess(sheet.index("onSent:"), sheet.index("V13Analytics.weeklyCardShared"))
        self.assertEqual(row.count("V13Analytics.weeklyCardShared("), 1)
        self.assertEqual(row.count("V13Analytics.sanghaGiftShared("), 1)
        self.assertNotIn(".onAppear", row)
        self.assertIn("items = shareItems()", row)
        self.assertIn("guard surface == .week else", row)
        self.assertIn("onDismiss: { items = [] }", row)
        # The image is rendered and passed with the message, not a bare URL.
        self.assertIn("return [picture, text]", row)
        self.assertIn("WeeklyInsightCardView(insight: insight, surface: surface).renderUIImage()", row)


class GiftMeasurement(unittest.TestCase):
    def test_events_exist_and_share_only_flow_source_code(self):
        expected = {
            "weeklyCardShared": ("weekly_card_shared", {"flow", "surface", "referral_code"}),
            "sanghaGiftShared": ("sangha_gift_shared", {"flow", "surface", "referral_code"}),
            "sanghaGiftOpened": ("sangha_gift_opened", {"flow", "source", "referral_code"}),
            "sanghaGiftJoined": ("sangha_gift_joined", {"flow", "referral_code"}),
        }
        for method, (event, keys) in expected.items():
            self.assertIn(f'case {method} = "{event}"', MANAGER)
            body = ANALYTICS.split(f"static func {method}(", 1)[1].split("\n    }", 1)[0]
            self.assertEqual(set(re.findall(r'"(\w+)":', body)), keys, method)
            self.assertIn(f".{method}", body)
        # K-factor formula is documented next to the events.
        self.assertIn("K-factor = sangha_gift_joined", ANALYTICS)
        # No free text, name, phone, email or answer may enter these payloads.
        for forbidden in ("insight", "text", "name", "email", "phone", "answer", "worry"):
            self.assertNotIn(f'"{forbidden}"', ANALYTICS.split("static func weeklyCardShared(", 1)[1].split("static func bell(", 1)[0])

    def test_handle_and_join_fire_at_the_right_moments(self):
        handle = GIFT.split("static func handle(", 1)[1].split("\n    }", 1)[0]
        self.assertIn("guard let link = parse(url), issuedFormat(link.code)", handle)
        self.assertIn("rememberPending(link, defaults: defaults, now: now)", handle)
        self.assertIn("V13Analytics.sanghaGiftOpened(link.code, source: link.source)", handle)
        consume = GIFT.split("static func consumePendingJoin(", 1)[1].split("\n    }", 1)[0]
        self.assertIn("guard let code = takePendingJoin(defaults: defaults, now: now),", consume)
        self.assertIn("V13Analytics.sanghaGiftJoined(code)", consume)
        advance = ONBOARDING.split("@MainActor func advance()", 1)[1].split("\n    }", 1)[0]
        self.assertLess(advance.index("V13Analytics.onboardingCompleted()"), advance.index("SanghaGift.consumePendingJoin()"))
        self.assertIn("if step == count {", advance)
        # A join is counted only after onboarding finishes, never at link open.
        self.assertEqual(ONBOARDING.count("SanghaGift.consumePendingJoin()"), 1)
        self.assertEqual(GIFT.count("V13Analytics.sanghaGiftJoined("), 1)

    def test_launch_buffers_gift_events_until_store_context(self):
        launch = MANAGER.split("private static func isLaunchMeasurement", 1)[1].split("switch event", 1)[1].split("return true", 1)[0]
        for event in (".weeklyCardShared", ".sanghaGiftShared", ".sanghaGiftOpened", ".sanghaGiftJoined"):
            self.assertRegex(launch, re.escape(event) + r"\b")


class Delivery(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_message_to_receiver(self):
        code = CARD[CARD.index("struct WeeklyInsight:"):CARD.index("struct WeeklyInsightCardView:")]
        day = (APP / "V13/MainTabsView.swift").read_text().split("struct Day: Codable, Equatable {", 1)[1].split("\n    }", 1)[0]
        resolver = (APP / "V13/OnboardingConfig.swift").read_text().split("enum StepKind", 1)[0]
        on_sent = CARD.split("onSent: {", 1)[1].split("\n            })", 1)[0]
        program = GIFT + resolver + """
enum PracticeLog { struct Day {
""" + day + """
} }
enum V13Analytics {
    static var events: [String] = []
    static func weeklyCardShared(_ code: String, surface: String) { events.append("weekly_card_shared" + code) }
    static func sanghaGiftShared(_ code: String, surface: String) { events.append("sangha_gift_shared" + code) }
    static func sanghaGiftOpened(_ code: String, source: String) { events.append(source + code) }
    static func sanghaGiftJoined(_ code: String) { events.append("join" + code) }
}
""" + code + """
let insight = WeeklyInsight(days: ["2026-12-30": .init(minutes: 22, aware: 37)], today: "2026-12-30")
@MainActor func verify(_ url: URL, _ surface: WeeklyCardSurface) {
    let suite = "Gift." + UUID().uuidString
    let receiver = UserDefaults(suiteName: suite)!
    defer { receiver.removePersistentDomain(forName: suite) }
    V13Analytics.events = []
    let code = "ABCDEFGHJK"
    var sent = false
    func onSent() {
""" + on_sent + """
    }
    onSent()
    precondition(sent)
    for _ in 0..<2 { _ = SanghaGift.handle(url, onboarding: true, defaults: receiver) }
    for _ in 0..<2 { _ = SanghaGift.consumePendingJoin(defaults: receiver) }
    let shared = surface == .week ? "weekly_card_shared" : "sangha_gift_shared"
    if V13Analytics.events != [shared + code, "scheme" + code, "join" + code] {
        print("unexpected event sequence")
    }
}
for locale in ["ja", "en", "de", "fr", "es", "pt-BR", "ko"] {
L10n.lang = locale
for surface in [WeeklyCardSurface.week, .gift] {
    let text = ElderWeeklyCardCopy.shareText(insight, code: "ABCDEFGHJK", surface: surface)
    print(text.contains("https://aniccaai.com/go/anicca?ct=gift_ABCDEFGHJK"), text.contains("37"))
    let links = text.components(separatedBy: .newlines).filter { $0.hasPrefix("anicca://") }
    print(links)
    if let link = links.first, let url = URL(string: link) {
        print(SanghaGift.parse(url)?.code ?? "missing")
        MainActor.assumeIsolated { verify(url, surface) }
    }
}
}
"""
        run = subprocess.run(["swift", "-"], input=program, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.splitlines(), [
            "true true", '["anicca://gift?ref=ABCDEFGHJK"]', "ABCDEFGHJK",
            "true false", '["anicca://gift?ref=ABCDEFGHJK"]', "ABCDEFGHJK",
        ] * 7)

    @unittest.skipUnless(shutil.which("swift"), "needs Swift")
    def test_first_open_and_single_join(self):
        program = GIFT + """
enum V13Analytics {
    static var events: [String] = []
    static func sanghaGiftOpened(_ code: String, source: String) { events.append(source + code) }
    static func sanghaGiftJoined(_ code: String) { events.append("join" + code) }
}
@MainActor func test() {
    let suite = "Test." + UUID().uuidString
    let store = UserDefaults(suiteName: suite)!
    defer { store.removePersistentDomain(forName: suite) }
    let start = Date(timeIntervalSince1970: 1000)
    store.set("JKMNPQRSTU", forKey: SanghaGift.codeKey)
    func open(_ code: String, _ seconds: Double = 0) {
        let url = URL(string: "anicca://gift?ref=" + code)!
        SanghaGift.handle(url, onboarding: true, defaults: store, now: start.addingTimeInterval(seconds))
    }
    SanghaGift.handle(SanghaGift.deepLink(code: "PQRSTUVWXZ")!, onboarding: false, defaults: store, now: start)
    SanghaGift.handle(SanghaGift.shareLink(code: "PQRSTUVWXZ")!, onboarding: true, defaults: store, now: start)
    open("JKMNPQRSTU")
    open("ABCDEFGHJK&ref=JKMNPQRSTU")
    open("1234567890")
    open("ABCDEFGHJK")
    open("ABCDEFGHJK", 3)
    open("PQRSTUVWXZ", 4)
    print(store.double(forKey: SanghaGift.pendingJoinAt))
    print(SanghaGift.consumePendingJoin(defaults: store, now: start.addingTimeInterval(60)))
    open("PQRSTUVWXZ", 61)
    print(SanghaGift.consumePendingJoin(defaults: store, now: start.addingTimeInterval(62)))
    print(V13Analytics.events)
    store.removePersistentDomain(forName: suite)
    open("ABCDEFGHJK")
    print(SanghaGift.consumePendingJoin(defaults: store, now: start.addingTimeInterval(14*86400+1)))
}
MainActor.assumeIsolated { test() }
"""
        run = subprocess.run(["swift", "-"], input=program, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.splitlines(), [
            "1000.0", "true", "false", '["schemeABCDEFGHJK", "joinABCDEFGHJK"]', "false",
        ])

    def test_observed_k(self):
        def event(name, user, time, code="ABCDEFGHJK", environment="production"):
            return {"event": name, "properties": {"flow": "v13", "app_environment": environment,
                    "app_id": "ai.anicca.app.ios", "ran_test_build": False,
                    "event_timestamp": time, "distinct_id": user, "referral_code": code}}
        shared, opened, joined = "sangha_gift_shared", "sangha_gift_opened", "sangha_gift_joined"
        def report(rows):
            run = subprocess.run([sys.executable, "-B", str(APP.parent / "scripts/sangha_gift_k.py")],
                                 text=True, input="".join(json.dumps(row) + "\n" for row in rows),
                                 capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            return json.loads(run.stdout)
        self.assertEqual(report([]), {"sharers": 0, "joined": 0, "k": None})
        rows = [event("weekly_card_shared", "a", 1), event(shared, "a", 2),
                event(shared, "b", 1, "JKMNPQRSTU"), event(shared, "c", 1, environment="unknown"),
                event(opened, "a", 3), event(joined, "a", 4), event(joined, "x", 4),
                event(opened, "y", 3), event(joined, "y", 4), event(joined, "y", 5),
                event(opened, "z", 3), event(joined, "z", 4 + 14 * 86400000),
                event(opened, "d", 3), event(joined, "d", 4, environment="sandbox"),
                event(opened, "e", 3), event(joined, "e", 4, "JKMNPQRSTU"),
                event(opened, "f", 0), event(joined, "f", 4)]
        for user, field, value in [("g", "ran_test_build", True), ("h", "ran_test_build", None),
                                   ("i", "validation_sha", "fixture"), ("j", "app_id", "other")]:
            row = event(joined, user, 4)
            row["properties"][field] = value
            rows.extend([event(opened, user, 3), row])
        rows.extend([event(shared, "k", 1, ""), event(opened, "l", 3, ""), event(joined, "l", 4, ""),
                     event(opened, "m", 4), event(joined, "m", 3)])
        self.assertEqual(report(reversed(rows)), {"sharers": 2, "joined": 1, "k": 0.5})
        self.assertEqual(report(rows + [event(opened, "n", 3), event(joined, "n", 4)])["joined"], 2)
        self.assertEqual(report(rows + [event(shared, "b", 1)])["joined"], 0)


if __name__ == "__main__":
    unittest.main()
