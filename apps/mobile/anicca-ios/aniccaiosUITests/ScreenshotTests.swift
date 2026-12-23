// UITests/ScreenshotTests.swift
// l.md Bible Step 2: XCTAttachment でスクリーンショット撮影

import XCTest

final class ScreenshotTests: XCTestCase {

    override func setUpWithError() throws {
        continueAfterFailure = false

        // システムアラート（通知許可など）を自動で処理
        addUIInterruptionMonitor(withDescription: "System Alert") { alert in
            let allowButtons = ["Allow", "許可", "OK", "開く", "Open", "キャンセル"]
            for title in allowButtons {
                if alert.buttons[title].exists {
                    alert.buttons[title].tap()
                    return true
                }
            }
            return false
        }
    }

    @MainActor
    func testCaptureScreen1() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--screenshot-screen1"]
        app.launch()

        sleep(5)
        // InterruptionMonitorを発火させるためにタップ（l.md: システムアラート自動処理）
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        sleep(2)

        takeScreenshot(named: "screen1")
    }

    @MainActor
    func testCaptureScreen2() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--screenshot-screen2"]
        app.launch()

        sleep(5)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        sleep(2)

        takeScreenshot(named: "screen2")
    }

    @MainActor
    func testCaptureScreen3() throws {
        let app = XCUIApplication()
        app.launchArguments = ["--screenshot-screen3"]
        app.launch()

        sleep(5)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        sleep(2)

        takeScreenshot(named: "screen3")
    }

    // 標準機能だけで撮影するヘルパー（l.md Bible: SnapshotHelper不使用）
    private func takeScreenshot(named name: String) {
        let screenshot = XCUIScreen.main.screenshot()
        let attachment = XCTAttachment(screenshot: screenshot)
        attachment.name = name
        // これが重要！デフォルトは成功時に削除されてしまう
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}

final class ChatListingTests: XCTestCase {
    @MainActor
    private func cancelPracticeSignInIfNeeded(_ welcome: XCUIElement) {
        #if targetEnvironment(simulator)
        let alerts = XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts
        guard alerts.firstMatch.waitForExistence(timeout: 3) else { return }
        guard alerts.count == 1 else { return XCTFail("Multiple system alerts.") }
        let titles = ["Sign in to Apple Account", "Sign In to Apple Account", "Apple Accountにサインイン",
                      "Sign In to the App Store", "Sign in to the App Store", "App Storeにサインイン"]
        let title = NSPredicate(format: "label IN %@", titles as NSArray)
        // Bind the tap to the matching alert even if SpringBoard replaces it.
        let alert = alerts.matching(title).firstMatch
        let signIn = alert.exists ? alert : alerts.containing(title).firstMatch
        guard signIn.exists else { return XCTFail("Unexpected system alert title.") }
        let buttons = signIn.buttons.matching(NSPredicate(format: "label IN %@", ["Cancel", "キャンセル"] as NSArray))
        guard buttons.count == 1 else { return XCTFail("Expected a single cancel button.") }
        let cancel = buttons.firstMatch
        guard cancel.isHittable else { return XCTFail("Cancel unavailable.") }
        cancel.tap()
        guard signIn.waitForNonExistence(timeout: 5) else { return XCTFail("Sign-in alert remained.") }
        guard !alerts.firstMatch.waitForExistence(timeout: 2) else { return XCTFail("System alert returned.") }
        XCTAssertTrue(welcome.waitForExistence(timeout: 10))
        #else
        XCTFail("Practice capture requires a simulator.")
        #endif
    }

