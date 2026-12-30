import XCTest
@testable import aniccaios

final class ManagerBenchCaseTests: XCTestCase {
    private let instant = Date(timeIntervalSince1970: 1_700_000_000)

    private func fixture() -> ManagerBenchCase {
        ManagerBenchCase(
            personId: "person-1", deliveryId: "delivery-1", decisionPointAt: instant,
            source: "onboarding_first_intervention", outcomeWindowSec: 1800,
            situation: .init(answerSnapshot: ["mood_baseline": ["heavy"]], answerVersion: 2,
                             scheduledTimeBand: "night", weekday: "tuesday", notificationPermission: "allowed"),
            stimulus: .init(messageId: "adaptive.calm.calm_gentle", category: "calm", tags: ["gentle"],
                            scheduledAt: instant, treatmentAssigned: "adaptive.calm.calm_gentle",
                            assignedProbability: 0.925, policyVersion: "rule_v2_adaptive")
        )
    }

    private func makeStore() -> (DecisionPointStore, URL) {
        let dir = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
        return (DecisionPointStore(directory: dir), dir)
    }

    func testEncodedCaseHasThreeElementsAndExplicitUnknownResponses() throws {
        let data = try ManagerBenchCase.encoder.encode(fixture())
        let row = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        XCTAssertEqual(row["person_id"] as? String, "person-1")
        XCTAssertNotNil(row["situation"])
        let stimulus = try XCTUnwrap(row["stimulus"] as? [String: Any])
        XCTAssertEqual(stimulus["assigned_probability"] as? Double, 0.925)
        XCTAssertTrue(stimulus["delivered_at"] is NSNull)
        let response = try XCTUnwrap(row["response"] as? [String: Any])
        XCTAssertTrue(response["notification_delivered"] is NSNull)
        XCTAssertTrue(response["saved"] is NSNull)
        XCTAssertTrue(response["saved_at"] is NSNull)
        XCTAssertEqual(try ManagerBenchCase.decoder.decode(ManagerBenchCase.self, from: data), fixture())
    }

    func testAssignmentCandidatesSurvivePersistenceAndUseSenderWireKeys() throws {
        var row = fixture()
        row.stimulus.candidateIDs = [row.stimulus.messageId, "another-candidate"]
        let data = try ManagerBenchCase.encoder.encode(row)
        let encoded = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        let stimulus = try XCTUnwrap(encoded["stimulus"] as? [String: Any])
        XCTAssertEqual(stimulus["candidate_ids"] as? [String], row.stimulus.candidateIDs)
        let decoded = try ManagerBenchCase.decoder.decode(ManagerBenchCase.self, from: data)
        XCTAssertEqual(decoded.stimulus.candidateIDs, row.stimulus.candidateIDs)
        XCTAssertEqual(decoded.stimulus.assignedProbability, 0.925)
        let (store, directory) = makeStore()
        defer { try? FileManager.default.removeItem(at: directory) }
        XCTAssertTrue(store.append(row))
        XCTAssertEqual(DecisionPointStore(directory: directory).allCases().first?.stimulus.candidateIDs,
                       row.stimulus.candidateIDs)
    }

    func testLegacyAssignmentDoesNotInventCandidateList() throws {
        let data = try ManagerBenchCase.encoder.encode(fixture())
        XCTAssertNil(try ManagerBenchCase.decoder.decode(ManagerBenchCase.self, from: data).stimulus.candidateIDs)
    }

    @MainActor
    func testDeliveryEventPreservesAssignmentAndDeliveryTime() {
        let properties = AnalyticsManager.interventionDeliveryProperties(
            deliveryId: "delivery-1", messageId: "chosen", candidateIDs: ["other", "chosen"],
            assignedProbability: 0.05, source: "notification", at: instant
        )
        XCTAssertEqual(properties["delivery_id"] as? String, "delivery-1")
        XCTAssertEqual(properties["message_id"] as? String, "chosen")
        XCTAssertEqual(properties["candidate_ids"] as? [String], ["other", "chosen"])
        XCTAssertEqual(properties["assigned_probability"] as? Double, 0.05)
        XCTAssertEqual(properties["delivered_at"] as? Int, 1_700_000_000_000)
        XCTAssertEqual(properties["assignment_metadata_available"] as? Bool, true)
    }

