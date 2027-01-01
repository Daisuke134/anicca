import XCTest
@testable import aniccaios

/// v1.6.0 通知頻度リデザインテスト
/// 1問題あたり3回/日（夜更かしのみ5回）、最低15分間隔
@MainActor
final class NotificationHotfixTests: XCTestCase {

    // MARK: - v1.6.0: 全41スロットがユニーク（バッティングゼロ）

    func test_allTimeSlotsAreUnique() {
        // 全13問題のスロットを収集
        var allSlots: [(problem: ProblemType, hour: Int, minute: Int)] = []
        for problem in ProblemType.allCases {
            for slot in problem.notificationSchedule {
                allSlots.append((problem: problem, hour: slot.hour, minute: slot.minute))
            }
        }

        // 時刻の重複チェック
        var seen: Set<String> = []
        var duplicates: [String] = []
        for slot in allSlots {
            let key = "\(slot.hour):\(String(format: "%02d", slot.minute))"
            if seen.contains(key) {
                duplicates.append("\(key) (\(slot.problem.rawValue))")
            }
            seen.insert(key)
        }

        XCTAssertTrue(duplicates.isEmpty, "Duplicate time slots found: \(duplicates.joined(separator: ", "))")
    }

    func test_totalSlotCountIs41() {
        // v1.6.0: 5 + 3*12 = 41スロット
        let total = ProblemType.allCases.reduce(0) { $0 + $1.notificationSchedule.count }
        XCTAssertEqual(total, 41, "Total slots should be 41 (5 + 3×12)")
    }

    // MARK: - v1.6.0: スロット間の最低間隔（15分以上）

    func test_minimumGapBetweenSlots_is15minutes() {
        var allSlots: [(minutes: Int, problem: String)] = []
        for problem in ProblemType.allCases {
            for slot in problem.notificationSchedule {
                // 翌日スロット（0:00-5:59）は +1440 で計算
                let mins = slot.hour < 6 ? slot.hour * 60 + slot.minute + 1440 : slot.hour * 60 + slot.minute
                allSlots.append((minutes: mins, problem: problem.rawValue))
            }
        }
        allSlots.sort { $0.minutes < $1.minutes }

        for i in 1..<allSlots.count {
            let gap = allSlots[i].minutes - allSlots[i-1].minutes
            XCTAssertGreaterThanOrEqual(gap, 15,
                "Gap between \(allSlots[i-1].problem)@\(allSlots[i-1].minutes) and \(allSlots[i].problem)@\(allSlots[i].minutes) is only \(gap) minutes")
        }
    }

    // MARK: - v1.6.0: 同一問題内の最低間隔（30分以上、cantWakeUp wake window除く）

    func test_sameProblemGap_minimum30minutes() {
        for problem in ProblemType.allCases {
            let slots = problem.notificationSchedule.map { slot -> Int in
                slot.hour < 6 ? slot.hour * 60 + slot.minute + 1440 : slot.hour * 60 + slot.minute
            }.sorted()

            for i in 1..<slots.count {
                let gap = slots[i] - slots[i-1]
                // cantWakeUp wake window (6:00-7:15) は30分未満許可
                if problem == .cantWakeUp && slots[i-1] >= 360 && slots[i] <= 435 {
                    XCTAssertGreaterThanOrEqual(gap, 30,
                        "\(problem.rawValue): gap between slots \(slots[i-1]) and \(slots[i]) is \(gap)min")
                } else {
                    XCTAssertGreaterThanOrEqual(gap, 30,
                        "\(problem.rawValue): gap between slots \(slots[i-1]) and \(slots[i]) is \(gap)min (minimum 30)")
                }
            }
        }
    }

    // MARK: - P2: validTimeRange

