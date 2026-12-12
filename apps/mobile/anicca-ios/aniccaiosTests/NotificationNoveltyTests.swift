import XCTest
@testable import aniccaios

/// Acceptance for T1212-0945-NOTIF-NOVELTY-SHIP: the ported 7-day no-repeat rule
/// must show 0 within-window template repeats in a 7-day simulation, while the
/// same simulation without the rule repeats.
///
/// The numbers asserted here (168/96 before, 0 after for 8 people; 1176/672
/// before, 0 after for 56 people) were computed with the reference implementation
/// `anicca-ops` `team/scripts/notification_novelty.py` on the same parameters, so
/// the Swift port is checked against an independent run of the original rule.
final class NotificationNoveltyTests: XCTestCase {

    private var calendar: Calendar = {
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = TimeZone(secondsFromGMT: 0)!
        return calendar
    }()

    // MARK: - 7-day simulation (the acceptance test)

    func testSevenDaySimulationHasZeroRepeatsForEightPeople() {
        let catalog = Self.catalog(count: 200)
        let before = Self.simulate(
            catalog: catalog, persons: 8, days: 7, slotsPerDay: 3, useNovelty: false
        )
        let after = Self.simulate(
            catalog: catalog, persons: 8, days: 7, slotsPerDay: 3, useNovelty: true
        )

        XCTAssertEqual(before.sends, 168)
        XCTAssertEqual(after.sends, 168)
        // Sensitivity: without the rule the (day + slot) rotation repeats inside the week.
        XCTAssertEqual(before.repeats, 96, "the simulation must be able to repeat without the rule")
        XCTAssertEqual(after.repeats, 0, "7-day no-repeat rule must remove every within-window repeat")
    }

    func testSevenDaySimulationHasZeroRepeatsForFiftySixPeople() {
        let catalog = Self.catalog(count: 200)
        let before = Self.simulate(
            catalog: catalog, persons: 56, days: 7, slotsPerDay: 3, useNovelty: false
        )
        let after = Self.simulate(
            catalog: catalog, persons: 56, days: 7, slotsPerDay: 3, useNovelty: true
        )

        XCTAssertEqual(before.sends, 1176)
        XCTAssertEqual(before.repeats, 672)
        XCTAssertEqual(after.sends, 1176)
        XCTAssertEqual(after.repeats, 0)
        XCTAssertEqual(after.personsWithAnyRepeat, 0)
    }

    /// The rule must hold for the pro plan too (4 slots/day => 28 sends/week).
    func testSevenDaySimulationHasZeroRepeatsForProSlots() {
        let catalog = Self.catalog(count: 200)
        let after = Self.simulate(
            catalog: catalog, persons: 8, days: 7, slotsPerDay: 4, useNovelty: true
        )
        XCTAssertEqual(after.sends, 224)
        XCTAssertEqual(after.repeats, 0)
    }

    // MARK: - Selector (parity with the Python reference)

