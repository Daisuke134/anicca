import AVFoundation
import XCTest
@testable import aniccaios

@MainActor
final class PracticeTodayTests: XCTestCase {
    func testTheRightQuestionForTheHour() {
        var day = PracticeLog.Day()
        XCTAssertEqual(PracticeCheckIn.due(hour: 12, day: day), .aware)
        XCTAssertEqual(PracticeCheckIn.due(hour: 20, day: day), .review)
        XCTAssertNil(PracticeCheckIn.due(hour: 1, day: day))
        day.aware = 1
        XCTAssertNil(PracticeCheckIn.due(hour: 12, day: day))
        day.precepts = [0: true, 1: true, 2: true, 3: false, 4: true]
        day.deeds = 0
        XCTAssertEqual(PracticeCheckIn.due(hour: 20, day: day), .review)
        day.minutes = 0
        XCTAssertNil(PracticeCheckIn.due(hour: 20, day: day), "A difficult precept and a zero are complete answers.")
    }

    /// 声が主役。消音スイッチで黙る種類の音にしない（TestFlight で声が聞こえなかった不具合）。
    func testTheElderIsHeardWithTheSilentSwitchOn() throws {
        try XCTSkipUnless(ElderVoice.speaks, "This language has no voice.")
        UserDefaults.standard.removeObject(forKey: ElderVoice.enabledKey)
        ElderVoice.shared.say("first.hello")
        XCTAssertEqual(AVAudioSession.sharedInstance().category, .playback)
        ElderVoice.shared.toggle()
        XCTAssertFalse(ElderVoice.isEnabled)
        ElderVoice.shared.toggle()
        XCTAssertTrue(ElderVoice.isEnabled)
        ElderVoice.shared.hush()
    }

    func testEverySpokenLineHasItsVoiceInTheApp() {
        for lang in ["ja", "en"] {
            for id in ElderScript.lines.keys where !id.hasPrefix("ui.") {
                let name = "elder_\(lang)_" + id.replacingOccurrences(of: ".", with: "_")
                XCTAssertNotNil(Bundle.main.url(forResource: name, withExtension: "m4a"), name)
            }
        }
    }

    /// The water jar counts days with any practice. An honest "that was hard" is practice too, and a rest pass covers a day off without counting it.
    func testAnyPracticeKeepsTheDaysInARow() {
        func progress(_ days: [String: PracticeProgress.Entry], _ today: String) -> PracticeProgress { PracticeProgress(entries: days, today: today) }
        let sat = PracticeProgress.Entry(precepts: [:], deeds: nil, minutes: 1)
        let gave = PracticeProgress.Entry(precepts: [:], deeds: 1, minutes: nil)
        let honest = PracticeProgress.Entry(precepts: [0: true, 1: false], deeds: nil, minutes: nil)
        XCTAssertTrue(progress(["2026-12-21": honest], "2026-12-21").practice.doneToday)
        XCTAssertEqual(progress(["2026-12-21": sat, "2026-12-22": gave, "2026-12-23": honest], "2026-12-23").practice.current, 3)
        let rested = progress(["2026-12-21": sat, "2026-12-23": gave], "2026-12-23")
        XCTAssertEqual(rested.practice.current, 2)
        XCTAssertEqual(rested.practice.passes, 1)
        XCTAssertEqual(rested.practiceDays, 2)
    }

    func testMinutesStayWithinADay() {
        XCTAssertEqual(PracticeCheckIn.adding(5, to: nil), 5)
        XCTAssertEqual(PracticeCheckIn.adding(60, to: 1_430), 1440)
    }

    func testOlderRecordsStillOpen() throws {
        let old = Data(#"{"2026-12-24":{"precepts":[0,true],"minutes":15}}"#.utf8)
        let days = try JSONDecoder().decode([String: PracticeLog.Day].self, from: old)
        XCTAssertEqual(days["2026-12-24"]?.minutes, 15)
        XCTAssertNil(days["2026-12-24"]?.aware)
    }

    func testClosedQuestionStaysClosedForThatDayAndOwnerOnly() throws {
        let suite = "practice-today-" + UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }
        let generation = UUID()
        let log = try XCTUnwrap(PracticeLog(owner: .member("A"), generation: generation, defaults: defaults))
        log.close("aware", on: "2026-12-25", current: UUID())
        XCTAssertFalse(log.isClosed("aware", on: "2026-12-25"))
        log.close("aware", on: "2026-12-25", current: generation)
        XCTAssertTrue(log.isClosed("aware", on: "2026-12-25"))
        XCTAssertFalse(log.isClosed("review", on: "2026-12-25"))
        XCTAssertFalse(log.isClosed("aware", on: "2026-12-26"))
        let other = try XCTUnwrap(PracticeLog(owner: .member("B"), generation: generation, defaults: defaults))
        XCTAssertFalse(other.isClosed("aware", on: "2026-12-25"))
        PracticeLog.erase(for: .member("A"), defaults: defaults)
        XCTAssertFalse(log.isClosed("aware", on: "2026-12-25"))
    }

    func testANotificationKeepsOneChatIdentity() {
        let id = UUID()
        XCTAssertEqual(ReminderPlanner.messageID("anicca-dm" + id.uuidString), id)
        XCTAssertEqual(ReminderPlanner.messageID("anicca-de" + id.uuidString), id)
        XCTAssertNil(ReminderPlanner.messageID("anicca-daily-setting"))
    }

    func testSevenDaysInARowForEveryPractice() {
        let kept = Dictionary(uniqueKeysWithValues: (0..<5).map { ($0, true) })
        let days = Dictionary(uniqueKeysWithValues: (18...24).map {
            ("2026-12-\($0)", PracticeLog.Day(precepts: kept, deeds: 1, minutes: 60, aware: 1))
        })
        let streaks = PracticeProgress(days: days, today: "2026-12-25").streaks
        for kind in PracticeProgress.Kind.allCases {
            XCTAssertEqual(streaks[kind]?.current, 7, kind.rawValue)
            XCTAssertEqual(streaks[kind]?.doneToday, false)
        }
    }
}