    func test_validTimeRange_sleepProblems() {
        // staying_up_late: 6:00-01:30
        let sul = ProblemType.stayingUpLate.validTimeRange
        XCTAssertNotNil(sul)
        XCTAssertEqual(sul?.startHour, 6)
        XCTAssertEqual(sul?.startMinute, 0)
        XCTAssertEqual(sul?.endHour, 1)
        XCTAssertEqual(sul?.endMinute, 31)

        // porn_addiction: 6:00-01:31 (exclusive, includes 1:30 slot)
        let pa = ProblemType.pornAddiction.validTimeRange
        XCTAssertNotNil(pa)
        XCTAssertEqual(pa?.startHour, 6)
        XCTAssertEqual(pa?.endHour, 1)
        XCTAssertEqual(pa?.endMinute, 31)
    }

    func test_validTimeRange_nonSleepProblems() {
        let nonSleep: [ProblemType] = [.cantWakeUp, .selfLoathing, .rumination, .procrastination,
                                        .anxiety, .lying, .badMouthing, .alcoholDependency,
                                        .anger, .obsessive, .loneliness]
        for problem in nonSleep {
            let range = problem.validTimeRange
            XCTAssertNotNil(range, "\(problem.rawValue) should have validTimeRange")
            XCTAssertEqual(range?.startHour, 6, "\(problem.rawValue) startHour")
            XCTAssertEqual(range?.endHour, 23, "\(problem.rawValue) endHour")
            XCTAssertEqual(range?.endMinute, 0, "\(problem.rawValue) endMinute")
        }
    }

    func test_isValidTime_crossesMidnight() {
        // staying_up_late: 6:00-01:30 (crosses midnight)
        let sul = ProblemType.stayingUpLate

        // 有効: 6:00, 20:00, 23:00, 0:00, 1:00, 1:29, 1:30
        XCTAssertTrue(sul.isValidTime(hour: 6, minute: 0))
        XCTAssertTrue(sul.isValidTime(hour: 20, minute: 0))
        XCTAssertTrue(sul.isValidTime(hour: 23, minute: 0))
        XCTAssertTrue(sul.isValidTime(hour: 0, minute: 0))
        XCTAssertTrue(sul.isValidTime(hour: 1, minute: 0))
        XCTAssertTrue(sul.isValidTime(hour: 1, minute: 29))
        XCTAssertTrue(sul.isValidTime(hour: 1, minute: 30))

        // 無効: 1:31, 2:00, 3:00, 5:59
        XCTAssertFalse(sul.isValidTime(hour: 1, minute: 31))
        XCTAssertFalse(sul.isValidTime(hour: 2, minute: 0))
        XCTAssertFalse(sul.isValidTime(hour: 3, minute: 0))
        XCTAssertFalse(sul.isValidTime(hour: 5, minute: 59))
    }

    func test_isValidTime_nonSleepProblem() {
        // anxiety: 6:00-23:00
        let anx = ProblemType.anxiety

        // 有効: 6:00, 12:00, 22:59
        XCTAssertTrue(anx.isValidTime(hour: 6, minute: 0))
        XCTAssertTrue(anx.isValidTime(hour: 12, minute: 0))
        XCTAssertTrue(anx.isValidTime(hour: 22, minute: 59))

        // 無効: 23:00, 23:15, 0:00, 5:59
        XCTAssertFalse(anx.isValidTime(hour: 23, minute: 0))
        XCTAssertFalse(anx.isValidTime(hour: 23, minute: 15))
        XCTAssertFalse(anx.isValidTime(hour: 0, minute: 0))
        XCTAssertFalse(anx.isValidTime(hour: 5, minute: 59))
    }

    func test_allSlotsWithinValidTimeRange() {
        // 全スロットが各問題の validTimeRange 内にあることを検証
        for problem in ProblemType.allCases {
            for slot in problem.notificationSchedule {
                XCTAssertTrue(problem.isValidTime(hour: slot.hour, minute: slot.minute),
                    "\(problem.rawValue) slot \(slot.hour):\(String(format: "%02d", slot.minute)) is outside validTimeRange")
            }
        }
    }

    // MARK: - v1.6.0: staying_up_late の新スケジュール（5スロット）

