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

    func testASitCountsReturnsAndSaysThem() {
        var notices = ElderNotices()
        XCTAssertTrue(notices.tap(at: 10, bells: [25, 60]))
        XCTAssertTrue(notices.tap(at: 28, bells: [25, 60]))
        XCTAssertEqual([notices.own, notices.called], [1, 1])
        XCTAssertTrue(returnedLine(2).contains("2"))
        XCTAssertTrue(togetherLine(45).contains("45"))
        XCTAssertTrue(togetherLine(300).contains("5"))
        XCTAssertEqual(ElderPath.sitBells(total: 60) { 0 }, [20, 40])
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
        XCTAssertNil(lateHeavy.lastShown?["call.teeth"], "the unshown normal line is rolled back from lastShown")
        XCTAssertEqual(lateHeavy.lastCallDraw(on: "2026-12-29", hard: true, shuffle: { $0 }).draw, replaced.draw, "the heavy line stays for the day")
        let dayAfterHard = lateHeavy.lastCallDraw(on: "2026-12-30", hard: false, shuffle: { $0 })
        XCTAssertEqual(dayAfterHard.draw.line, "call.teeth", "the rolled-back line stays unseen for the next day")
        XCTAssertEqual(dayAfterHard.draw.chance, 1.0 / 5.0, accuracy: 1e-9, "five unseen lines remain after a hard day")
        // Previously shown line displaced by a later hard day keeps its earlier date.
        var priorRestored = ElderMemory()
        for day in 1...6 {
            _ = priorRestored.lastCallDraw(on: String(format: "2027-01-%02d", day), hard: false, shuffle: { $0 })
        }
        XCTAssertEqual(priorRestored.lastCallDraw(on: "2027-01-07", hard: false, shuffle: { $0 }).draw.line, "call.teeth")
        _ = priorRestored.lastCallDraw(on: "2027-01-07", hard: true, shuffle: { $0 })
        XCTAssertEqual(priorRestored.lastShown?["call.teeth"], "2027-01-01", "the prior shown date is restored")
        XCTAssertEqual(priorRestored.lastCallDraw(on: "2027-01-08", hard: false, shuffle: { $0 }).draw.line, "call.teeth")
        var other = ElderMemory()
        XCTAssertEqual(other.lastCallDraw(on: "2026-12-29", hard: false, shuffle: { $0.reversed() }).draw.line, "call.good", "the first order is drawn per person")
    }

    func testLastCallRevocationBreaksSameDayLink() throws {
        var memory = ElderMemory()
        memory.lots = true
        let day = "2026-12-29"
        let old = memory.lastCallDraw(on: day, hard: false).draw
        memory.lastDraws?[day]?.lotRecorded = true
        memory.lots = false
        XCTAssertNotEqual(memory.lastDraws?[day]?.id, old.id)
        XCTAssertNil(memory.lastDraws?[day]?.lotRecorded)
        memory.lots = true
        let next = memory.lastCallDraw(on: day, hard: false).draw
        XCTAssertEqual(next.line, old.line)
        XCTAssertNotEqual(next.id, old.id)
        XCTAssertEqual(next.chance, 1)
        XCTAssertNil(next.lotRecorded)
    }

    func testLastCallDistinguishesInterruptedCancelledAndFinishedSittings() throws {
        let fire = Date(timeIntervalSince1970: 1_800_000_000)
        let start = fire.addingTimeInterval(7190)
        let end = fire.addingTimeInterval(7200)
        var memory = ElderMemory()
        memory.lots = true
        memory.lastCalls = [.init(at: fire, kind: "last", text: "call.bed", minute: 1320, why: "last",
                                  lot: .init(id: "night", sent: true, chance: 1))]
        memory.beginSitting(at: start)
        var restarted = try JSONDecoder().decode(ElderMemory.self, from: JSONEncoder().encode(memory))
        XCTAssertEqual(restarted.lastCalls?.first?.unfinished, 1)
        XCTAssertTrue(restarted.takeLastCalls(now: end).isEmpty)
        XCTAssertTrue(restarted.lastCalls?.isEmpty == true)
        var cancelled = memory
        cancelled.cancelSitting(at: start)
        XCTAssertEqual(cancelled.takeLastCalls(now: end).first?.practised, false)
        XCTAssertTrue(memory.takeLastCalls(now: end, activeStarts: [start]).isEmpty)
        memory.practise(at: start, day: "2026-12-29", minute: 1439, sat: true)
        XCTAssertEqual(memory.takeLastCalls(now: end).first?.practised, true)
    }

    func testTheLastCallKeepsTheLineTheChanceAndPracticeWithinTwoHours() throws {
        let fire = Date(timeIntervalSince1970: 1_800_000_000)
        var memory = ElderMemory()
        memory.lots = true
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

        // Revoking consent discards pending outcomes and re-enabling never brings old ones back.
        var revoked = ElderMemory()
        revoked.lots = true
        revoked.lastCalls = [ElderMemory.Rung(at: fire, kind: "last", text: "call.bed", minute: 1320, why: "last",
                                              lot: .init(id: "old", sent: true, chance: 0.2))]
        revoked.lots = false
        XCTAssertNil(revoked.lastCalls, "revoking consent clears pending last-call outcomes")
        XCTAssertTrue(revoked.takeLastCalls(now: fire.addingTimeInterval(7200)).isEmpty)
        revoked.lots = true
        XCTAssertTrue(revoked.takeLastCalls(now: fire.addingTimeInterval(7200)).isEmpty, "re-enabling consent does not restore old outcomes")
        // Decoded legacy LastDraw (without previousShown/lotRecorded) and persisted unconsented lastCalls are handled safely.
        let legacyDraw = try JSONDecoder().decode(ElderMemory.LastDraw.self,
                                                  from: Data(#"{"id":"old","line":"call.teeth","chance":0.5}"#.utf8))
        XCTAssertNil(legacyDraw.previousShown)
        XCTAssertNil(legacyDraw.lotRecorded)
        var unconsented = ElderMemory()
        unconsented.lastCalls = [ElderMemory.Rung(at: fire, kind: "last", text: "call.bed", minute: 1320, why: "last",
                                                  lot: .init(id: "legacy", sent: true, chance: 0.2))]
        XCTAssertTrue(unconsented.takeLastCalls(now: fire.addingTimeInterval(7200)).isEmpty)
        XCTAssertNil(unconsented.lastCalls)

        // A sitting started inside the two-hour window defers finalization until it ends.
        var active = ElderMemory()
        active.lots = true
        active.lastCalls = [ElderMemory.Rung(at: fire, kind: "last", text: "call.sleepy", minute: 1320, why: "last",
                                             lot: .init(id: "active", sent: true, chance: 0.25))]
        let sittingStart = fire.addingTimeInterval(7190)
        for offset in [0.0, 60.0, 120.0, 180.0, 240.0, 300.0] {
            XCTAssertTrue(active.takeLastCalls(now: fire.addingTimeInterval(7200 + offset), activeStarts: [sittingStart]).isEmpty,
                          "active sitting started within two hours holds outcome at +\(Int(offset))s")
        }
        active.practise(at: sittingStart, day: "2026-12-29", minute: 1439, sat: true)
        let afterSit = active.takeLastCalls(now: fire.addingTimeInterval(7560), activeStarts: [])
        XCTAssertEqual(afterSit.count, 1)
        XCTAssertEqual(afterSit.first?.practised, true, "finishing the in-progress sitting counts as practised")
    }
}
