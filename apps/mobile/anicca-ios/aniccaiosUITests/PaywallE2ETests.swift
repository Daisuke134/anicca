// PaywallE2ETests.swift
// 2026-06-23: ハードペイウォール E2E（StoreKit Configuration でログイン不要・無料購入）。
// `--screenshot-paywall` で paywall 直行 → スクショ → 購入 → 解錠検証。
// Test action の StoreKitConfigurationFileReference (Anicca.storekit) により simulator でサインイン不要。

import StoreKitTest
import XCTest

final class PaywallE2ETests: XCTestCase {

    override func setUpWithError() throws {
        continueAfterFailure = false
        // 通知許可・StoreKit 確認などのシステムダイアログを自動処理
        addUIInterruptionMonitor(withDescription: "System dialogs") { alert in
            let titles = ["Allow", "許可", "App の使用中は許可", "OK",
                          "Subscribe", "Confirm", "Buy", "購入", "確認", "購入する",
                          "Continue", "Done", "Not Now", "今はしない"]
            for t in titles where alert.buttons[t].exists {
                alert.buttons[t].tap()
                return true
            }
            return false
        }
    }

    private func launchPaywall(lang: String, locale: String) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = ["--screenshot-paywall",
                               "-AppleLanguages", "(\(lang))",
                               "-AppleLocale", locale]
        app.launch()
        return app
    }

    private func snap(_ name: String) {
        let s = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        s.name = name
        s.lifetime = .keepAlways
        add(s)
    }

    /// primer → PaywallVariantBView（paywall-plan-cta が出るまで）
    @discardableResult
    private func gotoPaywall(_ app: XCUIApplication) -> Bool {
        let primer = app.buttons["paywall-primer-cta"]
        if primer.waitForExistence(timeout: 25) { primer.tap() }
        return app.buttons["paywall-plan-cta"].waitForExistence(timeout: 25)
    }

    @MainActor
    func testPaywallScreenshotEN() throws {
        let app = launchPaywall(lang: "en", locale: "en_US")
        XCTAssertTrue(gotoPaywall(app), "EN paywall not reached")
        snap("paywall-EN")
        // no-trial: トライアルバッジが無い
        XCTAssertFalse(app.staticTexts["3 DAYS FREE"].exists, "trial badge must be gone")
    }

    @MainActor
    func testPaywallScreenshotJA() throws {
        let app = launchPaywall(lang: "ja", locale: "ja_JP")
        XCTAssertTrue(gotoPaywall(app), "JA paywall not reached")
        snap("paywall-JA")
        XCTAssertFalse(app.staticTexts["3日間無料"].exists, "trial badge must be gone")
    }

    /// ★ ハードペイウォール突破: 購入 → 解錠 ★
    @MainActor
    func testPurchaseUnlocksApp() throws {
        let app = launchPaywall(lang: "en", locale: "en_US")
        XCTAssertTrue(gotoPaywall(app), "paywall not reached")
        snap("before-purchase")

        // CTA（既定=年額選択）をタップ → StoreKit ローカル購入シート
        app.buttons["paywall-plan-cta"].tap()

        // 解錠まで「購入/確認/リテンションAccept」系ボタンを叩き続ける堅牢ループ。
        // StoreKit シート確認 + リテンション(Accept Offer) + paywall CTA 再タップを全部試す。
        let mypath = app.otherElements["mypath-root"]
        let sb = XCUIApplication(bundleIdentifier: "com.apple.springboard")
        let confirmTitles = ["Subscribe", "Confirm", "購入する", "購入", "Buy", "確認",
                             "Accept Offer", "オファーを受ける", "paywall-plan-cta"]
        var unlocked = false
        for _ in 0..<35 {
            if mypath.exists { unlocked = true; break }
            var tapped = false
            for t in confirmTitles {
                let b = app.buttons[t]
                if b.exists && b.isHittable { b.tap(); tapped = true; break }
                let s = sb.buttons[t]
                if s.exists && s.isHittable { s.tap(); tapped = true; break }
            }
            if !tapped { app.tap() } // interruption monitor 発火
            sleep(1)
        }
        unlocked = unlocked || mypath.waitForExistence(timeout: 10)
        snap("after-purchase")
        XCTAssertTrue(unlocked, "entitlement not unlocked after purchase (hard paywall not passed)")
    }

    /// Dais 最終チェック用: 英語・最初(onboarding)からアプリを起動し長時間保持（手動ウォークスルー）
    @MainActor
    func testManualWalkthrough() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-resetOnLaunch", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        sleep(1500) // 25分: Dais が最初から英語で全画面を手動確認
    }
}

/// Screenshots the live paywall with `Anicca.storekit` applied by the test
/// action (xcodebuild test), not by a bare `simctl install`.
final class PaywallStoreKitScreenshotTests: XCTestCase {
    private var session: SKTestSession?

