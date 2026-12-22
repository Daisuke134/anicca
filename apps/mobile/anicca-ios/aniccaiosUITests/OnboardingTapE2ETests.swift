import XCTest

/// Release gate for the onboarding that ships: aniccaiosApp shows V13Root
/// (anicca#9618), so this drives V13 from a fresh install to the chat home.
/// One normal coordinate tap per action, including blank label padding.
/// The first chat test needs a real backend reply. Historical intake cases explicitly opt into diagnostics and use StoreKit products.
/// Screen ids come from V13/OnboardingView.swift (v13-sNN-<role>, NN = step index in OnboardingConfig.steps),
/// the same ids the Maestro flow maestro/v13-live-capture/capture.yaml uses.
final class OnboardingTapE2ETests: XCTestCase {
    private struct Answers {
        let age: String
        let gender: String
        let sleepHours: String
        let morning: String
        let overwhelm: String
        let support: String
        let routine: String
        /// Big Five scenario option per trait (e, a, c, n, o): option index 0...3.
        let scenario: Int
        let goal: String
    }

    override func setUpWithError() throws {
        continueAfterFailure = false
    }

    @MainActor
    func testFreshInstallGoesToOneChatAndReceivesFirstReply() {
        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-ANICCA_LANG", "en", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()

        tap(app.buttons["v13-s00-continue"], x: 0.5)
        let agree = button(in: app, id: "v13-consent-agree", label: "Agree and start")
        XCTAssertTrue(agree.waitForExistence(timeout: 20), "One welcome tap opens consent, not intake or plans")
        XCTAssertFalse(app.textFields["v13-s01-input"].exists)
        XCTAssertFalse(app.textFields["v13-s15-input"].exists)
        XCTAssertFalse(app.buttons["paywall-close-button"].exists)
        tap(agree, x: 0.5)

        let composer = app.descendants(matching: .any).matching(identifier: "v13-chat-input").firstMatch
        let prompt = "Please reply with a short joke about a sleepy cactus."
        enter(prompt, into: composer)
        tap(app.buttons["v13-chat-send"], x: 0.5)
        XCTAssertTrue(app.staticTexts[prompt].waitForExistence(timeout: 15), "The first ordinary turn must send")
        XCTAssertTrue(app.descendants(matching: .any).matching(identifier: "v13-chat-reply").firstMatch.waitForExistence(timeout: 45),
                      "The first ordinary turn must receive an actual reply")
        XCTAssertFalse(app.buttons["paywall-close-button"].exists)
        XCTAssertFalse(app.descendants(matching: .any).matching(identifier: "v13-chat-limit").firstMatch.exists)
        XCTAssertFalse(app.descendants(matching: .any).matching(identifier: "v13-chat-offline").firstMatch.exists)

        tap(app.buttons["v13-voice-call"], x: 0.5, captureFailure: false)
        let signIn = app.descendants(matching: .any).matching(identifier: "v13-duet-sign-in").firstMatch
        XCTAssertTrue(signIn.waitForExistence(timeout: 20))
        XCTAssertTrue(signIn.isEnabled)
        XCTAssertTrue(signIn.isHittable)
        XCTAssertFalse(app.buttons["v13-duet-live-start"].exists)
        XCTAssertFalse(app.buttons["v13-duet-live-stop"].exists)
        XCTAssertFalse(app.descendants(matching: .any).matching(identifier: "v13-duet-elapsed").firstMatch.exists)
        tap(app.navigationBars.buttons["Close"], x: 0.5, captureFailure: false)

        tap(app.buttons["v13-chat-add"], x: 0.5, captureFailure: false)
        XCTAssertFalse(app.buttons["v13-comedy"].exists)
        XCTAssertFalse(app.buttons["AI comedian"].exists)
        XCTAssertFalse(app.buttons["Comedy Duo"].exists)
    }

    @MainActor
    func testFullOnboardingCenterTaps() {
        completeOnboarding(tapX: 0.5, answers: Answers(age: "25-34", gender: "x", sleepHours: "57", morning: "m",
                                                       overwhelm: "ow2", support: "sp2", routine: "rt2",
                                                       scenario: 0, goal: "Wake up on time"))
    }

    @MainActor
    func testFullOnboardingLeadingPaddingTaps() {
        completeOnboarding(tapX: 0.12, answers: Answers(age: "u18", gender: "f", sleepHours: "5", morning: "h",
                                                        overwhelm: "ow4", support: "sp4", routine: "rt3",
                                                        scenario: 3, goal: ""))
    }

