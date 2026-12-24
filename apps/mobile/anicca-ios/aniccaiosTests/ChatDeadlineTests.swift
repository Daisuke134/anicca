import Testing
import Foundation
import CoreFoundation
@testable import aniccaios

/// 「Anicca is thinking ...」が出たまま返答が来ない不具合の再発防止:
/// 返答待ちには必ず総時間の上限(20秒)があり、超えたら失敗(timeout)になって画面は即「もう一度送る」を出す。
/// 再送可能な503だけ一度再試行し、クイック返信チップの連打は1リクエストに抑える。
@MainActor
@Suite(.serialized)
struct ChatDeadlineTests {
    @Test func malformedSuccessFlagsCannotCountAsGeneratedReplies() async {
        for body in [
            #"{"simulated":0,"choice":"pass","backend":"request","reply":""}"#,
            #"{"simulated":false,"choice":"pass","backend":"request","reply":" "}"#,
            #"{"simulated":false,"choice":"pass","backend":"request","reply":"","manager_receipt":null}"#,
            #"{"simulated":false,"choice":"pass","backend":"other","reply":""}"#,
            #"{"simulated":false,"choice":"listen","backend":"request","reply":"hi"}"#,
            #"{"simulated":false,"choice":"pass","reply":""}"#,
            #"{"simulated":true,"choice":"pass","reply":"conflicting text"}"#,
            #"{"simulated":true,"choice":"pass","reply":null}"#,
            #"{"simulated":true,"choice":"pass"}"#,
            #"{"simulated":1,"choice":"listen","reply":"hi"}"#,
            #"{"simulated":true,"degraded":"true","choice":"listen","reply":"hi"}"#,
            #"{"simulated":true,"degraded":null,"choice":"listen","reply":"hi"}"#,
            #"{"simulated":true,"degraded":0,"choice":"listen","reply":"hi"}"#
        ] {
            StubChatURLProtocol.reset()
            StubChatURLProtocol.handler = { req in
                if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
                return (200, Data(body.utf8))
            }
            let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                    chatSession: StubChatURLProtocol.session())
            let outcome = await client.reply(to: "test", context: ["intervention_channel": "chat"])
            guard case .failure("decode", _) = outcome else {
                Issue.record("invalid simulation flags accepted")
                continue
            }
        }
    }

    @Test func malformedRetryFlagCannotReplayAPost() async {
        for body in [
            "", "{}", #"{"error":"unknown delivery"}"#, #"{"retryable":1}"#,
            #"{"retryable":"false"}"#, #"{"retryable":null}"#, "bad gateway"
        ] {
            StubChatURLProtocol.reset()
            StubChatURLProtocol.handler = { req in
                if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
                return (503, Data(body.utf8))
            }
            let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                    chatSession: StubChatURLProtocol.session())
            let outcome = await client.reply(to: "test", context: ["intervention_channel": "chat"])
            guard case .failure("http_503", _) = outcome else { Issue.record("expected 503"); return }
            #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
        }
    }

    @Test func simulatedPassIsNeitherAnErrorNorAGeneratedMessage() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { req in
            if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
            return (200, Data(#"{"simulated":true,"choice":"pass","reply":""}"#.utf8))
        }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                chatSession: StubChatURLProtocol.session())
        let outcome = await client.reply(to: "no reply", context: ["intervention_channel":"chat"])
        guard case .silence = outcome else { Issue.record("expected deliberate pass"); return }
    }
    @Test func explicitStop() {
        var box = ChatOutbox()
        let failed = ChatTurn(text: "retry", context: [:], replyTo: nil)
        let first = ChatTurn(text: "first", context: [:], replyTo: nil)
        let second = ChatTurn(text: "second", context: [:], replyTo: nil)
        let next = ChatTurn(text: "next", context: [:], replyTo: nil)
        _ = box.begin(failed)
        box.finish(failed, failed: true)
        let idle = box.consumeStop("stop")
        #expect(!idle)
        _ = box.begin(first)
        _ = box.begin(second)
        for text in ["「返信不要」", "やめて？", "stop?", "stop smoking", "no reply yet", "“stop”"] {
            let consumed = box.consumeStop(text)
            #expect(!consumed)
        }
        #expect(box.pending == 2)
        let consumed = box.consumeStop("返信不要。")
        #expect(consumed)
        #expect(box.pending == 0)
        _ = box.begin(next)
        let late = box.canContinue(first, active: true)
        let queued = box.canContinue(second, active: true)
        let staleFailure = box.finish(first, failed: true)
        #expect(!late && !queued && !staleFailure)
        #expect(box.pending == 1)
        #expect(box.failed == [failed.id: failed])
        box.stopWaiting()
        for text in ["停止", "返事不要", "do not reply", "やめて", "ストップ", " STOP! ", "no reply", "no respondas", "ne réponds pas", "antworte nicht", "não responda"] {
            let joke = ComedyFormat.ogiri.turn(lang: "ja")
            _ = box.begin(joke)
            let stopped = box.consumeStop(text)
            let stale = box.canContinue(joke, active: true)
            #expect(stopped && !stale)
            #expect(box.pending == 0)
        }
    }

    @Test func newSupportSupersedesComedyEvenOnRetry() {
        var box = ChatOutbox()
        let comedy = ComedyFormat.ogiri.turn(lang: "ja")
        let support = ChatTurn(text: "talk", context: [:], replyTo: nil)
        _ = box.begin(comedy)
        _ = box.finish(comedy, failed: true)
        _ = box.begin(comedy)
        _ = box.begin(support)
        #expect(box.pending == 1)
        let delivered = box.finish(support, failed: false)
        let stale = box.finish(comedy, failed: false)
        #expect(delivered)
        #expect(!stale)
        #expect(box.pending == 0)
        #expect(box.failed.isEmpty)
    }

    @Test func cancelledSendReleasesOnlyItsOwnWaitAndAllowsManualRetry() async {
        let first = ChatTurn(text: "first", context: ["lang": "ja"], replyTo: "d1")
        let second = ChatTurn(text: "second", context: [:], replyTo: nil)
        // Child cancellation keeps the test runner's own task usable for a retry.
        var box = await Task { @MainActor in
            var pending = ChatOutbox()
            _ = pending.begin(first)
            _ = pending.begin(second)
            #expect(pending.canContinue(first, active: true) == true)
            withUnsafeCurrentTask { $0?.cancel() }
            #expect(pending.canContinue(first, active: true) == false)
            return pending
        }.value
        #expect(box.pending == 1)
        #expect(box.failed[first.id] == first)
        box.finish(second, failed: false)
        #expect(V13ChatSendGate.quickReplyAllowed(pending: box.pending))
        #expect(box.begin(first) == true)
        #expect(box.canContinue(first, active: true) == true)
        box.finish(first, failed: false)
        #expect(box.pending == 0)
        #expect(box.failed.isEmpty)
    }

    @Test func interruptedAccountAndSupersededJokeCannotSendOrExposeRetry() {
        let turn = ChatTurn(text: "fixture", context: [:], replyTo: nil)
        let joke = ComedyFormat.ogiri.turn(lang: "ja")
        var box = ChatOutbox()
        _ = box.begin(joke)
        _ = box.begin(turn)
        #expect(box.canContinue(joke, active: true) == false)
        #expect(box.pending == 1)
        #expect(box.canContinue(turn, active: false) == false)
        #expect(box.pending == 0)
        #expect(box.failed.isEmpty)
    }

    @Test func anotherSuccessCannotEraseFailedTurn() {
        let first = ChatTurn(text: "first", context: ["lang":"ja"], replyTo: "d1")
        let second = ChatTurn(text: "second", context: [:], replyTo: nil)
        var box = ChatOutbox()
        #expect(box.begin(first) == true)
        #expect(box.begin(second) == true)
        #expect(box.pending == 2)
        box.finish(first, failed: true)
        box.finish(second, failed: false)
        #expect(box.pending == 0)
        #expect(box.failed[first.id] == first)
        #expect(box.begin(first) == true)
        #expect(!box.begin(first) == true)
        #expect(box.pending == 1)
        box.finish(first, failed: false)
        #expect(box.failed.isEmpty)
        #expect(box.pending == 0)
    }

    @Test func comedyOnlySendsChosenFormatAndLanguage() {
        for style in ComedyFormat.allCases {
            let ja = style.turn(lang: "ja")
            #expect(ja.context == ["lang":"ja", "comedy_format":style.rawValue])
            #expect(ja.replyTo == nil)
            #expect(ja.text != style.turn(lang: "en").text)
            #expect(ja.comedy == style)
        }
        #expect(ChatTurn(text: "Feeling low", context: [:], replyTo: nil).comedy == nil)
    }

    @Test func timeoutDoesNotRepost() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.timeoutSuffixes = ["/manager/chat"]
        StubChatURLProtocol.handler = { _ in (200, Data(#"{"token":"t"}"#.utf8)) }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                session: StubChatURLProtocol.session(),
                                chatSession: StubChatURLProtocol.session())
        let outcome = await client.reply(to: "hi", context: [:])
        guard case .failure("timeout", _) = outcome else { Issue.record("timeout required"); return }
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
    }

    @Test func cancellingTheCallerStopsWaiting() async {
        let task = Task {
            await ChatDeadline.run(seconds: 10) {
                try? await Task.sleep(nanoseconds: 5_000_000_000)
                return "ignored"
            }
        }
        task.cancel()
        let result = await task.value
        #expect(result == nil)
    }

    @Test func deadlineDoesNotJoinAnUncooperativeChild() async {
        let start = ContinuousClock.now
        let result: String? = await ChatDeadline.run(seconds: 0.05) {
            await withCheckedContinuation { continuation in
                DispatchQueue.global().asyncAfter(deadline: .now() + 1.5) {
                    continuation.resume(returning: "stale")
                }
            }
        }
        #expect(result == nil)
        #expect(start.duration(to: .now) < .seconds(1))
    }

    @Test func requestCoversGenerationBudget() {
        let config = ChatClient.defaultChatSession.configuration
        #expect(config.timeoutIntervalForRequest > 15)
        #expect(config.timeoutIntervalForRequest < ChatClient.replyDeadlineSeconds)
    }

    @Test func degradedResponseIsNotAModelSuccess() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { req in
            if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
            return (200, Data(#"{"reply":"temporary notice","degraded":true}"#.utf8))
        }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                chatSession: StubChatURLProtocol.session())
        let outcome = await client.reply(to: "hi", context: [:])
        if case .success = outcome { Issue.record("counted a fallback as a generation") }
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
    }


    // MARK: - ChatDeadline primitive

    @Test func returnsResultWhenOperationFinishesBeforeDeadline() async {
        let r = await ChatDeadline.run(seconds: 5) { "reply" }
        #expect(r == "reply")
    }

    @Test func returnsNilWhenOperationNeverFinishes() async {
        let start = Date()
        let r: String? = await ChatDeadline.run(seconds: 0.3) {
            // 期限でキャンセルされると sleep が throw して抜ける (本物の URLSession も同様)
            try? await Task.sleep(nanoseconds: 60_000_000_000)
            return Task.isCancelled ? nil : "late"
        }
        #expect(r == nil)
        #expect(Date().timeIntervalSince(start) < 5)
    }

    @Test func replyDeadlineIsTwentySeconds() {
        // 45秒はユーザーには固まりに見える。総待ちは20秒で打ち切る。
        #expect(ChatClient.replyDeadlineSeconds == 20)
        #expect(ChatClient.replyDeadlineSeconds <= 20)
    }

    // MARK: - Hung URLProtocol: the deadline must fire and report timeout

    @Test func deadlineCancelsHungRequestAndReportsTimeout() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.hangSuffixes = ["/manager/chat"]   // /auth/guest は即200、/manager/chat は宙吊り
        StubChatURLProtocol.handler = { req in
            if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
            return (200, Data())   // 宙吊りのためここには来ない
        }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                session: StubChatURLProtocol.session(),
                                chatSession: StubChatURLProtocol.session(),
                                deadlineOverride: 0.4)
        let start = Date()
        let outcome = await client.reply(to: "hi", context: [:])
        let elapsed = Date().timeIntervalSince(start)
        if case .failure(let reason, _) = outcome {
            #expect(reason == "timeout")
        } else {
            Issue.record("expected timeout failure, got \(outcome)")
        }
        #expect(elapsed < 3)                                                       // 期限(0.4s)で必ず打ち切る
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") >= 1)     // 実際に叩いている
    }

    @Test func ambiguousServerFailureNeedsManualRetry() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { req in
            if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
            return (503, Data(#"{"error":"Manager unavailable","retryable":false}"#.utf8))
        }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                chatSession: StubChatURLProtocol.session())
        var box = ChatOutbox()
        let turn = ChatTurn(text: "おはよう", context: ["intervention_channel":"chat"], replyTo: nil)
        #expect(box.begin(turn) == true)
        let first = await client.reply(to: turn.text, context: turn.context)
        guard case .failure("http_503", _) = first else { Issue.record("Expected 503"); return }
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
        box.finish(turn, failed: true)
        #expect(box.pending == 0)
        #expect(box.failed[turn.id] == turn)
        StubChatURLProtocol.handler = { _ in
            (200, Data(#"{"simulated":true,"choice":"listen","reply":"おはよう！"}"#.utf8))
        }
        #expect(box.begin(turn) == true)
        let second = await client.reply(to: turn.text, context: turn.context)
        guard case .success("おはよう！", _, _) = second else { Issue.record("Expected recovery"); return }
        box.finish(turn, failed: false)
        #expect(box.pending == 0)
        #expect(box.failed.isEmpty)
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 2)
    }

    @Test func lostResponseIsNotReposted() async {
        StubChatURLProtocol.reset()
        UserDefaults.standard.set("t", forKey: "anicca.guest.token.v1")
        defer { UserDefaults.standard.removeObject(forKey: "anicca.guest.token.v1") }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                session: StubChatURLProtocol.session(), chatSession: StubChatURLProtocol.session())
        let result = await client.reply(to: "hi", context: [:])
        guard case .failure = result else { Issue.record("Expected a transport failure"); return }
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
    }

    @Test func shortPreSendFailureCanRetryButSlowOrAmbiguousFailureCannot() {
        #expect(ChatClient.canRetryChat(status: 503, retryable: true, elapsed: .milliseconds(800)))
        #expect(!ChatClient.canRetryChat(status: 503, retryable: true, elapsed: .seconds(5)))
        #expect(!ChatClient.canRetryChat(status: 503, retryable: false, elapsed: .seconds(1)))
        #expect(!ChatClient.canRetryChat(status: 503, retryable: nil, elapsed: .seconds(1)))
        #expect(!ChatClient.canRetryChat(status: 504, retryable: nil, elapsed: .seconds(1)))
        #expect(!ChatClient.canRetryChat(status: 429, retryable: true, elapsed: .seconds(1)))
    }

    // MARK: - Explicitly retryable 503 retried exactly once

    @Test func serverErrorRetriesOnceThenFails() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { req in
            if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
            return (503, Data(#"{"retryable":true}"#.utf8))
        }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                session: StubChatURLProtocol.session(),
                                chatSession: StubChatURLProtocol.session())
        let outcome = await client.reply(to: "hi", context: [:])
        if case .failure(let reason, _) = outcome {
            #expect(reason == "http_503")
        } else {
            Issue.record("expected http_503 failure, got \(outcome)")
        }
        // 初回 + 一度だけ再試行 = 2回。3回以上叩いたら回帰。
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 2)
    }

    // MARK: - Quick-reply chip double-tap starts one request

    @Test func chipDoubleTapStartsOneRequest() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { req in
            if req.url?.path.hasSuffix("/auth/guest") == true { return (200, Data(#"{"token":"t"}"#.utf8)) }
            return (200, Data(#"{"reply":"ok"}"#.utf8))
        }
        let client = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                                session: StubChatURLProtocol.session(),
                                chatSession: StubChatURLProtocol.session())
        let model = HungaryDoubleTap(client: client)
        // 同じチップを返答待ちの間に2回叩く。ChatView と同じ V13ChatSendGate で判定する。
        async let a: Void = model.tap()
        async let b: Void = model.tap()
        _ = await (a, b)
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
    }
}

/// ChatView のクイック返信チップと同じゲートを持つ小さなモデル。
/// pending>0 の間のタップを落とし、1タップ=1リクエストを保証する。
@MainActor
private final class HungaryDoubleTap {
    private let client: ChatClient
    private var pending = 0
    init(client: ChatClient) { self.client = client }
    func tap() async {
        guard V13ChatSendGate.quickReplyAllowed(pending: pending) else { return }
        pending += 1
        _ = await client.reply(to: "hi", context: [:])
        pending = max(0, pending - 1)
    }
}

/// /manager/chat と /auth/guest を差し替えるテスト用 URLProtocol。
/// hangSuffixes に入れたパスは応答を返さず宙吊りにし、総待ちの期限が効くことを確かめる。
final class StubChatURLProtocol: URLProtocol {
    static var handler: ((URLRequest) -> (Int, Data))?
    static var hangSuffixes: [String] = []
    static var timeoutSuffixes: [String] = []
    static var observed: [String] = []

    static func reset() {
        handler = nil
        hangSuffixes = []
        timeoutSuffixes = []
        observed = []
    }
    static func requestCount(suffix: String) -> Int {
        observed.filter { $0.hasSuffix(suffix) }.count
    }
    static func session() -> URLSession {
        let config = URLSessionConfiguration.ephemeral
        config.protocolClasses = [StubChatURLProtocol.self]
        config.timeoutIntervalForRequest = 12
        config.timeoutIntervalForResource = 20
        return URLSession(configuration: config)
    }

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }

    override func startLoading() {
        let path = request.url?.path ?? ""
        Self.observed.append(path)
        if Self.timeoutSuffixes.contains(where: { path.hasSuffix($0) }) {
            client?.urlProtocol(self, didFailWithError: URLError(.timedOut))
            return
        }
        if Self.hangSuffixes.contains(where: { path.hasSuffix($0) }) {
            return   // 応答しない -> URLSession の総待ち(resource)か ChatDeadline の期限で打ち切られる
        }
        guard let handler = Self.handler else {
            client?.urlProtocol(self, didFailWithError: URLError(.badServerResponse))
            return
        }
        let (code, data) = handler(request)
        let resp = HTTPURLResponse(url: request.url!, statusCode: code, httpVersion: nil, headerFields: nil)!
        client?.urlProtocol(self, didReceive: resp, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: data)
        client?.urlProtocolDidFinishLoading(self)
    }
    override func stopLoading() {}
}

extension ChatDeadlineTests {
    @Test @MainActor func homeOpeningBelongsToOneOwnerAndOneDay() throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let a = try #require(ChatLocalHistory(subject: "guest|a", generation: UUID()))
        let b = try #require(ChatLocalHistory(subject: "member|b", generation: UUID()))
        let now = Calendar.current.startOfDay(for: Date()).addingTimeInterval(10)
        #expect(!a.claimOpening(now: now, last: now.addingTimeInterval(-30), in: defaults))
        #expect(a.claimOpening(now: now, last: nil, in: defaults))
        #expect(!a.claimOpening(now: now.addingTimeInterval(3600), last: nil, in: defaults))
        #expect(b.claimOpening(now: now, last: nil, in: defaults))
        let later = try #require(Calendar.current.date(byAdding: .day, value: 1, to: now))
        #expect(!a.claimOpening(now: later, last: later, in: defaults))
        #expect(a.claimOpening(now: later, last: now, in: defaults))
        a.erase(defaults)
        #expect(a.claimOpening(now: later, last: nil, in: defaults))
    }

    @Test @MainActor func openingClaimsOnlyAfterAuthenticationAndOnlyOnceOn401() async throws {
        let name = UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: name))
        defer { defaults.removePersistentDomain(forName: name) }
        let history = try #require(ChatLocalHistory(subject: "member|test-a", generation: UUID()))
        let now = Date()
        let id = UUID()
        var client = signedInClient()
        client.memberToken = { _, _, _ in nil }
        StubChatURLProtocol.reset()
        var attempts: [Bool] = []
        let authorize: @MainActor (Bool) -> Bool = { firstAttempt in
            attempts.append(firstAttempt)
            return !firstAttempt || history.claimOpening(now: now, last: nil, in: defaults)
        }
        _ = await client.opening(id: id, language: "ja", timeBand: "day", preference: nil, authorized: authorize)
        #expect(attempts.isEmpty)
        #expect(history.canClaimOpening(now: now, last: nil, in: defaults))
        client.memberToken = { _, _, refresh in refresh ? "refreshed" : "original" }
        StubChatURLProtocol.handler = { request in
            let stream = request.httpBodyStream ?? request.httpBody.map { InputStream(data: $0) }
            stream?.open()
            defer { stream?.close() }
            let body = stream.flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] }
            #expect(body?["delivery_id"] as? String == id.uuidString)
            return (request.value(forHTTPHeaderField: "Authorization") == "Bearer original" ? 401 : 503, Data())
        }
        _ = await client.opening(id: id, language: "ja", timeBand: "day", preference: nil, authorized: authorize)
        #expect(attempts == [true, false])
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/decisions") == 2)
        #expect(!history.claimOpening(now: now, last: nil, in: defaults))
    }

    @Test @MainActor func homeOpeningUsesOnlyTheCurrentChatOwnerAndContext() async throws {
        let id = UUID()
        let speech = #"{"id":"a","kind":"teaching","text":"気づいた今から。","probability":0.8}"#
        let none = #"{"id":"c","kind":"none","text":"","probability":0.2}"#
        let client = signedInClient()
        StubChatURLProtocol.reset()
        let revoked = await client.opening(id: id, language: "ja", timeBand: "day",
                                           preference: nil, authorized: { _ in false })
        #expect(revoked == nil)
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/decisions") == 0)
        for (replyID, shouldSend, expected) in [(id, true, "気づいた今から。" as String?), (UUID(), true, nil), (id, false, nil)] {
            StubChatURLProtocol.reset()
            StubChatURLProtocol.handler = { request in
                #expect(request.url?.path == "/api/manager/decisions")
                #expect(request.value(forHTTPHeaderField: "Authorization") == "Bearer original")
                if let stream = request.httpBodyStream ?? request.httpBody.map({ InputStream(data: $0) }) {
                    stream.open()
                    defer { stream.close() }
                    let payload = try? JSONSerialization.jsonObject(with: stream) as? [String: Any]
                    #expect(payload?["delivery_id"] as? String == id.uuidString)
                    let context = payload?["context"] as? [String: String]
                    #expect(context == ["source":"daily_home", "time_band":"day", "language":"ja", "desired_state":"unknown"])
                } else {
                    Issue.record("no opening request body")
                }
                let data = Data(#"{"backend":"manager-v1","delivery_id":"\#(replyID.uuidString)","policy_version":"manager-generated-v1","generator_model":"test","send":\#(shouldSend),"chosen":\#(shouldSend ? speech : none),"assigned_probability":\#(shouldSend ? 0.8 : 0.2),"candidates":[\#(speech),\#(none)]}"#.utf8)
                return (200, data)
            }
            let result = await client.opening(id: id, language: "ja", timeBand: "day", preference: "private free text", authorized: { _ in true })
            #expect(result == expected)
            #expect(StubChatURLProtocol.requestCount(suffix: "/manager/decisions") == 1)
        }
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { _ in (401, Data()) }
        let denied = await client.opening(id: id, language: "ja", timeBand: "day", preference: nil, authorized: { _ in true })
        #expect(denied == nil)
        #expect(StubChatURLProtocol.requestCount(suffix: "/auth/guest") == 0)
    }

    private func signedInClient() -> ChatClient {
        let session = StubChatURLProtocol.session()
        var c = ChatClient(baseURL: URL(string: "https://test.local/api")!,
                           session: session, chatSession: session)
        c.identity = { .member("test-a") }
        c.memberToken = { _, _, _ in "original" }
        return c
    }

    @Test func explicitPassIsAdvertisedOnlyForTypedChatAndHasNoReceipt() async {
        let client = signedInClient()
        for typed in [true, false] {
            StubChatURLProtocol.reset()
            StubChatURLProtocol.handler = { request in
                guard request.value(forHTTPHeaderField: "Authorization") == "Bearer original" else { return (401, Data()) }
                let stream = request.httpBodyStream ?? InputStream(data: request.httpBody ?? Data())
                stream.open()
                defer { stream.close() }
                let payload = (try? JSONSerialization.jsonObject(with: stream)) as? [String: Any]
                let flag = payload?["supports_explicit_pass"] as? NSNumber
                if typed {
                    #expect(flag.map { CFGetTypeID($0) == CFBooleanGetTypeID() && $0.boolValue } == true)
                } else {
                    #expect(payload != nil && payload?["supports_explicit_pass"] == nil)
                }
                return (200, Data(#"{"simulated":false,"choice":"pass","backend":"request","reply":""}"#.utf8))
            }
            let outcome = await client.reply(to: "no reply", context: typed ? ["intervention_channel": "chat"] : [:])
            if typed {
                guard case .silence(nil) = outcome else { Issue.record("expected explicit pass without receipt"); return }
            } else {
                guard case .failure("decode", _) = outcome else { Issue.record("unexpected pass outside typed chat"); return }
            }
            #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
        }
    }

    @Test func aRejectedMemberCannotRetryAsGuest() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { _ in (401, Data()) }
        let c = signedInClient()
        let chat = await c.reply(to: "test", context: [:])
        if case .success = chat { Issue.record("unexpected reply") }
        let saved = await c.createTwin(answers: ["fixture": "test"])
        let fetched = await c.fetchTwin()
        #expect(!saved && fetched == nil)
        #expect(StubChatURLProtocol.requestCount(suffix: "/auth/guest") == 0)
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/twin") == 2)
    }

    @Test func refreshedMemberCanGetReplyWithoutUsingGuest() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { request in
            guard request.value(forHTTPHeaderField: "Authorization") == "Bearer updated" else {
                return (401, Data())
            }
            return (200, Data(#"{"reply":"hello"}"#.utf8))
        }
        var c = signedInClient()
        c.memberToken = { id, _, force in
            guard id == "test-a" else { return nil }
            return force ? "updated" : "original"
        }
        let chat = await c.reply(to: "test", context: [:])
        guard case .success("hello", _, _) = chat else {
            Issue.record("valid member refresh did not recover")
            return
        }
        #expect(StubChatURLProtocol.requestCount(suffix: "/auth/guest") == 0)
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 2)
    }

    @Test func switchingAccountsDuringRefreshSuppressesReplay() async {
        @MainActor final class Account { var id = "test-a" }
        let current = Account()
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { _ in (401, Data()) }
        var c = signedInClient()
        c.identity = { .member(current.id) }
        c.memberToken = { _, _, force in
            if force { current.id = "test-b" }
            return current.id
        }
        _ = await c.reply(to: "test", context: [:])
        #expect(StubChatURLProtocol.requestCount(suffix: "/manager/chat") == 1)
        #expect(StubChatURLProtocol.requestCount(suffix: "/auth/guest") == 0)
    }

    @Test func noRequestsWhileSigningIn() async {
        StubChatURLProtocol.reset()
        StubChatURLProtocol.handler = { _ in (401, Data()) }
        var c = signedInClient()
        c.identity = { nil }
        _ = await c.reply(to: "test", context: [:])
        _ = await c.createTwin(answers: [:])
        _ = await c.fetchTwin()
        #expect(StubChatURLProtocol.observed.isEmpty)
    }
}
