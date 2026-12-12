import XCTest
@testable import aniccaios

/// Dummy-data read-back verification for SelfLogStore. Fixtures mirror
/// models/shared/intervention_specs.py fixture_events("self_monitoring"):
/// treated+observed, control+observed, treated+unobserved.
final class SelfLogStoreTests: XCTestCase {
    private var store: SelfLogStore!
    private var fileURL: URL!

    override func setUp() {
        super.setUp()
        fileURL = FileManager.default.temporaryDirectory
            .appendingPathComponent("selflog-test-\(UUID().uuidString).jsonl")
        store = SelfLogStore(fileURL: fileURL)
    }

    override func tearDown() {
        try? FileManager.default.removeItem(at: fileURL)
        super.tearDown()
    }

    private func makeFixtures() {
        store.recordDelivery(deliveryId: "fx-dlv-1", subjectId: "fixture-twin-1",
                             arm: "treatment", interventionId: "nudge_self_log_morning",
                             assignedProbability: 0.5, decidedAt: "2026-12-12T09:00:00Z")
        store.recordDelivery(deliveryId: "fx-dlv-2", subjectId: "fixture-twin-2",
                             arm: "control", interventionId: nil,
                             assignedProbability: 0.5, decidedAt: "2026-12-12T09:00:00Z")
        store.recordDelivery(deliveryId: "fx-dlv-3", subjectId: "fixture-twin-3",
                             arm: "treatment", interventionId: "nudge_self_log_morning",
                             assignedProbability: 0.5, decidedAt: "2026-12-12T09:00:00Z")
        store.recordOutcome(deliveryId: "fx-dlv-1", observed: true, proximalOutcome: 1,
                            observedAt: "2026-12-12T21:00:00Z")
        store.recordOutcome(deliveryId: "fx-dlv-2", observed: true, proximalOutcome: 0,
                            observedAt: "2026-12-12T21:00:00Z")
        store.recordOutcome(deliveryId: "fx-dlv-3", observed: false, proximalOutcome: nil,
                            observedAt: nil)
    }

    func testRoundTripReadBack() {
        makeFixtures()
        let events = store.readBack()
        XCTAssertEqual(events.count, 3)
        XCTAssertEqual(events.map { $0.schemaVersion }, Array(repeating: "event-outcome-v1", count: 3))
        XCTAssertEqual(events[0].outcome?.outcomeName, "self_log")
        XCTAssertEqual(events[0].outcome?.proximalOutcome, 1)
        XCTAssertEqual(events[0].outcome?.outcomeWindowSec, 86400)
    }

    func testFixtureFilePersistsAcrossStoreInstancesAndCanBeRemoved() throws {
        makeFixtures()
        let data = try Data(contentsOf: fileURL)
        XCTAssertEqual(data.split(separator: 0x0A).count, 3)
        let reopened = SelfLogStore(fileURL: fileURL)
        XCTAssertEqual(reopened.readBack(), store.readBack())
        try FileManager.default.removeItem(at: fileURL)
        XCTAssertFalse(FileManager.default.fileExists(atPath: fileURL.path))
        XCTAssertTrue(reopened.readBack().isEmpty)
    }

    func testControlDeliveryKeepsNullIntervention() {
        makeFixtures()
        let control = store.readBack()[1]
        XCTAssertEqual(control.decision.arm, "control")
        XCTAssertNil(control.decision.interventionId)
    }

    func testUnobservedStaysUnobserved() {
        makeFixtures()
        let unobserved = store.readBack()[2]
        XCTAssertEqual(unobserved.outcome?.outcomeObserved, false)
        XCTAssertNil(unobserved.outcome?.proximalOutcome)
        XCTAssertNil(unobserved.outcome?.observedAt)
    }

    func testOutcomeJoinsOneToOneByDeliveryId() {
        makeFixtures()
        let events = store.readBack()
        XCTAssertTrue(events.allSatisfy { $0.outcome != nil })
        XCTAssertEqual(Set(events.map { $0.decision.deliveryId }).count, 3)
    }
}
