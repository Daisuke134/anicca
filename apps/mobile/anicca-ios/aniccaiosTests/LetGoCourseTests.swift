import Foundation
import Testing
@testable import aniccaios

struct LetGoCourseTests {
    @Test func bundledCourseHasFourteenDaysInBothLanguages() throws {
        let days = try LetGoCourse.load()
        #expect(days.map(\.day) == Array(1...14))
        #expect(days.allSatisfy { $0.text["ja"] != nil && $0.text["en"] != nil })
        #expect(days[0].copy("fr") == days[0].copy("en"))
    }

    @Test func oneDayAtATimeAndAGapChangesNothing() {
        var progress = LetGoCourse.Progress()
        #expect(LetGoCourse.current(progress, today: "2027-01-10") == 1)
        LetGoCourse.finish(2, feeling: nil, today: "2027-01-10", in: &progress)
        #expect(progress.finished.isEmpty)
        LetGoCourse.finish(1, feeling: .lighter, today: "2027-01-10", in: &progress)
        #expect(LetGoCourse.current(progress, today: "2027-01-10") == nil)
        #expect(LetGoCourse.current(progress, today: "2027-01-20") == 2)
    }

    @Test func answersUseTheSameScaleAsAReplyRating() {
        #expect(LetGoCourse.Feeling.lighter.benefitScore == 1)
        #expect(LetGoCourse.Feeling.same.benefitScore == 0.5)
        #expect(LetGoCourse.Feeling.heavier.benefitScore == 0)
    }

    @Test func threeDaysAreFree() {
        #expect(LetGoCourse.isOpen(3, unlocked: false))
        #expect(!LetGoCourse.isOpen(4, unlocked: false))
        #expect(LetGoCourse.isOpen(14, unlocked: true))
        #expect(!LetGoCourse.isOpen(15, unlocked: true))
    }

    @Test func firstAnswerAtACheckpointIsKept() {
        var progress = LetGoCourse.Progress()
        LetGoCourse.record(trouble: 7, at: 0, in: &progress)
        LetGoCourse.record(trouble: 2, at: 0, in: &progress)
        LetGoCourse.record(trouble: 11, at: 14, in: &progress)
        #expect(LetGoCourse.change(progress, at: 14) == nil)
        LetGoCourse.record(trouble: 4, at: 14, in: &progress)
        #expect(LetGoCourse.change(progress, at: 14) == -3)
    }

    @Test func twoHeavierDaysSuggestAPause() {
        var progress = LetGoCourse.Progress()
        progress.feelings = [1: .heavier, 2: .same, 3: .heavier]
        #expect(!LetGoCourse.shouldSuggestPause(progress))
        progress.feelings[4] = .heavier
        #expect(LetGoCourse.shouldSuggestPause(progress))
    }

    @Test func checkpointsAreAskedOnceAtTheRightTime() {
        var progress = LetGoCourse.Progress()
        #expect(LetGoCourse.dueCheckpoint(progress, today: "2027-01-01") == 0)
        LetGoCourse.record(trouble: 6, at: 0, in: &progress)
        #expect(LetGoCourse.dueCheckpoint(progress, today: "2027-01-01") == nil)
        for day in 1...7 { progress.finished[day] = "2027-01-0\(day)" }
        #expect(LetGoCourse.dueCheckpoint(progress, today: "2027-01-07") == 7)
        for day in 8...14 { progress.finished[day] = String(format: "2027-01-%02d", day) }
        #expect(LetGoCourse.dueCheckpoint(progress, today: "2027-01-14") == 14)
        LetGoCourse.record(trouble: 4, at: 14, in: &progress)
        #expect(LetGoCourse.dueCheckpoint(progress, today: "2027-01-27") == nil)
        #expect(LetGoCourse.dueCheckpoint(progress, today: "2027-01-28") == 28)
    }
}