    func testSelectorAdvancesPastRecentTemplate() {
        let catalog = ["a", "b", "c", "d", "e"]
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: 0, catalog: catalog, recentTemplates: ["a"], lastSentDay: ["a": 0], currentDay: 0
            ),
            1
        )
        // Base 3 is "d"; a recent "c" does not move the choice.
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: 3, catalog: catalog, recentTemplates: ["c"], lastSentDay: [:], currentDay: 0
            ),
            3
        )
        // Two recent entries in a row are skipped.
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: 0, catalog: catalog, recentTemplates: ["a", "b"], lastSentDay: [:], currentDay: 0
            ),
            2
        )
    }

    func testSelectorWrapsAroundTheCatalogEnd() {
        let catalog = ["a", "b", "c", "d", "e"]
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: 3, catalog: catalog, recentTemplates: ["d", "e"], lastSentDay: [:], currentDay: 0
            ),
            0
        )
    }

    func testSelectorFallsBackToLeastRecentlyUsedWhenPoolIsExhausted() {
        let catalog = ["a", "b", "c", "d", "e"]
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: 4,
                catalog: catalog,
                recentTemplates: Set(catalog),
                lastSentDay: ["a": 0, "b": 1, "c": 2, "d": 6, "e": 5],
                currentDay: 6
            ),
            0,
            "oldest (a, day 0) wins when every template is inside the window"
        )
    }

    func testSelectorWrapsNegativeAndLargeBaseIndex() {
        let catalog = ["a", "b", "c"]
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: -1, catalog: catalog, recentTemplates: [], lastSentDay: [:], currentDay: 0
            ),
            2
        )
        XCTAssertEqual(
            NotificationNovelty.selectWithNovelty(
                baseIndex: 7, catalog: catalog, recentTemplates: [], lastSentDay: [:], currentDay: 0
            ),
            1
        )
    }

    // MARK: - History window

    func testRecentTemplatesUseTheTrailingSevenDayWindow() {
        var history = NotificationNoveltyHistory()
        history.record(templateId: "q001", day: 0)
        history.record(templateId: "q002", day: 6)
        history.record(templateId: "q003", day: 7)

        // Day 7: q001 is 7 days old (out of window), q002 and q003 are inside.
        XCTAssertEqual(history.recentTemplates(currentDay: 7), ["q002", "q003"])
    }

    func testHistoryPruneDropsEntriesOutsideTheWindow() {
        var history = NotificationNoveltyHistory()
        history.record(templateId: "old", day: 0)
        history.record(templateId: "fresh", day: 10)

        history.prune(currentDay: 10)

        XCTAssertEqual(history.lastSentDay.keys.sorted(), ["fresh"])
    }

    func testDayIndexIsACalendarDayNotTwentyFourHours() {
        let lateNight = DateComponents(
            calendar: calendar, year: 2026, month: 12, day: 11, hour: 23, minute: 50
        ).date!
        let afterMidnight = DateComponents(
            calendar: calendar, year: 2026, month: 12, day: 12, hour: 0, minute: 10
        ).date!

        let first = NotificationNoveltyHistory.dayIndex(for: lateNight, calendar: calendar)
        let second = NotificationNoveltyHistory.dayIndex(for: afterMidnight, calendar: calendar)

        XCTAssertEqual(second - first, 1, "20 minutes apart across midnight is one day")
    }

    // MARK: - Persistence

    func testStorePersistsTheHistoryAcrossInstances() {
        let suite = "anicca.tests.novelty.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }

        let date = DateComponents(
            calendar: calendar, year: 2026, month: 12, day: 12, hour: 9
        ).date!

        let writer = NotificationNoveltyStore(defaults: defaults, key: "k")
        writer.record(templateId: "body:abc", at: date, calendar: calendar)

        let reader = NotificationNoveltyStore(defaults: defaults, key: "k")
        XCTAssertEqual(reader.load().lastSentDay, ["body:abc": NotificationNoveltyHistory.dayIndex(for: date, calendar: calendar)])
        XCTAssertEqual(reader.recentTemplates(at: date, calendar: calendar), ["body:abc"])
    }

    func testStoreIgnoresNilTemplateId() {
        let suite = "anicca.tests.novelty.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        let date = Date(timeIntervalSince1970: 1_800_000_000)

        let store = NotificationNoveltyStore(defaults: defaults, key: "k")
        store.record(templateId: nil, at: date, calendar: calendar)

        XCTAssertTrue(store.load().lastSentDay.isEmpty)
    }

    // MARK: - Template identity

    func testTemplateIdPrefersTheQuoteId() {
        XCTAssertEqual(
            NotificationTemplateIdentity.templateId(quoteId: "q042", body: "anything"),
            "quote:q042"
        )
    }

    func testTemplateIdHashesTheBodyWhenQuoteIdIsMissing() {
        let first = NotificationTemplateIdentity.templateId(quoteId: nil, body: "I am enough today.")
        let second = NotificationTemplateIdentity.templateId(quoteId: nil, body: "I am enough today.")
        let different = NotificationTemplateIdentity.templateId(quoteId: nil, body: "I am enough tomorrow.")

        XCTAssertEqual(first, second)
        XCTAssertNotEqual(first, different)
        XCTAssertTrue(first?.hasPrefix("body:") == true)
        XCTAssertEqual(first?.count, "body:".count + NotificationTemplateIdentity.bodyHashLength)
    }

    func testTemplateIdIgnoresFormattingNoiseButNotWording() {
        let spaced = NotificationTemplateIdentity.templateId(
            quoteId: nil, body: "  Breathe in.\nBreathe out.  "
        )
        let plain = NotificationTemplateIdentity.templateId(quoteId: nil, body: "breathe in. breathe out.")
        XCTAssertEqual(spaced, plain)

        let paraphrase = NotificationTemplateIdentity.templateId(quoteId: nil, body: "breathe out, breathe in.")
        XCTAssertNotEqual(spaced, paraphrase)
    }

    func testTemplateIdIsNilForAnEmptyBody() {
        XCTAssertNil(NotificationTemplateIdentity.templateId(quoteId: nil, body: "   \n "))
        XCTAssertNil(NotificationTemplateIdentity.templateId(quoteId: "", body: ""))
    }

    // MARK: - Simulation helper

    private struct SimulationResult {
        let sends: Int
        let repeats: Int
        let personsWithAnyRepeat: Int
    }

    private static func catalog(count: Int) -> [String] {
        (1...count).map { String(format: "q%03d", $0) }
    }

    /// Mirrors `simulate()` in team/scripts/notification_novelty.py: `(day + slot) % n`
    /// rotation, no activity gaps, per-person history, the same 7-day window.
    private static func simulate(
        catalog: [String],
        persons: Int,
        days: Int = 7,
        slotsPerDay: Int,
        useNovelty: Bool
    ) -> SimulationResult {
        let n = catalog.count
        var total = 0
        var repeats = 0
        var personsWithAnyRepeat = 0

        for _ in 0..<persons {
            var history: [(day: Int, template: String)] = []
            var lastSentDay: [String: Int] = [:]

            for day in 0..<days {
                for slot in 0..<slotsPerDay {
                    let baseIndex = (day + slot) % n
                    let index: Int
                    if useNovelty {
                        let recent = Set(
                            history
                                .filter { day - $0.day < NotificationNovelty.windowDays }
                                .map(\.template)
                        )
                        index = NotificationNovelty.selectWithNovelty(
                            baseIndex: baseIndex,
                            catalog: catalog,
                            recentTemplates: recent,
                            lastSentDay: lastSentDay,
                            currentDay: day
                        )
                    } else {
                        index = baseIndex
                    }
                    let template = catalog[index]
                    history.append((day, template))
                    lastSentDay[template] = day
                }
            }

            var personRepeats = 0
            var seen: [(day: Int, template: String)] = []
            for entry in history {
                if seen.contains(where: {
                    $0.template == entry.template && entry.day - $0.day < NotificationNovelty.windowDays
                }) {
                    personRepeats += 1
                }
                seen.append(entry)
            }
            if personRepeats > 0 { personsWithAnyRepeat += 1 }
            repeats += personRepeats
            total += history.count
        }

        return SimulationResult(sends: total, repeats: repeats, personsWithAnyRepeat: personsWithAnyRepeat)
    }
}
