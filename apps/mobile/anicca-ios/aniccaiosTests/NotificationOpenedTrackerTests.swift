import XCTest
import UserNotifications
@testable import aniccaios

final class NotificationOpenedTrackerTests: XCTestCase {

    /// The exact key set `notification_sent` carries server-side.
    private let notificationSentKeys: Set<String> = [
        "nudge_id",
        "delivery_id",
        "send_row_id",
        "variant",
        "quote_id",
        "local_hour",
        "slot",
        "lang",
        "decision_source",
        "assigned_probability",
        "event_scope",
    ]

    private let fullPayload: [AnyHashable: Any] = [
        "deliveryId": "3ba34f1b-8174-4ba3-abe8-6091f052c3a6",
        "messageId": "3ba34f1b-8174-4ba3-abe8-6091f052c3a6",
        "quoteId": "quote-en-007",
        "scheduledTime": "09:00",
        "deliveryDayLocal": "2026-12-04",
    ]

    // MARK: - Contract with notification_sent

    func testProperties_carryEveryNotificationSentKey() {
        let props = NotificationOpenedTracker.properties(
            userInfo: fullPayload,
            requestIdentifier: "req-1",
            actionIdentifier: UNNotificationDefaultActionIdentifier,
            lang: "en"
        )
        let missing = notificationSentKeys.subtracting(Set(props.keys))
        XCTAssertTrue(missing.isEmpty, "missing notification_sent keys: \(missing.sorted())")
    }

    func testProperties_joinKeysMatchSentValues() {
        let props = NotificationOpenedTracker.properties(
            userInfo: fullPayload,
            requestIdentifier: "req-1",
            actionIdentifier: UNNotificationDefaultActionIdentifier,
            lang: "en"
        )
        let deliveryId = "3ba34f1b-8174-4ba3-abe8-6091f052c3a6"
        XCTAssertEqual(props["delivery_id"] as? String, deliveryId)
        XCTAssertEqual(props["nudge_id"] as? String, deliveryId, "nudge_id == delivery_id on the sent side")
        XCTAssertEqual(props["notification_id"] as? String, deliveryId)
        XCTAssertEqual(props["slot"] as? String, "09:00")
        XCTAssertEqual(props["local_hour"] as? Int, 9)
        XCTAssertEqual(props["quote_id"] as? String, "quote-en-007")
        XCTAssertEqual(props["lang"] as? String, "en")
        XCTAssertEqual(props["delivery_day_local"] as? String, "2026-12-04")
    }

    func testProperties_scopeAndSourceMarkThisAsClientOpen() {
        let props = NotificationOpenedTracker.properties(userInfo: fullPayload, lang: "en")
        XCTAssertEqual(props["event_scope"] as? String, "CLIENT_NOTIFICATION_OPENED")
        XCTAssertEqual(props["decision_source"] as? String, "client")
    }

    // MARK: - Unobservable values are null, never invented

    func testProperties_unobservableKeysAreNull() {
        let props = NotificationOpenedTracker.properties(userInfo: fullPayload, lang: "en")
        XCTAssertTrue(props["send_row_id"] is NSNull, "send_row_id is a server DB row")
        XCTAssertTrue(props["assigned_probability"] is NSNull, "manager probability never reaches the device")
        XCTAssertTrue(props["variant"] is NSNull, "no variant in the APNs payload")
    }

    func testProperties_absentQuoteIdIsNull() {
        var payload = fullPayload
        payload["quoteId"] = NSNull()
        let props = NotificationOpenedTracker.properties(userInfo: payload, lang: "en")
        XCTAssertTrue(props["quote_id"] is NSNull)
    }

    func testProperties_blankValuesBecomeNull() {
        var payload = fullPayload
        payload["quoteId"] = "   "
        payload["scheduledTime"] = ""
        let props = NotificationOpenedTracker.properties(userInfo: payload, lang: "en")
        XCTAssertTrue(props["quote_id"] is NSNull)
        XCTAssertTrue(props["slot"] is NSNull)
        XCTAssertTrue(props["local_hour"] is NSNull)
    }

    // MARK: - Identification fallbacks

    func testProperties_fallsBackToMessageIdAndRequestIdentifier() {
        let payload: [AnyHashable: Any] = ["messageId": "msg-42"]
        let props = NotificationOpenedTracker.properties(
            userInfo: payload,
            requestIdentifier: "req-42",
            lang: nil
        )
        XCTAssertEqual(props["delivery_id"] as? String, "msg-42")
        XCTAssertEqual(props["nudge_id"] as? String, "msg-42")
        XCTAssertEqual(props["notification_id"] as? String, "msg-42")
        XCTAssertTrue(props["lang"] is NSNull)
    }

    func testProperties_prefersDeliveryIdOverMessageId() {
        let payload: [AnyHashable: Any] = ["deliveryId": "d-1", "messageId": "m-1"]
        let props = NotificationOpenedTracker.properties(userInfo: payload, lang: "ja")
        XCTAssertEqual(props["delivery_id"] as? String, "d-1")
        XCTAssertEqual(props["lang"] as? String, "ja")
    }

    func testProperties_readsSnakeCaseDeliveryIdThisAppSends() {
        // The live APNs payload from this app uses snake_case `delivery_id`.
        let payload: [AnyHashable: Any] = ["delivery_id": "snake-9", "quoteId": "quote-ja-001"]
        let props = NotificationOpenedTracker.properties(userInfo: payload, lang: "ja")
        XCTAssertEqual(props["delivery_id"] as? String, "snake-9")
        XCTAssertEqual(props["nudge_id"] as? String, "snake-9")
        XCTAssertEqual(props["notification_id"] as? String, "snake-9")
    }

    func testProperties_withoutAnyIdentifierUsesRequestIdentifier() {
        let props = NotificationOpenedTracker.properties(
            userInfo: [:],
            requestIdentifier: "local-nudge-0",
            lang: "en"
        )
        XCTAssertEqual(props["notification_id"] as? String, "local-nudge-0")
        XCTAssertTrue(props["delivery_id"] is NSNull)
        XCTAssertTrue(props["slot"] is NSNull)
    }

    // MARK: - Slot parsing

    func testLocalHour_parsesZeroPaddedSlotOnly() {
        XCTAssertEqual(NotificationOpenedTracker.localHour(from: "00:00"), 0)
        XCTAssertEqual(NotificationOpenedTracker.localHour(from: "09:00"), 9)
        XCTAssertEqual(NotificationOpenedTracker.localHour(from: "21:30"), 21)
        XCTAssertNil(NotificationOpenedTracker.localHour(from: "9:00"))
        XCTAssertNil(NotificationOpenedTracker.localHour(from: "24:00"))
        XCTAssertNil(NotificationOpenedTracker.localHour(from: ""))
        XCTAssertNil(NotificationOpenedTracker.localHour(from: nil))
    }

    // MARK: - Which interactions count as opened

    func testShouldCapture_tapAndCustomActionCount() {
        XCTAssertTrue(NotificationOpenedTracker.shouldCapture(actionIdentifier: UNNotificationDefaultActionIdentifier))
        XCTAssertTrue(NotificationOpenedTracker.shouldCapture(actionIdentifier: "AFFIRMATION_ACTION"))
        XCTAssertFalse(NotificationOpenedTracker.shouldCapture(actionIdentifier: UNNotificationDismissActionIdentifier))
    }
}
