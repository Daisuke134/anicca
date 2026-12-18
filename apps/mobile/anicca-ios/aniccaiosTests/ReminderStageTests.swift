import XCTest
@testable import aniccaios

final class ReminderStageTests: XCTestCase {
    private var calendar: Calendar {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(identifier: "Asia/Tokyo")!
        return cal
    }

    private func date(_ hour: Int, _ minute: Int = 0, day: Int = 19) -> Date {
        calendar.date(from: DateComponents(year: 2026, month: 12, day: day, hour: hour, minute: minute))!
    }

    func testStagedDatesSchedulesAllThreeLeadsBeforeTheBaseFire() {
        let base = date(20)
        let now = date(18)
        let stages = Set(ReminderPlanner.ReminderStage.allCases)

        let staged = ReminderPlanner.stagedDates(base: [base], stages: stages, now: now, calendar: calendar)

        XCTAssertEqual(staged.map(\.stage), [.fifteen, .five, .atTime])
        XCTAssertEqual(staged[0].date, date(19, 45))
        XCTAssertEqual(staged[1].date, date(19, 55))
        XCTAssertEqual(staged[2].date, date(20))
    }

    func testStagedDatesHonoursTheSelectedStagesOnly() {
        let staged = ReminderPlanner.stagedDates(
            base: [date(20)],
            stages: [.atTime],
            now: date(18),
            calendar: calendar
        )

        XCTAssertEqual(staged.map(\.stage), [.atTime])
    }

    func testStagedDatesSkipsDatesAlreadyInThePast() {
        let staged = ReminderPlanner.stagedDates(
            base: [date(20)],
            stages: Set(ReminderPlanner.ReminderStage.allCases),
            now: date(19, 50),
            calendar: calendar
        )

        XCTAssertEqual(staged.map(\.stage), [.five, .atTime])
    }

    func testStagedDatesWithNoSelectedStageSchedulesNothing() {
        XCTAssertTrue(ReminderPlanner.stagedDates(base: [date(20)], stages: [], now: date(18), calendar: calendar).isEmpty)
    }

    func testStageOffsetsAreFifteenFiveAndZeroMinutes() {
        XCTAssertEqual(ReminderPlanner.ReminderStage.fifteen.minutesBefore, 15)
        XCTAssertEqual(ReminderPlanner.ReminderStage.five.minutesBefore, 5)
        XCTAssertEqual(ReminderPlanner.ReminderStage.atTime.minutesBefore, 0)
    }
}

final class TodayInterventionSelectorTests: XCTestCase {
    private var calendar: Calendar {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(identifier: "Asia/Tokyo")!
        return cal
    }

    func testPickIsDeterministicForTheSameDay() {
        let day = calendar.date(from: DateComponents(year: 2026, month: 12, day: 19, hour: 9))!
        let texts = ["anxiety": ["a1", "a2", "a3"]]

        let first = TodayInterventionSelector.pick(struggles: ["anxiety"], texts: texts, date: day, calendar: calendar, fallback: "fb")
        let second = TodayInterventionSelector.pick(struggles: ["anxiety"], texts: texts, date: day, calendar: calendar, fallback: "fb")

        XCTAssertEqual(first.line, second.line)
        XCTAssertTrue(texts["anxiety"]!.contains(first.line))
        XCTAssertEqual(first.emoji, "🌊")
    }

    func testPickFallsBackWhenNoStrugglesExist() {
        let picked = TodayInterventionSelector.pick(struggles: [], texts: [:], date: Date(), calendar: calendar, fallback: "fb")

        XCTAssertEqual(picked.line, "fb")
        XCTAssertEqual(picked.emoji, "🪷")
    }

    func testPickKeepsTheStruggleEmojiWhenItsTextPoolIsEmpty() {
        let picked = TodayInterventionSelector.pick(struggles: ["loneliness"], texts: [:], date: Date(), calendar: calendar, fallback: "fb")

        XCTAssertEqual(picked.line, "fb")
        XCTAssertEqual(picked.emoji, "💙")
    }
}
