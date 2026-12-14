import XCTest
import UserNotifications
import Mixpanel
@testable import aniccaios


/// Records PostHog captures instead of hitting the network.
private final class RecordingTransport: PostHogCapturing {
    struct Sent {
        let event: String
        let distinctId: String
        let properties: [String: Any]
    }

    private(set) var sent: [Sent] = []

    func capture(event: String, distinctId: String, properties: [String: Any]) {
        sent.append(Sent(event: event, distinctId: distinctId, properties: properties))
    }
}

/// T1207-0945: `notification_received` / `notification_opened` payload contract
/// for PostHog project 327882 (join with the backend's `notification_sent`).
@MainActor
final class NotificationEngagementTrackerTests: XCTestCase {

    /// The exact key set `notification_sent` carries server-side
    /// (`apps/api/src/services/analytics/posthogCapture.js`).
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

    func testProperties_bothEventsCarryEveryNotificationSentKey() {
        for event in NotificationEngagementTracker.Engagement.allCases {
            let props = NotificationEngagementTracker.properties(
                event: event,
                userInfo: fullPayload,
                category: "AFFIRMATION",
                requestIdentifier: "req-1",
                actionIdentifier: UNNotificationDefaultActionIdentifier,
                appState: "foreground",
                lang: "en"
            )
            let missing = notificationSentKeys.subtracting(Set(props.keys))
            XCTAssertTrue(missing.isEmpty, "\(event.rawValue) missing sent keys: \(missing.sorted())")
        }
    }

    /// The three properties T1207-0945 names explicitly.
    func testProperties_carryNotificationIdCategoryAndSlot() {
        let props = NotificationEngagementTracker.properties(
            event: .opened,
            userInfo: fullPayload,
            category: "AFFIRMATION",
            lang: "en"
        )
        XCTAssertEqual(props["notification_id"] as? String, "3ba34f1b-8174-4ba3-abe8-6091f052c3a6")
        XCTAssertEqual(props["category"] as? String, "AFFIRMATION")
        XCTAssertEqual(props["slot"] as? String, "09:00")
    }

    func testProperties_categoryIsTakenFromThePayloadCategoryIdentifier() {
        let props = NotificationEngagementTracker.properties(
            event: .received,
            userInfo: ["scheduledTime": "21:00"],
            category: "PRE_REMINDER"
        )
        XCTAssertEqual(props["category"] as? String, "PRE_REMINDER")
        XCTAssertNil(props["notification_id"] as? String, "no identifier anywhere -> null")
        XCTAssertTrue(props["notification_id"] is NSNull)
    }

    func testProperties_joinKeysMatchSentValues() {
        let props = NotificationEngagementTracker.properties(
            event: .opened,
            userInfo: fullPayload,
            category: "AFFIRMATION",
            requestIdentifier: "req-1",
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

    func testProperties_eventScopeAndNameDistinguishReceivedFromOpened() {
        let received = NotificationEngagementTracker.properties(
            event: .received, userInfo: fullPayload, category: "AFFIRMATION", appState: "foreground"
        )
        let opened = NotificationEngagementTracker.properties(
            event: .opened,
            userInfo: fullPayload,
            category: "AFFIRMATION",
            actionIdentifier: UNNotificationDefaultActionIdentifier
        )
        XCTAssertEqual(received["event_scope"] as? String, "CLIENT_NOTIFICATION_RECEIVED")
        XCTAssertEqual(opened["event_scope"] as? String, "CLIENT_NOTIFICATION_OPENED")
        XCTAssertEqual(received["decision_source"] as? String, "client")
        XCTAssertEqual(opened["decision_source"] as? String, "client")
        XCTAssertEqual(NotificationEngagementTracker.Engagement.received.rawValue, "notification_received")
        XCTAssertEqual(NotificationEngagementTracker.Engagement.opened.rawValue, "notification_opened")
        XCTAssertEqual(received["app_state"] as? String, "foreground")
        XCTAssertEqual(opened["action_identifier"] as? String, UNNotificationDefaultActionIdentifier)
    }

    // MARK: - Unobservable values are null, never invented

    func testProperties_unobservableKeysAreNull() {
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: fullPayload, category: "AFFIRMATION", lang: "en"
        )
        XCTAssertTrue(props["send_row_id"] is NSNull, "send_row_id is a server DB row")
        XCTAssertTrue(props["assigned_probability"] is NSNull, "manager probability never reaches the device")
        XCTAssertTrue(props["variant"] is NSNull, "no variant in the APNs payload")
    }

    func testProperties_blankValuesBecomeNull() {
        var payload = fullPayload
        payload["quoteId"] = "   "
        payload["scheduledTime"] = ""
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: payload, category: "", lang: "en"
        )
        XCTAssertTrue(props["quote_id"] is NSNull)
        XCTAssertTrue(props["slot"] is NSNull)
        XCTAssertTrue(props["local_hour"] is NSNull)
        XCTAssertTrue(props["category"] is NSNull)
    }