    override func setUpWithError() throws {
        continueAfterFailure = false
        let storekit = try SKTestSession(configurationFileNamed: "Anicca")
        storekit.disableDialogs = true
        storekit.resetToDefaultState()
        storekit.clearTransactions()
        session = storekit
    }

    override func tearDownWithError() throws {
        session = nil
    }

    @MainActor
    func testPaywallStoreKitScreenshotJA() throws {
        try capture(lang: "ja", locale: "ja_JP", name: "paywall-ja", annualName: "年額プラン", monthlyName: "月額プラン", trialMarker: "無料")
    }

    @MainActor
    func testPaywallStoreKitScreenshotEN() throws {
        try capture(lang: "en", locale: "en_US", name: "paywall-en", annualName: "Annual Plan", monthlyName: "Monthly Plan", trialMarker: "free")
    }

    /// Offerings never arrive, so the paywall must show retry and still close.
    @MainActor
    func testPaywallLoadFailureKeepsCloseAndRetry() throws {
        let app = XCUIApplication()
        app.launchArguments = ["-resetOnLaunch", "--screenshot-paywall", "-screenshot-paywall", "UITESTING", "-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
        app.launch()
        openPaywall(app)
        try Self.writeScreen(app, name: "load-failed-screen")
        let failed = app.staticTexts["paywall-load-failed"]
        let failedLabel = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "Couldn't load plans")).firstMatch
        XCTAssertTrue(failed.waitForExistence(timeout: 15) || failedLabel.waitForExistence(timeout: 2), "load failure missing. \(Self.snapshot(app))")
        let retry = Self.firstExisting(app, identifier: "paywall-load-retry", label: "Reload plans", timeout: 8)
        XCTAssertTrue(retry.exists, "retry never appeared. \(Self.snapshot(app))")
        let close = Self.firstExisting(app, identifier: "paywall-close-button", label: "Close", timeout: 8)
        XCTAssertTrue(close.exists, "close button missing while plans load. \(Self.snapshot(app))")
        Self.tap(close, in: app)
        let leftPaywall = app.staticTexts["v13-chat-first-message"].waitForExistence(timeout: 8)
            || app.staticTexts["What Anicca learned"].exists
            || app.staticTexts["アニッチャが知ったこと"].exists
        XCTAssertTrue(leftPaywall, "close did not leave the paywall. \(Self.snapshot(app))")
    }

    /// The launch flag should open the paywall immediately. If it does not,
    /// walk the same v13 questions the live capture uses.
    @MainActor
    private func openPaywall(_ app: XCUIApplication) {
        if Self.firstExisting(app, identifier: "paywall-close-button", label: "Close", timeout: 4).exists { return }
        if Self.firstExisting(app, identifier: "paywall-close-button", label: "閉じる", timeout: 2).exists { return }
        if app.staticTexts["Annual Plan"].exists || app.staticTexts["年額プラン"].exists { return }
        if app.otherElements["v13-root-step-16"].exists || app.otherElements["v13-paywall-real"].exists { return }
        func tap(_ id: String) {
            let button = app.buttons[id]
            XCTAssertTrue(button.waitForExistence(timeout: 20), "missing \(id). \(Self.snapshot(app))")
            if button.isHittable {
                button.tap()
            } else {
                button.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
            }
        }
        func type(_ id: String, _ text: String) {
            let field = app.textFields[id].exists ? app.textFields[id] : app.textViews[id]
            XCTAssertTrue(field.waitForExistence(timeout: 15), "missing field \(id). \(Self.snapshot(app))")
            field.tap()
            field.typeText(text)
        }
        tap("v13-s00-continue")
        type("v13-s01-input", "Aoi")
        tap("v13-s01-continue")
        tap("v13-s02-skip")
        let steps = [
            ("v13-choice-25-34", "v13-s03-continue"),
            ("v13-choice-x", "v13-s04-continue"),
            ("v13-choice-57", "v13-s05-continue"),
            ("v13-choice-m", "v13-s06-continue"),
            ("v13-choice-ow2", "v13-s07-continue"),
            ("v13-choice-sp2", "v13-s08-continue"),
            ("v13-choice-rt2", "v13-s09-continue"),
            ("v13-scn-scn_e-e1", "v13-s10-continue"),
            ("v13-scn-scn_a-a1", "v13-s11-continue"),
            ("v13-scn-scn_c-c1", "v13-s12-continue"),
            ("v13-scn-scn_n-n1", "v13-s13-continue"),
            ("v13-scn-scn_o-o1", "v13-s14-continue"),
        ]
        for (choice, next) in steps {
            tap(choice)
            tap(next)
        }
        type("v13-s15-input", "Sleep before midnight")
        tap("v13-s15-continue")
        XCTAssertTrue(app.buttons["paywall-close-button"].waitForExistence(timeout: 20), "paywall did not open. \(Self.snapshot(app))")
    }

    @MainActor
    private static func writeScreen(_ app: XCUIApplication, name: String) throws {
        let shot = XCUIScreen.main.screenshot()
        let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["PAYWALL_PROOF_DIR"] ?? "/tmp/anicca-paywall-proof", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        try shot.pngRepresentation.write(to: dir.appendingPathComponent("\(name).png"))
    }

    /// Plan cards publish their titles and price labels. On iOS 26 a
    /// button identifier is dropped once its label has several
    /// accessibility children, so accept the button, its label, or the
    /// same identifier on an image or static text.
    @MainActor
    private static func firstExisting(_ app: XCUIApplication, identifier: String, label: String, timeout: TimeInterval) -> XCUIElement {
        let candidates = [
            app.buttons[identifier],
            app.buttons[label],
            app.images[identifier],
            app.staticTexts[identifier],
            app.staticTexts[label],
            app.otherElements[identifier],
        ]
        let slice = max(0.5, timeout / Double(candidates.count))
        for candidate in candidates {
            if candidate.waitForExistence(timeout: slice) { return candidate }
        }
        return candidates[0]
    }

    @MainActor
    private static func tap(_ element: XCUIElement, in app: XCUIApplication) {
        if element.exists && element.isHittable {
            element.tap()
            return
        }
        if element.exists {
            element.coordinate(withNormalizedOffset: CGVector(dx: 0.5, dy: 0.5)).tap()
            return
        }
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.91, dy: 0.07)).tap()
    }

    private static func snapshot(_ app: XCUIApplication) -> String {
        func named(_ query: XCUIElementQuery, prefix: String) -> [String] {
            query.allElementsBoundByIndex.prefix(40).compactMap { element in
                let name = element.identifier.isEmpty ? element.label : "\(element.identifier)=\(element.label)"
                if name.hasPrefix("v13-root") { return nil }
                return "\(prefix):\(name)"
            }
        }
        return (named(app.buttons, prefix: "B") + named(app.staticTexts, prefix: "T")).joined(separator: " | ")
    }

    @MainActor
    private func capture(lang: String, locale: String, name: String, annualName: String, monthlyName: String, trialMarker: String) throws {
        let app = XCUIApplication()
        app.launchArguments = ["-resetOnLaunch", "--screenshot-paywall", "-screenshot-paywall", "-AppleLanguages", "(\(lang))", "-AppleLocale", locale]
        app.launch()
        openPaywall(app)
        try Self.writeScreen(app, name: "\(name)-arrived")

        let annual = app.staticTexts[annualName]
        let annualShown = annual.waitForExistence(timeout: 90)
        if !annualShown {
            let shot = XCUIScreen.main.screenshot()
            let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["PAYWALL_PROOF_DIR"] ?? "/tmp/anicca-paywall-proof", isDirectory: true)
            try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
            try? shot.pngRepresentation.write(to: dir.appendingPathComponent("\(name)-failed.png"))
        }
        XCTAssertTrue(annualShown, "annual plan did not leave the spinner (\(lang)). \(Self.snapshot(app))")
        let monthly = app.staticTexts[monthlyName]
        XCTAssertTrue(monthly.waitForExistence(timeout: 5), "monthly plan missing (\(lang))")
        let closeLabel = lang == "ja" ? "閉じる" : "Close"
        XCTAssertTrue(Self.firstExisting(app, identifier: "paywall-close-button", label: closeLabel, timeout: 6).exists, "close missing. \(Self.snapshot(app))")
        XCTAssertFalse(app.staticTexts["paywall-load-failed"].exists)
        let amounts = app.staticTexts.matching(identifier: "paywall-billed-amount")
        XCTAssertTrue(amounts.firstMatch.waitForExistence(timeout: 5), "prices missing")
        var sawAnnualPrice = false
        var sawMonthlyPrice = false
        for index in 0..<amounts.count {
            let label = amounts.element(boundBy: index).label
            if label.contains("59.99") { sawAnnualPrice = true }
            if label.contains("14.99") { sawMonthlyPrice = true }
        }
        XCTAssertTrue(sawAnnualPrice, "annual price 59.99 not visible")
        XCTAssertTrue(sawMonthlyPrice, "monthly price 14.99 not visible")
        let disclosureLabel = app.staticTexts.allElementsBoundByIndex.lazy.map(\.label).first { label in
            label.contains("59.99") && label.localizedCaseInsensitiveContains(trialMarker) && label.count > 24
        }
        XCTAssertNotNil(disclosureLabel, "billing disclosure missing. \(Self.snapshot(app))")
        XCTAssertTrue(annual.isHittable, "annual price is off the first screen")
        XCTAssertTrue(monthly.isHittable, "monthly price is off the first screen")

        let shot = XCUIScreen.main.screenshot()
        let attachment = XCTAttachment(screenshot: shot)
        attachment.name = name
        attachment.lifetime = .keepAlways
        add(attachment)

        let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["PAYWALL_PROOF_DIR"] ?? "/tmp/anicca-paywall-proof", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        try shot.pngRepresentation.write(to: dir.appendingPathComponent("\(name).png"))
    }
}

