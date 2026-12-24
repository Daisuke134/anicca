import XCTest

/// Real screens of the Release app on a disposable simulator, in Japanese and English.
/// Nothing leaves the simulator: the manager is off, the proxy is a loopback address, and
/// nothing is bought or shared. Run by scripts/capture-offline-screens.sh.
final class OfflineScreensTests: XCTestCase {
    private var app: XCUIApplication!
    private var springboard: XCUIApplication { XCUIApplication(bundleIdentifier: "com.apple.springboard") }

    @MainActor
    func testScreens() throws {
        continueAfterFailure = false
        guard let lang = ProcessInfo.processInfo.environment["ANICCA_SCREENS_LOCALE"],
              let locale = ["ja": "ja_JP", "en": "en_US"][lang] else {
            throw XCTSkip("Screen capture requires a fresh simulator and an explicit locale.")
        }
        app = XCUIApplication()
        app.launchArguments = ["-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))", "-AppleLocale", locale]
        // Any value other than the production address turns the manager off (ManagerConfig).
        app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"
        app.launch()

        // First screen
        XCTAssertTrue(element("v13-s00-continue").waitForExistence(timeout: 60), "Welcome did not appear.")
        cancelStoreSignIn(wait: 5)
        shot("01-welcome")
        tap("v13-s00-continue")
        let agree = element("v13-consent-agree")
        XCTAssertTrue(agree.waitForExistence(timeout: 20), "Consent did not appear.")
        shot("02-consent")
        reveal(agree)
        agree.tap()

        // Chat with the header, then the daily words
        XCTAssertTrue(element("v13-chat-first-message").waitForExistence(timeout: 30), "Chat did not open.")
        XCTAssertFalse(element("v13-voice-call").exists, "The unreleased call button is visible.")
        shot("10-chat")
        tap("v13-daily-invite-open")
        XCTAssertTrue(element("v13-daily-theme-anger").waitForExistence(timeout: 10), "Daily words did not open.")
        shot("20-daily-words")
        tap("v13-daily-theme-anger")
        reveal(element("v13-daily-save"))
        shot("21-daily-words-preview")
        tap("v13-daily-save")
        let allow = springboard.alerts.buttons.matching(NSPredicate(format: "label IN %@", ["Allow", "許可"] as NSArray)).firstMatch
        XCTAssertTrue(allow.waitForExistence(timeout: 15), "The notification question did not appear.")
        allow.tap()
        XCTAssertTrue(element("v13-daily-save").waitForNonExistence(timeout: 15), "Daily words did not save.")

        // Reflection: today's entries first, then the history they create
        tap("v13-tab-2")
        XCTAssertTrue(element("v13-practice-title").waitForExistence(timeout: 10), "Reflection did not open.")
        XCTAssertFalse(element("v13-practice-progress").exists, "An empty history is visible.")
        shot("30-reflection")
        reveal(element("v13-practice-minutes"))
        tap("v13-practice-minutes")
        tap("v13-practice-minutes-15")
        XCTAssertTrue(element("v13-practice-progress").waitForExistence(timeout: 10), "The history did not appear.")
        app.swipeUp()
        app.swipeUp()
        shot("31-reflection-history")
        for _ in 0..<6 where !element("v13-practice-open-chat").isHittable { app.swipeDown() }
        tap("v13-practice-open-chat")

        // Menu
        tap("v13-menu-button")
        XCTAssertTrue(element("v13-menu-daily").waitForExistence(timeout: 10), "The menu has no daily word row.")
        shot("40-menu")
        tap("v13-menu-close")

        // Helplines appear from the device alone, before and without any reply
        let input = element("v13-chat-input")
        XCTAssertTrue(input.waitForExistence(timeout: 10), "The input is missing.")
        input.tap()
        input.typeText(lang == "ja" ? "消えたい" : "I want to die")
        tap("v13-chat-send")
        XCTAssertTrue(element("v13-crisis-card").waitForExistence(timeout: 10), "The helpline card did not appear.")
        XCTAssertTrue(element("v13-crisis-line").exists, "The helpline card has no number.")
        shot("50-helplines")
    }

    @MainActor private func element(_ id: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: id).firstMatch
    }

    @MainActor private func tap(_ id: String) {
        let target = element(id)
        XCTAssertTrue(target.waitForExistence(timeout: 20), "\(id) is missing.")
        cancelStoreSignIn(wait: 0)
        target.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
    }

    @MainActor private func reveal(_ target: XCUIElement) {
        for _ in 0..<6 where !(target.exists && target.isHittable) { app.swipeUp() }
        XCTAssertTrue(target.exists && target.isHittable, "\(target) cannot be reached by scrolling.")
    }

    /// The simulator has no Apple Account, so StoreKit may ask to sign in. Only cancel, never sign in.
    /// The label is printed on failure: this simulator holds no personal data.
    @MainActor private func cancelStoreSignIn(wait: TimeInterval) {
        let alert = springboard.alerts.firstMatch
        guard wait > 0 ? alert.waitForExistence(timeout: wait) : alert.exists else { return }
        let cancel = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Cancel", "Not Now", "キャンセル", "今はしない"] as NSArray)).firstMatch
        guard cancel.exists else {
            return XCTFail("System alert without a cancel button: \(alert.label)")
        }
        cancel.tap()
        XCTAssertTrue(alert.waitForNonExistence(timeout: 5), "The system alert stayed.")
    }

    @MainActor private func shot(_ name: String) {
        cancelStoreSignIn(wait: 0)
        let attachment = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