    @MainActor
    func testMissingOrInvalidSenderProbabilityIsNeverInvented() {
        let probabilities: [Double?] = [nil, .nan, .infinity, 0, -1, 1.01]
        for probability in probabilities {
            let properties = AnalyticsManager.interventionDeliveryProperties(
                deliveryId: "delivery-1", messageId: "chosen", candidateIDs: nil,
                assignedProbability: probability, source: "notification", at: instant
            )
            XCTAssertNil(properties["assigned_probability"])
            XCTAssertEqual(properties["assignment_metadata_available"] as? Bool, false)
        }
    }

    @MainActor
    func testAudienceKeepsTestersAndFirstDownloadApart() {
        XCTAssertEqual(AnalyticsManager.downloadDay(instant), "2023-11-14")
        let known = AnalyticsManager.audience(ranTestBuild: true, firstDownloadDay: "2023-11-14")
        XCTAssertEqual(known["ran_test_build"] as? Bool, true)
        XCTAssertEqual(known["first_download_day"] as? String, "2023-11-14")
        let unknown = AnalyticsManager.audience(ranTestBuild: false, firstDownloadDay: nil)
        XCTAssertEqual(unknown["ran_test_build"] as? Bool, false)
        XCTAssertNil(unknown["first_download_day"])
    }

    func testResponseJoinsSameRowSurvivesReloadAndDoesNotOverwriteEarlierEvents() throws {
        let (store, dir) = makeStore()
        defer { try? FileManager.default.removeItem(at: dir) }
        XCTAssertTrue(store.append(fixture()))
        XCTAssertTrue(store.recordResponse(personId: "person-1", deliveryId: "delivery-1", event: .saved, at: instant.addingTimeInterval(10)))
        XCTAssertTrue(store.recordResponse(personId: "person-1", deliveryId: "delivery-1", event: .shared, at: instant.addingTimeInterval(20)))
        let loaded = DecisionPointStore(directory: dir).allCases()
        XCTAssertEqual(loaded.count, 1)
        XCTAssertEqual(loaded[0].response.saved, true)
        XCTAssertEqual(loaded[0].response.shared, true)
        XCTAssertEqual(loaded[0].response.savedAt, instant.addingTimeInterval(10))
        XCTAssertNil(loaded[0].response.notificationDelivered)
    }

    func testWindowClosureOnlyMarksObservableAbsenceFalseAndLateEventsDoNotRewriteWindow() {
        var row = fixture()
        row.closeObservationWindow(at: instant.addingTimeInterval(1799))
        XCTAssertNil(row.response.saved)
        row.closeObservationWindow(at: instant.addingTimeInterval(1800))
        XCTAssertEqual(row.response.saved, false)
        XCTAssertEqual(row.response.responded, false)
        XCTAssertNil(row.response.savedAt)
        XCTAssertNil(row.response.notificationDelivered)
        XCTAssertNil(row.response.notificationOpened)
        row.observe(.saved, at: instant.addingTimeInterval(2000))
        XCTAssertEqual(row.response.saved, false)
        XCTAssertNil(row.response.savedAt)
    }

    func testWindowClosureInfersAppOpenOnlyForNotificationSource() {
        var notification = fixture()
        notification.source = "notification"
        notification.closeObservationWindow(at: instant.addingTimeInterval(1800))
        XCTAssertEqual(notification.response.appOpened, false)

        var home = fixture()
        home.source = "daily_home"
        home.closeObservationWindow(at: instant.addingTimeInterval(1800))
        XCTAssertNil(home.response.appOpened)

        var onboarding = fixture()
        onboarding.source = "onboarding_first_intervention"
        onboarding.closeObservationWindow(at: instant.addingTimeInterval(1800))
        XCTAssertNil(onboarding.response.appOpened)

        var onboardingPreview = fixture()
        onboardingPreview.source = "onboarding_preview"
        onboardingPreview.closeObservationWindow(at: instant.addingTimeInterval(1800))
        XCTAssertNil(onboardingPreview.response.appOpened)

        var observed = fixture()
        observed.source = "daily_home"
        observed.observe(.appOpened, at: instant.addingTimeInterval(30))
        observed.closeObservationWindow(at: instant.addingTimeInterval(1800))
        XCTAssertEqual(observed.response.appOpened, true)
        XCTAssertEqual(observed.response.appOpenedAt, instant.addingTimeInterval(30))
    }

