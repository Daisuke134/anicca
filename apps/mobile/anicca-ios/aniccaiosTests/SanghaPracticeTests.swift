import XCTest
@testable import aniccaios

@MainActor
final class SanghaPracticeTests: XCTestCase {
    func testFriendStreakCapsAtFiveFriendsLikeDuolingo() {
        var board = FriendStreakBoard(myCode: "MYSELF")
        for idx in 1...5 {
            let result = board.addOrUpdateFriend(rawCode: "FRND0\(idx)", name: "Friend \(idx)")
            if case .added = result {
                // expected
            } else {
                XCTFail("Expected friend \(idx) to be added, got \(result)")
            }
        }
        XCTAssertTrue(board.isFull)
        XCTAssertEqual(board.remainingSlots, 0)
        XCTAssertEqual(board.addOrUpdateFriend(rawCode: "FRND06", name: "Sixth"), .full)
        XCTAssertEqual(board.friends.count, FriendStreakBoard.maxFriends)
    }

    func testSelfCodeAndInvalidCodeAreRejected() {
        var board = FriendStreakBoard(myCode: "S7K4M2")
        XCTAssertEqual(board.addOrUpdateFriend(rawCode: "ANICCA-S7K4M2"), .selfCode)
        XCTAssertEqual(board.addOrUpdateFriend(rawCode: "s7k4m2"), .selfCode)
        XCTAssertEqual(board.addOrUpdateFriend(rawCode: "AB"), .invalidCode)
        XCTAssertEqual(board.addOrUpdateFriend(rawCode: "   "), .invalidCode)
        XCTAssertTrue(board.friends.isEmpty)
    }

    func testMutualDailyPracticeIncrementsSharedStreakOnlyWhenBothPractice() {
        var board = FriendStreakBoard(myCode: "MYCODE")
        board.addOrUpdateFriend(rawCode: "BUDDY1", name: "Aoi")

        // Day 1: both practice -> shared streak 1
        board.recordMyPractice(day: "2027-01-01")
        board.recordFriendPractice(code: "BUDDY1", day: "2027-01-01")
        var s = board.friends[0].summary(today: "2027-01-01")
        XCTAssertEqual(s.current, 1)
        XCTAssertEqual(s.state, .bothDone)

        // Day 2: only I practice -> still 1 from yesterday, waiting gently on friend
        board.recordMyPractice(day: "2027-01-02")
        s = board.friends[0].summary(today: "2027-01-02")
        XCTAssertEqual(s.current, 1)
        XCTAssertEqual(s.state, .waitingOnFriend)

        // Day 2: friend practices too -> shared streak 2
        board.recordFriendPractice(code: "BUDDY1", day: "2027-01-02")
        s = board.friends[0].summary(today: "2027-01-02")
        XCTAssertEqual(s.current, 2)
        XCTAssertEqual(s.longest, 2)
        XCTAssertEqual(s.state, .bothDone)

        // Day 4 (gap on Day 3): current resets cleanly to 0 while longest stays 2
        s = board.friends[0].summary(today: "2027-01-04")
        XCTAssertEqual(s.current, 0)
        XCTAssertEqual(s.longest, 2)
        XCTAssertEqual(s.state, .openToday)
    }

    func testDuplicateFriendCodeUpdatesInsteadOfDuplicating() {
        var board = FriendStreakBoard(myCode: "MYCODE")
        _ = board.addOrUpdateFriend(rawCode: "BUDDY1", name: "Old")
        let updated = board.addOrUpdateFriend(rawCode: "ANICCA-BUDDY1", name: "New", friendDoneDay: "2027-01-02")
        guard case .updated(let friend) = updated else {
            return XCTFail("Expected .updated, got \(updated)")
        }
        XCTAssertEqual(board.friends.count, 1)
        XCTAssertEqual(friend.displayName, "New")
        XCTAssertTrue(friend.friendCompletedDays.contains("2027-01-02"))
    }

    func testRejoiceAndGentleNudgeTrackPerDay() {
        var board = FriendStreakBoard(myCode: "MYCODE")
        board.addOrUpdateFriend(rawCode: "BUDDY1", name: "Ren")
        board.recordMyPractice(day: "2027-01-02")

        XCTAssertFalse(board.friends[0].summary(today: "2027-01-02").nudgedToday)
        XCTAssertTrue(board.markNudged(code: "BUDDY1", day: "2027-01-02"))
        XCTAssertTrue(board.friends[0].summary(today: "2027-01-02").nudgedToday)

        board.recordFriendPractice(code: "BUDDY1", day: "2027-01-02")
        XCTAssertFalse(board.friends[0].summary(today: "2027-01-02").rejoicedToday)
        XCTAssertTrue(board.markRejoiced(code: "BUDDY1", day: "2027-01-02"))
        XCTAssertTrue(board.friends[0].summary(today: "2027-01-02").rejoicedToday)
        // Next day resets daily action flags
        XCTAssertFalse(board.friends[0].summary(today: "2027-01-03").rejoicedToday)
    }

