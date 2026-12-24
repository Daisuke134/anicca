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
    private func cancelListingSignInIfNeeded(_ app: XCUIApplication, strictQA: Bool) {
        #if targetEnvironment(simulator)
        let alerts = XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts
        guard alerts.firstMatch.waitForExistence(timeout: 3) else { return }
        guard !app.alerts.firstMatch.exists else { return XCTFail("App alert visible.") }
        guard alerts.count == 1 else { return XCTFail("Multiple system alerts.") }
        let titles = ["Sign in to Apple Account", "Sign In to Apple Account", "Apple Accountにサインイン",
                      "Sign In to the App Store", "Sign in to the App Store", "App Storeにサインイン"]
        let title = NSPredicate(format: "label IN %@", titles as NSArray)
        // Bind the tap to the matching alert even if SpringBoard replaces it.
        // On disposable offline QA only, an alert's accessible root can combine
        // a recognized title and body. Bind the tap to the exact title + newline.
        // Never match a substring or accept an unknown title.
        var signIn = alerts.matching(title).firstMatch
        if strictQA && !signIn.exists,
           let firstLine = alerts.firstMatch.label.split(whereSeparator: \.isNewline).first.map(String.init),
           titles.contains(firstLine) {
            let composite = alerts.matching(NSPredicate(format: "label BEGINSWITH %@", firstLine + "\n"))
            if composite.count == 1 { signIn = composite.firstMatch }
        }
        guard signIn.exists else {
            diagnoseUnexpectedListingAlert(alerts.firstMatch)
            return
        }
        let buttons = signIn.buttons.matching(NSPredicate(format: "label IN %@", ["Cancel", "キャンセル"] as NSArray))
        if strictQA {
            let login = signIn.buttons.matching(NSPredicate(format: "label IN %@", ["Sign In", "Sign in", "サインイン"] as NSArray))
            guard signIn.buttons.count == 2, buttons.count == 1, login.count == 1,
                  alerts.count == 1, !app.alerts.firstMatch.exists else {
                return XCTFail("Recognized title, unexpected button topology.")
            }
        }
        guard buttons.count == 1 else { return XCTFail("Expected a single cancel button.") }
        let cancel = buttons.firstMatch
        guard cancel.isHittable else { return XCTFail("Cancel unavailable.") }
        cancel.tap()
        guard signIn.waitForNonExistence(timeout: 5) else { return XCTFail("Sign-in alert remained.") }
        guard !alerts.firstMatch.waitForExistence(timeout: 2) else { return XCTFail("System alert returned.") }
        #else
        XCTFail("Listing capture requires a simulator.")
        #endif
    }

    // Fixed diagnostic categories only; no arbitrary dialog acceptance, raw text,
    // screenshot, or tap. The runner publishes the assertion source line only.
    @MainActor
    private func diagnoseUnexpectedListingAlert(_ alert: XCUIElement) {
        let accountTitles = ["Sign in to Apple Account", "Sign In to Apple Account", "Apple Accountにサインイン"]
        let storeTitles = ["Sign In to the App Store", "Sign in to the App Store", "App Storeにサインイン"]
        let legacyAccountTitles = ["Sign In to Apple ID", "Sign in to Apple ID", "Apple IDにサインイン",
                                   "Apple ID Verification", "Apple IDの確認"]
        let legacyStoreTitles = ["Sign In to iTunes Store", "Sign in to iTunes Store", "iTunes Storeにサインイン"]
        let signInRequiredTitles = ["Sign In Required", "Sign-in Required", "サインインが必要です"]
        func childHas(_ titles: [String]) -> Bool {
            alert.staticTexts.matching(NSPredicate(format: "label IN %@", titles as NSArray)).count > 0
        }
        if childHas(accountTitles) { return XCTFail("Diagnostic category: known account child title.") }
        if childHas(storeTitles) { return XCTFail("Diagnostic category: known store child title.") }
        if legacyAccountTitles.contains(alert.label) { return XCTFail("Diagnostic category: legacy account root title.") }
        if legacyStoreTitles.contains(alert.label) { return XCTFail("Diagnostic category: legacy store root title.") }
        if signInRequiredTitles.contains(alert.label) { return XCTFail("Diagnostic category: sign-in-required root title.") }
        if childHas(legacyAccountTitles) { return XCTFail("Diagnostic category: legacy account child title.") }
        if childHas(legacyStoreTitles) { return XCTFail("Diagnostic category: legacy store child title.") }
        if childHas(signInRequiredTitles) { return XCTFail("Diagnostic category: sign-in-required child title.") }
        if alert.label.isEmpty { return XCTFail("Diagnostic category: empty root title.") }
        // Topology only. No unknown label or screenshot leaves the simulator.
        let cancelCount = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Cancel", "キャンセル"] as NSArray)).count
        let signInCount = alert.buttons.matching(NSPredicate(format: "label IN %@", ["Sign In", "Sign in", "サインイン"] as NSArray)).count
        let okCount = alert.buttons.matching(NSPredicate(format: "label IN %@", ["OK"] as NSArray)).count
        if alert.buttons.count == 2, cancelCount == 1, signInCount == 1 {
            return XCTFail("Diagnostic topology: unknown title with sign-in pair; no action.")
        }
        if alert.buttons.count == 1, okCount == 1 {
            return XCTFail("Diagnostic topology: unknown title with single OK; no action.")
        }
        return XCTFail("Diagnostic category: unrecognized system alert; no action.")
    }

    @MainActor
    func testNewChat() throws {
        continueAfterFailure = false
        guard let lang = ProcessInfo.processInfo.environment["ANICCA_LISTING_LOCALE"] else {
            throw XCTSkip("Listing capture requires a fresh simulator and an explicit locale.")
        }
        let mode = ProcessInfo.processInfo.environment["ANICCA_LISTING_MODE"] ?? "reply"
        guard ["reply", "no-send"].contains(mode), mode != "no-send" || ["ja", "en"].contains(lang) else { return XCTFail("Unsupported listing mode.") }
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
        app.launchArguments = ["-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))",
                               "-AppleLocale", copy.locale]
        if mode == "no-send" {
            // Use the shipped ManagerConfig fail-closed path in disposable simulator only.
            // No UI_TEST_DEVICE_ID shared backend identity; no fabricated responses.
            app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-gallery-no-manager"
        } else {
            app.launchArguments.insert("-uiTesting", at: 0)
        }
        func stage(_ name: String) {
            guard mode == "no-send" else { return }
            // Fixed markers carry no text, screenshots or account data.
            let attachment = XCTAttachment(string: "qa")
            attachment.name = "qa-stage-" + name
            attachment.lifetime = .keepAlways
            add(attachment)
        }
        stage("before-launch")
        app.launch()
        stage("launched")
        if mode == "no-send" {
            // One bounded wait for the actual entry screen OR a system alert.
            // The same single strict startup guard handles only recognized sign-in.
            let ready = NSPredicate { _, _ in
                app.buttons["v13-s00-continue"].exists ||
                XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists
            }
            let startup = XCTNSPredicateExpectation(predicate: ready, object: nil)
            guard XCTWaiter.wait(for: [startup], timeout: 40) == .completed else {
                return XCTFail("Startup screen or system alert unavailable.")
            }
        }
        stage("startup-ready")
        cancelListingSignInIfNeeded(app, strictQA: mode == "no-send")
        stage("startup-clear")
        func alertsClear() -> Bool {
            !app.alerts.firstMatch.exists &&
                !XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts.firstMatch.exists
        }
        func element(_ id: String) -> XCUIElement {
            app.descendants(matching: .any).matching(identifier: id).firstMatch
        }
        func tap(_ target: XCUIElement) {
            XCTAssertTrue(target.waitForExistence(timeout: 30))
            guard alertsClear() else { return XCTFail("Alert before tap.") }
            if mode == "no-send" {
                guard target.wait(for: \.isHittable, toEqual: true, timeout: 5), alertsClear() else {
                    return XCTFail("QA control not hittable.")
                }
            }
            target.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        }
        func capture(_ name: String) {
            for id in ["v13-chat-retry", "v13-chat-offline", "v13-chat-typing", "v13-chat-limit"] {
                XCTAssertFalse(element(id).exists, id)
            }
            XCTAssertFalse(element("v13-voice-call").exists)
            guard alertsClear() else { return XCTFail("Alert before capture.") }
            let png = XCUIScreen.main.screenshot().pngRepresentation
            guard alertsClear() else { return XCTFail("Alert during capture.") }
            let attachment = XCTAttachment(data: png, uniformTypeIdentifier: "public.png")
            attachment.name = name
            attachment.lifetime = .keepAlways
            add(attachment)
            stage("captured-" + name)
        }

        let welcome = app.buttons["v13-s00-continue"]
        let appeared = welcome.waitForExistence(timeout: 30)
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
        guard XCTWaiter.wait(for: [expectation], timeout: 30) == .completed, alertsClear() else {
            return XCTFail("Welcome button was not ready for a tap.")
        }
        if mode == "no-send" { capture("01-welcome") }
        welcome.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        stage("welcome-tapped")
        let agree = app.buttons.matching(NSPredicate(format: "identifier == %@ OR label == %@",
                                                     "v13-consent-agree", copy.agree)).firstMatch
        XCTAssertTrue(agree.waitForExistence(timeout: 20))
        XCTAssertEqual(agree.label, copy.agree)
        guard alertsClear() else { return XCTFail("Alert before consent.") }
        if !agree.isHittable {
            app.scrollViews.firstMatch.swipeUp()
        }
        guard agree.wait(for: \.isHittable, toEqual: true, timeout: 5),
              agree.isEnabled, alertsClear() else {
            return XCTFail("Consent button unavailable.")
        }
        agree.tap()
        stage("consent-tapped")

        let composer = element("v13-chat-input")
        let replies = app.descendants(matching: .any).matching(identifier: "v13-chat-reply")
        XCTAssertTrue(element("v13-chat-first-message").waitForExistence(timeout: 30))
        XCTAssertTrue(composer.waitForExistence(timeout: 10))
        XCTAssertEqual(replies.count, 0)
        capture("15-chat-landing")
        if mode == "no-send", ProcessInfo.processInfo.environment["ANICCA_LISTING_INTERVIEW_ONLY"] == "1" {
            tap(element("v13-tab-1"))
            XCTAssertTrue(element("v13-ivtab-start").waitForExistence(timeout: 10))
            capture("20-interview")
            return
        }

        if mode == "reply" {
            tap(composer)
            guard alertsClear() else { return XCTFail("Alert before typing.") }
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
        }

        if mode == "no-send" {
            tap(element("v13-tab-2"))
            XCTAssertTrue(element("v13-practice-title").waitForExistence(timeout: 10))
            XCTAssertTrue(element("v13-practice-date").waitForExistence(timeout: 10))
            capture("17-reflection")
            // Only the disposable simulator's local practice log. No prompt or share is sent.
            tap(element("v13-practice-minutes"))
            XCTAssertTrue(element("v13-practice-minutes-15").waitForExistence(timeout: 10))
            tap(element("v13-practice-minutes-15"))
            XCTAssertTrue(element("v13-practice-title").waitForExistence(timeout: 10))
            let updatedLabel = lang == "ja" ? "この日の瞑想の合計を変更" : "Change daily meditation total"
            XCTAssertTrue(element("v13-practice-minutes").wait(for: \.label, toEqual: updatedLabel, timeout: 10))
            capture("17b-practice-detail")
            tap(element("v13-practice-open-chat"))
            XCTAssertTrue(composer.waitForExistence(timeout: 10))
        }

        tap(app.buttons["v13-menu-button"])
        if mode == "no-send" {
            XCTAssertTrue(element("v13-menu-proactive").waitForExistence(timeout: 10))
            capture("18-menu")
        }
        tap(app.buttons["v13-menu-close"])
        XCTAssertTrue(app.buttons["v13-gift"].wait(for: \.isHittable, toEqual: true, timeout: 10))
        tap(app.buttons["v13-gift"])
        XCTAssertTrue(element("v13-growth-share").waitForExistence(timeout: 10))
        if mode == "no-send" {
            capture("19-share")
            // Landing only: do not press Start or answer any question.
            tap(element("v13-tab-1"))
            XCTAssertTrue(element("v13-ivtab-start").waitForExistence(timeout: 10))
            capture("20-interview")
        }
    }
}