    func test_stayingUpLate_hasCorrectSlots() {
        let slots = ProblemType.stayingUpLate.notificationSchedule
        XCTAssertEqual(slots.count, 5, "staying_up_late should have 5 slots (v1.6.0)")

        let expected = [(20, 0), (22, 0), (23, 30), (0, 0), (1, 0)]
        for (i, exp) in expected.enumerated() {
            XCTAssertEqual(slots[i].hour, exp.0, "Slot \(i+1) hour")
            XCTAssertEqual(slots[i].minute, exp.1, "Slot \(i+1) minute")
        }
    }

    // MARK: - v1.6.0: porn_addiction の新スケジュール（3スロット）

    func test_pornAddiction_hasCorrectSlots() {
        let slots = ProblemType.pornAddiction.notificationSchedule
        XCTAssertEqual(slots.count, 3, "porn_addiction should have 3 slots (v1.6.0)")

        let expected = [(20, 30), (22, 30), (23, 45)]
        for (i, exp) in expected.enumerated() {
            XCTAssertEqual(slots[i].hour, exp.0, "Slot \(i+1) hour")
            XCTAssertEqual(slots[i].minute, exp.1, "Slot \(i+1) minute")
        }
    }

    // MARK: - v1.6.0: 各問題タイプの正確なスロット（3スロット）

    func test_cantWakeUp_hasCorrectSlots() {
        let slots = ProblemType.cantWakeUp.notificationSchedule
        XCTAssertEqual(slots.count, 3)
        let expected = [(6, 0), (6, 45), (7, 15)]
        for (i, exp) in expected.enumerated() {
            XCTAssertEqual(slots[i].hour, exp.0, "cantWakeUp slot \(i+1) hour")
            XCTAssertEqual(slots[i].minute, exp.1, "cantWakeUp slot \(i+1) minute")
        }
    }

    func test_selfLoathing_hasCorrectSlots() {
        let slots = ProblemType.selfLoathing.notificationSchedule
        XCTAssertEqual(slots.count, 3)
        let expected = [(8, 0), (13, 0), (19, 0)]
        for (i, exp) in expected.enumerated() {
            XCTAssertEqual(slots[i].hour, exp.0, "selfLoathing slot \(i+1) hour")
            XCTAssertEqual(slots[i].minute, exp.1, "selfLoathing slot \(i+1) minute")
        }
    }

    func test_obsessive_hasCorrectSlots() {
        let slots = ProblemType.obsessive.notificationSchedule
        XCTAssertEqual(slots.count, 3)
        let expected = [(9, 0), (13, 45), (18, 30)]
        for (i, exp) in expected.enumerated() {
            XCTAssertEqual(slots[i].hour, exp.0, "obsessive slot \(i+1) hour")
            XCTAssertEqual(slots[i].minute, exp.1, "obsessive slot \(i+1) minute")
        }
    }

    // MARK: - P3: notificationVariantCount - v1.8.0: 全問題60バリアントに拡張（20日間新鮮体験）

    func test_variantCount_allProblems() {
        // v1.8.0: notificationVariantCount は全 ProblemType で 60 に統一
        for problem in ProblemType.allCases {
            XCTAssertEqual(problem.notificationVariantCount, 60, "\(problem.rawValue) should have 60 variants")
        }
    }

}

// MARK: - V13 ReminderPlanner
@MainActor
final class ReminderPlannerTests: XCTestCase {
    private var calendar: Calendar {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(identifier: "America/Los_Angeles")!
        return cal
    }

    private func when(_ day: Int, _ hour: Int) -> Date {
        calendar.date(from: DateComponents(year: 2026, month: 3, day: day, hour: hour))!
    }

    private func withDefaults(_ run: (UserDefaults) -> Void) {
        let suite = "reminders.\(UUID().uuidString)"
        let defaults = UserDefaults(suiteName: suite)!
        defer { defaults.removePersistentDomain(forName: suite) }
        run(defaults)
    }

    private func at(_ day: Int, _ minute: Int) -> Date {
        calendar.date(from: DateComponents(year: 2026, month: 3, day: day, hour: minute / 60, minute: minute % 60))!
    }

