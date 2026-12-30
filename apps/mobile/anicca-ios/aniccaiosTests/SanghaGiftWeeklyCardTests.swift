import XCTest
import SwiftUI
@testable import aniccaios

final class SanghaGiftTests: XCTestCase {
    private func defaults() -> UserDefaults {
        let suite = "SanghaGiftTests.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defaults.removePersistentDomain(forName: suite)
        return defaults
    }

    func testFreshCodeIsRandomUppercaseAlphanumericAndStable() {
        let store = defaults()
        let first = SanghaGift.currentCode(defaults: store)
        XCTAssertEqual(first.count, SanghaGift.codeLength)
        XCTAssertEqual(SanghaGift.normalize(first), first)
        XCTAssertEqual(SanghaGift.currentCode(defaults: store), first)

        let generated = Set((0..<50).map { _ in SanghaGift.freshCode() })
        XCTAssertEqual(generated.count, 50)
        for code in generated {
            XCTAssertNotNil(SanghaGift.normalize(code))
        }
    }

    func testSharesExistingGoLinkAndBuildsAppDeepLink() {
        XCTAssertEqual(SanghaGift.shareLink(code: "ab12cd34ef")?.absoluteString,
                       "https://aniccaai.com/go/anicca?ct=gift_AB12CD34EF")
        XCTAssertEqual(SanghaGift.deepLink(code: "ab12cd34ef")?.absoluteString,
                       "anicca://gift?ref=AB12CD34EF")
        XCTAssertNil(SanghaGift.shareLink(code: "short"))
        XCTAssertNil(SanghaGift.deepLink(code: "bad-code"))
    }

    func testParsesSchemeWebAndGoReferralLinks() {
        let scheme = SanghaGift.parse(URL(string: "anicca://gift?ref=ab12cd34ef")!)
        XCTAssertEqual(scheme, SanghaGiftLink(code: "AB12CD34EF", source: "scheme"))
        let path = SanghaGift.parse(URL(string: "anicca://gift/AB12CD34EF")!)
        XCTAssertEqual(path?.code, "AB12CD34EF")
        let web = SanghaGift.parse(URL(string: "https://aniccaai.com/gift?ref=AB12CD34EF&utm_source=imessage")!)
        XCTAssertEqual(web, SanghaGiftLink(code: "AB12CD34EF", source: "link"))
        let webPath = SanghaGift.parse(URL(string: "https://www.aniccaai.com/gift/ab12cd34ef")!)
        XCTAssertEqual(webPath, SanghaGiftLink(code: "AB12CD34EF", source: "link"))
        let go = SanghaGift.parse(URL(string: "https://aniccaai.com/go/anicca?ct=gift_ab12cd34ef")!)
        XCTAssertEqual(go, SanghaGiftLink(code: "AB12CD34EF", source: "go"))
    }

    func testIgnoresLinksThatAreNotSanghaGifts() {
        for raw in [
            "anicca://elder/seven-drops",
            "https://aniccaai.com/gift",
            "https://aniccaai.com/gift?ref=abc",
            "https://aniccaai.com/gift?ref=abc-def-123",
            "https://example.com/gift?ref=AB12CD34EF",
            "http://aniccaai.com/gift?ref=AB12CD34EF",
            "https://aniccaai.com/go/anicca?ct=app_friend",
            "https://aniccaai.com/go/anicca?ct=gift_",
            "https://aniccaai.com/other?ref=AB12CD34EF",
        ] {
            XCTAssertNil(SanghaGift.parse(URL(string: raw)!), raw)
        }
    }

