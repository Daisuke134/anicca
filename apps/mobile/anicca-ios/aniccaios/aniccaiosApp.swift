//
//  aniccaiosApp.swift
//  aniccaios
//
//  Created by CBNS03 on 2025/11/02.
//

import Combine
import SwiftUI
import Sentry

@main
struct aniccaiosApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @StateObject private var appState = AppState.shared

    init() {
        guard let rawDSN = Bundle.main.object(forInfoDictionaryKey: "SENTRY_DSN") as? String else { return }
        let dsn = rawDSN.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !dsn.isEmpty, !dsn.contains("$(") else { return }

        SentrySDK.start { options in
            options.dsn = dsn
            options.sendDefaultPii = false
            options.tracesSampleRate = 0
        }

        #if DEBUG
        if ProcessInfo.processInfo.arguments.contains("-sentry-test-crash") {
            SentrySDK.crash()
        }
        #endif
    }

    var body: some Scene {
        WindowGroup {
            ContentRouterView()
                .environmentObject(appState)
                // v3: OSロケールに追従（locale overrideを撤廃）
                .tint(AppTheme.Colors.accent)
                .onAppear {
                    #if DEBUG
                    ScreenshotDebugManager.shared.configure()
                    #endif
                }
                .onOpenURL { url in
                    guard url.scheme == "anicca" else { return }

                    // 4-daily affirmation deep link: anicca://quote/<qid>
                    if url.host == "quote" {
                        let qid = url.lastPathComponent
                        if !qid.isEmpty && qid != "quote" {
                            QuoteNavigationCoordinator.shared.request(quoteID: qid, alertBody: nil)
                        }
                        return
                    }
                }
        }
    }
}
