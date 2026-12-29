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
        // A slow test machine can lose a tap made just as the screen appears. A person would tap again: once more, and the log says so.
        func press(_ button: XCUIElement) {
            let middle = button.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5))
            middle.tap()
            guard !button.waitForNonExistence(timeout: 5) else { return }
            print("elder-second-tap \(button)")
            middle.tap()
        }
        // Nothing starts until the first screen is answered. The walk test has already answered it.
        let start = app.buttons.matching(identifier: "elder-start-voice").firstMatch
        if start.waitForExistence(timeout: 5) { press(start) }
        // The greeting, the breath and the first drop play by themselves, up to the first question.
        let worry = wait("elder-pick-none", 120)
        seen("worry")
        press(worry)
        press(wait("elder-pick-never", 120))
        // A new install is asked once where it heard of the elder. It can be passed by.
        let skip = wait("elder-ask-skip", 60)
        seen("heard")
        press(skip)
        // "Yes, come" asks iOS for notifications. The capture never grants them.
        press(wait("elder-notnow", 60))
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


/// Real screens of the Release app on a disposable simulator, in the selected language.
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

    /// The supported languages, with the words the walk waits for. scripts/tests/test_walk_languages.py keeps them equal to elder-script.json.
    private static let walked: [String: (locale: String, breatheIn: String, breatheOut: String, listen: String, inRow: String)] = [
        "ja": ("ja_JP", "吸って", "吐いて", "聞く", "日つづいた修行"),
        "en": ("en_US", "Breathe in", "And out", "Listen", "days of practice in a row"),
        "es": ("es_ES", "Inspira", "Y suelta el aire", "Escuchar", "días seguidos"),
        "fr": ("fr_FR", "Inspire", "Et expire", "Écouter", "jours de suite"),
        "de": ("de_DE", "Einatmen", "Und ausatmen", "Anhören", "Tage in Folge"),
        "pt-BR": ("pt_BR", "Inspire", "E solte o ar", "Ouvir", "dias seguidos"),
        "ko": ("ko_KR", "들이쉬고", "내쉬고", "법문 읽기", "일 이어진 수행"),
    ]

    @MainActor
    func testScreens() throws {
        continueAfterFailure = false
        // More than fifty screens, with the sermons at their own speed. Xcode stops a test after ten minutes otherwise.
        executionTimeAllowance = 1200
        guard let lang = ProcessInfo.processInfo.environment["ANICCA_SCREENS_LOCALE"],
              let said = Self.walked[lang] else {
            throw XCTSkip("Screen capture requires a fresh simulator and an explicit locale.")
        }
        let locale = said.locale
        app = XCUIApplication()
        app.launchArguments = ["-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))", "-AppleLocale", locale]
        // Any value other than the production address turns the manager off (ManagerConfig).
        app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"
        app.launch()

        // First minute: two breaths, two answers, the path before any price
        XCTAssertTrue(element("elder-words").waitForExistence(timeout: 60), "The elder did not appear.")
        cancelStoreSignIn()
        XCTAssertTrue(element("elder-start-quiet").exists, "The first screen has no silent start.")
        shot("00-start")
        tap("elder-start-voice")
        XCTAssertTrue(element("elder-tile-aware").waitForExistence(timeout: 10), "The elder did not walk in.")
        shot("01-welcome")
        // The elder breathes, then the first drop is counted, with nothing tapped.
        let breath = app.staticTexts.matching(NSPredicate(
            format: "identifier == 'elder-words' AND (label BEGINSWITH %@ OR label BEGINSWITH %@)",
            said.breatheIn, said.breatheOut)).firstMatch
        XCTAssertTrue(breath.waitForExistence(timeout: 90), "The first breath did not start by itself.")
        shot("02-breath")
        let counted = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier == 'elder-tile-aware' AND label ENDSWITH ' 1'")).firstMatch
        XCTAssertTrue(counted.waitForExistence(timeout: 60), "The first breath was not counted.")
        shot("10-drop")
        ElderFirstMinute.pass(app) { name in shot(name == "worry" ? "03-worry" : name == "heard" ? "72-heard" : "04-path") }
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

        // Menu. The elder speaks first: there is no chat to open.
        XCTAssertFalse(element("elder-talk").exists, "The retired chat button is visible.")
        tap("elder-menu")
        XCTAssertTrue(element("v13-menu-daily").waitForExistence(timeout: 10), "The menu has no daily word row.")
        XCTAssertFalse(element("v13-menu-talk").exists, "The retired chat row is visible.")
        for work in ["notice", "fit", "beat", "gong"] {
            XCTAssertTrue(element("v13-menu-" + work).exists, "A work cannot be started from the menu: \(work)")
        }
        shot("40-menu")

        for gone in ["v13-menu-practice", "v13-menu-interview", "v13-menu-share", "v13-tab-0", "v13-consent"] {
            XCTAssertFalse(element(gone).exists, "A retired screen can still be opened: \(gone)")
        }
        reveal(element("v13-menu-friend"))
        XCTAssertTrue(element("v13-menu-friend").exists, "The invite-a-friend row is missing from the menu.")
        shot("41-friend")

        // Daily words, without saving
        reveal(element("v13-menu-daily"))
        tap("v13-menu-daily")
        XCTAssertTrue(element("v13-daily-ai").waitForExistence(timeout: 10), "Daily words did not open.")
        for id in ["v13-daily-theme-anger", "v13-daily-auto", "v13-daily-count", "v13-daily-time-0"] {
            XCTAssertFalse(element(id).exists, "A new person is asked to choose: \(id)")
        }
        shot("20-daily-words")
        reveal(element("v13-daily-save"))
        shot("21-daily-words-preview")
        reveal(element("v13-daily-close"))
        tap("v13-daily-close")
        XCTAssertTrue(element("v13-daily").waitForNonExistence(timeout: 15), "Daily preview did not close.")
        tap("v13-menu-close")
        XCTAssertTrue(element("v13-menu-close").waitForNonExistence(timeout: 10), "The menu did not close.")

        // Back in the elder's room: the five mirrors, one of them hard, and the day's first drop
        tap("elder-tile-precepts")
        for index in 0..<5 {
            XCTAssertTrue(element("elder-mirror-kept").waitForExistence(timeout: 60), "A mirror is missing.")
            if index == 0 { shot("11-precepts") }
            tap(index == 1 ? "elder-mirror-hard" : "elder-mirror-kept")
            XCTAssertTrue(element("elder-mirror-kept").waitForNonExistence(timeout: 10), "A mirror did not answer.")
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
        reveal(element("v13-menu-learned"))
        tap("v13-menu-learned")
        XCTAssertTrue(element("elder-forget-hard").waitForExistence(timeout: 10), "The hard precept was not remembered.")
        shot("14-learned")
        tap("elder-forget-hard")
        XCTAssertTrue(element("elder-forget-hard").waitForNonExistence(timeout: 10), "Forgetting did not work.")
        tap("elder-close")

        // The noticing work starts from the menu at any time.
        tap("elder-menu")
        reveal(element("v13-menu-notice"))
        tap("v13-menu-notice")
        XCTAssertTrue(element("elder-work-begin").waitForExistence(timeout: 10), "The menu did not open the noticing work.")
        tap("elder-work-later")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "Saying not now did not lead home.")

        // The bell to strike by hand opens after the menu has closed. The first strike of a day offers one minute.
        tap("elder-menu")
        reveal(element("v13-menu-bell"))
        tap("v13-menu-bell")
        XCTAssertTrue(element("one-tap-bell").waitForExistence(timeout: 10), "The menu did not open the bell.")
        shot("87-bell")
        tap("one-tap-bell")
        XCTAssertTrue(element("one-tap-bell-sit").waitForExistence(timeout: 10), "The first strike did not offer one minute.")
        shot("88-bell-first")
        tap("one-tap-bell-first-close")
        tap("one-tap-bell-close")

        // The one thing handed over now depends on the hour: a sermon in the morning, a walk or a sit later.
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "The elder's room did not return.")
        if element("elder-main").label == said.listen {
            tap("elder-main")
            let end = element("elder-main")
            XCTAssertTrue(element("elder-skip").waitForExistence(timeout: 10), "The sermon did not start.")
            for _ in 0..<24 where !end.exists {
                // The skip button turns into the next one when the elder stops speaking. Tap the place, not the button:
                // a button that goes away in the middle of a tap fails the test.
                if let frame = position(element("elder-next")) ?? position(element("elder-skip")) {
                    app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: frame.midX, dy: frame.midY)).tap()
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.6))
            }
            XCTAssertTrue(end.waitForExistence(timeout: 10), "The sermon did not lead home.")
        }

        // Scenes that come days or months later, opened directly (only the test build has this door)
        @MainActor func openScene(_ scene: String) {
            app.terminate()
            app.launchArguments = ["-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))", "-AppleLocale", locale, "-elderScene", scene]
            app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"
            app.launch()
        }
        let later = [("50-path", "elder-next"), ("51-ten", "elder-ten-plan"), ("52-month", "elder-next"),
                     ("53-vessels", "elder-next"), ("54-renew", "elder-renew-stop"), ("55-plans", "paywall-entry-continue"), ("65-begun", "paywall-begun-continue"),
                     ("58-broken", "elder-jar-days"), ("59-mend", "elder-jar-mend"),
                     ("69-rest", "elder-jar-rest"), ("70-seven", "elder-jar-steps"), ("71-times", "elder-times-keep"), ("75-told", "elder-skip"),
                     ("77-stand", "elder-sit-stop"), ("78-notice", "elder-work-begin"), ("80-beat", "elder-work-begin"), ("82-fit", "elder-work-begin"), ("84-gong", "elder-work-begin"),
                     ("66-relief", "elder-relief-skip"), ("68-reliefskip", "elder-relief-skip")]
        for (name, ready) in later {
            let scene = String(name.dropFirst(3))
            openScene(scene)
            XCTAssertTrue(element(ready).waitForExistence(timeout: 60), "The scene did not open: \(scene)")
            shot(name)
            if scene == "broken" {
                // Three days were missed, more than the passes cover: the row is zero, the total stays.
                XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label BEGINSWITH '0' AND label CONTAINS %@", said.inRow)).firstMatch.exists, "The row did not go back to zero.")
                XCTAssertTrue(element("elder-jar-days").label.hasSuffix(" 1"), "The practised days were lost.")
            }
            if scene == "told" {
                // The words made for one person show who wrote them first, and where the story comes from last.
                XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS 'SN 36.6'")).firstMatch.waitForExistence(timeout: 60), "The source of the teaching is not shown.")
                shot("76-told-source")
            }
            let ends = ["notice": "79-notice-end", "beat": "81-beat-end", "fit": "83-fit-end", "gong": "85-gong-end"]
            if let end = ends[scene] {
                // One tap, then stop: the counts are shown even when the work was short.
                tap("elder-work-begin")
                XCTAssertTrue(element("elder-work-tap").waitForExistence(timeout: 10), "The work did not start.")
                RunLoop.current.run(until: Date().addingTimeInterval(3))
                tap("elder-work-tap")
                tap("elder-work-stop")
                if scene == "fit" {
                    XCTAssertTrue(element("elder-drift-foggy").waitForExistence(timeout: 10), "The question about drifting did not come.")
                    shot("86-drift")
                    tap("elder-drift-foggy")
                }
                XCTAssertTrue(element("elder-work-done").waitForExistence(timeout: 10), "The work has no ending.")
                shot(end)
            }
            if scene == "seven" {
                XCTAssertTrue(element("elder-share").waitForExistence(timeout: 20), "The seventh day cannot be shown to a friend.")
                shot("73-seven-share")
                tap("elder-share")
                let sheet = app.otherElements["ActivityListView"].firstMatch
                XCTAssertTrue(sheet.waitForExistence(timeout: 20), "The share sheet did not open.")
                shot("74-share-sheet")
            }
            if scene == "relief" {
                for answer in ["lighter", "little", "same", "heavier"] {
                    XCTAssertTrue(element("elder-relief-" + answer).exists)
                }
                XCTAssertFalse(element("elder-relief-share").exists, "Simulator answers must stay on the device.")
                reveal(element("elder-relief-heavier"))
                tap("elder-relief-heavier")
                XCTAssertTrue(element("elder-relief-next").waitForExistence(timeout: 10))
                shot("67-relief-reply")
                tap("elder-relief-next")
                XCTAssertTrue(element("elder-hard-safe").waitForExistence(timeout: 10))
            }
            if scene == "times" {
                XCTAssertFalse(element("elder-times-self").exists, "The person is asked to choose the times.")
                tap("elder-times-later")
                XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "Saying not now did not lead home.")
            }
            if scene == "reliefskip" {
                tap("elder-relief-skip")
                XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10))
            }
            if scene == "ten" {
                tap("elder-ten-plan")
                XCTAssertTrue(element("elder-ten-try").waitForExistence(timeout: 10), "The thirty days did not open.")
                shot("56-thirty-days")
            }
            if scene == "plans" {
                tap("paywall-entry-continue")
                XCTAssertTrue(element("paywall-compare-continue").waitForExistence(timeout: 10), "The table did not open.")
                shot("57-compare")
            }
        }

        // Outside the app, the row stands beside the camera while today has no drop.
        openScene("island")
        XCTAssertTrue(element("elder-jar").waitForExistence(timeout: 60), "Home did not open: island")
        XCUIDevice.shared.press(.home)
        XCTAssertTrue(app.wait(for: .runningBackground, timeout: 20) || app.state == .runningBackgroundSuspended, "The app did not leave the screen.")
        let limit = Date().addingTimeInterval(30)
        while !islandIsWide(), Date() < limit { RunLoop.current.run(until: Date().addingTimeInterval(1)) }
        RunLoop.current.run(until: Date().addingTimeInterval(1))
        shot("64-island")
        XCTAssertTrue(islandIsWide(), "The row did not appear beside the camera.")

        // The last line of the sermon and the following precept cite their own words.
        for name in ["60-guest", "61-chou", "62-yoru", "63-arrows"] {
            let scene = String(name.dropFirst(3))
            openScene(scene)
            XCTAssertTrue(element("elder-skip").waitForExistence(timeout: 60), "No sermon: \(scene)")
            if scene == "arrows" {
                let sermon = app.staticTexts.matching(NSPredicate(format: "identifier == %@ AND label == %@", "elder-note", "SN 36.6")).firstMatch
                XCTAssertTrue(sermon.waitForExistence(timeout: 90), "Missing source on the sermon")
            }
            XCTAssertTrue(element("elder-next").waitForExistence(timeout: 90), "No final precept: \(scene)")
            let note = element("elder-note")
            XCTAssertTrue(note.waitForExistence(timeout: 5))
            XCTAssertEqual(note.label, "AN 8.39", "The precept has its own source: \(scene)")
            shot(name)
        }
    }

    /// The black around the camera reaches a third of the way in only while something stands beside it.
    @MainActor private func islandIsWide() -> Bool {
        guard let image = XCUIScreen.main.screenshot().image.cgImage,
              let dot = image.cropping(to: CGRect(x: image.width * 316 / 1000, y: image.height * 32 / 1000, width: 1, height: 1)) else { return false }
        var rgba = [UInt8](repeating: 255, count: 4)
        CGContext(data: &rgba, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(),
                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)?.draw(dot, in: CGRect(x: 0, y: 0, width: 1, height: 1))
        return rgba[..<3].allSatisfy { $0 < 24 }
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
    /// A row scrolled out of a List can leave the tree, so a missing position tries down first
    /// and then sweeps up, instead of only scrolling down.
    @MainActor private func reveal(_ target: XCUIElement) {
        var below = true
        for attempt in 0..<18 {
            let frame = position(target)
            if let frame, isOnScreen(frame, clear: true) { return }
            guard alertsClear() else { return XCTFail("Unexpected alert during scroll.") }
            if let frame {
                below = frame.midY > app.frame.midY
            } else if attempt == 9 {
                below = false
            }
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

/// Real 1.15.5 (1061) English 7-scene recording for the YC demo video (team/applications/yc-demo-1229/README.md).
final class YCDemoRecordTests: XCTestCase {
    private var app: XCUIApplication!
    private var springboard: XCUIApplication { XCUIApplication(bundleIdentifier: "com.apple.springboard") }
    private var seq = 0

    override func setUpWithError() throws {
        continueAfterFailure = false
    }

    private func signal(_ action: String, _ scene: String) {
        seq += 1
        let ts = String(format: "%.6f", Date().timeIntervalSince1970)
        let payload = "\(seq)|\(action)|\(scene)|\(ts)\n"
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("yc-demo-cmd.txt")
        try? payload.write(to: url, atomically: true, encoding: .utf8)
        NSLog("%@", "YC_DEMO_CMD \(payload)")
    }

    private func hold(_ seconds: TimeInterval) {
        RunLoop.current.run(until: Date().addingTimeInterval(seconds))
    }

    @MainActor private func element(_ id: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: id).firstMatch
    }

    @MainActor private func tap(_ id: String, timeout: TimeInterval = 20,
                                file: StaticString = #filePath, line: UInt = #line) {
        let target = element(id)
        XCTAssertTrue(target.waitForExistence(timeout: timeout), "Missing \(id)", file: file, line: line)
        target.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
    }

    @MainActor private func launchApp(scene: String? = nil) {
        app = XCUIApplication()
        var args = ["-ANICCA_LANG", "en", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        if let scene { args += ["-elderScene", scene] }
        app.launchArguments = args
        app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"
        app.launchEnvironment["TZ"] = "Asia/Bangkok"
        app.launch()
    }

    @MainActor private func cancelStoreSignInIfPresent() {
        let alerts = springboard.alerts
        guard alerts.firstMatch.waitForExistence(timeout: 3) else { return }
        let cancel = alerts.firstMatch.buttons["Cancel"]
        if cancel.exists && cancel.isHittable {
            cancel.tap()
            _ = alerts.firstMatch.waitForNonExistence(timeout: 5)
        }
    }

    @MainActor private func allowNotificationsIfPrompted() {
        let alerts = springboard.alerts
        guard alerts.firstMatch.waitForExistence(timeout: 10) else { return }
        let allow = alerts.firstMatch.buttons["Allow"]
        if allow.exists && allow.isHittable {
            allow.tap()
            _ = alerts.firstMatch.waitForNonExistence(timeout: 5)
        }
    }

    @MainActor private func reveal(_ target: XCUIElement) {
        for _ in 0..<8 {
            let frame = target.frame
            if !frame.isEmpty && app.frame.insetBy(dx: 0, dy: 24).contains(frame) && target.isHittable { return }
            let below = frame.isEmpty || frame.midY > app.frame.midY
            let from = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: below ? 0.72 : 0.28))
            let to = app.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: below ? 0.30 : 0.70))
            from.press(forDuration: 0.05, thenDragTo: to, withVelocity: .default, thenHoldForDuration: 0.1)
            hold(0.3)
        }
    }

    @MainActor
    func testRecordSevenScenes() throws {
        executionTimeAllowance = 900

        // --- Setup (not recorded): pass first minute, grant notifications, reach clean morning Home ---
        launchApp()
        XCTAssertTrue(element("elder-words").waitForExistence(timeout: 60), "Elder did not appear.")
        cancelStoreSignInIfPresent()
        tap("elder-start-voice", timeout: 15)
        tap("elder-pick-none", timeout: 120)
        tap("elder-pick-never", timeout: 120)
        tap("elder-ask-skip", timeout: 60)
        // Accept notifications so Scene 02 delivers a real morning iOS notification banner.
        tap("elder-next", timeout: 60)
        allowNotificationsIfPrompted()
        tap("paywall-entry-free", timeout: 60)
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 30), "Home did not open after setup.")
        hold(1.5)

        // --- Scene 01 (0-6s): Home. Elder speaks first. ---
        app.terminate()
        hold(1.0)
        signal("START", "01-home-elder-speaks")
        hold(0.6)
        launchApp()
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 30), "Scene 01 Home did not open.")
        hold(7.5)
        signal("END", "01-home-elder-speaks")
        hold(2.5)

        // --- Scene 02 (6-18s): Tap morning notification -> Elder's short sermon (with voice). ---
        app.terminate()
        hold(0.6)
        launchApp(scene: "morningBell")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 30), "Scene 02 trigger launch failed.")
        hold(0.7)
        XCUIDevice.shared.press(.home)
        hold(0.6)
        signal("START", "02-morning-notification-sermon")
        let bannerPred = NSPredicate(format: "identifier == 'NotificationShortLookView' OR label CONTAINS 'You sat down' OR label CONTAINS 'Look at this glass'")
        let banner = springboard.descendants(matching: .any).matching(bannerPred).firstMatch
        XCTAssertTrue(banner.waitForExistence(timeout: 15), "Morning notification banner did not appear.")
        hold(1.8)
        banner.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
        XCTAssertTrue(element("elder-skip").waitForExistence(timeout: 20), "Sermon did not open from notification.")
        hold(17.5)
        signal("END", "02-morning-notification-sermon")
        hold(2.5)

        // --- Scene 03 (18-32s): Sit 1 minute. Ending bell. ---
        app.terminate()
        hold(0.6)
        launchApp()
        XCTAssertTrue(element("elder-tile-sit").waitForExistence(timeout: 30), "Scene 03 Home did not open.")
        hold(1.2)
        signal("START", "03-one-minute-sit-bell")
        hold(0.8)
        tap("elder-tile-sit", timeout: 15)
        XCTAssertTrue(element("elder-sit-stop").waitForExistence(timeout: 20), "1-minute sit did not start.")
        // Wait naturally for the full 1:00 -> 0:00 sit and ending bell (no speed-up).
        XCTAssertTrue(element("elder-next").waitForExistence(timeout: 95), "1-minute sit did not finish naturally.")
        // Let the ending bell resonance (4s) and Elder's closing voice finish.
        hold(11.0)
        signal("END", "03-one-minute-sit-bell")
        hold(2.5)

        // --- Scene 06 (56-66s): One drop in water jar. Streak days. ---
        // Recorded immediately after Scene 03 while v13.elder.dropped is unset so afterPractice() triggers dropping:true naturally.
        signal("START", "06-water-jar-drop-streak")
        hold(0.8)
        tap("elder-next", timeout: 15)
        XCTAssertTrue(element("elder-close").waitForExistence(timeout: 20), "Water jar did not open.")
        hold(9.5)
        signal("END", "06-water-jar-drop-streak")
        hold(2.5)

        // Unrecorded transition: consume one-time ElderTimesView if it appears after first drop, then reopen Jar for Scene 07.
        tap("elder-close", timeout: 15)
        hold(2.0)
        if element("elder-times-later").waitForExistence(timeout: 3) {
            tap("elder-times-later", timeout: 10)
        }
        XCTAssertTrue(element("elder-jar").waitForExistence(timeout: 20), "Home did not appear after jar.")
        tap("elder-jar", timeout: 15)
        XCTAssertTrue(element("elder-close").waitForExistence(timeout: 15), "Jar did not reopen for Scene 07.")
        hold(1.0)

        // --- Scene 07 (66-75s): Return to Home. Elder. ---
        signal("START", "07-return-home-elder")
        hold(0.8)
        tap("elder-close", timeout: 15)
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 20), "Did not return to Home.")
        hold(8.0)
        signal("END", "07-return-home-elder")
        hold(2.5)

        // --- Scene 04 (32-44s): Ask one precept -> answer -> Elder's reply. ---
        XCTAssertTrue(element("elder-tile-precepts").waitForExistence(timeout: 15), "Precepts tile missing.")
        hold(0.8)
        signal("START", "04-precept-answer-reply")
        hold(0.8)
        tap("elder-tile-precepts", timeout: 15)
        XCTAssertTrue(element("elder-mirror-hard").waitForExistence(timeout: 30), "First precept did not appear.")
        hold(4.2)
        tap("elder-mirror-hard", timeout: 15)
        hold(7.5)
        signal("END", "04-precept-answer-reply")
        hold(2.5)

        // --- Scene 05 (44-56s, 1.15.5): Menu -> "Tap when you notice" -> tap a few times -> self-notice count. ---
        app.terminate()
        hold(0.6)
        launchApp()
        XCTAssertTrue(element("elder-menu").waitForExistence(timeout: 30), "Scene 05 Home did not open.")
        hold(1.2)
        signal("START", "05-menu-notice-count-1.15.5")
        hold(0.8)
        tap("elder-menu", timeout: 15)
        XCTAssertTrue(element("v13-menu-daily").waitForExistence(timeout: 15), "Menu did not open.")
        hold(0.8)
        let noticeRow = element("v13-menu-notice")
        reveal(noticeRow)
        tap("v13-menu-notice", timeout: 15)
        XCTAssertTrue(element("elder-work-begin").waitForExistence(timeout: 15), "Notice intro did not open.")
        hold(3.8)
        tap("elder-work-begin", timeout: 15)
        XCTAssertTrue(element("elder-work-tap").waitForExistence(timeout: 15), "Notice work did not begin.")
        hold(2.2)
        tap("elder-work-tap", timeout: 10)
        hold(2.2)
        tap("elder-work-tap", timeout: 10)
        hold(2.2)
        tap("elder-work-tap", timeout: 10)
        hold(1.8)
        tap("elder-work-stop", timeout: 10)
        XCTAssertTrue(element("elder-work-done").waitForExistence(timeout: 15), "Notice done screen did not appear.")
        hold(7.5)
        signal("END", "05-menu-notice-count-1.15.5")
        hold(2.5)
    }
}
