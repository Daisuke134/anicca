// UITests/ScreenshotTests.swift
// l.md Bible Step 2: XCTAttachment でスクリーンショット撮影

import XCTest

/// The first minute as a person goes through it: two breaths, two answers, "No, thank you" to the plans.
/// Ends on the consent screen. Ids come from V13/Elder/ and Onboarding/PaywallIntroSteps.swift.
@MainActor
enum ElderFirstMinute {
    static func pass(_ app: XCUIApplication, seen: (String) -> Void = { _ in },
                     file: StaticString = #filePath, line: UInt = #line) {
        func wait(_ id: String, _ seconds: TimeInterval = 30) -> XCUIElement {
            let button = app.buttons.matching(identifier: id).firstMatch
            XCTAssertTrue(button.waitForExistence(timeout: seconds), "Missing \(id)", file: file, line: line)
            return button
        }
        func press(_ button: XCUIElement) {
            button.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        }
        // The words move on by themselves, so wait for the last line instead of racing it.
        press(wait("elder-next", 60))
        press(wait("elder-next"))
        let worry = wait("elder-pick-none")
        seen("worry")
        press(worry)
        press(wait("elder-next", 60))
        press(wait("elder-pick-never"))
        press(wait("elder-next"))
        press(wait("elder-next"))
        let free = wait("paywall-entry-free")
        seen("path")
        press(free)
    }
}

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
    private func cancelListingSignInIfNeeded(_ app: XCUIApplication) {
        #if targetEnvironment(simulator)
        let alerts = XCUIApplication(bundleIdentifier: "com.apple.springboard").alerts
        guard alerts.firstMatch.waitForExistence(timeout: 3) else { return }
        guard !app.alerts.firstMatch.exists else { return XCTFail("App alert visible.") }
        guard alerts.count == 1 else { return XCTFail("Multiple system alerts.") }
        let titles = ["Sign in to Apple Account", "Sign In to Apple Account", "Apple Accountにサインイン",
                      "Sign In to the App Store", "Sign in to the App Store", "App Storeにサインイン"]
        let title = NSPredicate(format: "label IN %@", titles as NSArray)
        // Bind the tap to the matching alert even if SpringBoard replaces it.
        let signIn = alerts.matching(title).firstMatch
        guard signIn.exists else { return XCTFail("Unexpected system alert title.") }
        let buttons = signIn.buttons.matching(NSPredicate(format: "label IN %@", ["Cancel", "キャンセル"] as NSArray))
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
        }

        let appeared = element("elder-words").waitForExistence(timeout: 60)
        if appeared { cancelListingSignInIfNeeded(app) }
        guard alertsClear() else { return XCTFail("Alert visible.") }
        guard appeared else { return XCTFail("The elder did not appear.") }
        ElderFirstMinute.pass(app)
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

        tap(element("elder-talk"))
        let composer = element("v13-chat-input")
        let replies = app.descendants(matching: .any).matching(identifier: "v13-chat-reply")
        XCTAssertTrue(element("v13-chat-first-message").waitForExistence(timeout: 30))
        XCTAssertTrue(composer.waitForExistence(timeout: 10))
        XCTAssertEqual(replies.count, 0)
        capture("15-chat-landing")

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

        tap(app.buttons["v13-menu-button"])
        tap(app.buttons["v13-menu-close"])
        XCTAssertTrue(app.buttons["v13-gift"].wait(for: \.isHittable, toEqual: true, timeout: 10))
        tap(app.buttons["v13-gift"])
        XCTAssertTrue(element("v13-growth-share").waitForExistence(timeout: 10))
    }
}


/// Real screens of the Release app on a disposable simulator, in Japanese and English.
/// QA manager is off, the proxy is loopback, no account login, prompt, notification grant, purchase or share. Run by scripts/capture-offline-screens.sh.
final class OfflineScreensTests: XCTestCase {
    private var app: XCUIApplication!
    private var springboard: XCUIApplication { XCUIApplication(bundleIdentifier: "com.apple.springboard") }

    /// What the phone showed when a check failed. The app has no account and no server here, so nothing private is in it.
    @MainActor override func tearDown() async throws {
        guard let app, testRun?.hasSucceeded == false else { return }
        let screen = XCTAttachment(data: XCUIScreen.main.screenshot().pngRepresentation, uniformTypeIdentifier: "public.png")
        screen.name = "failure-screen"
        let tree = XCTAttachment(string: "state \(app.state.rawValue)\n" + (app.state == .runningForeground ? app.debugDescription : ""))
        tree.name = "failure-tree"
        for item in [screen, tree] {
            item.lifetime = .keepAlways
            add(item)
        }
    }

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

