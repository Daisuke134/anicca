import XCTest
@testable import aniccaios

final class FutureSimulationTests: XCTestCase {
    func testSixLocaleHelperReturnsAllLocales() {
        let original = L10n.lang
        defer { L10n.lang = original }

        let cases: [(String, String)] = [
            ("ja", "これから"),
            ("en", "Future"),
            ("es", "Futuro"),
            ("fr", "Futur"),
            ("de", "Zukunft"),
            ("pt-BR", "FuturoBR")
        ]
        for (locale, expected) in cases {
            L10n.lang = locale
            let value = L10n.t6(ja: "これから", en: "Future", es: "Futuro", fr: "Futur", de: "Zukunft", ptBR: "FuturoBR")
            XCTAssertEqual(value, expected, "Mismatch for locale \(locale)")
        }
    }

    private let sample = #"{"simulated":true,"future":{"week":"A quieter week","month":"A slower morning","environment":"The light on the desk","small_step":"Open the curtains","scene":"morning"}}"#

    func testRequiresAnObservedRoutineAndConsent() throws {
        XCTAssertNil(LifePreview.request(routine: "   ", goal: "sleep", lang: "en", allowed: true))
        XCTAssertNil(LifePreview.request(routine: "read", goal: "", lang: "en", allowed: false))
        let body = try XCTUnwrap(LifePreview.request(routine: " read ", goal: " ", lang: "ja", allowed: true))
        let wire = try XCTUnwrap(JSONSerialization.jsonObject(with: body) as? [String: Any])
        XCTAssertEqual(wire["message"] as? String, "")
        XCTAssertEqual(wire["context"] as? [String: String], ["routine": "read", "lang": "ja", "intervention_channel": "future_preview"])
    }

