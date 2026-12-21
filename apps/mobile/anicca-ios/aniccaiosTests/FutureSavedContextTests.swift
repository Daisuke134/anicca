import XCTest
@testable import aniccaios

final class FutureSavedContextTests: XCTestCase {
    func testActualCurrentAndLegacyTwinEncodingsAreAccepted() {
        let pairs: [(FutureSavedContext, String, String)] = [
            (.underFive, "under-5", "under 5 hours"),
            (.fiveToSeven, "5-7", "5-7 hours"),
            (.sevenToNine, "7-9", "7-9 hours"),
            (.overNine, "over-9", "over 9 hours"),
        ]
        for (band, current, legacy) in pairs {
            XCTAssertEqual(OnboardingSemantics.sleepBand(band.rawValue), current)
            for encoded in [current, legacy] {
                XCTAssertEqual(FutureSavedContext.sleep(fromTwin: ["profile": ["sleep": encoded]]), band)
            }
        }
    }

    func testNoEstimateFromAspirationsMalformedValuesOrUnscopedStorage() {
        let cases: [[String: Any]?] = [
            nil,
            ["sleep": "5-7"],
            ["profile": ["routine": "wants to improve routine", "goal_text": "sleep for 8 hours"]],
            ["profile": ["sleep": 7]],
            ["profile": ["sleep": "7-9 hours if I ever get time"]],
            ["profile": ["sleep": "sleep? 5-7 hours"]],
        ]
        for response in cases {
            XCTAssertNil(FutureSavedContext.sleep(fromTwin: response))
        }
    }

    func testExplicitRevocationAndRegrantChangeExistingPermissionRevision() {
        let key = "FutureSavedContextTests." + UUID().uuidString
        guard let defaults = UserDefaults(suiteName: key) else {
            XCTFail("isolated defaults unavailable"); return
        }
        defer { defaults.removePersistentDomain(forName: key) }
        XCTAssertEqual(ConsentStore.revision(defaults), "legacy")
        ConsentStore.agree(defaults)
        let first = ConsentStore.revision(defaults)
        ConsentStore.agree(defaults)
        XCTAssertEqual(ConsentStore.revision(defaults), first)
        ConsentStore.revoke(defaults)
        XCTAssertFalse(defaults.bool(forKey: ConsentStore.key))
        XCTAssertNotEqual(ConsentStore.revision(defaults), first)
        ConsentStore.agree(defaults)
        XCTAssertTrue(defaults.bool(forKey: ConsentStore.key))
        XCTAssertNotEqual(ConsentStore.revision(defaults), first)
    }

    @MainActor
    func testStaleOwnerOrGenerationCannotReadOrOverwriteCurrentContext() {
        let cache = FutureSavedContextCache()
        let a = cache.scope(owner: .member("a"), generation: UUID(), aiConsent: true)!
        let b = cache.scope(owner: .member("b"), generation: UUID(), aiConsent: true)!
        let bNext = cache.scope(owner: b.owner, generation: UUID(), aiConsent: true)!
        let five: [String: Any] = ["profile": ["sleep": "5-7"]]
        let seven: [String: Any] = ["profile": ["sleep": "7-9"]]

        cache.acceptReadback(five, fetchedFor: a, currentScope: a)
        XCTAssertEqual(cache.value(currentScope: a), .fiveToSeven)
        XCTAssertNil(cache.value(currentScope: b))
        cache.acceptReadback(seven, fetchedFor: b, currentScope: b)
        cache.acceptReadback(five, fetchedFor: a, currentScope: b)
        XCTAssertEqual(cache.value(currentScope: b), .sevenToNine)
        cache.acceptReadback(seven, fetchedFor: b, currentScope: bNext)
        XCTAssertNil(cache.value(currentScope: bNext))
        XCTAssertNil(cache.value(currentScope: b))
    }

    @MainActor
    func testAResponseFromThePriorAIConsentEpochCannotBeShownAfterRegrant() {
        let cache = FutureSavedContextCache()
        let generation = UUID()
        let prior = cache.scope(owner: .member("a"), generation: generation,
                                aiConsent: true, aiPermissionRevision: "first")!
        let current = cache.scope(owner: .member("a"), generation: generation,
                                  aiConsent: true, aiPermissionRevision: "second")!
        let saved: [String: Any] = ["profile": ["sleep": "7-9"]]
        cache.acceptReadback(saved, fetchedFor: prior, currentScope: current)
        XCTAssertNil(cache.value(currentScope: current))
        cache.acceptReadback(saved, fetchedFor: current, currentScope: current)
        XCTAssertEqual(cache.value(currentScope: current), .sevenToNine)
    }

    @MainActor
    func testRevocationPreventsLateReadbackAndRegrantDoesNotReviveOldData() {
        let cache = FutureSavedContextCache()
        let scope = cache.scope(owner: .guest("t"), generation: UUID(), aiConsent: true)!
        let saved: [String: Any] = ["profile": ["sleep": "5-7"]]
        cache.acceptReadback(saved, fetchedFor: scope, currentScope: scope)
        XCTAssertEqual(cache.value(currentScope: scope), .fiveToSeven)
        cache.updateAccess(to: nil)
        cache.acceptReadback(saved, fetchedFor: scope, currentScope: nil)
        XCTAssertNil(cache.value(currentScope: nil))
        XCTAssertNil(cache.value(currentScope: scope))
        let regranted = cache.scope(owner: scope.owner, generation: scope.generation, aiConsent: true)!
        XCTAssertNotEqual(scope, regranted)
        cache.acceptReadback(saved, fetchedFor: scope, currentScope: regranted)
        XCTAssertNil(cache.value(currentScope: regranted))
        cache.acceptReadback(saved, fetchedFor: regranted, currentScope: regranted)
        XCTAssertEqual(cache.value(currentScope: regranted), .fiveToSeven)
        cache.acceptReadback(nil, fetchedFor: regranted, currentScope: regranted)
        XCTAssertNil(cache.value(currentScope: regranted))
    }
}