    @MainActor
    func testFullOnboardingTrailingPaddingTaps() {
        completeOnboarding(tapX: 0.88, answers: Answers(age: "55+", gender: "m", sleepHours: "9", morning: "e",
                                                        overwhelm: "ow1", support: "sp1", routine: "rt1",
                                                        scenario: 1, goal: "Sleep before midnight"))
    }

    @MainActor
    private func completeOnboarding(tapX: CGFloat, answers: Answers) {
        let app = XCUIApplication()
        // Lowercase -uiTesting suppresses the nondeterministic StoreKit rating prompt.
        // Uppercase UITESTING would disable RevenueCat and is deliberately not used.
        // -ANICCA_LANG pins V13's own strings (L10n) to English, as the Maestro flow pins ja.
        app.launchArguments = ["-uiTesting", "-ANICCA_DIAGNOSTIC_INTAKE", "true", "-ANICCA_LANG", "en", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()

        // s00 welcome
        tap(app.buttons["v13-s00-continue"], x: tapX)
        // s01 name is required: Next stays disabled until something is typed.
        let nameNext = app.buttons["v13-s01-continue"]
        XCTAssertTrue(nameNext.waitForExistence(timeout: 30), "A single normal welcome tap must advance to the name step")
        XCTAssertFalse(nameNext.isEnabled, "Name must be required")
        enter("Dais", into: app.textFields["v13-s01-input"])
        tap(nameNext, x: tapX)

        // s02 notification priming asks the OS once on a fresh install.
        tap(app.buttons["v13-s02-continue"], x: tapX)
        let springboard = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let deny = springboard.buttons.matching(NSPredicate(format: "label IN %@", ["Don't Allow", "Don’t Allow"])).firstMatch
        XCTAssertTrue(deny.waitForExistence(timeout: 10), "Fresh install must request notification permission")
        tap(deny, x: 0.5)

        // s03-s04 are optional; s05-s09 must require a selection.
        choose(answers.age, step: 3, required: false, in: app, x: tapX)
        choose(answers.gender, step: 4, required: false, in: app, x: tapX)
        choose(answers.sleepHours, step: 5, required: true, in: app, x: tapX)
        choose(answers.morning, step: 6, required: true, in: app, x: tapX)
        choose(answers.overwhelm, step: 7, required: true, in: app, x: tapX)
        choose(answers.support, step: 8, required: true, in: app, x: tapX)
        choose(answers.routine, step: 9, required: true, in: app, x: tapX)

        // s10-s14 Big Five scenarios, ids v13-scn-scn_<trait>-<trait><index>.
        for (offset, trait) in ["e", "a", "c", "n", "o"].enumerated() {
            let element = app.buttons["v13-scn-scn_\(trait)-\(trait)\(answers.scenario)"]
            let next = app.buttons[String(format: "v13-s%02d-continue", 10 + offset)]
            XCTAssertTrue(next.waitForExistence(timeout: 30))
            XCTAssertFalse(next.isEnabled, "Scenario \(trait) must require a selection")
            expose(element, in: app)
            tap(element, x: tapX)
            tap(next, x: tapX)
        }

        // s15 goal is optional: an empty goal must still continue.
        let goalNext = app.buttons["v13-s15-continue"]
        XCTAssertTrue(goalNext.waitForExistence(timeout: 30))
        if !answers.goal.isEmpty { enter(answers.goal, into: app.textFields["v13-s15-input"]) }
        tap(goalNext, x: tapX)

        // s16 is the real RevenueCat paywall (PaywallFlowContainer). Its container id
        // v13-paywall-real can replace the children's ids, so match id or English label.
        // The paywall opens directly on the real RevenueCat plan cards (plans first).
        XCTAssertFalse(app.buttons["paywall-entry-continue"].exists, "The paywall must open on the plan cards")
        let purchase = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label IN %@", "paywall-plan-cta",
                                                        ["Start For Free", "Subscribe", "Unlock lifetime"])).firstMatch
        XCTAssertTrue(purchase.waitForExistence(timeout: 60), "Configured paywall products must load")
        XCTAssertTrue(purchase.isEnabled, "An unloaded product is not a passing gate")
        tap(button(in: app, id: "paywall-close-button", label: "Close"), x: 0.5)