    func testDeepLinkRoundTripAndUserInputParsing() throws {
        let url = try XCTUnwrap(SanghaLink.inviteURL(code: "K9P3X2", name: "Daisuke", day: "2027-01-02", done: true))
        XCTAssertEqual(
            SanghaLink.parse(url),
            .friendInvite(code: "K9P3X2", name: "Daisuke", day: "2027-01-02", done: true)
        )

        let sitURL = try XCTUnwrap(SanghaLink.sitURL(minutes: 10))
        XCTAssertEqual(SanghaLink.parse(sitURL), .sitTogether(minutes: 10))

        let fromShareText = SanghaLink.parseUserInput("Join me\n\(url.absoluteString)\nhttps://aniccaai.com/go/anicca?ct=app_friend_streak")
        XCTAssertEqual(fromShareText?.code, "K9P3X2")
        XCTAssertEqual(fromShareText?.name, "Daisuke")
        XCTAssertEqual(fromShareText?.day, "2027-01-02")
        XCTAssertEqual(fromShareText?.done, true)

        let fromCode = SanghaLink.parseUserInput("anicca-k9p3x2")
        XCTAssertEqual(fromCode?.code, "K9P3X2")
    }

    func testSitTogetherScheduleAlignsToHalfHourSlots() throws {
        var cal = Calendar(identifier: .gregorian)
        cal.timeZone = TimeZone(secondsFromGMT: 0)!
        let d1 = try XCTUnwrap(cal.date(from: DateComponents(year: 2027, month: 1, day: 2, hour: 16, minute: 12)))
        let s1 = SitTogetherSchedule.nextBell(after: d1, calendar: cal)
        XCTAssertEqual(cal.component(.hour, from: s1.start), 16)
        XCTAssertEqual(cal.component(.minute, from: s1.start), 30)
        XCTAssertEqual(s1.minutesUntil, 18)

        let d2 = try XCTUnwrap(cal.date(from: DateComponents(year: 2027, month: 1, day: 2, hour: 23, minute: 45)))
        let s2 = SitTogetherSchedule.nextBell(after: d2, calendar: cal)
        XCTAssertEqual(cal.component(.day, from: s2.start), 3)
        XCTAssertEqual(cal.component(.hour, from: s2.start), 0)
        XCTAssertEqual(cal.component(.minute, from: s2.start), 0)
        XCTAssertEqual(s2.minutesUntil, 15)
    }

    func testRealtimePresenceParserNeverInventsSittersWhenDisconnected() {
        let client = SanghaRealtimeClient(credentials: nil)
        XCTAssertEqual(client.presence.source, .localOnly)

        client.handleFrameText(#"{"event":"presence_state","payload":{"A1":{},"B2":{}}}"#)
        XCTAssertEqual(client.presence.source, .live(count: 2, rejoicing: 0))

        client.handleFrameText(#"{"event":"presence_diff","payload":{"joins":{"C3":{}},"leaves":{"A1":{}}}}"#)
        XCTAssertEqual(client.presence.source, .live(count: 2, rejoicing: 0))

        client.handleFrameText(#"{"event":"broadcast","payload":{"event":"rejoice"}}"#)
        XCTAssertEqual(client.presence.source, .live(count: 2, rejoicing: 1))

        client.leaveRoom()
        XCTAssertEqual(client.presence.source, .localOnly)
    }

    func testStoreIsOwnerScopedAndClearedByPracticeLogErase() throws {
        let suite = "sangha-store-" + UUID().uuidString
        let defaults = try XCTUnwrap(UserDefaults(suiteName: suite))
        defer { defaults.removePersistentDomain(forName: suite) }

        let owner = ChatClient.Owner.member("sangha-user-1")
        let gen = UUID()
        let store = SanghaStore(defaults: defaults)
        store.reload(owner: owner, currentGeneration: gen, today: "2027-01-02")
        let myCode = try XCTUnwrap(store.board?.myCode)
        XCTAssertEqual(myCode.count, 6)
        _ = store.addOrUpdateFriend(rawCode: "FRIEND1", name: "Mina", today: "2027-01-02")
        XCTAssertEqual(store.board?.friends.count, 1)

        // Erase removes Sangha data alongside PracticeLog
        PracticeLog.erase(for: owner, defaults: defaults)
        let key = try XCTUnwrap(SanghaStore.storageKey(for: owner))
        XCTAssertNil(defaults.data(forKey: key))

        // Reloading generates a fresh board with no leftover friends
        store.reload(owner: owner, currentGeneration: gen, today: "2027-01-02")
        XCTAssertEqual(store.board?.friends.count, 0)
        XCTAssertNotNil(store.board?.myCode)
    }
}
