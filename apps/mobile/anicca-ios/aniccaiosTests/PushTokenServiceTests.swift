import XCTest
import UserNotifications
@testable import aniccaios

/// Records PostHog captures without a network request.
private struct NoopPostHogTransport: PostHogCapturing {
    func capture(event: String, distinctId: String, properties: [String: Any]) {}
}

@MainActor
final class PushTokenServiceTests: XCTestCase {
    override func setUp() {
        super.setUp()
        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [TestURLProtocol.self]
        NetworkSessionManager.testSession = URLSession(configuration: config)
        TestURLProtocol.interceptedURL = AppConfig.pushTokenRegisterURL
        TestURLProtocol.observedRequestURLs = []
        UserDefaults.standard.removeObject(forKey: "com.anicca.apnsRegisteredOnce")
    }

    override func tearDown() {
        NetworkSessionManager.testSession = nil
        TestURLProtocol.requestHandler = nil
        TestURLProtocol.interceptedURL = nil
        TestURLProtocol.observedRequestURLs = []
        super.tearDown()
    }

    func testRegister_sendsHexTokenWithHeaders() async {
        XCTAssertNotNil(NetworkSessionManager.testSession, "the injected URLSession must be used")
        // 32 bytes -> 64 hex chars
        let tokenBytes = Data((0..<32).map { UInt8($0) })
        let expectedHex = tokenBytes.map { String(format: "%02x", $0) }.joined()
        let expectedDeviceId = AppState.shared.resolveDeviceId()

        let exp = expectation(description: "request captured")

        TestURLProtocol.requestHandler = { request in
            XCTAssertEqual(request.httpMethod, "POST")
            XCTAssertTrue(request.url?.absoluteString.contains("/mobile/push/token") == true)
            XCTAssertEqual(request.value(forHTTPHeaderField: "device-id"), expectedDeviceId)
            XCTAssertNotNil(request.value(forHTTPHeaderField: "x-timezone"))
            XCTAssertNotNil(request.value(forHTTPHeaderField: "x-lang"))

            // Under URLProtocol, URLSession may deliver the body only via
            // httpBodyStream (observed in the CI simulator): httpBody is
            // nil there, and JSONSerialization on empty data would throw
            // before exp.fulfill() is reached.
            let body: Data = {
                if let httpBody = request.httpBody { return httpBody }
                guard let stream = request.httpBodyStream else { return Data() }
                stream.open()
                defer { stream.close() }
                var data = Data()
                var buffer = [UInt8](repeating: 0, count: 4096)
                while stream.hasBytesAvailable {
                    let count = stream.read(&buffer, maxLength: buffer.count)
                    if count > 0 { data.append(buffer, count: count) } else { break }
                }
                return data
            }()
            let obj = try JSONSerialization.jsonObject(with: body) as? [String: Any]
            XCTAssertEqual(obj?["token"] as? String, expectedHex)
            XCTAssertEqual(obj?["platform"] as? String, "ios")

            exp.fulfill()
            let resp = HTTPURLResponse(url: request.url!, statusCode: 200, httpVersion: nil, headerFields: nil)!
            return (resp, Data("{\"ok\":true,\"remoteDeliveryEnabled\":true,\"remoteProblemNudgesEnabled\":true}".utf8))
        }

        await PushTokenService.shared.register(deviceToken: tokenBytes)
        XCTAssertTrue(
            TestURLProtocol.observedRequestURLs.contains { $0.contains("/mobile/push/token") },
            "Observed requests: \(TestURLProtocol.observedRequestURLs)"
        )
        await fulfillment(of: [exp], timeout: 2.0)
        // Production never returns profileId. An accepted token is enough to leave the server's old pushes for good.
        XCTAssertTrue(PushTokenService.shared.hasRegisteredOnce)
    }

