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
        let close = app.descendants(matching: .any)["paywall-close-button"]
        XCTAssertTrue(close.waitForExistence(timeout: 20), "close button missing while plans load. \(Self.snapshot(app))")
        XCTAssertTrue(app.buttons["paywall-load-retry"].waitForExistence(timeout: 12), "retry never appeared. \(Self.snapshot(app))")
        XCTAssertTrue(app.staticTexts["paywall-load-failed"].exists)
        close.tap()
        XCTAssertTrue(app.buttons["v13-chat-send"].waitForExistence(timeout: 8), "close did not leave the paywall. \(Self.snapshot(app))")
    }

    /// The launch flag should open the paywall immediately. If it does not,
    /// walk the same v13 questions the live capture uses.
    @MainActor
    private func openPaywall(_ app: XCUIApplication) {
        let close = app.descendants(matching: .any)["paywall-close-button"]
        if close.waitForExistence(timeout: 20) { return }
        let onPaywallStep = app.descendants(matching: .any)["v13-root-step-16"].exists
            || app.descendants(matching: .any)["v13-paywall-real"].exists
        if onPaywallStep { return }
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

    private static func snapshot(_ app: XCUIApplication) -> String {
        let named = app.descendants(matching: .any).allElementsBoundByIndex.compactMap { element -> String? in
            let identifier = element.identifier
            if !identifier.isEmpty { return identifier }
            let label = element.label
            return label.isEmpty ? nil : label
        }
        return named.prefix(40).joined(separator: " | ")
    }

    @MainActor
    private func capture(lang: String, locale: String, name: String, annualName: String, monthlyName: String, trialMarker: String) throws {
        let app = XCUIApplication()
        app.launchArguments = ["-resetOnLaunch", "--screenshot-paywall", "-screenshot-paywall", "-AppleLanguages", "(\(lang))", "-AppleLocale", locale]
        app.launch()
        openPaywall(app)
        try Self.writeScreen(app, name: "\(name)-arrived")

        let annual = app.buttons["paywall-plan-annual"]
        let annualShown = annual.waitForExistence(timeout: 120)
        if !annualShown {
            let shot = XCUIScreen.main.screenshot()
            let dir = URL(fileURLWithPath: ProcessInfo.processInfo.environment["PAYWALL_PROOF_DIR"] ?? "/tmp/anicca-paywall-proof", isDirectory: true)
            try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
            try? shot.pngRepresentation.write(to: dir.appendingPathComponent("\(name)-failed.png"))
        }
        XCTAssertTrue(annualShown, "annual plan did not leave the spinner (\(lang)). \(Self.snapshot(app))")
        let monthly = app.buttons["paywall-plan-monthly"]
        XCTAssertTrue(monthly.waitForExistence(timeout: 5), "monthly plan missing (\(lang))")
        XCTAssertTrue(app.buttons["paywall-close-button"].exists)
        XCTAssertFalse(app.staticTexts["paywall-load-failed"].exists)
        XCTAssertTrue(app.staticTexts[annualName].waitForExistence(timeout: 5), "annual name missing")
        XCTAssertTrue(app.staticTexts[monthlyName].exists, "monthly name missing")
        let disclosure = app.staticTexts["paywall-billing-disclosure"]
        XCTAssertTrue(disclosure.waitForExistence(timeout: 10), "billing disclosure missing")
        XCTAssertTrue(disclosure.label.contains("59.99"), "annual price missing from disclosure: \(disclosure.label)")
        XCTAssertTrue(disclosure.label.localizedCaseInsensitiveContains(trialMarker), "trial line missing from disclosure: \(disclosure.label)")
        let monthlyPrice = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "14.99")).firstMatch
        XCTAssertTrue(monthlyPrice.waitForExistence(timeout: 5), "monthly price 14.99 not visible")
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
