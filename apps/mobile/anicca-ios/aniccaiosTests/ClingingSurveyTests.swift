import XCTest
@testable import aniccaios

final class ClingingSurveyTests: XCTestCase {
    private func makeIsolatedDefaults(name: String = #function) -> UserDefaults {
        let suite = "com.anicca.tests.clingingSurvey.\(name).\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defaults.removePersistentDomain(forName: suite)
        return defaults
    }

    func testPureGateRequiresSevenDistinctDaysAndNotClosed() {
        XCTAssertFalse(ClingingSurvey.shouldShow(activeDays: 0, closed: false))
        XCTAssertFalse(ClingingSurvey.shouldShow(activeDays: 6, closed: false))
        XCTAssertTrue(ClingingSurvey.shouldShow(activeDays: 7, closed: false))
        XCTAssertTrue(ClingingSurvey.shouldShow(activeDays: 14, closed: false))
        XCTAssertFalse(ClingingSurvey.shouldShow(activeDays: 7, closed: true))
    }

    func testRecordActiveDayIsIdempotentPerCalendarDay() {
        let defaults = makeIsolatedDefaults()
        let cal = Calendar(identifier: .gregorian)
        let base = cal.date(from: DateComponents(year: 2026, month: 12, day: 1, hour: 9))!

        // Same day twice -> still 1 distinct day
        ClingingSurvey.recordActiveDay(base, defaults: defaults)
        ClingingSurvey.recordActiveDay(base.addingTimeInterval(3600), defaults: defaults)
        XCTAssertFalse(ClingingSurvey.shouldShowCard(defaults: defaults))

        // Add days 2..6 -> still false
        for offset in 1...5 {
            let d = cal.date(byAdding: .day, value: offset, to: base)!
            ClingingSurvey.recordActiveDay(d, defaults: defaults)
        }
        XCTAssertFalse(ClingingSurvey.shouldShowCard(defaults: defaults))

        // Day 7 -> flips true
        let day7 = cal.date(byAdding: .day, value: 6, to: base)!
        ClingingSurvey.recordActiveDay(day7, defaults: defaults)
        XCTAssertTrue(ClingingSurvey.shouldShowCard(defaults: defaults))

        // Closing suppresses future display
        ClingingSurvey.close(defaults: defaults)
        XCTAssertFalse(ClingingSurvey.shouldShowCard(defaults: defaults))
    }

    func testSaveAndLoadResponsePersistsRealNonSyntheticRecordAndClosesPrompt() {
        let defaults = makeIsolatedDefaults()
        let response = ClingingSurveyResponse(
            overall: .love,
            clingingRelief: .reallyHelped,
            silenceAwareness: .reallyWell,
            isSynthetic: false
        )
        XCTAssertFalse(response.isSynthetic)

        ClingingSurvey.saveResponse(response, defaults: defaults)
        let loaded = ClingingSurvey.loadSavedResponse(defaults: defaults)
        XCTAssertEqual(loaded?.overall, "love")
        XCTAssertEqual(loaded?.clingingRelief, "really_helped")
        XCTAssertEqual(loaded?.silenceAwareness, "really_well")
        XCTAssertEqual(loaded?.isSynthetic, false)
        XCTAssertFalse(ClingingSurvey.shouldShowCard(defaults: defaults))
    }

    func testAllThreeQuestionsHaveNonEmptyLabels() {
        XCTAssertEqual(ClingingSurvey.OverallRating.allCases.count, 4)
        XCTAssertEqual(ClingingSurvey.ClingingRelief.allCases.count, 4)
        XCTAssertEqual(ClingingSurvey.SilenceAwareness.allCases.count, 4)
        for item in ClingingSurvey.OverallRating.allCases { XCTAssertFalse(item.label.isEmpty) }
        for item in ClingingSurvey.ClingingRelief.allCases { XCTAssertFalse(item.label.isEmpty) }
        for item in ClingingSurvey.SilenceAwareness.allCases { XCTAssertFalse(item.label.isEmpty) }
    }
}
