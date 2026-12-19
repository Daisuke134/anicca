//
//  aniccaiosApp.swift
//  aniccaios
//
//  Created by CBNS03 on 2025/11/02.
//

import Combine
import SwiftUI

@main
struct aniccaiosApp: App {
    @UIApplicationDelegateAdaptor(AppDelegate.self) private var appDelegate
    @StateObject private var appState = AppState.shared
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            V13Root()
                .environmentObject(appState)
                // v3: OSロケールに追従（locale overrideを撤廃）
                .tint(AppTheme.Colors.accent)
                .onAppear {
                    #if DEBUG
                    if !OfflineDockCapture.enabled { ScreenshotDebugManager.shared.configure() }
                    #endif
                }
                // 1.11.4: stamp authenticated foreground activity on each activation
                // so the backend can stop nudges after 7 inactive days (#1004).
                .task(id: scenePhase) {
                    guard !OfflineDockCapture.enabled, scenePhase == .active else { return }
                    await PushTokenService.shared.recordAppOpen()
                }
                .onOpenURL { url in
                    guard url.scheme == "anicca" else { return }

                    if url.host == "today" {
                        if url.pathComponents.contains("done") {
                            TodayRouter.shared.openDone(source: "url")
                        } else {
                            TodayRouter.shared.open(source: "url")
                        }
                        return
                    }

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