/// Walks "14 days of letting go" on the real screens: the first answer, three free days, the price and the purchase.
/// The price comes from `Anicca.storekit` and is a local test price.
final class LetGoStoreKitTests: XCTestCase {
    private var session: SKTestSession?

    override func setUpWithError() throws {
        continueAfterFailure = false
        let storekit = try SKTestSession(configurationFileNamed: "Anicca")
        storekit.resetToDefaultState()
        storekit.disableDialogs = true
        storekit.clearTransactions()
        storekit.storefront = "JPN"
        session = storekit
    }

    override func tearDownWithError() throws { session = nil }

    @MainActor
    func testThreeFreeDaysThenOnePaymentJA() throws { try walk(lang: "ja", locale: "ja_JP", buys: true) }

    @MainActor
    func testANoIsANoEN() throws { try walk(lang: "en", locale: "en_US", buys: false) }

    @MainActor
    private func walk(lang: String, locale: String, buys: Bool) throws {
        var app = launch(lang, locale, daysAhead: 0, reset: true)
        XCTAssertTrue(app.sliders["let-go-trouble"].waitForExistence(timeout: 40), app.debugDescription)
        app.sliders["let-go-trouble"].adjust(toNormalizedSliderPosition: 0.7)
        try shoot("let-go-\(lang)-1-before")
        tap("let-go-answer", in: app)

        for day in 1...3 {
            if day > 1 { app = launch(lang, locale, daysAhead: day - 1) }
            XCTAssertTrue(app.buttons["let-go-start"].waitForExistence(timeout: 40), "day \(day). \(app.debugDescription)")
            if day == 1 {
                try shoot("let-go-\(lang)-2-day1")
                tap("let-go-start", in: app)
                sleep(2)
                try shoot("let-go-\(lang)-3-timer")
            }
            tap("let-go-feeling-lighter", in: app)
            XCTAssertFalse(app.buttons["let-go-start"].waitForExistence(timeout: 3), "one day at a time")
            if day == 1 { try shoot("let-go-\(lang)-4-rest") }
        }

        app = launch(lang, locale, daysAhead: 3)
        XCTAssertTrue(app.buttons["let-go-buy"].waitForExistence(timeout: 40), app.debugDescription)
        XCTAssertTrue(app.buttons["let-go-buy"].label.contains("1,500"), app.buttons["let-go-buy"].label)
        XCTAssertTrue(app.buttons["let-go-not-now"].exists)
        try shoot("let-go-\(lang)-5-offer")
        tap("let-go-want-an_end", in: app)
        guard buys else {
            tap("let-go-not-now", in: app)
            XCTAssertFalse(app.alerts.firstMatch.waitForExistence(timeout: 2), "a no must not open anything else")
            return
        }
        tap("let-go-buy", in: app)
        XCTAssertTrue(app.buttons["let-go-start"].waitForExistence(timeout: 60), "paid, but day 4 did not open. \(app.debugDescription)")
        try shoot("let-go-\(lang)-6-day4")

        app = launch(lang, locale, daysAhead: 3)
        XCTAssertTrue(app.buttons["let-go-start"].waitForExistence(timeout: 40), "the purchase was forgotten after a restart")
    }

    @MainActor
    private func launch(_ lang: String, _ locale: String, daysAhead: Int, reset: Bool = false) -> XCUIApplication {
        let app = XCUIApplication()
        app.launchArguments = (reset ? ["-resetOnLaunch"] : []) + [
            "--let-go", "-letGoDaysAhead", "\(daysAhead)",
            "-anicca.device.v1", "6F9619FF-8B86-4011-B42D-00C04FC964FF",
            "-ANICCA_LANG", lang, "-AppleLanguages", "(\(lang))", "-AppleLocale", locale,
        ]
        app.launch()
        return app
    }

    @MainActor
    private func tap(_ id: String, in app: XCUIApplication) {
        let button = app.buttons[id]
        XCTAssertTrue(button.waitForExistence(timeout: 10), "missing \(id). \(app.debugDescription)")
        for _ in 0..<5 where !button.isHittable { app.swipeUp() }
        button.tap()
    }

    @MainActor
    private func shoot(_ name: String) throws {
        let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["PAYWALL_PROOF_DIR"] ?? "/tmp/anicca-paywall-proof", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        try XCUIScreen.main.screenshot().pngRepresentation.write(to: dir.appendingPathComponent("\(name).png"))
    }
}