    func testPendingObservationIsNotAnEvalCaseUntilAssignmentArrives() {
        let (store, dir) = makeStore()
        defer { try? FileManager.default.removeItem(at: dir) }
        XCTAssertTrue(store.recordResponse(personId: "person-1", deliveryId: "delivery-1", event: .notificationOpened, at: instant.addingTimeInterval(12)))
        XCTAssertTrue(store.allCases().isEmpty)
        XCTAssertEqual(store.pendingObservations().count, 1)
        XCTAssertTrue(store.append(fixture()))
        XCTAssertTrue(store.pendingObservations().isEmpty)
        XCTAssertEqual(store.allCases().first?.response.notificationOpened, true)
        XCTAssertEqual(store.allCases().first?.response.notificationOpenedAt, instant.addingTimeInterval(12))
    }

    func testPersonBoundaryPreventsJoiningAnotherPersonsDelivery() {
        let (store, dir) = makeStore()
        defer { try? FileManager.default.removeItem(at: dir) }
        XCTAssertTrue(store.append(fixture()))
        XCTAssertTrue(store.recordResponse(personId: "person-2", deliveryId: "delivery-1", event: .saved, at: instant))
        XCTAssertNil(store.allCases().first?.response.saved)
        XCTAssertEqual(store.pendingObservations().count, 1)
    }

    func testInvalidProbabilityCannotBecomeAnEvalCase() {
        let (store, dir) = makeStore()
        defer { try? FileManager.default.removeItem(at: dir) }
        var row = fixture()
        row.stimulus.assignedProbability = 0
        XCTAssertFalse(store.append(row))
        row.stimulus.assignedProbability = 1.1
        XCTAssertFalse(store.append(row))
        XCTAssertTrue(store.allCases().isEmpty)
    }
    func testLateRealEventIsPreservedSeparatelyFromClosedWindowOutcome() {
        let (store, dir) = makeStore()
        defer { try? FileManager.default.removeItem(at: dir) }
        XCTAssertTrue(store.append(fixture()))
        store.closeObservationWindows(at: instant.addingTimeInterval(1800))
        XCTAssertTrue(store.recordResponse(personId: "person-1", deliveryId: "delivery-1", event: .saved, at: instant.addingTimeInterval(2000)))
        XCTAssertEqual(store.allCases().first?.response.saved, false)
        XCTAssertEqual(store.outsideWindowObservations().first?.event, .saved)
        XCTAssertEqual(store.outsideWindowObservations().first?.observedAt, instant.addingTimeInterval(2000))
    }

    func testLegacyPositiveIsNotChangedToFalseWhenWindowCloses() throws {
        let (_, dir) = makeStore()
        defer { try? FileManager.default.removeItem(at: dir) }
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let old = DecisionPointRecord(recordKind: "decision", personId: "p", deliveryId: "d",
            decisionPointAt: "2023-11-14T22:13:20Z", available: true, treatmentAssigned: "q029",
            assignedProbability: 1, messageId: "q029", policyVersion: "rule_v1", source: "onboarding_first_intervention",
            painPointIds: [], proximalOutcome: "responded", outcomeWindowSec: 1800)
        try JSONEncoder().encode(old).write(to: dir.appendingPathComponent("decision-points.jsonl"))
        let store = DecisionPointStore(directory: dir)
        store.closeObservationWindows(at: instant.addingTimeInterval(2000))
        XCTAssertEqual(store.allCases().first?.response.responded, true)
        XCTAssertNil(store.allCases().first?.response.respondedAt)
        XCTAssertEqual(DecisionPointStore(directory: dir).allCases().count, 1)
    }

    @MainActor
    func testRemoteSituationRejectsNamesRawBirthDatesAndUnmeasuredPermissionClaims() {
        var situation = fixture().situation
        situation.notificationPermission = "authorized"
        XCTAssertTrue(DecisionPointRecorder.isEnumeratedSituation(situation))
        situation.answerSnapshot["preferred_name"] = ["Private Name"]
        XCTAssertFalse(DecisionPointRecorder.isEnumeratedSituation(situation))
        situation.answerSnapshot.removeValue(forKey: "preferred_name")
        situation.answerSnapshot["birth_context"] = ["1980-01-01"]
        XCTAssertFalse(DecisionPointRecorder.isEnumeratedSituation(situation))
        situation.answerSnapshot["birth_context"] = ["date_provided"]
        situation.notificationPermission = "skipped"
        XCTAssertFalse(DecisionPointRecorder.isEnumeratedSituation(situation))
    }

}