    func testOneWordEveryDayForTwoWeeksWithoutAReply() async {
        let plan = ReminderPlanner.Schedule()
        XCTAssertEqual(plan.fireDates(now: when(6, 7), calendar: calendar, authorized: true),
                       (6...19).map { when($0, 8) }) // crosses the DST change on the 8th
        XCTAssertTrue(plan.fireDates(now: when(6, 7), calendar: calendar, authorized: false).isEmpty)
        XCTAssertTrue(plan.fireDates(now: when(6, 7), calendar: calendar, authorized: true, days: -1).isEmpty)
    }

    func testChosenTimesAreKeptAndNeverExceedTheChosenCount() async {
        var plan = ReminderPlanner.Schedule()
        let minutes = [7 * 60 + 15, 21 * 60 + 30]
        @MainActor func fires(_ now: Date, _ days: Int = 2) -> [Date] {
            plan.fireDates(now: now, calendar: calendar, authorized: true, minutes: minutes, days: days)
        }
        XCTAssertEqual(fires(when(10, 6)), [at(10, 435), at(10, 1290), at(11, 435), at(11, 1290)])
        plan.reserved = [at(10, 435)]
        XCTAssertEqual(fires(when(10, 9), 1), [at(10, 1290)])
        plan.reserved = [at(10, 435), at(10, 500)] // an earlier choice already used today's two
        XCTAssertTrue(fires(when(10, 9), 1).isEmpty)
        XCTAssertEqual(fires(when(10, 9)), [at(11, 435), at(11, 1290)])
        // 56 at most, below iOS's limit of 64 pending requests.
        XCTAssertEqual(ReminderPlanner.Schedule().fireDates(now: when(6, 1), calendar: calendar, authorized: true,
            minutes: DailyWordPlan.usual, days: 99).count, 56)
    }

    func testTalkingOnlySkipsTheNextHour() async {
        var plan = ReminderPlanner.Schedule()
        plan.conversation(at: at(10, 7 * 60 + 30))
        let both = [8 * 60, 20 * 60]
        XCTAssertEqual(plan.fireDates(now: at(10, 451), calendar: calendar, authorized: true, minutes: both, days: 1),
                       [when(10, 20)])
        plan.proactive = when(10, 19)
        XCTAssertEqual(plan.fireDates(now: when(10, 19), calendar: calendar, authorized: true, minutes: both, days: 1),
                       [when(10, 20)])
        plan.proactive = at(10, 19 * 60 + 1)
        XCTAssertTrue(plan.fireDates(now: at(10, 1142), calendar: calendar, authorized: true, minutes: both, days: 1).isEmpty)
        // A clock moved back must not produce a burst.
        XCTAssertTrue(plan.fireDates(now: when(9, 7), calendar: calendar, authorized: true).isEmpty)
    }

    func testPauseSurvivesConversationAndRestartUntilExplicitResume() async {
        withDefaults { defaults in
            var plan = ReminderPlanner.Schedule()
            plan.setPaused(true, at: when(6, 8))
            plan.save(for: "A", in: defaults)
            var restored = ReminderPlanner.Schedule.load(for: "A", in: defaults)
            restored.conversation(at: when(7, 6))
            XCTAssertTrue(restored.fireDates(now: when(7, 7), calendar: calendar, authorized: true).isEmpty)
            XCTAssertFalse(ReminderPlanner.Schedule.load(for: "B", in: defaults).paused)
            restored.setPaused(false, at: when(7, 6))
            XCTAssertEqual(restored.fireDates(now: when(7, 6), calendar: calendar, authorized: true, days: 2),
                           [when(7, 8), when(8, 8)])
        }
    }