        // First minute: two breaths, two answers, the path before any price
        XCTAssertTrue(element("elder-words").waitForExistence(timeout: 60), "The elder did not appear.")
        cancelStoreSignIn()
        shot("01-welcome")
        ElderFirstMinute.pass(app) { name in shot(name == "worry" ? "03-worry" : "04-path") }
        let agree = element("v13-consent-agree")
        XCTAssertTrue(agree.waitForExistence(timeout: 30), "Consent did not appear.")
        shot("02-consent")
        reveal(agree)
        tapElement(agree)

        // The elder's room, then each practice that opens from it
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 30), "The elder's room did not open.")
        shot("05-home")
        tap("elder-tile-aware")
        shot("06-noticed")
        tap("elder-tile-deed")
        XCTAssertTrue(element("elder-deed-another").waitForExistence(timeout: 10), "The good deed did not open.")
        shot("07-deed")
        tap("elder-deed-later")
        tap("elder-next")
        tap("elder-jar")
        XCTAssertTrue(element("elder-close").waitForExistence(timeout: 10), "The jar did not open.")
        shot("08-jar")
        tap("elder-close")
        tap("elder-tile-sit")
        XCTAssertTrue(element("elder-sit-stop").waitForExistence(timeout: 20), "The sit did not start.")
        shot("09-sit")
        tap("elder-sit-stop")
        tap("elder-next")
        tap("elder-close")   // every practice ends at the water jar
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 15), "Stopping the sit did not lead home.")
        tap("elder-talk")

        // Chat with the header
        XCTAssertTrue(element("v13-chat-first-message").waitForExistence(timeout: 30), "Chat did not open.")
        XCTAssertFalse(element("v13-voice-call").exists, "The unreleased call button is visible.")
        shot("10-chat")

        // Menu
        tap("v13-menu-button")
        XCTAssertTrue(element("v13-menu-daily").waitForExistence(timeout: 10), "The menu has no daily word row.")
        shot("40-menu")
        tap("v13-menu-close")
        XCTAssertTrue(element("v13-menu-close").waitForNonExistence(timeout: 10), "The menu did not close.")

        // Interview: the first question only. Nothing is answered, saved or synced.
        tap("v13-tab-1")
        XCTAssertTrue(element("v13-ivtab-start").waitForExistence(timeout: 10), "Interview did not open.")
        shot("50-interview")
        tap("v13-ivtab-start")
        XCTAssertTrue(element("v13-iv-next").waitForExistence(timeout: 10), "The first question did not appear.")
        XCTAssertFalse(element("v13-iv-next").isEnabled, "An answer is already selected.")
        let gauge = app.descendants(matching: .any).matching(NSPredicate(
            format: "label MATCHES %@", (lang == "ja" ? "答えた質問" : "Questions answered") + " [0-9]+/16")).firstMatch
        XCTAssertTrue(gauge.exists, "The answered count is missing.")
        XCTAssertFalse(app.descendants(matching: .any).matching(NSPredicate(
            format: "label CONTAINS %@", lang == "ja" ? "類似度" : "similarity")).firstMatch.exists, "An unmeasured score is shown.")
        shot("51-interview-question")
        tap("v13-iv-exit")
        XCTAssertTrue(element("v13-iv-exit").waitForNonExistence(timeout: 10), "The interview did not close.")

        // Reflection: initial input, then actual local history. No behavior score.
        tap("v13-tab-2")
        XCTAssertTrue(element("v13-practice-title").waitForExistence(timeout: 10), "Reflection did not open.")
        let history = element("v13-practice-progress")
        let recent = element("v13-practice-recent")
        XCTAssertTrue(history.waitForExistence(timeout: 10), "The first noticed breath was not recorded.")
        shot("30-reflection")
        let clearAwareness = button(lang == "ja" ? "記録を消す 気づき" : "Clear entry Moments of awareness")
        reveal(clearAwareness)
        tapElement(clearAwareness)
        XCTAssertTrue(history.waitForNonExistence(timeout: 10), "An empty history is visible.")
        let practiceDays = lang == "ja" ? "実践した日" : "Practice days"
        let reflectionDays = lang == "ja" ? "五戒を振り返った日" : "Days reflecting on the precepts"
        let kindness = lang == "ja" ? "善行の記録（回）" : "Recorded kind acts"
        let meditationDays = lang == "ja" ? "瞑想した日" : "Meditation days"
        let totalMinutes = lang == "ja" ? "瞑想の合計（分）" : "Total meditation minutes"
        let currentStreak = lang == "ja" ? "瞑想の連続日数" : "Current meditation streak"
        let unknown = lang == "ja" ? "未記録" : "Not recorded"

        reveal(element("v13-practice-minutes"))
        tap("v13-practice-minutes")
        tap("v13-practice-minutes-15")
        XCTAssertTrue(history.waitForExistence(timeout: 10), "The history did not appear.")
        reveal(history)
        shot("31-reflection-history")
        reveal(recent)
        shot("32-reflection-calendar")
        reveal(element("v13-practice-open-chat"))
        tap("v13-practice-open-chat")

        // Daily words, without saving
        tap("v13-menu-button")
        tap("v13-menu-daily")
        XCTAssertTrue(element("v13-daily-theme-anger").waitForExistence(timeout: 10), "Daily words did not open.")
        shot("20-daily-words")
        tap("v13-daily-theme-anger")
        reveal(element("v13-daily-save"))
        shot("21-daily-words-preview")
        reveal(element("v13-daily-close"))
        tap("v13-daily-close")
        XCTAssertTrue(element("v13-daily").waitForNonExistence(timeout: 15), "Daily preview did not close.")
        tap("v13-menu-close")
        XCTAssertTrue(element("v13-menu-close").waitForNonExistence(timeout: 10), "The menu did not close.")

        // Every picture is taken. Now check that the history counts only what was entered.
        tap("v13-tab-2")
        XCTAssertTrue(history.waitForExistence(timeout: 10), "The history was lost after leaving the tab.")
        XCTAssertTrue(metric(practiceDays, "1"), "Practice day count mismatch.")
        XCTAssertTrue(metric(meditationDays, "1"), "Meditation days mismatch.")
        XCTAssertTrue(metric(totalMinutes, "15"), "Meditation minutes mismatch.")
        XCTAssertTrue(metric(currentStreak, "1"), "Meditation streak mismatch.")
        var calendar = Calendar(identifier: .gregorian)
        calendar.timeZone = .current
        let formatter = DateFormatter()
        formatter.calendar = calendar
        formatter.timeZone = calendar.timeZone
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd"
        let today = Date()
        for offset in -6...0 {
            guard let date = calendar.date(byAdding: .day, value: offset, to: today) else {
                return XCTFail("Cannot derive seven local dates.")
            }
            let key = formatter.string(from: date)
            let day = app.descendants(matching: .any).matching(NSPredicate(format: "label == %@", key)).firstMatch
            XCTAssertTrue(day.exists, "A calendar day is missing.")
        }

        // Explicit zero is a real local entry but is not a practiced day.
        reveal(element("v13-practice-minutes"))
        tap("v13-practice-minutes")
        tap("v13-practice-minutes-0")
        XCTAssertTrue(history.waitForNonExistence(timeout: 10), "Zero incorrectly counted as practice.")
        let clearMeditation = button(lang == "ja" ? "記録を消す 瞑想" : "Clear entry Meditation")
        reveal(clearMeditation)
        tapElement(clearMeditation)
        let setLabel = lang == "ja" ? "この日の瞑想の合計を設定" : "Set daily meditation total"
        XCTAssertTrue(element("v13-practice-minutes").wait(for: \.label, toEqual: setLabel, timeout: 10), "Clear did not restore unrecorded state.")
        XCTAssertFalse(history.exists, "Cleared history is visible.")

        let precept = element("v13-practice-precept-0")
        reveal(precept)
        tapElement(precept)
        tapElement(app.buttons[lang == "ja" ? "難しかった" : "It was hard"])
        XCTAssertTrue(history.waitForExistence(timeout: 10), "Reflecting on difficulty did not count.")
        reveal(history)
        XCTAssertTrue(metric(reflectionDays, "1"), "Reflection day count mismatch.")
        XCTAssertTrue(metric(practiceDays, "1"), "Practice day count mismatch after reflection.")
        reveal(precept)
        tapElement(precept)
        tapElement(app.buttons[unknown])
        XCTAssertTrue(history.waitForNonExistence(timeout: 10), "Cleared precept counted as practice.")

        let plus = button(lang == "ja" ? "善行" : "Kind acts", plus: true)
        reveal(plus)
        tapElement(plus)
        XCTAssertTrue(history.waitForExistence(timeout: 10), "Kindness did not count.")
        reveal(history)
        XCTAssertTrue(metric(kindness, "1"), "Kindness count mismatch.")
        XCTAssertTrue(metric(practiceDays, "1"), "Practice day count mismatch after kindness.")
        let clear = button(lang == "ja" ? "記録を消す 善行" : "Clear entry Kind acts")
        reveal(clear)
        tapElement(clear)
        XCTAssertTrue(history.waitForNonExistence(timeout: 10), "Cleared kindness counted as practice.")

        // Back in the elder's room: the five mirrors, one of them hard, and the day's first drop
        tap("v13-tab-0")
        tap("elder-tile-precepts")
        tap("elder-next")
        for index in 0..<5 {
            XCTAssertTrue(element("elder-mirror-kept").waitForExistence(timeout: 10), "A mirror is missing.")
            if index == 0 { shot("11-precepts") }
            tap(index == 1 ? "elder-mirror-hard" : "elder-mirror-kept")
            tap("elder-next")
        }
        tap("elder-next")
        XCTAssertTrue(element("elder-jar-days").waitForExistence(timeout: 10), "The mirrors did not lead to the jar.")
        XCTAssertTrue(element("elder-jar-days").label.hasSuffix(" 1"), "The first drop did not count.")
        shot("12-first-drop")
        tap("elder-close")

        // A good deed done. The jar stays at one drop for one day.
        tap("elder-tile-deed")
        tap("elder-deed-done")
        tap("elder-next")
        XCTAssertTrue(element("elder-jar-days").waitForExistence(timeout: 10), "The deed did not lead to the jar.")
        XCTAssertTrue(element("elder-jar-days").label.hasSuffix(" 1"), "A second practice added a second drop.")
        tap("elder-close")

        // A hard moment: safety first, then home
        tap("elder-hard")
        XCTAssertTrue(element("elder-hard-help").waitForExistence(timeout: 10), "Help is missing.")
        shot("13-hard")
        tap("elder-hard-safe")
        tap("elder-close")

        // What the elder learned, from the menu. Forgetting removes it.
        tap("elder-menu")
        reveal(element("v13-menu-voice"))
        tap("v13-menu-learned")
        XCTAssertTrue(element("elder-forget-hard").waitForExistence(timeout: 10), "The hard precept was not remembered.")
        shot("14-learned")
        tap("elder-forget-hard")
        XCTAssertTrue(element("elder-forget-hard").waitForNonExistence(timeout: 10), "Forgetting did not work.")
        tap("elder-close")

        // The one thing handed over now depends on the hour: a sermon in the morning, a walk or a sit later.
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "The elder's room did not return.")
        if element("elder-main").label == (lang == "ja" ? "聞く" : "Listen") {
            tap("elder-main")
            let end = element("elder-later")
            for _ in 0..<20 where !end.exists {
                let next = element("elder-next").exists ? element("elder-next") : element("elder-skip")
                if next.waitForExistence(timeout: 10) { next.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap() }
                RunLoop.current.run(until: Date().addingTimeInterval(0.6))
            }
            XCTAssertTrue(end.waitForExistence(timeout: 10), "The sermon did not reach its precept.")
            tap("elder-later")
            tap("elder-close")
            XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "The sermon did not lead home.")
        }
    }

    @MainActor private func element(_ id: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: id).firstMatch
    }

    /// A button by the start of its spoken name. `plus` picks the one that adds, not the one that subtracts.
    @MainActor private func button(_ start: String, plus: Bool = false) -> XCUIElement {
        app.buttons.matching(plus
            ? NSPredicate(format: "label BEGINSWITH %@ AND label ENDSWITH '1' AND NOT (label CONTAINS '−')", start)
            : NSPredicate(format: "label BEGINSWITH %@", start)).firstMatch
    }

    @MainActor private func alertsClear() -> Bool {
        !app.alerts.firstMatch.exists && !springboard.alerts.firstMatch.exists
    }

    @MainActor private func tap(_ id: String) { tapElement(element(id)) }

    // Never ask for isHittable here: while a view moves, XCTest can fail to compute it and
    // records that as a test failure. Compare positions from snapshots, which only throw.
    @MainActor private func position(_ target: XCUIElement) -> CGRect? {
        guard let frame = try? target.snapshot().frame, !frame.isEmpty else { return nil }
        return frame
    }

    @MainActor private func tapElement(_ target: XCUIElement) {
        guard target.waitForExistence(timeout: 20) else { return XCTFail("Expected control is missing.") }
        guard alertsClear() else { return XCTFail("Unexpected alert before a tap.") }
        var last = position(target)
        for _ in 0..<15 {   // wait until a sheet, menu or tab has stopped moving
            RunLoop.current.run(until: Date().addingTimeInterval(0.3))
            let now = position(target)
            if now != nil, now == last { break }
            last = now
        }
        guard let last, isOnScreen(last) else { return XCTFail("Expected control is off screen.") }
        target.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
    }

    /// The center is on the screen, clear of the status bar and the tab bar when `clear` is set.
    @MainActor private func isOnScreen(_ frame: CGRect, clear: Bool = false) -> Bool {
        let screen = app.frame
        return frame.midX > screen.minX && frame.midX < screen.maxX
            && frame.midY > screen.minY + (clear ? 60 : 0) && frame.midY < screen.maxY - (clear ? 120 : 0)
    }

    /// Scrolls by about a third of the screen, toward the control when its position is known.
    @MainActor private func reveal(_ target: XCUIElement) {
        for _ in 0..<15 {
            let frame = position(target)
            if let frame, isOnScreen(frame, clear: true) { return }
            guard alertsClear() else { return XCTFail("Unexpected alert during scroll.") }
            let below = frame.map { $0.midY > app.frame.midY } ?? true
            let from = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: below ? 0.65 : 0.35))
            let to = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: below ? 0.35 : 0.65))
            from.press(forDuration: 0.05, thenDragTo: to, withVelocity: .default, thenHoldForDuration: 0.1)
        }
        guard let frame = position(target) else { return XCTFail("Expected control is missing after scrolling.") }
        guard isOnScreen(frame) else { return XCTFail("Expected control not reachable by bounded scroll.") }
    }

    /// The number shown on a history row. The text that joins a row's name and number, and the
    /// brackets in the name, depend on the system language, so compare only the name and the digits.
    @MainActor private func metric(_ label: String, _ value: String) -> Bool {
        let name = String(label.prefix { $0 != "（" && $0 != "(" })
        let rows = app.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH %@", name))
            .allElementsBoundByIndex
        guard !rows.isEmpty else { XCTFail("A history row is missing."); return false }
        return rows.contains { row in
            (row.label + (row.value as? String ?? "")).filter { $0.isASCII && $0.isNumber } == value
        }
    }

    // One recognized StoreKit sign-in alert on startup, not a generic dialog handler.
    @MainActor private func cancelStoreSignIn() {
        #if targetEnvironment(simulator)
        let alerts = springboard.alerts
        guard alerts.firstMatch.waitForExistence(timeout: 3) else { return }
        guard alerts.count == 1, !app.alerts.firstMatch.exists else { return XCTFail("Unexpected alert topology.") }
        let titles = ["Sign in to Apple Account", "Sign In to Apple Account", "Apple Accountにサインイン",
                      "Sign In to the App Store", "Sign in to the App Store", "App Storeにサインイン"]
        let exact = NSPredicate(format: "label IN %@", titles as NSArray)
        var signIn = alerts.matching(exact).firstMatch
        if !signIn.exists, let first = alerts.firstMatch.label.split(whereSeparator: \.isNewline).first.map(String.init),
           titles.contains(first) {
            let composite = alerts.matching(NSPredicate(format: "label BEGINSWITH %@", first + "\n"))
            if composite.count == 1 { signIn = composite.firstMatch }
        }
        guard signIn.exists else { return XCTFail("Unknown system alert, no action.") }
        let cancel = signIn.buttons.matching(NSPredicate(format: "label IN %@", ["Cancel", "キャンセル"] as NSArray))
        let login = signIn.buttons.matching(NSPredicate(format: "label IN %@", ["Sign In", "Sign in", "サインイン"] as NSArray))
        guard signIn.buttons.count == 2, cancel.count == 1, login.count == 1, alerts.count == 1,
              !app.alerts.firstMatch.exists, cancel.firstMatch.isHittable else {
            return XCTFail("Unexpected sign-in button topology, no action.")
        }
        cancel.firstMatch.tap()
        guard signIn.waitForNonExistence(timeout: 5), !alerts.firstMatch.waitForExistence(timeout: 2) else {
            return XCTFail("Sign-in alert remained or returned.")
        }
        #else
        XCTFail("Offline QA requires simulator.")
        #endif
    }

    @MainActor private func shot(_ name: String) {
        guard alertsClear() else { return XCTFail("Unexpected alert before capture.") }
        let png = XCUIScreen.main.screenshot().pngRepresentation
        guard alertsClear() else { return XCTFail("Unexpected alert during capture.") }
        let attachment = XCTAttachment(data: png, uniformTypeIdentifier: "public.png")
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
