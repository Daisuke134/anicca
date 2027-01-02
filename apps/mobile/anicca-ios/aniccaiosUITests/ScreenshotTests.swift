// UITests/ScreenshotTests.swift
// l.md Bible Step 2: XCTAttachment でスクリーンショット撮影

import XCTest

/// The first minute as a person goes through it: two breaths, two answers, "No, thank you" to the plans.
/// Ends on the consent screen. Ids come from V13/Elder/ and Onboarding/PaywallIntroSteps.swift.
@MainActor
enum ElderFirstMinute {
    static func pass(_ app: XCUIApplication, worryID: String = "elder-pick-none", seen: (String) -> Void = { _ in },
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
        let worry = wait(worryID, 120)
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
        "ko": ("ko_KR", "들이쉬고", "내쉬고", "법문 듣기", "일 이어진 수행"),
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
        let voiceStart = app.buttons["elder-start-voice"]
        XCTAssertTrue(voiceStart.waitForExistence(timeout: 20), "The voice start button is missing.")
        shot("00-start", settledOn: voiceStart)
        guard voiceStart.isEnabled, voiceStart.wait(for: \.isHittable, toEqual: true, timeout: 10), alertsClear() else {
            return XCTFail("The voice start button cannot be pressed.")
        }
        voiceStart.tap()
        XCTAssertTrue(voiceStart.waitForNonExistence(timeout: 10), "The start screen did not close.")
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
        // "None" gives a lying practice at night, without the notice button exercised below.
        ElderFirstMinute.pass(app, worryID: "elder-pick-work") { name in shot(name == "worry" ? "03-worry" : name == "heard" ? "72-heard" : "04-path") }
        // The elder's room, then each practice that opens from it
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 30), "The elder's room did not open.")
        shot("05-home", settledOn: element("elder-main"))
        tap("elder-tile-aware")
        let noticed = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier == 'elder-tile-aware' AND label ENDSWITH ' 2'")).firstMatch
        shot("06-noticed", settledOn: noticed)
        let deedsBefore = element("elder-tile-deed").label
        tap("elder-tile-deed")
        XCTAssertTrue(element("elder-deed-ok").waitForExistence(timeout: 10), "The good deed did not open.")
        shot("07-deed")
        tap("elder-deed-ok")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10))
        XCTAssertEqual(element("elder-tile-deed").label, deedsBefore, "An acknowledgement counted as a deed.")
        let jar = element("elder-jar")
        guard jar.waitForExistence(timeout: 10), jar.wait(for: \.isEnabled, toEqual: true, timeout: 10),
              jar.wait(for: \.isHittable, toEqual: true, timeout: 10), alertsClear() else {
            return XCTFail("The jar was not tappable after the good deed.")
        }
        jar.tap()
        XCTAssertTrue(element("elder-jar-days").waitForExistence(timeout: 10), "The jar did not show the practice days.")
        XCTAssertTrue(element("elder-close").waitForExistence(timeout: 10), "The jar did not offer a way back.")
        XCTAssertFalse(element("elder-week-deed-give").exists, "An acknowledgement opened the weekly tally.")
        tap("elder-close")
        tap("elder-tile-sit")
        // Every practice asks the same question first: this long, or until I stop. The menu is the way out.
        XCTAssertTrue(element("elder-length-until").waitForExistence(timeout: 10), "The sit did not ask how long.")
        XCTAssertTrue(element("elder-menu").exists, "The length screen has no way out.")
        tap("elder-length-usual")
        XCTAssertTrue(element("elder-sit-stop").waitForExistence(timeout: 20), "The sit did not start.")
        // A tap counts only once the clock runs.
        let ticking = app.staticTexts.matching(NSPredicate(format: "identifier == 'elder-sit-left' AND label MATCHES '[0-9]+:[0-5][1-9]'")).firstMatch
        XCTAssertTrue(ticking.waitForExistence(timeout: 15), "The sit's clock did not start.")
        tap("elder-sit-tap")
        shot("09-sit")
        tap("elder-sit-stop")
        XCTAssertTrue(element("elder-sit-returns").waitForExistence(timeout: 10), "The sit did not say how often I came back.")
        tap("elder-next")   // stopped early: straight home
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 15), "Stopping the sit did not lead home.")

        // Menu. The elder speaks first: there is no chat to open.
        XCTAssertFalse(element("elder-talk").exists, "The retired chat button is visible.")
        tap("elder-menu")
        XCTAssertTrue(element("v13-menu-daily").waitForExistence(timeout: 10), "The menu has no daily word row.")
        XCTAssertFalse(element("v13-menu-talk").exists, "The retired chat row is visible.")
        let hasLongTalks = lang == "ja" || lang == "en"
        XCTAssertEqual(element("v13-menu-long").exists, hasLongTalks, "Long talks do not match the selected language.")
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
        XCTAssertTrue(element("v13-daily").waitForExistence(timeout: 10), "Daily words did not open.")
        XCTAssertTrue(element("v13-daily-bell-0").waitForExistence(timeout: 10), "The first scheduled bell is missing.")
        for id in ["v13-daily-theme-anger", "v13-daily-auto", "v13-daily-count", "v13-daily-time-0"] {
            XCTAssertFalse(element(id).exists, "A new person is asked to choose: \(id)")
        }
        shot("20-daily-words")
        // The two buttons stay at the bottom. Pulling the page down would close it.
        XCTAssertTrue(element("v13-daily-save").waitForExistence(timeout: 10), "The save button is missing.")
        XCTAssertTrue(element("v13-daily-close").waitForExistence(timeout: 10), "The back button is missing.")
        shot("21-daily-words-preview")
        tap("v13-daily-close")
        XCTAssertTrue(element("v13-daily").waitForNonExistence(timeout: 15), "Daily preview did not close.")
        reveal(element("v13-menu-write-review"))
        XCTAssertTrue(element("v13-menu-write-review").exists, "The App Store review link is missing from the menu.")
        shot("42-write-review")
        tap("v13-menu-close")
        XCTAssertTrue(element("v13-menu-close").waitForNonExistence(timeout: 10), "The menu did not close.")

        // Standing in the menu offers a guided or open session. Its own menu, once closed, leads home.
        tap("elder-menu")
        reveal(element("v13-menu-stand"))
        tap("v13-menu-stand")
        XCTAssertTrue(element("elder-length-usual").waitForExistence(timeout: 10))
        XCTAssertTrue(element("elder-length-until").exists)
        tap("elder-menu")
        tap("v13-menu-close")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10))

        // Back in the elder's room: the five mirrors, one of them hard, and the day's first drop
        tap("elder-tile-precepts")
        for index in 0..<5 {
            XCTAssertTrue(element("elder-mirror-kept").waitForExistence(timeout: 60), "A mirror is missing.")
            if index == 0 { shot("11-precepts") }
            tap(index == 1 ? "elder-mirror-hard" : "elder-mirror-kept")
            XCTAssertTrue(element("elder-mirror-kept").waitForNonExistence(timeout: 10), "A mirror did not answer.")
        }
        tap("elder-next")
        // From five in the evening, the day is summed up once before the jar.
        if element("elder-day-next").waitForExistence(timeout: 3) { tap("elder-day-next") }
        XCTAssertTrue(element("elder-jar-days").waitForExistence(timeout: 10), "The mirrors did not lead to the jar.")
        XCTAssertTrue(element("elder-jar-days").label.hasSuffix(" 1"), "The first drop did not count.")
        shot("12-first-drop")
        tap("elder-close")

        // Only reporting the deed after opening it again changes its count.
        tap("elder-tile-deed")
        XCTAssertTrue(element("elder-deed-confirm").waitForExistence(timeout: 10))
        tap("elder-deed-close")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10))
        XCTAssertEqual(element("elder-tile-deed").label, deedsBefore)
        tap("elder-tile-deed")
        tap("elder-deed-confirm")
        XCTAssertTrue(element("elder-jar-days").waitForExistence(timeout: 10))
        XCTAssertTrue(element("elder-jar-days").label.hasSuffix(" 1"), "A second practice added a second drop.")
        for kind in ["give", "keep", "grow"] {
            let row = element("elder-week-deed-" + kind)
            guard row.waitForExistence(timeout: 10), let frame = position(row), app.frame.contains(frame) else {
                return XCTFail("Weekly deed row missing or off screen: \(kind)")
            }
        }
        shot("08-jar", settledOn: element("elder-week-deed-grow"))
        tap("elder-close")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10))
        XCTAssertTrue(element("elder-tile-deed").label.hasSuffix(" 1"))
        tap("elder-tile-deed")
        XCTAssertTrue(element("elder-deed-close").waitForExistence(timeout: 10))
        XCTAssertFalse(element("elder-deed-confirm").exists)
        tap("elder-deed-close")

        // A hard moment, from the menu: two arrows, a breath, a talk, then home
        XCTAssertFalse(element("elder-hard").exists, "Home shows one thing to do and the jar.")
        tap("elder-menu")
        reveal(element("v13-menu-hard"))
        tap("v13-menu-hard")
        XCTAssertTrue(element("elder-hard-next").waitForExistence(timeout: 10), "The hard moment did not open.")
        XCTAssertFalse(element("elder-hard-crisis").exists, "Help lives in the menu, not on this path.")
        shot("13-hard")
        for _ in 0..<3 { tap("elder-hard-next") }   // two arrows, then one breath
        tap("elder-hard-teaching")
        // The long night talk, or the short one where it has no voice.
        let teaching = app.descendants(matching: .any).matching(NSPredicate(format: "identifier IN {'elder-long-end', 'elder-skip'}")).firstMatch
        XCTAssertTrue(teaching.waitForExistence(timeout: 10), "The teaching did not open.")
        if element("elder-long-end").exists {
            tap("elder-long-end")
        } else {
            for _ in 0..<24 where !element("elder-menu").exists {
                // Same reason as for the morning sermon: tap the place, not the button.
                if let frame = position(element("elder-next")) ?? position(element("elder-skip")) {
                    app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: frame.midX, dy: frame.midY)).tap()
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.6))
            }
        }

        // Help for a person in danger is always one row in the menu, right under the hard moment.
        checkHelp(capture: "13-help")

        // What the elder learned, from the menu. Forgetting removes it.
        tap("elder-menu")
        reveal(element("v13-menu-learned"))
        tap("v13-menu-learned")
        let targets = app.buttons.matching(identifier: "elder-forget-hard")
        let forget = targets.firstMatch
        let close = element("elder-close")
        let list = app.scrollViews.containing(.button, identifier: "elder-forget-hard").firstMatch
        let tomorrow = ["ja": "明日の戒：", "en": "Tomorrow:", "es": "Mañana:", "fr": "Demain :",
                        "de": "Morgen:", "pt-BR": "Amanhã:", "ko": "내일의 계:"]
        guard let prefix = tomorrow[lang], list.waitForExistence(timeout: 10), alertsClear() else {
            return XCTFail("The learned list with the hard precept did not open.")
        }
        // A delayed row can already have an accessibility frame while still transparent.
        // Scroll the list itself to its last card, not the sheet with its fixed Back button.
        list.swipeUp()
        let detail = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", prefix)).firstMatch
        guard detail.waitForExistence(timeout: 10), forget.wait(for: \.isEnabled, toEqual: true, timeout: 10),
              forget.wait(for: \.isHittable, toEqual: true, timeout: 10) else {
            return XCTFail("The hard precept and its forget button did not appear together.")
        }
        let controls = app.buttons.matching(NSPredicate(format: "identifier BEGINSWITH 'elder-forget-'"))
        func forgetIDs() -> [String] { controls.allElementsBoundByIndex.map(\.identifier).sorted() }
        let before = forgetIDs()
        guard targets.count == 1, before.count > 1, Set(before).count == before.count,
              let card = position(detail), let button = position(forget),
              let viewport = position(list), let footer = position(close),
              Self.learnedRowVisible(card: card, button: button, viewport: viewport, footer: footer) else {
            return XCTFail("The hard precept is clipped, ambiguous or covered by Back.")
        }
        shot("14-learned", settledOn: forget)
        guard position(detail) == card, position(forget) == button, position(close) == footer,
              position(list) == viewport, targets.count == 1, forget.isEnabled, forget.isHittable, alertsClear() else {
            return XCTFail("The learned row moved during capture.")
        }
        forget.tap()
        guard forget.waitForNonExistence(timeout: 10), detail.waitForNonExistence(timeout: 10),
              close.exists, close.isHittable, !element("v13-menu-close").exists,
              forgetIDs() == before.filter({ $0 != "elder-forget-hard" }) else {
            return XCTFail("Expected only the hard precept to disappear on the learned screen.")
        }
        tap("elder-close")
        // It was opened from the menu, so it goes back there.
        tap("v13-menu-close")

        // The noticing work starts from the menu at any time: two minutes, or until I stop.
        tap("elder-menu")
        reveal(element("v13-menu-notice"))
        tap("v13-menu-notice")
        XCTAssertTrue(element("elder-work-two").waitForExistence(timeout: 10), "The menu did not open the noticing work.")
        XCTAssertTrue(element("elder-work-until").exists, "The noticing work cannot be kept going until I stop.")
        tap("elder-work-until")
        XCTAssertTrue(element("elder-work-tap").waitForExistence(timeout: 10), "Until I stop did not start.")
        tap("elder-work-stop")
        XCTAssertTrue(element("elder-work-done").waitForExistence(timeout: 10), "A manual stop needs an ending.")
        XCTAssertFalse(element("elder-work-stay").exists, "An open exercise can't offer an extension.")
        tap("elder-work-done")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "Finishing the menu exercise did not lead home.")

        // The bell to strike by hand opens after the menu has closed. The first strike of a day offers one minute.
        tap("elder-menu")
        reveal(element("v13-menu-bell"))
        tap("v13-menu-bell")
        XCTAssertTrue(element("one-tap-bell").waitForExistence(timeout: 10), "The menu did not open the bell.")
        shot("87-bell")
        tap("one-tap-bell")
        XCTAssertTrue(element("one-tap-bell-sit").waitForExistence(timeout: 10), "The first strike did not offer one minute.")
        shot("88-bell-first")
        tap("one-tap-bell-sit")
        // The stop button is visible during preparation. Wait for the one-minute timer to tick.
        let bellCountdown = app.staticTexts.matching(NSPredicate(
            format: "identifier == 'elder-sit-left' AND label MATCHES '0:[45][0-9]'")).firstMatch
        XCTAssertTrue(bellCountdown.waitForExistence(timeout: 15), "The one-minute sit did not start.")
        tap("elder-sit-stop")
        tap("elder-next")
        tap("one-tap-bell-close")

        // The one thing handed over now depends on the hour: a sermon in the morning, a walk or a sit later.
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "The elder's room did not return.")
        if element("elder-main").label == said.listen {
            tap("elder-main")
            let end = element("elder-mind-ok")
            XCTAssertTrue(element("elder-skip").waitForExistence(timeout: 10), "The sermon did not start.")
            for _ in 0..<24 where !end.exists {
                // The skip button turns into the next one when the elder stops speaking. Tap the place, not the button:
                // a button that goes away in the middle of a tap fails the test.
                if let frame = position(element("elder-next")) ?? position(element("elder-skip")) {
                    app.coordinate(withNormalizedOffset: .zero).withOffset(CGVector(dx: frame.midX, dy: frame.midY)).tap()
                }
                RunLoop.current.run(until: Date().addingTimeInterval(0.6))
            }
            XCTAssertTrue(end.waitForExistence(timeout: 30), "The sermon did not lead to the thing to keep in mind.")
            tap("elder-mind-ok")
            XCTAssertTrue(element("elder-menu").waitForExistence(timeout: 10), "Today's practice did not open.")
            tap("elder-menu")
            tap("v13-menu-close")
            XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "Closing the menu did not lead home.")
        }

        // Scenes that come days or months later, opened directly (only the test build has this door)
        @MainActor func openScene(_ scene: String) {
            app.terminate()
            app.launchArguments = ["-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))", "-AppleLocale", locale, "-elderScene", scene]
            app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"
            app.launch()
        }
        let later = [("50-path", "elder-next"), ("51-ten", "elder-next"), ("52-month", "elder-next"),
                     ("53-vessels", "elder-next"), ("86-stones", "elder-stones-done"), ("87-stone", "elder-stone-place"), ("88-passes", "elder-passes-done"), ("89-week", "elder-week-done"), ("90-stroll", "elder-work-two"), ("91-bedtime", "elder-skip"), ("94-day", "elder-day-next"), ("95-lastbreath", "elder-last-breath"), ("96-heard", "elder-heard-done"), ("98-long", "elder-long-walk"), ("54-renew", "elder-renew-stop"), ("55-plans", "paywall-entry-continue"), ("65-begun", "paywall-begun-continue"),
                     ("58-broken", "elder-jar-days"), ("59-mend", "elder-jar-mend"),
                     ("69-rest", "elder-jar-rest"), ("70-seven", "elder-jar-steps"), ("71-times", "elder-times-keep"), ("75-told", "elder-skip"),
                     ("77-stand", "elder-sit-stop"), ("92-length", "elder-length-until"), ("93-open", "elder-sit-stop"), ("78-notice", "elder-work-two"), ("80-beat", "elder-work-begin"), ("82-fit", "elder-work-two"), ("84-gong", "elder-work-begin"),
                     ("66-relief", "elder-relief-skip"), ("68-reliefskip", "elder-relief-skip")]
        for (name, ready) in later {
            let scene = String(name.dropFirst(3))
            if scene == "long" && !hasLongTalks { continue }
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
                let source = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS '36.6'")).firstMatch
                XCTAssertTrue(source.waitForExistence(timeout: 60), "The source of the teaching is not shown.")
                shot("76-told-source", settledOn: source)
            }
            let ends = ["notice": "79-notice-end", "beat": "81-beat-end", "fit": "83-fit-end", "gong": "85-gong-end"]
            if let end = ends[scene] {
                // One tap, then stop: the counts are shown even when the work was short.
                tap(["notice", "fit"].contains(scene) ? "elder-work-two" : "elder-work-begin")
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
                if scene == "notice" {
                    XCTAssertFalse(element("elder-work-stay").exists, "An early stop is not two minutes.")
                }
                shot(end)
            }
            if scene == "stroll" {
                tap("elder-work-until")
                XCTAssertTrue(element("elder-work-tap").waitForExistence(timeout: 10), "Walking until I stop did not start.")
                tap("elder-work-stop")
                XCTAssertTrue(element("elder-work-done").waitForExistence(timeout: 10), "The walk has no ending.")
            }
            if scene == "seven" {
                XCTAssertTrue(element("elder-share").waitForExistence(timeout: 20), "The seventh day cannot be shown to a friend.")
                shot("73-seven-share")
                tap("elder-share")
                let sheet = app.otherElements["ActivityListView"].firstMatch
                XCTAssertTrue(sheet.waitForExistence(timeout: 20), "The share sheet did not open.")
                shot("74-share-sheet", settledOn: sheet.descendants(matching: .button).firstMatch)
            }
            if scene == "relief" {
                for answer in ["lighter", "little", "same", "heavier"] {
                    XCTAssertTrue(element("elder-relief-" + answer).exists)
                }
                reveal(element("elder-relief-heavier"))
                tap("elder-relief-heavier")
                XCTAssertTrue(element("elder-relief-next").waitForExistence(timeout: 10))
                XCTAssertFalse(element("elder-relief-send").exists, "Simulator answers must stay on the device.")
                shot("67-relief-reply")
                tap("elder-relief-next")
                XCTAssertTrue(element("elder-hard-next").waitForExistence(timeout: 10))
                checkHelp(capture: nil)
            }
            if scene == "times" {
                XCTAssertFalse(element("elder-times-self").exists, "The person is asked to choose the times.")
                tap("elder-times-later")
                XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "Finishing the menu exercise did not lead home.")
            }
            if scene == "long" {
                tap("elder-long-walk")
                XCTAssertTrue(element("elder-long-pause").waitForExistence(timeout: 10), "The long talk did not start.")
                let words = element("elder-long-pause").label
                tap("elder-long-pause")
                let paused = XCTNSPredicateExpectation(predicate: NSPredicate(format: "label != %@", words), object: element("elder-long-pause"))
                XCTAssertEqual(XCTWaiter.wait(for: [paused], timeout: 10), .completed, "The long talk cannot be paused.")
                shot("99-long-talk")
                tap("elder-long-end")
                XCTAssertTrue(element("elder-long-home").waitForExistence(timeout: 10), "Ending the long talk did not lead back to the list.")
            }
            if scene == "reliefskip" {
                tap("elder-relief-skip")
                XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10))
            }
            if scene == "ten" {
                tap("elder-next")
                XCTAssertTrue(element("elder-ten-plan").waitForExistence(timeout: 10), "The ten days did not open.")
                shot("97-ten-days")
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
            XCTAssertTrue(element("elder-mind-ok").waitForExistence(timeout: 90), "No final precept: \(scene)")
            let note = element("elder-note")
            XCTAssertTrue(note.waitForExistence(timeout: 5))
            XCTAssertEqual(note.label, "AN 8.39", "The precept has its own source: \(scene)")
            shot(name)
        }
    }

    /// The checks before a release that need the real plans. They used to wait for a GitHub Mac with Maestro (maestro/gate/02, 05, 07).
    /// Runs after testScreens, by name. Nothing is bought.
    @MainActor
    func testStoreGate() throws {
        continueAfterFailure = false
        executionTimeAllowance = 600
        guard let lang = ProcessInfo.processInfo.environment["ANICCA_SCREENS_LOCALE"], let said = Self.walked[lang] else {
            throw XCTSkip("The gate requires a fresh simulator and an explicit locale.")
        }
        let base = ["-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))", "-AppleLocale", said.locale]
        app = XCUIApplication()
        app.launchEnvironment["V13_MANAGER_BASE_URL"] = "offline-screens"

        // The path to the plans: yearly and monthly are sold, weekly and lifetime are not, and the page can be left without paying.
        app.launchArguments = base + ["-elderScene", "plans"]
        app.launch()
        XCTAssertTrue(element("paywall-entry-continue").waitForExistence(timeout: 60), "The plans did not open.")
        tap("paywall-entry-continue")
        tap("paywall-compare-continue")
        let limit = Date().addingTimeInterval(60)
        while !element("paywall-plan-annual").exists, !element("paywall-load-retry").exists, Date() < limit {
            // The day-by-day page stands in between only when the store says the trial is still open.
            // That page promises a notice, so it asks iOS for notifications. The gate never grants them.
            let refuse = springboard.alerts.buttons.matching(NSPredicate(format: "label IN %@", ["Don’t Allow", "Don't Allow", "許可しない"] as NSArray)).firstMatch
            if refuse.exists { refuse.tap() } else if element("paywall-reminder-continue").exists { tap("paywall-reminder-continue") }
            RunLoop.current.run(until: Date().addingTimeInterval(1))
        }
        // The walk is built without the store key, so that it can reach no real server: its plans never load.
        // What must hold there is that the page says so, offers to try again and can still be left without paying.
        if element("paywall-load-retry").exists {
            XCTAssertTrue(element("paywall-load-failed").exists, "The page does not say that the plans did not load.")
        } else {
            XCTAssertTrue(element("paywall-plan-annual").exists, "The yearly plan did not load.")
            XCTAssertTrue(element("paywall-plan-monthly").exists, "The monthly plan is missing.")
            for gone in ["paywall-plan-weekly", "paywall-plan-lifetime"] {
                XCTAssertFalse(element(gone).exists, "A plan that is not for sale is shown: \(gone)")
            }
            XCTAssertTrue(element("paywall-plan-cta").exists, "The plans have no button.")
            XCTAssertTrue(element("paywall-billing-disclosure").exists, "The price is not explained.")
        }
        shot("gate-plans")
        tap("paywall-close-button")
        XCTAssertTrue(element("paywall-close-button").waitForNonExistence(timeout: 15), "The plans cannot be left without paying.")

        // The elder's room. The menu reaches its last rows and leads back.
        // testScreens runs first on the same simulator and leaves a person on their 30th day, who is met by a milestone and not by the room.
        // "home" is no made scene: it only keeps milestones away.
        app.terminate()
        app.launchArguments = base + ["-elderScene", "home"]
        app.launch()
        if element("elder-start-voice").waitForExistence(timeout: 10) { ElderFirstMinute.pass(app) }
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 60), "The elder's room did not open.")
        tap("elder-menu")
        reveal(element("v13-menu-reminders"))
        reveal(element("v13-menu-about"))
        tap("v13-menu-about")
        XCTAssertTrue(element("v13-menu-voice").waitForExistence(timeout: 10), "The page about the app did not open.")
        tap("v13-menu-back")
        XCTAssertFalse(element("v13-research-consent").exists, "A retired choice is visible.")
        tap("v13-menu-close")
        XCTAssertTrue(element("v13-menu-close").waitForNonExistence(timeout: 10), "The menu did not close.")
        XCTAssertTrue(element("elder-main").waitForExistence(timeout: 10), "The menu did not lead back to the room.")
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

    /// Check both entrances without following the phone or directory link.
    @MainActor private func checkHelp(capture name: String?) {
        tap("elder-menu")
        reveal(element("v13-menu-help"))
        tap("v13-menu-help")
        XCTAssertTrue(element("v13-crisis-card").waitForExistence(timeout: 10), "Help did not open.")
        let link = app.descendants(matching: .any).matching(NSPredicate(
            format: "identifier IN {'v13-crisis-line', 'v13-crisis-directory'}")).firstMatch
        XCTAssertTrue(link.waitForExistence(timeout: 10), "No phone or support directory was offered.")
        if let name { shot(name, settledOn: element("v13-crisis-card")) }
        tap("v13-menu-back")
        tap("v13-menu-close")
    }

    private static func learnedRowVisible(card: CGRect, button: CGRect, viewport: CGRect, footer: CGRect) -> Bool {
        viewport.contains(card) && viewport.contains(button)
            && card.minY <= button.midY && button.midY <= card.maxY
            && card.maxY < footer.minY && button.maxY < footer.minY
    }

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

    /// The center is on the screen, clear of the sheet header and the tab bar when `clear` is set.
    private static let sheetHeader: CGFloat = 140
    @MainActor private func isOnScreen(_ frame: CGRect, clear: Bool = false) -> Bool {
        let screen = app.frame
        return frame.midX > screen.minX && frame.midX < screen.maxX
            && frame.midY > screen.minY + (clear ? Self.sheetHeader : 0) && frame.midY < screen.maxY - (clear ? 120 : 0)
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
        guard isOnScreen(frame), frame.midY > app.frame.minY + Self.sheetHeader else { return XCTFail("Expected control not reachable by bounded scroll.") }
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

    @MainActor private func shot(_ name: String, settledOn target: XCUIElement? = nil) {
        if let target {
            // Existence can precede the last slide or crossfade. Don't delay transient shots such as the first drop.
            var last: CGRect?
            var stable = 0
            for _ in 0..<20 {
                let frame = position(target)
                if let frame, isOnScreen(frame), frame == last {
                    stable += 1
                    if stable == 3 { break }
                } else {
                    stable = 0
                }
                last = frame
                RunLoop.current.run(until: Date().addingTimeInterval(0.3))
            }
            guard stable == 3 else { return XCTFail("Capture did not settle: \(name)") }
        }
        guard alertsClear() else { return XCTFail("Unexpected alert before capture.") }
        let png = XCUIScreen.main.screenshot().pngRepresentation
        guard alertsClear() else { return XCTFail("Unexpected alert during capture.") }
        let attachment = XCTAttachment(data: png, uniformTypeIdentifier: "public.png")
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)
    }
}