    /// 前の版で保存した予約に lastCall は無い。読めないと停止扱いになり、鐘が全部止まる。
    func testScheduleSavedBeforeTheLastCallStillRings() throws {
        let saved = try JSONDecoder().decode(ReminderPlanner.Schedule.self, from: Data(#"{"paused":false,"reserved":[]}"#.utf8))
        XCTAssertFalse(saved.paused)
        XCTAssertNil(saved.lastCall)
    }

    func testTimeZoneChangeCannotRepeatToday() async {
        var tokyo = calendar
        tokyo.timeZone = TimeZone(identifier: "Asia/Tokyo")!
        var plan = ReminderPlanner.Schedule()
        plan.reserved = [when(6, 8)] // Tokyo 7th, 01:00
        let result = plan.fireDates(now: when(6, 9), calendar: tokyo, authorized: true, days: 2)
        XCTAssertEqual(result.map { tokyo.component(.day, from: $0) }, [8])
        XCTAssertEqual(result.map { tokyo.component(.hour, from: $0) }, [8])
    }

    func testPlanIsPersonalAndKeepsOneToFourTimes() async {
        withDefaults { defaults in
            XCTAssertNil(DailyWordPlan.load(for: "A", in: defaults))
            DailyWordPlan(theme: .anger, minutes: [1290, 435, 435, -1, 9999]).save(for: "A", in: defaults)
            XCTAssertEqual(DailyWordPlan.load(for: "A", in: defaults), DailyWordPlan(theme: .anger, minutes: [435, 1290]))
            XCTAssertNil(DailyWordPlan.load(for: "B", in: defaults))
            // Saved before the elder chose times: still the person's own. A theme can be picked while the elder keeps the times.
            XCTAssertEqual(DailyWordPlan.load(for: "A", in: defaults)?.own, [435, 1290])
            DailyWordPlan(theme: .anger, minutes: [435], auto: true).save(for: "A", in: defaults)
            let trusted = DailyWordPlan.load(for: "A", in: defaults)
            XCTAssertNil(trusted?.own)
            var memory = ElderMemory()
            memory.practise(at: when(6, 8), day: "2026-03-06", minute: 455, sat: true)
            // Moving to 07:05 would leave 325 minutes before the 12:30 bell.
            XCTAssertEqual(DailyWordPlan.effective(saved: trusted, memory: memory), DailyWordPlan(theme: .anger, minutes: [480, 750, 1020, 1200]))
            // A practice on a later day can still move it to 08:20 and keep the saved theme.
            memory.practise(at: when(7, 9), day: "2026-03-07", minute: 530, sat: true)
            XCTAssertEqual(DailyWordPlan.effective(saved: trusted, memory: memory), DailyWordPlan(theme: .anger, minutes: [500, 750, 1020, 1200]))
            XCTAssertEqual(DailyWordPlan(minutes: []).minutes, [480])
            XCTAssertEqual(DailyWordPlan(minutes: [1, 2, 3, 4, 5]).minutes, [1, 2, 3, 4])
        }
    }

    func testWordsFollowTheThemeAndDoNotRepeatWithinAWeek() async {
        XCTAssertEqual(DailyWord.all.count, 63)
        for theme in DailyWordTheme.allCases {
            for count in DailyWordPlan.countChoices {
                let plan = DailyWordPlan(theme: theme, minutes: DailyWordPlan.defaults(count: count))
                var seen: [String] = []
                for day in 1...7 {
                    for (slot, minute) in plan.minutes.enumerated() {
                        let word = plan.word(at: at(day, minute), calendar: calendar, seed: 12_345)
                        XCTAssertEqual(word, plan.word(at: at(day, minute), calendar: calendar, seed: 12_345))
                        if slot > 0, slot == plan.minutes.count - 1, minute >= DailyWordPlan.eveningStart { XCTAssertEqual(word?.theme, "review") }
                        else if slot > 0 { XCTAssertTrue(["aware", "common"].contains(word?.theme)) }
                        else if theme != .any { XCTAssertEqual(word?.theme, theme.rawValue) }
                        else { XCTAssertNotEqual(word?.theme, "common") }
                        seen.append(word?.id ?? "")
                    }
                }
                XCTAssertFalse(seen.contains(""))
                XCTAssertEqual(Set(seen).count, seen.count, "\(theme) \(count)")
            }
        }
        for minutes in [[480, 720, 900], [480, 1080, 1290], [1200]] {
            let plan = DailyWordPlan(theme: .worry, minutes: minutes)
            let ids = (1...7).flatMap { day in plan.minutes.compactMap { plan.word(at: at(day, $0), calendar: calendar, seed: 5)?.id } }
            XCTAssertEqual(ids.count, minutes.count * 7)
            XCTAssertEqual(Set(ids).count, ids.count, "\(minutes)")
        }
        // Without a choice of their own, a person hears from the elder morning, midday and evening.
        XCTAssertEqual(DailyWordPlan().minutes, [480, 750, 1020, 1200])
        let worry = DailyWordPlan(theme: .worry)
        XCTAssertNotEqual(worry.word(at: at(3, 480), calendar: calendar, seed: 0),
                          worry.word(at: at(3, 480), calendar: calendar, seed: 1))
    }
}

@MainActor
final class CrisisSupportTests: XCTestCase {
    func testHintsInSixLanguagesAndOrdinaryTalk() {
        for text in ["もう死にたい", "消えたいです", "I want to die", "I don’t want to live", "quiero morir",
                     "J’ai envie de mourir", "Ich will sterben", "Quero morrer"] {
            XCTAssertTrue(CrisisSupport.matches(text), text)
        }
        for text in ["死にたくない", "死ぬほど疲れた", "祖母が死んで悲しい", "I am dying to see it", "怒りが消えない"] {
            XCTAssertFalse(CrisisSupport.matches(text), text)
        }
    }

    func testNumbersFollowTheCountryAndCanBeDialled() {
        XCTAssertEqual(CrisisSupport.lines(region: "JP").map(\.number), ["0120-279-338", "0120-061-338"])
        XCTAssertEqual(CrisisSupport.lines(region: "US").first?.url?.absoluteString, "tel:988")
        XCTAssertEqual(CrisisSupport.lines(region: "GB").first?.url?.absoluteString, "tel:116123")
        XCTAssertTrue(CrisisSupport.lines(region: nil).isEmpty)
    }
}

#if canImport(UserNotifications)
import UserNotifications

@MainActor
final class ReminderRequestTests: XCTestCase {
    func testTheTitleSaysWhichDayItIsAndWhatIsLeft() {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(identifier: "Asia/Tokyo")!
        func at(_ day: Int, _ hour: Int) -> Date { cal.date(from: DateComponents(year: 2027, month: 1, day: day, hour: hour))! }
        func row(_ current: Int, _ done: Bool) -> PracticeProgress.Streak { .init(current: current, longest: current, doneToday: done, week: []) }
        func key(_ work: ElderCall.Work, _ fire: Date, _ practice: PracticeProgress.Streak) -> String { ElderCall.key(work, on: fire, now: at(1, 7), practice: practice, calendar: cal) }
        // 朝は、話でも、すわるでも、同じ題。昼すぎは、するワークの題。
        XCTAssertEqual(key(.talk, at(1, 8), row(6, false)), "call.morning.day")
        XCTAssertEqual(key(.sit, at(1, 8), row(6, false)), "call.morning.day")
        XCTAssertEqual(key(.talk, at(1, 12), row(6, false)), "call.talk.day")
        XCTAssertEqual(key(.sit, at(1, 12), row(6, false)), "call.sit.day")
        XCTAssertEqual(key(.aware, at(1, 12), row(6, false)), "call.aware")
        XCTAssertEqual(key(.walk, at(1, 12), row(6, false)), "call.walk")
        XCTAssertEqual(key(.minute, at(1, 20), row(6, false)), "call.minute.day")
        XCTAssertEqual(key(.minute, at(1, 20), row(0, false)), "call.minute")
        XCTAssertEqual(key(.minute, at(1, 20), row(7, true)), "call.done")
        XCTAssertEqual(key(.minute, at(2, 20), row(7, true)), "call.minute.day")
        // 先の日は、何日目か分からないので言わない。
        XCTAssertEqual(key(.minute, at(2, 20), row(6, false)), "call.minute")
        XCTAssertEqual(key(.talk, at(3, 8), row(7, true)), "call.morning")
        XCTAssertEqual(ElderCall.day(on: at(1, 20), now: at(1, 7), practice: row(6, false), calendar: cal), 7)
        XCTAssertEqual(ElderCall.day(on: at(2, 8), now: at(1, 7), practice: row(7, true), calendar: cal), 8)
        XCTAssertTrue(ElderCall.title(.minute, on: at(1, 20), now: at(1, 7), practice: row(6, false), calendar: cal).contains("7"))
    }

    func testTheWordOfTheBellDecidesTheWork() {
        for (word, hour, work) in [("ui.push.sermon.glass.1", 8, ElderCall.Work.talk), ("plan", 20, .talk), ("ui.push.seat.am", 8, .sit),
                                   ("ui.push.nudge.give", 20, .deed), ("ui.push.bell.walk", 12, .walk), ("ui.push.bell.open", 12, .aware),
                                   ("ui.push.recall.arrows", 20, .minute), ("ui.push.bell.forgot", 20, .minute), ("worry-2", 8, .sit)] {
            XCTAssertEqual(ElderCall.work(word, hour: hour), work, word)
        }
        let word = DailyWord(id: "ui.push.recall.arrows", theme: "menu", ref: "", ja: "a", en: "a", es: "a", fr: "a", de: "a", ptBR: "a", ko: "a")
        let request = ReminderPlanner.request(for: Date().addingTimeInterval(3600), calendar: .current, word: word, title: "t", work: .minute)
        XCTAssertEqual(request.content.userInfo[ReminderPlanner.workKey] as? String, "minute")
        XCTAssertEqual(request.content.categoryIdentifier, ReminderPlanner.deedCategory)
    }

    func testOneCallADayBeforeMeetingsAndNoneWhereThePersonSaidNo() {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(identifier: "Asia/Tokyo")!
        func at(_ day: Int, _ hour: Int) -> Date { cal.date(from: DateComponents(year: 2027, month: 1, day: day, hour: hour))! }
        let meetings = [at(4, 15), at(4, 10), at(5, 6), at(6, 10), at(7, 10), at(8, 10)].map { ElderBefore.Meeting(start: $0) }
        let all = ElderBefore.calls(meetings, muted: [], now: at(4, 8), calendar: cal).map(\.start)
        XCTAssertEqual(all, [at(4, 10), at(6, 10), at(7, 10)])
        let less = ElderBefore.calls(meetings, muted: [ElderBefore.slot(at(4, 10), cal)], now: at(4, 8), calendar: cal).map(\.start)
        XCTAssertEqual(less, [at(4, 15), at(6, 10), at(7, 10)])
    }

    func testOwnPendingRequestsOnlyAndUniqueDeliveryIDs() async {
        let unrelated = ["daily-other", "trial-expiring", "anicca-daily-setting", "anicca-device-setting"]
        let old = ["anicca-dm" + UUID().uuidString, "anicca-de" + UUID().uuidString]
        XCTAssertEqual(ReminderPlanner.pendingIDs(in: unrelated + old), old)
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(identifier: "Asia/Tokyo")!
        let word = DailyWord.all[0]
        for hour in [8, 20] {
            let fire = cal.date(from: DateComponents(year: 2027, month: 1, day: 1, hour: hour))!
            let request = ReminderPlanner.request(for: fire, calendar: cal, word: word)
            let other = ReminderPlanner.request(for: fire, calendar: cal, word: word)
            XCTAssertNotEqual(request.identifier, other.identifier)
            XCTAssertTrue(request.identifier.hasPrefix(hour == 8 ? "anicca-dm" : "anicca-de"))
            XCTAssertEqual(request.content.body, word.text)
            XCTAssertTrue(request.content.userInfo.isEmpty)
            let trigger = request.trigger as? UNCalendarNotificationTrigger
            XCTAssertEqual(trigger?.repeats, false)
            XCTAssertEqual(trigger?.dateComponents.hour, hour)
            XCTAssertEqual(trigger?.dateComponents.timeZone, cal.timeZone)
            XCTAssertEqual(trigger?.dateComponents.day, 1)
        }
    }
}
#endif