    // MARK: - Identification fallbacks

    func testProperties_fallsBackToMessageIdAndRequestIdentifier() {
        let payload: [AnyHashable: Any] = ["messageId": "msg-42"]
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: payload, category: "AFFIRMATION", requestIdentifier: "req-42"
        )
        XCTAssertEqual(props["delivery_id"] as? String, "msg-42")
        XCTAssertEqual(props["nudge_id"] as? String, "msg-42")
        XCTAssertEqual(props["notification_id"] as? String, "msg-42")
        XCTAssertTrue(props["lang"] is NSNull)
    }

    func testProperties_prefersDeliveryIdOverMessageId() {
        let payload: [AnyHashable: Any] = ["deliveryId": "d-1", "messageId": "m-1"]
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: payload, category: "AFFIRMATION", lang: "ja"
        )
        XCTAssertEqual(props["delivery_id"] as? String, "d-1")
        XCTAssertEqual(props["lang"] as? String, "ja")
    }

    func testProperties_readsSnakeCaseDeliveryIdFirst() {
        let payload: [AnyHashable: Any] = [
            "delivery_id": "snake-9",
            "deliveryId": "camel-1",
            "quoteId": "quote-ja-001",
        ]
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: payload, category: "AFFIRMATION", lang: "ja"
        )
        XCTAssertEqual(props["delivery_id"] as? String, "snake-9")
        XCTAssertEqual(props["nudge_id"] as? String, "snake-9")
        XCTAssertEqual(props["notification_id"] as? String, "snake-9")
    }

    func testProperties_withoutAnyIdentifierUsesRequestIdentifier() {
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: [:], category: "AFFIRMATION", requestIdentifier: "local-nudge-0", lang: "en"
        )
        XCTAssertEqual(props["notification_id"] as? String, "local-nudge-0")
        XCTAssertTrue(props["delivery_id"] is NSNull)
        XCTAssertTrue(props["slot"] is NSNull)
    }

    func testProperties_slotFallsBackToSnakeCaseSlotKey() {
        let props = NotificationEngagementTracker.properties(
            event: .opened, userInfo: ["slot": "18:30"], category: "AFFIRMATION"
        )
        XCTAssertEqual(props["slot"] as? String, "18:30")
        XCTAssertEqual(props["local_hour"] as? Int, 18)
    }

    // MARK: - Slot parsing

    func testLocalHour_parsesZeroPaddedSlotOnly() {
        XCTAssertEqual(NotificationEngagementTracker.localHour(from: "00:00"), 0)
        XCTAssertEqual(NotificationEngagementTracker.localHour(from: "09:00"), 9)
        XCTAssertEqual(NotificationEngagementTracker.localHour(from: "21:30"), 21)
        XCTAssertNil(NotificationEngagementTracker.localHour(from: "9:00"))
        XCTAssertNil(NotificationEngagementTracker.localHour(from: "24:00"))
        XCTAssertNil(NotificationEngagementTracker.localHour(from: ""))
        XCTAssertNil(NotificationEngagementTracker.localHour(from: nil))
    }

    // MARK: - Which interactions count as opened

    func testShouldCaptureOpened_tapAndCustomActionCount_dismissDoesNot() {
        XCTAssertTrue(NotificationEngagementTracker.shouldCaptureOpened(
            actionIdentifier: UNNotificationDefaultActionIdentifier
        ))
        XCTAssertTrue(NotificationEngagementTracker.shouldCaptureOpened(actionIdentifier: "AFFIRMATION_ACTION"))
        XCTAssertFalse(NotificationEngagementTracker.shouldCaptureOpened(
            actionIdentifier: UNNotificationDismissActionIdentifier
        ))
        XCTAssertFalse(NotificationEngagementTracker.shouldCaptureOpened(
            actionIdentifier: "DISMISS_ALL",
            dismissAllActionIdentifier: "DISMISS_ALL"
        ))
    }

    // MARK: - Routing: one PostHog event + one Mixpanel event per interaction

    func testRecord_openedSendsPostHogAndMixpanelOnce() {
        let transport = RecordingTransport()
        var mixpanelEvents: [String] = []
        var mixpanelProps: [[String: MixpanelType]] = []

        let sent = NotificationEngagementTracker.record(
            event: .opened,
            userInfo: fullPayload,
            category: "AFFIRMATION",
            requestIdentifier: "req-1",
            actionIdentifier: UNNotificationDefaultActionIdentifier,
            lang: "en",
            appVersion: "1.11.4",
            appBuild: "874",
            distinctId: "person-1",
            transport: transport
        ) { event, props in
            mixpanelEvents.append(event.rawValue)
            mixpanelProps.append(props)
        }

        XCTAssertTrue(sent)
        XCTAssertEqual(transport.sent.count, 1)
        XCTAssertEqual(transport.sent.first?.event, "notification_opened")
        XCTAssertEqual(transport.sent.first?.distinctId, "person-1")
        XCTAssertEqual(transport.sent.first?.properties["category"] as? String, "AFFIRMATION")
        XCTAssertEqual(transport.sent.first?.properties["slot"] as? String, "09:00")
        XCTAssertEqual(transport.sent.first?.properties["$app_version"] as? String, "1.11.4")
        XCTAssertEqual(transport.sent.first?.properties["$app_build"] as? String, "874")

        XCTAssertEqual(mixpanelEvents, ["notification_opened"])
        XCTAssertEqual(mixpanelProps.first?["notification_id"] as? String, "3ba34f1b-8174-4ba3-abe8-6091f052c3a6")
        XCTAssertNil(mixpanelProps.first?["send_row_id"], "Mixpanel cannot store null -> dropped, not fabricated")
    }

    func testRecord_receivedSendsItsOwnEventName() {
        let transport = RecordingTransport()
        let sent = NotificationEngagementTracker.record(
            event: .received,
            userInfo: fullPayload,
            category: "AFFIRMATION",
            appState: "foreground",
            distinctId: "person-1",
            transport: transport
        ) { _, _ in }

        XCTAssertTrue(sent)
        XCTAssertEqual(transport.sent.map(\.event), ["notification_received"])
        XCTAssertEqual(transport.sent.first?.properties["event_scope"] as? String, "CLIENT_NOTIFICATION_RECEIVED")
        XCTAssertEqual(transport.sent.first?.properties["app_state"] as? String, "foreground")
    }

    func testRecord_noDistinctIdSendsNothing() {
        let transport = RecordingTransport()
        var mixpanelCalled = false
        let sent = NotificationEngagementTracker.record(
            event: .opened,
            userInfo: fullPayload,
            category: "AFFIRMATION",
            distinctId: "   ",
            transport: transport
        ) { _, _ in
            mixpanelCalled = true
        }

        XCTAssertFalse(sent)
        XCTAssertTrue(transport.sent.isEmpty)
        XCTAssertFalse(mixpanelCalled)
    }

    // MARK: - PostHog transport request contract

    func testMakeRequest_buildsLegacyCapturePost() throws {
        let props = NotificationEngagementTracker.properties(
            event: .received, userInfo: fullPayload, category: "AFFIRMATION"
        )
        let request = try XCTUnwrap(PostHogCaptureTransport.makeRequest(
            apiKey: "phc_test",
            event: "notification_received",
            distinctId: "person-1",
            properties: props
        ))

        XCTAssertEqual(request.httpMethod, "POST")
        XCTAssertEqual(request.url?.absoluteString, "https://us.i.posthog.com/i/v0/e/")
        XCTAssertEqual(request.value(forHTTPHeaderField: "Content-Type"), "application/json")

        let body = try XCTUnwrap(request.httpBody)
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: body) as? [String: Any])
        XCTAssertEqual(json["api_key"] as? String, "phc_test")
        XCTAssertEqual(json["event"] as? String, "notification_received")
        XCTAssertEqual(json["distinct_id"] as? String, "person-1")
        XCTAssertNotNil(json["timestamp"] as? String)
        let sentProperties = try XCTUnwrap(json["properties"] as? [String: Any])
        XCTAssertEqual(sentProperties["notification_id"] as? String, "3ba34f1b-8174-4ba3-abe8-6091f052c3a6")
        XCTAssertEqual(sentProperties["category"] as? String, "AFFIRMATION")
        XCTAssertEqual(sentProperties["slot"] as? String, "09:00")
    }

    func testMakeRequest_failsClosedWithoutAPIKey() {
        XCTAssertNil(PostHogCaptureTransport.makeRequest(
            apiKey: nil, event: "notification_opened", distinctId: "person-1", properties: [:]
        ))
        XCTAssertNil(PostHogCaptureTransport.makeRequest(
            apiKey: "  ", event: "notification_opened", distinctId: "person-1", properties: [:]
        ))
        XCTAssertNil(PostHogCaptureTransport.makeRequest(
            apiKey: "phc_test", event: "notification_opened", distinctId: "", properties: [:]
        ))
    }

    // MARK: - Build configuration

    /// A build without a usable project key would silently produce no PostHog
    /// events at all (the exact failure T1207-0945 measures). The app must fall
    /// back to the published public project key when the Info.plist entry is
    /// blank or left as an unexpanded `$(...)` reference.
    func testPostHogCaptureKey_isUsableInThisBuild() {
        let key = AppConfig.postHogAPICaptureKey
        XCTAssertEqual(key?.hasPrefix("phc_"), true)
    }

    func testMixpanelProperties_dropsNullsAndKeepsScalars() {
        let props: [String: Any] = [
            "notification_id": "id-1",
            "local_hour": 9,
            "send_row_id": NSNull(),
            "assigned_probability": NSNull(),
        ]
        let mixpanel = NotificationEngagementTracker.mixpanelProperties(props)
        XCTAssertEqual(mixpanel["notification_id"] as? String, "id-1")
        XCTAssertEqual(mixpanel["local_hour"] as? Int, 9)
        XCTAssertNil(mixpanel["send_row_id"])
        XCTAssertNil(mixpanel["assigned_probability"])
    }

    // MARK: - PostHog identity join (T1213-0945-NOTIF-IDENTITY-JOIN)

    private func withRecordingTransport(_ body: (RecordingTransport) -> Void) {
        let transport = RecordingTransport()
        PostHogIdentity.transport = transport
        defer { PostHogIdentity.transport = PostHogCaptureTransport.shared }
        body(transport)
    }

    /// `emitIdentify` builds the PostHog `$identify` merge the docs describe:
    /// the event's distinct_id is the new (server) id and `$anon_distinct_id`
    /// is the id being merged into it.
    func testEmitIdentify_sendsAnonDistinctIdForMerge() {
        withRecordingTransport { transport in
            PostHogIdentity.emitIdentify(
                distinctId: "server-uuid-1",
                previousDistinctId: "$RCAnonymousID:anon"
            )
            XCTAssertEqual(transport.sent.count, 1)
            XCTAssertEqual(transport.sent.first?.event, "$identify")
            XCTAssertEqual(transport.sent.first?.distinctId, "server-uuid-1")
            XCTAssertEqual(transport.sent.first?.properties["$anon_distinct_id"] as? String, "$RCAnonymousID:anon")
            XCTAssertEqual(transport.sent.first?.properties["$lib"] as? String, "anicca-ios-capture")
        }
    }

    func testEmitIdentify_omitsAnonWhenSameIdentity() {
        withRecordingTransport { transport in
            PostHogIdentity.emitIdentify(distinctId: "server-uuid-1", previousDistinctId: "server-uuid-1")
            XCTAssertEqual(transport.sent.count, 1)
            XCTAssertNil(transport.sent.first?.properties["$anon_distinct_id"])
        }
    }

    /// Storing the server profile UUID switches the notification distinct_id to it
    /// (so opens join `notification_sent`), and merges the previous id exactly once.
    func testRecordServerProfileId_switchesDistinctIdAndMergesOnce() {
        UserDefaults.standard.removeObject(forKey: PostHogIdentity.serverProfileIdKey)
        UserDefaults.standard.removeObject(forKey: PostHogIdentity.mergedFromKey)
        defer {
            UserDefaults.standard.removeObject(forKey: PostHogIdentity.serverProfileIdKey)
            UserDefaults.standard.removeObject(forKey: PostHogIdentity.mergedFromKey)
        }
        withRecordingTransport { transport in
            PostHogIdentity.recordServerProfileId("server-uuid-2", previousDistinctId: "$RCAnonymousID:anon")

            XCTAssertEqual(PostHogIdentity.serverProfileId, "server-uuid-2")
            XCTAssertEqual(PostHogIdentity.distinctId, "server-uuid-2", "notification events now use the server id")
            XCTAssertEqual(transport.sent.count, 1, "exactly one $identify merge")
            XCTAssertEqual(transport.sent.first?.event, "$identify")
            XCTAssertEqual(transport.sent.first?.distinctId, "server-uuid-2")
            XCTAssertEqual(transport.sent.first?.properties["$anon_distinct_id"] as? String, "$RCAnonymousID:anon")

            // Re-registering the same id is idempotent: no second merge event.
            PostHogIdentity.recordServerProfileId("server-uuid-2", previousDistinctId: "$RCAnonymousID:anon")
            XCTAssertEqual(transport.sent.count, 1)
        }
    }

    func testRecordServerProfileId_ignoresEmptyValue() {
        UserDefaults.standard.removeObject(forKey: PostHogIdentity.serverProfileIdKey)
        defer { UserDefaults.standard.removeObject(forKey: PostHogIdentity.serverProfileIdKey) }
        PostHogIdentity.recordServerProfileId("   ")
        XCTAssertNil(PostHogIdentity.serverProfileId)
    }
}