final class DuetPolicyTests: XCTestCase {
    @MainActor
    func testFourStylesHaveNoPersonalContext() async {
        XCTAssertEqual(Set(DuetStyle.allCases.map(\.rawValue)), ["auto","comic","encourage","listen"])
        for style in DuetStyle.allCases {
            let input = DuetInput(text: "A", style: style, lang: "ja")
            XCTAssertEqual(input.context, ["lang":"ja","duet_style":style.rawValue])
        }
    }

    @MainActor
    func testDeclineLimitRetryAndCancel() async throws {
        var gate = DuetPolicy()
        let input = DuetInput(text:"A", style:.comic, lang:"en")
        XCTAssertNil(gate.begin(input, consent:false, quotaReached:false))
        XCTAssertNil(gate.begin(input, consent:true, quotaReached:true))
        let first = try XCTUnwrap(gate.begin(input, consent:true, quotaReached:false))
        XCTAssertTrue(first.charge)
        XCTAssertNil(gate.begin(input, consent:true, quotaReached:false))
        gate.finish(first.id, reply:nil)
        let retry = try XCTUnwrap(gate.begin(input, consent:true, quotaReached:true))
        XCTAssertFalse(retry.charge)
        gate.cancel()
        gate.finish(retry.id, reply:.line(.comic,"late joke"))
        XCTAssertNil(gate.reply)
        XCTAssertFalse(gate.pending)
        XCTAssertNil(gate.begin(input, consent:true, quotaReached:true))
    }