    func testForecastIsNotAnOrdinaryChatOrAFixedScore() throws {
        let scene = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        XCTAssertEqual(scene.scene, .morning)
        XCTAssertNotEqual(scene.week, scene.month)
        XCTAssertNil(LifePreview.parse(Data(#"{"reply":"Hi","simulated":true}"#.utf8)))
        for (find, replace) in [("true", "false"), ("true", "true,\"degraded\":true"),
                                ("quieter week", "81%"), ("A quieter week", "A slower morning"), ("Open the curtains", "  "),
                                ("morning", "unknown"), ("morning", "unknown%")] {
            let data = Data(sample.replacingOccurrences(of: find, with: replace).utf8)
            XCTAssertNil(LifePreview.parse(data))
        }
    }

    func testEveryEnvironmentAndLanguage() {
        for kind in ["night", "desk", "home", "outdoors", "morning"] {
            let s = sample.replacingOccurrences(of: #""scene":"morning""#, with: #""scene":""# + kind + #"""#)
            XCTAssertEqual(LifePreview.parse(Data(s.utf8))?.scene.rawValue, kind)
        }
        for language in L10n.supportedLocales {
            XCTAssertNotNil(LifePreview.request(routine: "walk", goal: "rest", lang: language, allowed: true))
        }
    }

    func testTwinLevelMilestonesProgressMonotonicallyAndHaveNoLatinInJapanese() {
        let original = L10n.lang
        defer { L10n.lang = original }
        L10n.lang = "ja"

        let lv1 = TwinLevelMilestone.current(for: 25)
        let lv2 = TwinLevelMilestone.current(for: 50)
        let lv3 = TwinLevelMilestone.current(for: 75)
        let lv4 = TwinLevelMilestone.current(for: 92)

        XCTAssertEqual([lv1.level, lv2.level, lv3.level, lv4.level], [1, 2, 3, 4])
        let latin = CharacterSet(charactersIn: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
        for m in [lv1, lv2, lv3, lv4] {
            XCTAssertNil(m.title.rangeOfCharacter(from: latin), "Japanese milestone must not contain Latin chars: \(m.title)")
        }
    }

    func testComparisonUsesOnlyEachAssumptionAndSharedGoal() async throws {
        let first = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        let other = try XCTUnwrap(LifePreview.parse(Data(sample.replacingOccurrences(of: "slower", with: "sunny").utf8)))
        for lang in L10n.supportedLocales {
            let plan = try XCTUnwrap(LifePaths(routine: " read ", alternative: " walk ", goal: " rest ", lang: lang, allowed: true))
            let stories = await plan.generate { data in
                guard let wire = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                      let context = wire["context"] as? [String: String],
                      let assumption = context["routine"] else { return nil }
                XCTAssertEqual(context, ["goal": "rest", "intervention_channel": "future_preview", "lang": lang, "routine": assumption])
                XCTAssertEqual(wire["message"] as? String, "")
                if assumption == "read" {
                    try? await Task.sleep(nanoseconds: 5_000_000)
                    return first
                }
                return assumption == "walk" ? other : nil
            }
            XCTAssertEqual(stories?.current, first)
            XCTAssertEqual(stories?.alternative, other)
        }
    }

    func testComparisonNeverSilentlyFallsBackToOnePath() async throws {
        let first = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        let pair = try XCTUnwrap(LifePaths(routine: "read", alternative: "walk", goal: "", lang: "ja", allowed: true))
        for missing in ["read", "walk", "neither"] {
            let result = await pair.generate { data in
                String(decoding: data, as: UTF8.self).contains(missing) ? nil : first
            }
            XCTAssertNil(result)
        }
        let single = try XCTUnwrap(LifePaths(routine: "read", alternative: "  ", goal: "", lang: "ja", allowed: true))
        let story = await single.generate { _ in first }
        XCTAssertEqual(story?.current, first)
        XCTAssertNil(story?.alternative)
    }

    func testRejectInvalidComparisonsBeforeSending() {
        for bad in [" read\n", String(repeating: "a", count: 2001)] {
            XCTAssertNil(LifePaths(routine: "read", alternative: bad, goal: "", lang: "en", allowed: true))
        }
        XCTAssertNil(LifePaths(routine: "read", alternative: "walk", goal: "", lang: "ja", allowed: false))
    }

    func testCancellationDiscardsEvenACompletedStory() async throws {
        let first = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        let plan = try XCTUnwrap(LifePaths(routine: "read", alternative: "", goal: "", lang: "ja", allowed: true))
        let job = Task {
            await plan.generate { _ in
                withUnsafeCurrentTask { $0?.cancel() }
                return first
            }
        }
        let result = await job.value
        XCTAssertNil(result)
    }

    func testSameArtworkIsShownOnlyOnceForAComparison() throws {
        let current = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        for (kind, shared) in [("morning", true), ("home", true), ("desk", true), ("night", false), ("outdoors", false)] {
            let other = try XCTUnwrap(LifePreview.parse(Data(sample.replacingOccurrences(of: #""scene":"morning""#, with: #""scene":""# + kind + #"""#).utf8)))
            XCTAssertEqual(LifePaths.Stories(current: current, alternative: other).sharesArtwork, shared)
        }
        XCTAssertFalse(LifePaths.Stories(current: current, alternative: nil).sharesArtwork)
    }

    func testCredentialsRefreshOnceAndOnlyRetryUnauthorizedPaths() async {
        let gate = PreviewAccess()
        let counter = RefreshCounter()
        let renew: @Sendable () async -> String? = { await counter.next() }
        async let a = gate.post(token: "old", refresh: renew) { token in
            (token == "old" ? 401 : 200, Data([1]))
        }
        async let b = gate.post(token: "old", refresh: renew) { token in
            (token == "old" ? 401 : 200, Data([2]))
        }
        let responses = await [a, b]
        XCTAssertEqual(responses, [Data([1]), Data([2])])
        let count = await counter.calls
        XCTAssertEqual(count, 1)
        let noRetry = await gate.post(token: "old", refresh: renew) { token in
            (token == "old" ? 500 : 200, Data())
        }
        XCTAssertNil(noRetry)
        let rejected = await gate.post(token: "old", refresh: renew) { _ in (401, Data()) }
        XCTAssertNil(rejected)
    }

    func testInactiveGenerationBlocksPostAndLateResponse() async {
        let gen = UUID()
        let gate = PreviewAccess()
        let noRefresh: @Sendable () async -> String? = { XCTFail("unexpected refresh"); return nil }
        let expired = await gate.post(token: "t", active: { gen == UUID() }, refresh: noRefresh) { _ in
            XCTFail("wrong generation"); return nil
        }
        XCTAssertNil(expired)
        let state = RefreshCounter()
        let late = await gate.post(token: "t", active: { await state.calls == 0 }, refresh: noRefresh) { _ in
            _ = await state.next()
            return (200, Data())
        }
        XCTAssertNil(late)
    }

    private actor RefreshCounter {
        var calls = 0
        func next() -> String { calls += 1; return "new" }
    }

    func testCancelBothAfterRequestsStart() async throws {
        let plan = try XCTUnwrap(LifePaths(routine: "read", alternative: "walk", goal: "", lang: "ja", allowed: true))
        let first = try XCTUnwrap(LifePreview.parse(Data(sample.utf8)))
        let other = try XCTUnwrap(LifePreview.parse(Data(sample.replacingOccurrences(of: "slower", with: "sunny").utf8)))
        let started = expectation(description: "Both paths started")
        started.expectedFulfillmentCount = 2
        let work = Task {
            await plan.generate { data in
                started.fulfill()
                try? await Task.sleep(nanoseconds: 3_000_000_000)
                return String(decoding: data, as: UTF8.self).contains("read") ? first : other
            }
        }
        await fulfillment(of: [started], timeout: 2)
        work.cancel()
        let result = await work.value
        XCTAssertNil(result)
    }
}