    /// The elder's bells are local. Leaving the server must not cancel them, even when it says it would send nudges itself.
    func testRegister_keepsTheEldersOwnBells() async {
        let center = UNUserNotificationCenter.current()
        let bell = "anicca-dm" + UUID().uuidString, before = "anicca-before-4102444800"
        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: 86_400, repeats: false)
        for id in [bell, before] {
            let content = UNMutableNotificationContent()
            content.body = "x"
            try? await center.add(UNNotificationRequest(identifier: id, content: content, trigger: trigger))
        }
        defer { center.removePendingNotificationRequests(withIdentifiers: [bell, before]) }
        let planned = Set(await center.pendingNotificationRequests().map(\.identifier))
        TestURLProtocol.requestHandler = { request in
            (HTTPURLResponse(url: request.url!, statusCode: 200, httpVersion: nil, headerFields: nil)!,
             Data("{\"ok\":true,\"remoteProblemNudgesEnabled\":true}".utf8))
        }
        await PushTokenService.shared.register(deviceToken: Data((0..<32).map { UInt8($0) }))
        let left = Set(await center.pendingNotificationRequests().map(\.identifier))
        XCTAssertTrue(planned.isSubset(of: left), "lost \(planned.subtracting(left))")
    }

    func testRegister_remoteDisabled_stillLeavesTheServer() async {
        let tokenBytes = Data((0..<32).map { UInt8($0) })

        let exp = expectation(description: "request captured")
        TestURLProtocol.requestHandler = { request in
            exp.fulfill()
            let resp = HTTPURLResponse(url: request.url!, statusCode: 200, httpVersion: nil, headerFields: nil)!
            return (resp, Data("{\"ok\":true,\"remoteDeliveryEnabled\":false,\"remoteProblemNudgesEnabled\":false}".utf8))
        }

        await PushTokenService.shared.register(deviceToken: tokenBytes)
        await fulfillment(of: [exp], timeout: 2.0)
        XCTAssertTrue(PushTokenService.shared.hasRegisteredOnce)
    }

    func testRegister_serverErrorIsTriedAgainNextLaunch() async {
        TestURLProtocol.requestHandler = { request in
            (HTTPURLResponse(url: request.url!, statusCode: 500, httpVersion: nil, headerFields: nil)!, Data())
        }
        await PushTokenService.shared.register(deviceToken: Data((0..<32).map { UInt8($0) }))
        XCTAssertFalse(PushTokenService.shared.hasRegisteredOnce)
    }

    func testRegister_nonHTTPResponseIsTriedAgainNextLaunch() async {
        let tokenBytes = Data((0..<32).map { UInt8($0) })

        TestURLProtocol.requestHandler = { request in
            let response = URLResponse(
                url: request.url!,
                mimeType: "text/plain",
                expectedContentLength: 0,
                textEncodingName: nil
            )
            return (response, Data())
        }

        await PushTokenService.shared.register(deviceToken: tokenBytes)

        XCTAssertFalse(PushTokenService.shared.hasRegisteredOnce)
    }

    /// T1213-0945: the server returns the profiles.id UUID the sender uses as the
    /// `notification_sent` distinct_id; registration must persist it so PostHog
    /// opens join sends. (The `$identify` merge itself is covered in
    /// NotificationEngagementTrackerTests.)
    func testRegister_persistsServerProfileIdForPostHogJoin() async {
        let profileId = "11111111-2222-3333-4444-555555555555"
        UserDefaults.standard.removeObject(forKey: PostHogIdentity.serverProfileIdKey)
        UserDefaults.standard.removeObject(forKey: PostHogIdentity.mergedFromKey)
        PostHogIdentity.transport = NoopPostHogTransport()
        defer {
            UserDefaults.standard.removeObject(forKey: PostHogIdentity.serverProfileIdKey)
            UserDefaults.standard.removeObject(forKey: PostHogIdentity.mergedFromKey)
            PostHogIdentity.transport = PostHogCaptureTransport.shared
        }

        let tokenBytes = Data((0..<32).map { UInt8($0) })
        let exp = expectation(description: "request captured")
        TestURLProtocol.requestHandler = { request in
            exp.fulfill()
            let resp = HTTPURLResponse(url: request.url!, statusCode: 200, httpVersion: nil, headerFields: nil)!
            let body = Data("{\"ok\":true,\"remoteDeliveryEnabled\":true,\"remoteProblemNudgesEnabled\":true,\"profileId\":\"\(profileId)\"}".utf8)
            return (resp, body)
        }

        await PushTokenService.shared.register(deviceToken: tokenBytes)
        await fulfillment(of: [exp], timeout: 2.0)
        XCTAssertEqual(PostHogIdentity.serverProfileId, profileId)
    }
}