        // Closing the paywall finishes onboarding without a purchase; AI consent comes before the first chat.
        let agree = button(in: app, id: "v13-consent-agree", label: "Agree and start")
        expose(agree, in: app)
        tap(agree, x: tapX)
        XCTAssertTrue(app.descendants(matching: .any).matching(identifier: "v13-chat-input").firstMatch.waitForExistence(timeout: 20),
                      "Consent must open the chat home")
        XCTAssertFalse(app.buttons["paywall-close-button"].exists)
        XCTAssertFalse(app.buttons["v13-s00-continue"].exists)
        XCTAssertFalse(app.descendants(matching: .any).matching(identifier: "v13-consent").firstMatch.exists)
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "completed-onboarding-tap-x-\(tapX)"
        screenshot.lifetime = .keepAlways
        add(screenshot)

        app.terminate()
        app.launchArguments = ["-ANICCA_LANG", "en", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        XCTAssertTrue(app.descendants(matching: .any).matching(identifier: "v13-chat-input").firstMatch.waitForExistence(timeout: 20),
                      "Completion and consent must persist across a normal relaunch")
        XCTAssertFalse(app.buttons["paywall-close-button"].exists)
        XCTAssertFalse(app.buttons["v13-s00-continue"].exists)
        XCTAssertFalse(app.descendants(matching: .any).matching(identifier: "v13-consent").firstMatch.exists)
    }

    @MainActor
    private func choose(_ option: String, step: Int, required: Bool, in app: XCUIApplication, x: CGFloat) {
        let next = app.buttons[String(format: "v13-s%02d-continue", step)]
        XCTAssertTrue(next.waitForExistence(timeout: 30), "Missing step \(step)")
        if required { XCTAssertFalse(next.isEnabled, "Step \(step) must require a selection") }
        let element = app.buttons["v13-choice-\(option)"]
        expose(element, in: app)
        tap(element, x: x)
        let enabled = XCTNSPredicateExpectation(predicate: NSPredicate(format: "enabled == true"), object: next)
        XCTAssertEqual(XCTWaiter.wait(for: [enabled], timeout: 5), .completed,
                       "A single normal tap must select \(option) and enable Next")
        tap(next, x: x)
    }

    /// The button by its own id, or by its English label where a container's id
    /// (v13-paywall-real, v13-consent) has replaced the button's own id.
    @MainActor
    private func button(in app: XCUIApplication, id: String, label: String) -> XCUIElement {
        app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@", id, label)).firstMatch
    }

    @MainActor
    private func enter(_ text: String, into field: XCUIElement) {
        XCTAssertTrue(field.waitForExistence(timeout: 30), "Missing \(field)")
        field.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        field.typeText(text)
    }

    @MainActor
    private func expose(_ element: XCUIElement, in app: XCUIApplication) {
        XCTAssertTrue(element.waitForExistence(timeout: 30), "Missing \(element.identifier)")
        // Require the entire row inside the viewport; scroll only to expose it, never to repeat a tap.
        for scrollAttempt in 0...8 {
            let row = element.frame
            if !row.isEmpty && app.frame.contains(row) && element.isHittable { return }
            guard scrollAttempt < 8 else {
                let screenshot = XCTAttachment(screenshot: app.screenshot())
                screenshot.name = "unexposed-\(element.identifier)"
                screenshot.lifetime = .keepAlways
                add(screenshot)
                XCTFail("Could not expose the complete row: \(element.identifier); row=\(row), hittable=\(element.isHittable)")
                return
            }
            let scroll = app.scrollViews.firstMatch
            if row.midY < app.frame.midY { scroll.swipeDown() } else { scroll.swipeUp() }
        }
    }

    @MainActor
    private func tap(_ element: XCUIElement, x: CGFloat, captureFailure: Bool = true,
                     file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertTrue(element.waitForExistence(timeout: 30), "Missing \(element)", file: file, line: line)
        // The cold simulator in run 44509771791 computed a valid hit point,
        // then the 10s outer waiter interrupted the next AX query. Avoid the
        // element-backed predicate's diagnostic description work during polling
        // and allow the same 30s readiness budget as waitForExistence above.
        let ready = NSPredicate { _, _ in
            element.exists && element.isEnabled && element.isHittable
        }
        let expectation = XCTNSPredicateExpectation(predicate: ready, object: nil)
        guard XCTWaiter.wait(for: [expectation], timeout: 30) == .completed else {
            // The real reply can remain visible behind the guest sheet.
            guard captureFailure else {
                XCTFail("Chat CTA never became tappable", file: file, line: line)
                return
            }
            let screenshot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
            screenshot.name = "untappable-cta"
            screenshot.lifetime = .keepAlways
            add(screenshot)
            XCTFail("CTA never became tappable: \(element.debugDescription)", file: file, line: line)
            return
        }
        element.coordinate(withNormalizedOffset: CGVector(dx: x, dy: 0.5)).tap()
    }
}
