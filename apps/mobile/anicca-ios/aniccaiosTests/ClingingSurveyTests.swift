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
        let store = ClingingSurvey.Store(for: .signedOut, defaults: makeIsolatedDefaults())!
        let cal = Calendar(identifier: .gregorian)
        let base = cal.date(from: DateComponents(year: 2026, month: 12, day: 1, hour: 9))!

        // Same day twice -> still 1 distinct day
        store.recordActiveDay(base)
        store.recordActiveDay(base.addingTimeInterval(3600))
        XCTAssertFalse(store.shouldShowCard)

        // Add days 2..6 -> still false
        for offset in 1...5 {
            let d = cal.date(byAdding: .day, value: offset, to: base)!
            store.recordActiveDay(d)
        }
        XCTAssertFalse(store.shouldShowCard)

        // Day 7 -> flips true
        let day7 = cal.date(byAdding: .day, value: 6, to: base)!
        store.recordActiveDay(day7)
        XCTAssertTrue(store.shouldShowCard)

        // Closing suppresses future display
        store.close()
        XCTAssertFalse(store.shouldShowCard)
    }

    func testSaveAndLoadResponsePersistsRealNonSyntheticRecordAndClosesPrompt() {
        let store = ClingingSurvey.Store(for: .signedOut, defaults: makeIsolatedDefaults())!
        let response = ClingingSurveyResponse(
            overall: .love,
            clingingRelief: .reallyHelped,
            silenceAwareness: .reallyWell,
            isSynthetic: false
        )
        XCTAssertFalse(response.isSynthetic)

        store.saveResponse(response)
        let loaded = store.loadSavedResponse()
        XCTAssertEqual(loaded?.overall, "love")
        XCTAssertEqual(loaded?.clingingRelief, "really_helped")
        XCTAssertEqual(loaded?.silenceAwareness, "really_well")
        XCTAssertEqual(loaded?.isSynthetic, false)
        XCTAssertFalse(store.shouldShowCard)
    }

    func testAllThreeQuestionsHaveNonEmptyLabels() {
        XCTAssertEqual(ClingingSurvey.OverallRating.allCases.count, 4)
        XCTAssertEqual(ClingingSurvey.ClingingRelief.allCases.count, 4)
        XCTAssertEqual(ClingingSurvey.SilenceAwareness.allCases.count, 4)
        for item in ClingingSurvey.OverallRating.allCases { XCTAssertFalse(item.label.isEmpty) }
        for item in ClingingSurvey.ClingingRelief.allCases { XCTAssertFalse(item.label.isEmpty) }
        for item in ClingingSurvey.SilenceAwareness.allCases { XCTAssertFalse(item.label.isEmpty) }
    }

    private func member(_ name: String) -> AuthStatus {
        .signedIn(UserCredentials(userId: name, displayName: "", email: nil))
    }

    private func addWeek(_ store: ClingingSurvey.Store) {
        let start = Date(timeIntervalSince1970: 1_720_000_000)
        for offset in 0..<7 {
            store.recordActiveDay(start.addingTimeInterval(Double(offset) * 86_400))
        }
    }

    private var sample: ClingingSurveyResponse {
        ClingingSurveyResponse(overall: .okay, clingingRelief: .somewhat,
                               silenceAwareness: .sometimes, isSynthetic: true)
    }

    func testSurveyScopeSeparatesDaysClosureAndAnswers() throws {
        let defaults = makeIsolatedDefaults()
        let a = try XCTUnwrap(ClingingSurvey.Store(for: member("fixture-A"), defaults: defaults))
        let b = try XCTUnwrap(ClingingSurvey.Store(for: member("fixture-B"), defaults: defaults))
        let guest = try XCTUnwrap(ClingingSurvey.Store(for: .signedOut, defaults: defaults))
        addWeek(a)
        XCTAssertTrue(a.shouldShowCard)
        XCTAssertFalse(b.shouldShowCard)
        XCTAssertFalse(guest.shouldShowCard)
        a.saveResponse(sample)
        XCTAssertNil(b.loadSavedResponse())
        XCTAssertNil(guest.loadSavedResponse())
        addWeek(b)
        addWeek(guest)
        XCTAssertTrue(b.shouldShowCard)
        b.close()
        XCTAssertTrue(guest.shouldShowCard)
        XCTAssertFalse(a.shouldShowCard)
        XCTAssertNotNil(ClingingSurvey.Store(for: member("fixture-A"), defaults: defaults)?.loadSavedResponse())
        XCTAssertFalse(defaults.dictionaryRepresentation().keys.contains { $0.contains("fixture-A") })
        XCTAssertNil(ClingingSurvey.Store(for: .signingIn, defaults: defaults))
        XCTAssertNil(ClingingSurvey.Store(for: member(""), defaults: defaults))
        XCTAssertNil(ClingingSurvey.Store(for: member("guest:forged"), defaults: defaults))
    }

    func testErasureRetainsPeerAndLegacyDataCannotMigrate() throws {
        let defaults = makeIsolatedDefaults()
        let keys = ["v13.clingingSurvey.activeDays", "v13.clingingSurvey.closed", "v13.clingingSurvey.response"]
        defaults.set(Array(repeating: "a", count: 7), forKey: keys[0])
        defaults.set(true, forKey: keys[1])
        defaults.set(try JSONEncoder().encode(sample), forKey: keys[2])
        let a = try XCTUnwrap(ClingingSurvey.Store(for: member("A"), defaults: defaults))
        XCTAssertNil(a.loadSavedResponse())
        for key in keys { XCTAssertNotNil(defaults.object(forKey: key)) }
        let b = try XCTUnwrap(ClingingSurvey.Store(for: member("B"), defaults: defaults))
        addWeek(a)
        a.saveResponse(sample)
        b.saveResponse(sample)
        ClingingSurvey.erase(for: member("A"), defaults: defaults)
        for key in keys { XCTAssertNil(defaults.object(forKey: key)) }
        XCTAssertFalse(a.shouldShowCard)
        XCTAssertNil(a.loadSavedResponse())
        XCTAssertNotNil(b.loadSavedResponse())
        addWeek(a)
        XCTAssertTrue(a.shouldShowCard)
    }

    func testGuestChangeDoesNotReuseLocalAnswers() throws {
        let defaults = makeIsolatedDefaults()
        let local = try XCTUnwrap(ClingingSurvey.Store(for: .signedOut, defaults: defaults))
        local.saveResponse(sample)
        defaults.set(UUID().uuidString, forKey: "anicca.device.v1")
        let guest = try XCTUnwrap(ClingingSurvey.Store(for: .signedOut, defaults: defaults))
        XCTAssertNil(guest.loadSavedResponse())
        guest.saveResponse(sample)
        defaults.set(UUID().uuidString, forKey: "anicca.device.v1")
        XCTAssertNil(ClingingSurvey.Store(for: .signedOut, defaults: defaults)?.loadSavedResponse())
    }
}
