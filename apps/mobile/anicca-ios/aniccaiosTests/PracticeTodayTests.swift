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

    func testTheLastCallRotatesSixLinesAndNeverRepeatsTwoDaysRunning() throws {
        let url = try XCTUnwrap(Bundle.main.url(forResource: "last-call", withExtension: "json"))
        let lines = ElderLastCall.decode(try Data(contentsOf: url))
        XCTAssertEqual(lines.map(\.id), ElderPath.callLines)
        XCTAssertEqual(lines.count, 6)
        for line in lines { XCTAssertFalse(line.text.isEmpty, line.id) }
        var memory = ElderMemory()
        let first = memory.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0 })
        let second = memory.lastCallDraw(on: "2026-12-30", hard: false, shuffle: { $0 })
        XCTAssertTrue(first.new)
        XCTAssertEqual(first.draw.line, "call.teeth")
        XCTAssertEqual(first.draw.chance, 1.0 / 6.0, accuracy: 1e-9)
        XCTAssertEqual(second.draw.line, "call.bed")
        XCTAssertNotEqual(first.draw.line, second.draw.line)
        XCTAssertEqual(memory.lastCallDraw(on: "2026-12-30", hard: false, shuffle: { $0 }).draw, second.draw, "planning the same day again keeps the line")
        var seen: [String] = []
        var cycle = ElderMemory()
        for day in 1...7 {
            seen.append(cycle.lastCallDraw(on: String(format: "2027-01-%02d", day), hard: false, shuffle: { $0 }).draw.line)
        }
        XCTAssertEqual(Set(seen.prefix(6)).count, 6, "six days show all six lines")
        XCTAssertEqual(seen[6], seen[0], "the longest unseen line comes back")
        var heavy = ElderMemory()
        XCTAssertEqual(heavy.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 }).draw.line, "call.heavy", "a hard day shows only the heavy line")
        var lateHeavy = ElderMemory()
        XCTAssertEqual(lateHeavy.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0 }).draw.line, "call.teeth")
        let replaced = lateHeavy.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 })
        XCTAssertEqual(replaced.draw.line, "call.heavy", "a hard day declared after the normal draw still shows only the heavy line")
        XCTAssertEqual(replaced.draw.chance, 1.0)
        XCTAssertTrue(replaced.new)
        XCTAssertEqual(lateHeavy.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 }).draw, replaced.draw, "the heavy line stays for the day")
        var other = ElderMemory()
        XCTAssertEqual(other.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0.reversed() }).draw.line, "call.good", "the first order is drawn per person")
    }

    func testTheLastCallKeepsTheLineTheChanceAndPracticeWithinTwoHours() {
        let fire = Date(timeIntervalSince1970: 1_800_000_000)
        var memory = ElderMemory()
        memory.lastCalls = [ElderMemory.Rung(at: fire, kind: "last", text: "call.teeth", minute: 1320, why: "last",
                                             lot: .init(id: "lot", sent: true, chance: 1))]
        memory.practise(at: fire.addingTimeInterval(3 * 3600), day: "2026-12-30", minute: 60, sat: true)
        XCTAssertEqual(memory.lastCalls?.first?.practised, false, "practice after two hours does not count")
        memory.practise(at: fire.addingTimeInterval(600), day: "2026-12-29", minute: 1330, sat: true)
        XCTAssertEqual(memory.lastCalls?.first?.practised, true, "practice within two hours counts")
        let taken = memory.takeLastCalls(now: fire.addingTimeInterval(7200))
        XCTAssertEqual(taken.count, 1)
        XCTAssertEqual(taken.first?.text, "call.teeth")
        XCTAssertEqual(taken.first?.lot?.chance, 1)
        XCTAssertEqual(taken.first?.practised, true)
        XCTAssertTrue(memory.lastCalls?.isEmpty ?? false, "the outcome is taken once")
    }
}