    @MainActor
    func testNewChat() throws {
        continueAfterFailure = false
        guard let lang = ProcessInfo.processInfo.environment["ANICCA_LISTING_LOCALE"] else {
            throw XCTSkip("Listing capture requires a fresh simulator and an explicit locale.")
        }
        let copy: (locale: String, agree: String, prompt: String)
        switch lang {
        case "ja": copy = ("ja_JP", "同意して始める", "同じことを何度も考えちゃう。どうしたらいい？")
        case "en": copy = ("en_US", "Agree and start", "I keep going over the same thing. What can I do?")
        case "es": copy = ("es_ES", "Aceptar y empezar", "Le doy vueltas a lo mismo. ¿Qué puedo hacer?")
        case "fr": copy = ("fr_FR", "Accepter et commencer", "Je rumine sans arrêt. Comment faire ?")
        case "de": copy = ("de_DE", "Zustimmen und starten", "Meine Gedanken kreisen ständig. Was kann ich tun?")
        case "pt-BR": copy = ("pt_BR", "Aceitar e começar", "Fico pensando na mesma coisa. O que posso fazer?")
        default: return XCTFail("Unsupported listing locale")
        }

        let app = XCUIApplication()
        app.launchArguments = ["-uiTesting", "-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))",
                               "-AppleLocale", copy.locale]
        app.launch()

        func element(_ id: String) -> XCUIElement {
            app.descendants(matching: .any).matching(identifier: id).firstMatch
        }
        func tap(_ target: XCUIElement) {
            XCTAssertTrue(target.waitForExistence(timeout: 30))
            target.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        }
        func capture(_ name: String) {
            for id in ["v13-chat-retry", "v13-chat-offline", "v13-chat-typing", "v13-chat-limit"] {
                XCTAssertFalse(element(id).exists, id)
            }
            XCTAssertFalse(element("v13-voice-call").exists)
            XCTAssertFalse(app.alerts.firstMatch.exists)
            let png = XCUIScreen.main.screenshot().pngRepresentation
            let attachment = XCTAttachment(data: png, uniformTypeIdentifier: "public.png")
            attachment.name = name
            attachment.lifetime = .keepAlways
            add(attachment)
        }

        let welcome = app.buttons["v13-s00-continue"]
        let practice = ProcessInfo.processInfo.environment["ANICCA_PRACTICE_CAPTURE"] == "1"
        var appeared = welcome.waitForExistence(timeout: 30)
        if practice {
            XCTAssertEqual(lang, "ja")
            cancelPracticeSignInIfNeeded(welcome)
            appeared = welcome.exists
        }
        if XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists {
            return XCTFail("System alert visible.")
        }
        if app.alerts.firstMatch.exists {
            return XCTFail("App alert visible.")
        }
        guard appeared else {
            return XCTFail("Welcome button did not appear.")
        }
        let frame = welcome.frame
        guard !frame.isEmpty, app.frame.contains(frame) else {
            return XCTFail("Welcome button is not fully on screen.")
        }
        // Match the normal onboarding tap without describing the element during polling.
        let ready = NSPredicate { _, _ in
            welcome.exists && welcome.isEnabled && welcome.isHittable
        }
        let expectation = XCTNSPredicateExpectation(predicate: ready, object: nil)
        guard XCTWaiter.wait(for: [expectation], timeout: 30) == .completed else {
            return XCTFail("Welcome button was not ready for a tap.")
        }
        welcome.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        let agree = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@",
                                                     "v13-consent-agree", copy.agree)).firstMatch
        XCTAssertTrue(agree.waitForExistence(timeout: 20))
        XCTAssertEqual(agree.label, copy.agree)
        tap(agree)

        let composer = element("v13-chat-input")
        let replies = app.descendants(matching: .any).matching(identifier: "v13-chat-reply")
        XCTAssertTrue(element("v13-chat-first-message").waitForExistence(timeout: 30))
        XCTAssertTrue(composer.waitForExistence(timeout: 10))
        XCTAssertEqual(replies.count, 0)
        if practice {
            let tab = app.buttons["v13-tab-2"]
            XCTAssertTrue(tab.wait(for: \.isHittable, toEqual: true, timeout: 10))
            XCTAssertEqual(tab.label, "振り返り")
            tab.tap()
            XCTAssertTrue(element("v13-practice-precept-0").wait(for: \.isHittable, toEqual: true, timeout: 10))
            XCTAssertTrue(element("v13-practice-date").exists)
            XCTAssertFalse(XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists)
            capture("practice-precepts")

            app.swipeUp()
            XCTAssertTrue(element("v13-practice-minutes").wait(for: \.isHittable, toEqual: true, timeout: 10))
            func visibleCounter(_ label: String) -> Bool {
                let row = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", label)).firstMatch
                return row.exists && !row.frame.isEmpty && app.frame.contains(row.frame)
            }
            XCTAssertTrue(visibleCounter("善行（回）"))
            XCTAssertTrue(visibleCounter("瞑想（分）"))
            XCTAssertFalse(XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists)
            capture("practice-counters")
            return
        }
        capture("15-chat-landing")

        tap(composer)
        composer.typeText(copy.prompt)
        tap(app.buttons["v13-chat-dismiss-keyboard"])
        let send = app.buttons["v13-chat-send"]
        guard composer.value as? String == copy.prompt else {
            return XCTFail("The composed question did not match the listing locale.")
        }
        tap(send)
        let sent = app.staticTexts.matching(NSPredicate(format: "label == %@", copy.prompt))
        XCTAssertTrue(sent.firstMatch.waitForExistence(timeout: 15))
        guard replies.firstMatch.waitForExistence(timeout: 45) else {
            // The listing job reports only the source line. Keep each failure on its own line.
            if app.alerts.firstMatch.exists { return XCTFail("Alert visible.") }
            if element("v13-chat-retry").exists || element("v13-chat-offline").exists {
                return XCTFail("Retry offered.")
            }
            if element("v13-chat-typing").exists { return XCTFail("Still typing.") }
            if element("v13-chat-limit").exists { return XCTFail("Limit visible.") }
            let quiet = ["既読・いまは見守ります", "Read · giving you space", "Leído · Te doy tu espacio",
                         "Lu · Je te laisse un peu de temps", "Gelesen · Ich lasse dir Zeit", "Lido · Vou te dar um tempo"]
            if app.staticTexts.matching(NSPredicate(format: "label IN %@", quiet as NSArray)).firstMatch.exists {
                return XCTFail("Quiet status visible.")
            }
            return XCTFail("Reply missing without a known status.")
        }
        XCTAssertEqual(sent.count, 1)
        XCTAssertEqual(replies.count, 1)
        XCTAssertFalse(replies.firstMatch.label.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty)
        XCTAssertFalse(send.exists)
        capture("16b-chat-reply")

        tap(app.buttons["v13-menu-button"])
        tap(app.buttons["v13-menu-close"])
        XCTAssertTrue(app.buttons["v13-gift"].wait(for: \.isHittable, toEqual: true, timeout: 10))
        tap(app.buttons["v13-gift"])
        XCTAssertTrue(element("v13-growth-share").waitForExistence(timeout: 10))
    }
}