    func testPendingJoinCountsOnceAndExpires() {
        let store = defaults()
        let link = SanghaGiftLink(code: "AB12CD34EF", source: "go")
        let opened = Date(timeIntervalSince1970: 1_700_000_000)
        SanghaGift.rememberPending(link, defaults: store, now: opened)
        XCTAssertEqual(SanghaGift.takePendingJoin(defaults: store, now: opened.addingTimeInterval(60)), "AB12CD34EF")
        XCTAssertNil(SanghaGift.takePendingJoin(defaults: store, now: opened.addingTimeInterval(60)))

        SanghaGift.rememberPending(link, defaults: store, now: opened)
        XCTAssertNil(SanghaGift.takePendingJoin(defaults: store, now: opened.addingTimeInterval(SanghaGift.pendingLifetime + 1)))
        XCTAssertNil(SanghaGift.takePendingJoin(defaults: store, now: opened))
    }
}

final class WeeklyInsightTests: XCTestCase {
    func testCountsOnlyTheLastSevenCivilDays() {
        let days: [String: PracticeLog.Day] = [
            "2026-12-23": PracticeLog.Day(minutes: 60, aware: 100),
            "2026-12-25": PracticeLog.Day(precepts: [0: false]),
            "2026-12-27": PracticeLog.Day(minutes: 0),
            "2026-12-28": PracticeLog.Day(deeds: 1, aware: 1),
            "2026-12-29": PracticeLog.Day(deeds: 0, minutes: 0, aware: 0),
            "2026-12-30": PracticeLog.Day(minutes: 10, aware: 2),
        ]
        let insight = WeeklyInsight(days: days, today: "2026-12-30")
        XCTAssertEqual(insight.startKey, "2026-12-24")
        XCTAssertEqual(insight.endKey, "2026-12-30")
        XCTAssertEqual(insight.practicedDays, 3)
        XCTAssertEqual(insight.awareCount, 3)
        XCTAssertEqual(insight.minutes, 10)
        XCTAssertEqual(WeeklyInsight.dayKeys(ending: "2026-12-30").count, 7)
        XCTAssertEqual(WeeklyInsight.dayKeys(ending: "2026-01-02").first, "2025-12-27")
        XCTAssertEqual(WeeklyInsight.dayKeys(ending: "not-a-day"), [])
    }

    func testEmptyAndInvalidTodayProduceZeroInsight() {
        let empty = WeeklyInsight(days: [:], today: "2026-12-30")
        XCTAssertEqual(empty.practicedDays, 0)
        XCTAssertEqual(empty.awareCount, 0)
        XCTAssertEqual(empty.minutes, 0)
        let invalid = WeeklyInsight(days: ["2026-12-30": PracticeLog.Day(aware: 3)], today: "2026-13-40")
        XCTAssertEqual(invalid.practicedDays, 0)
        XCTAssertEqual(invalid.awareCount, 0)
    }

    func testShareTextCarriesTheGiftCode() {
        let insight = WeeklyInsight(days: ["2026-12-30": PracticeLog.Day(minutes: 5, aware: 1)], today: "2026-12-30")
        let week = ElderWeeklyCardCopy.shareText(insight, code: "AB12CD34EF", surface: .week)
        XCTAssertTrue(week.contains("https://aniccaai.com/go/anicca?ct=gift_AB12CD34EF"))
        XCTAssertTrue(week.contains("1"))
        let gift = ElderWeeklyCardCopy.shareText(insight, code: "AB12CD34EF", surface: .gift)
        XCTAssertTrue(gift.contains("https://aniccaai.com/go/anicca?ct=gift_AB12CD34EF"))
        for text in [week, gift] {
            XCTAssertTrue(text.contains("anicca://gift?ref=AB12CD34EF"))
        }
        XCTAssertNotEqual(week, gift)
    }

    @MainActor
    func testWeeklyCardRendersARealPortraitImage() {
        let insight = WeeklyInsight(days: ["2026-12-30": PracticeLog.Day(minutes: 20, aware: 3)], today: "2026-12-30")
        let view = WeeklyInsightCardView(insight: insight, surface: .week)
        let image = view.renderUIImage()
        XCTAssertEqual(image?.size, CGSize(width: 360, height: 640))
        XCTAssertEqual(image?.cgImage?.width, 1080)
        XCTAssertEqual(image?.cgImage?.height, 1920)
        XCTAssertNotNil(image?.pngData())
    }
}