    @MainActor
    func testOldServerAndFallbackCannotBeReadAloud() async {
        for raw in [#"{"reply":"legacy"}"#, #"{"duet":true,"reply":"   "}"#,
                    #"{"duet":true,"degraded":true,"reply":"fallback"}"#, #"{"duet":1,"reply":"wrong"}"#] {
            XCTAssertNil(DuetPolicy.decode(Data(raw.utf8)))
        }
        XCTAssertNil(DuetPolicy.decode(Data(#"{"duet":true,"reply":"hi"}"#.utf8)))
        XCTAssertEqual(DuetPolicy.decode(Data(#"{"duet":true,"simulated":true,"choice":"listen","reply":"hi"}"#.utf8)), .line(.listen, "hi"))
        XCTAssertEqual(DuetPolicy.decode(Data(#"{"duet":true,"simulated":true,"choice":"pass"}"#.utf8)), .silence)
        XCTAssertNil(DuetPolicy.decode(Data(#"{"duet":true,"simulated":true,"choice":"comic","reply":"hi","degraded":true}"#.utf8)))
    }

    @MainActor
    func testDuetPayloadRejectsLegacyRouting() async throws {
        let input = DuetInput(text: "確認済み", style: .listen, lang: "ja")
        let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: input.body()) as? [String: Any])
        XCTAssertEqual(Set(payload.keys), ["message", "duet_text", "context"])
        XCTAssertEqual(payload["message"] as? String, "")
        XCTAssertEqual(payload["duet_text"] as? String, input.text)
        XCTAssertEqual(payload["context"] as? [String: String], input.context)
    }

    @MainActor
    func testPrivateCallOnlyPlaysOneCurrentLine() async throws {
        let input = DuetInput(text: "Hi", style: .auto, lang: "en")
        let answer = DuetAnswer.line(.listen, "Hello")
        var gate = DuetPolicy()
        let manual = try XCTUnwrap(gate.begin(input, consent: true, quotaReached: false))
        XCTAssertNil(gate.finish(manual.id, reply: answer, canPlay: true))
        XCTAssertEqual(gate.reply, answer)
        for result in [nil, DuetAnswer.silence, answer] {
            let request = try XCTUnwrap(gate.begin(input, consent: true, quotaReached: false, privateCall: true))
            let line = gate.finish(request.id, reply: result, canPlay: true)
            XCTAssertEqual(line, result == answer ? "Hello" : nil)
            XCTAssertNil(gate.finish(request.id, reply: answer, canPlay: true))
        }
        let old = try XCTUnwrap(gate.begin(input, consent: true, quotaReached: false, privateCall: true))
        gate.cancel()
        let current = try XCTUnwrap(gate.begin(input, consent: true, quotaReached: false, privateCall: true))
        XCTAssertNil(gate.finish(old.id, reply: answer, canPlay: true))
        XCTAssertTrue(gate.pending)
        XCTAssertNil(gate.finish(current.id, reply: answer, canPlay: false))
    }

    @MainActor
    func testLiveHostFirstExclusiveMicAndCancellation() async throws {
        var gate = DuetPolicy()
        let human = DuetInput(text: "host first", style: .comic, lang: "en")
        XCTAssertFalse(gate.startLive(consent: false, quotaReached: false))
        XCTAssertFalse(gate.startLive(consent: true, quotaReached: true))
        XCTAssertTrue(gate.startLive(consent: true, quotaReached: false))
        XCTAssertEqual(gate.live, .listening)
        XCTAssertNil(gate.begin(.init(text: "  ", style: .comic, lang: "ja"), consent: true, quotaReached: false))
        let first = try XCTUnwrap(gate.begin(human, consent: true, quotaReached: false))
        let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: first.input.body()) as? [String: Any])
        XCTAssertEqual(payload["duet_scene"] as? String, "duo")
        XCTAssertNil(payload["duet_history"])
        XCTAssertEqual(gate.live, .waiting)
        XCTAssertNil(gate.begin(human, consent: true, quotaReached: false))
        XCTAssertEqual(gate.finish(first.id, reply: .line(.comic, "reply"), canPlay: true), "reply")
        XCTAssertEqual(gate.live, .speaking)
        XCTAssertNil(gate.begin(human, consent: true, quotaReached: false))
        gate.playbackEnded()
        XCTAssertEqual(gate.live, .listening)
        let second = try XCTUnwrap(gate.begin(human, consent: true, quotaReached: false))
        XCTAssertEqual(second.input.liveHistory, "Human: host first\nAnicca: reply")
        XCTAssertNil(gate.finish(second.id, reply: .silence, canPlay: true))
        XCTAssertEqual(gate.live, .listening)
        let third = try XCTUnwrap(gate.begin(human, consent: true, quotaReached: false))
        gate.cancel()
        XCTAssertNil(gate.finish(third.id, reply: .line(.comic, "late"), canPlay: true))
        gate.playbackEnded()
        XCTAssertEqual(gate.live, .off)
    }

    @MainActor
    func testLiveHistoryIsBoundedAndClearedAfterFailure() async throws {
        var gate = DuetPolicy()
        XCTAssertTrue(gate.startLive(consent: true, quotaReached: false))
        let long = String(repeating: "あ", count: 300)
        for i in 0..<3 {
            let input = DuetInput(text: "h\(i)" + long, style: .auto, lang: "ja")
            let request = try XCTUnwrap(gate.begin(input, consent: true, quotaReached: false))
            let reply = DuetAnswer.line(.listen, "a\(i)" + long)
            XCTAssertNotNil(gate.finish(request.id, reply: reply, canPlay: true))
            gate.playbackEnded()
        }
        let input = DuetInput(text: "いま", style: .auto, lang: "ja")
        let request = try XCTUnwrap(gate.begin(input, consent: true, quotaReached: false))
        let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: request.input.body()) as? [String: Any])
        XCTAssertEqual(payload["duet_scene"] as? String, "conversation")
        let history = try XCTUnwrap(payload["duet_history"] as? String)
        XCTAssertLessThanOrEqual(history.unicodeScalars.count, 800)
        XCTAssertFalse(history.contains("h0"))
        XCTAssertTrue(history.contains("h1") && history.contains("a2"))
        XCTAssertNil(gate.finish(request.id, reply: nil, canPlay: true))
        XCTAssertEqual(gate.live, .off)
        XCTAssertTrue(gate.startLive(consent: true, quotaReached: false))
        XCTAssertEqual(gate.begin(input, consent: true, quotaReached: false)?.input.liveHistory, "")
    }
}
